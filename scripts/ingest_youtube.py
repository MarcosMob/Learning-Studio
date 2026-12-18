#!/usr/bin/env python3
"""Ingestão de vídeos e playlists do YouTube para o Learning Studio.

Extrai metadados e transcrições/legendas (sem baixar arquivos de vídeo pesados)
em Markdown estruturado pronto para as skills `research-assistant`,
`study-planner`, `aula-interativa`, `flashcard-generator` e `socratic-tutor`.

Uso:
  .venv/bin/python scripts/ingest_youtube.py "<URL_VIDEO_OU_PLAYLIST>"
  .venv/bin/python scripts/ingest_youtube.py "<URL_PLAYLIST>" --metadata-only
  .venv/bin/python scripts/ingest_youtube.py "<URL_PLAYLIST>" --range 1-5 --lang pt,pt-BR,en
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import tempfile
import time
import unicodedata
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

try:
    import yt_dlp
except ImportError:
    print(
        "Erro: 'yt-dlp' não encontrado. Instale com: .venv/bin/pip install -r requirements.txt",
        file=sys.stderr,
    )
    sys.exit(1)

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except ImportError:
    YouTubeTranscriptApi = None  # type: ignore[assignment]


@dataclass
class VideoResult:
    index: int
    video_id: str
    title: str
    channel: str
    url: str
    duration_seconds: int | None
    duration_hms: str
    status: str  # ok | metadata_only | no_transcript | error
    transcript_lang: str | None = None
    transcript_source: str | None = None  # manual | auto | yt-dlp | None
    word_count: int = 0
    file: str | None = None
    error: str | None = None


def slugify(text: str, max_len: int = 64) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", norm.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return (slug[:max_len].rstrip("-")) or "video"


def format_timestamp(seconds: float | int | None) -> str:
    if seconds is None or seconds < 0:
        return "00:00"
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def is_playlist_url(url: str, force_playlist: bool) -> bool:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    if parsed.path.rstrip("/").endswith("/playlist") and "list" in qs:
        return True
    if force_playlist and "list" in qs:
        return True
    return False


def parse_range(spec: str | None, total: int) -> tuple[int, int]:
    if not spec:
        return 1, total
    m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?", spec)
    if not m:
        raise ValueError(f"Intervalo inválido '{spec}'. Use formato N ou N-M (ex.: 1-5).")
    start = max(1, int(m.group(1)))
    end = int(m.group(2)) if m.group(2) else start
    if end < start:
        raise ValueError(f"Intervalo inválido '{spec}': fim menor que início.")
    return start, min(end, total)


def fetch_metadata(url: str, treat_as_playlist: bool) -> dict[str, Any]:
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist" if treat_as_playlist else False,
        "noplaylist": not treat_as_playlist,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if not isinstance(info, dict):
        raise RuntimeError("Não foi possível extrair metadados da URL fornecida.")
    return info


def _clean_snippet_text(raw: str) -> str:
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def group_snippets(snippets: list[dict[str, Any]], block_seconds: int = 45) -> list[tuple[str, str]]:
    """Agrupa legendas curtas em blocos legíveis com timestamp [MM:SS]."""
    blocks: list[tuple[str, str]] = []
    cur_start: float | None = None
    cur_parts: list[str] = []
    last_text = ""

    for item in snippets:
        txt = _clean_snippet_text(str(item.get("text", "")))
        if not txt or txt == last_text:
            continue
        last_text = txt
        start = float(item.get("start", 0.0))
        if cur_start is None:
            cur_start = start
            cur_parts = [txt]
        elif (start - cur_start) >= block_seconds or len(" ".join(cur_parts)) >= 480:
            blocks.append((format_timestamp(cur_start), " ".join(cur_parts)))
            cur_start = start
            cur_parts = [txt]
        else:
            cur_parts.append(txt)

    if cur_start is not None and cur_parts:
        blocks.append((format_timestamp(cur_start), " ".join(cur_parts)))
    return blocks


def _fetch_transcript_primary(video_id: str, langs: list[str]) -> tuple[list[dict[str, Any]], str, str] | None:
    if YouTubeTranscriptApi is None:
        return None
    api = YouTubeTranscriptApi()
    tlist = api.list(video_id)

    chosen = None
    source = "manual"
    try:
        chosen = tlist.find_manually_created_transcript(langs)
        source = "manual"
    except Exception:
        pass

    if chosen is None:
        try:
            chosen = tlist.find_generated_transcript(langs)
            source = "auto"
        except Exception:
            pass

    if chosen is None:
        available = list(tlist)
        if available:
            chosen = available[0]
            source = "auto" if getattr(chosen, "is_generated", False) else "manual"

    if chosen is None:
        return None

    fetched = chosen.fetch()
    raw_items = fetched.to_raw_data() if hasattr(fetched, "to_raw_data") else [
        {"text": getattr(s, "text", ""), "start": getattr(s, "start", 0.0), "duration": getattr(s, "duration", 0.0)}
        for s in fetched
    ]
    return raw_items, str(getattr(chosen, "language_code", "unknown")), source


def _parse_vtt(vtt_path: Path) -> list[dict[str, Any]]:
    content = vtt_path.read_text(encoding="utf-8", errors="ignore")
    snippets: list[dict[str, Any]] = []
    time_re = re.compile(r"(\d{2}:)?(\d{2}):(\d{2})[.,](\d{3})\s*-->")

    cur_start: float | None = None
    cur_lines: list[str] = []

    def flush() -> None:
        nonlocal cur_start, cur_lines
        if cur_start is not None and cur_lines:
            joined = _clean_snippet_text(" ".join(cur_lines))
            if joined:
                snippets.append({"start": cur_start, "text": joined})
        cur_start = None
        cur_lines = []

    for line in content.splitlines():
        s = line.strip()
        m = time_re.match(s)
        if m:
            flush()
            h = int(m.group(1)[:-1]) if m.group(1) else 0
            mn = int(m.group(2))
            sec = int(m.group(3))
            cur_start = h * 3600 + mn * 60 + sec
        elif not s:
            flush()
        elif cur_start is not None and not s.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            cur_lines.append(s)

    flush()
    return snippets


def _fetch_transcript_ytdlp(video_url: str, langs: list[str]) -> tuple[list[dict[str, Any]], str, str] | None:
    with tempfile.TemporaryDirectory(prefix="ls-yt-sub-") as tmp:
        ydl_opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "writesubtitles": True,
            "writeautomaticsub": True,
            "subtitleslangs": langs,
            "subtitlesformat": "vtt",
            "outtmpl": str(Path(tmp) / "%(id)s.%(ext)s"),
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
        vtt_files = sorted(Path(tmp).glob("*.vtt"))
        if not vtt_files:
            return None
        chosen = vtt_files[0]
        parts = chosen.stem.split(".")
        lang = parts[-1] if len(parts) > 1 else "unknown"
        snippets = _parse_vtt(chosen)
        if not snippets:
            return None
        return snippets, lang, "yt-dlp"


def fetch_transcript(video_id: str, video_url: str, langs: list[str]) -> tuple[list[dict[str, Any]], str, str] | None:
    try:
        res = _fetch_transcript_primary(video_id, langs)
        if res and res[0]:
            return res
    except Exception:
        pass

    try:
        res = _fetch_transcript_ytdlp(video_url, langs)
        if res and res[0]:
            return res
    except Exception:
        pass

    return None


def write_video_markdown(
    out_file: Path,
    res: VideoResult,
    blocks: list[tuple[str, str]],
    playlist_title: str | None = None,
) -> None:
    lines = [
        f"# {res.title}",
        "",
        f"- **Canal:** {res.channel}",
        f"- **URL:** {res.url}",
        f"- **Duração:** {res.duration_hms}",
        f"- **Idioma da legenda:** `{res.transcript_lang or 'n/a'}` ({res.transcript_source or 'n/a'})",
    ]
    if playlist_title:
        lines.append(f"- **Playlist:** {playlist_title} (vídeo #{res.index})")
    lines.extend([
        f"- **Palavras extraídas:** {res.word_count}",
        f"- **Ingerido em:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "---",
        "",
        "## Transcrição com Timestamps",
        "",
    ])
    for ts, paragraph in blocks:
        lines.append(f"- **[{ts}]** {paragraph}")
    lines.append("")
    out_file.write_text("\n".join(lines), encoding="utf-8")


def write_playlist_index(
    out_dir: Path,
    playlist_title: str,
    playlist_url: str,
    channel: str,
    total_in_playlist: int,
    results: list[VideoResult],
) -> None:
    md_lines = [
        f"# Playlist — {playlist_title}",
        "",
        f"- **Canal / Curador:** {channel}",
        f"- **URL:** {playlist_url}",
        f"- **Vídeos na playlist:** {total_in_playlist} (processados: {len(results)})",
        f"- **Gerado em:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## Índice de Vídeos",
        "",
        "| # | Título | Duração | Status | Legenda | Arquivo |",
        "| :-: | :--- | :-: | :-: | :-: | :--- |",
    ]
    for r in results:
        safe_title = r.title.replace("|", "\\|")
        file_col = f"[{Path(r.file).name}](./{Path(r.file).name})" if r.file else "—"
        lang_col = f"`{r.transcript_lang}` ({r.transcript_source})" if r.transcript_lang else "—"
        md_lines.append(
            f"| {r.index:02d} | [{safe_title}]({r.url}) | {r.duration_hms} | `{r.status}` | {lang_col} | {file_col} |"
        )
    md_lines.append("")
    (out_dir / "playlist-index.md").write_text("\n".join(md_lines), encoding="utf-8")
    (out_dir / "playlist-index.json").write_text(
        json.dumps(
            {
                "type": "playlist",
                "title": playlist_title,
                "channel": channel,
                "url": playlist_url,
                "total_in_playlist": total_in_playlist,
                "processed": len(results),
                "videos": [asdict(r) for r in results],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def process_single_video(
    entry: dict[str, Any],
    index: int,
    out_dir: Path,
    langs: list[str],
    metadata_only: bool,
    playlist_title: str | None = None,
    prefix_index: bool = False,
) -> VideoResult:
    vid = str(entry.get("id") or "")
    title = str(entry.get("title") or f"video-{vid or index}")
    channel = str(entry.get("channel") or entry.get("uploader") or "Desconhecido")
    url = str(entry.get("webpage_url") or entry.get("url") or f"https://www.youtube.com/watch?v={vid}")
    if vid and not url.startswith("http"):
        url = f"https://www.youtube.com/watch?v={vid}"
    duration = entry.get("duration")
    dur_int = int(duration) if isinstance(duration, (int, float)) else None

    res = VideoResult(
        index=index,
        video_id=vid,
        title=title,
        channel=channel,
        url=url,
        duration_seconds=dur_int,
        duration_hms=format_timestamp(dur_int),
        status="metadata_only" if metadata_only else "no_transcript",
    )

    if metadata_only:
        return res

    if not vid:
        res.status = "error"
        res.error = "ID de vídeo ausente (vídeo privado ou indisponível)."
        return res

    fetched = fetch_transcript(vid, url, langs)
    if not fetched:
        res.status = "no_transcript"
        res.error = "Nenhuma legenda/transcrição pública disponível."
        return res

    snippets, lang, source = fetched
    blocks = group_snippets(snippets)
    word_count = sum(len(p.split()) for _, p in blocks)

    res.status = "ok"
    res.transcript_lang = lang
    res.transcript_source = source
    res.word_count = word_count

    fname = f"{index:02d}-{slugify(title)}.md" if prefix_index else f"{slugify(title)}.md"
    out_file = out_dir / fname
    write_video_markdown(out_file, res, blocks, playlist_title=playlist_title)
    res.file = str(out_file)
    return res


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extrai metadados e transcrições de vídeos ou playlists do YouTube para estudo."
    )
    parser.add_argument("url", help="URL de um vídeo ou playlist pública do YouTube.")
    parser.add_argument(
        "--out",
        default=None,
        help="Diretório de saída (padrão: conteudo/youtube/<slug-do-titulo>/).",
    )
    parser.add_argument(
        "--lang",
        default="pt,pt-BR,en",
        help="Ordem de preferência de idiomas separados por vírgula (padrão: pt,pt-BR,en).",
    )
    parser.add_argument(
        "--playlist",
        action="store_true",
        help="Força o processamento como playlist quando a URL contém v= e list=.",
    )
    parser.add_argument(
        "--metadata-only",
        action="store_true",
        help="Extrai apenas títulos, URLs e durações (ideal para montar roadmap no study-planner).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Número máximo de vídeos a processar em uma playlist.",
    )
    parser.add_argument(
        "--range",
        dest="item_range",
        default=None,
        help="Intervalo 1-indexado de vídeos da playlist (ex.: 1-5).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Pausa em segundos entre vídeos de uma playlist (padrão: 0.5).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Exibe resumo final em JSON estruturado no stdout.",
    )
    args = parser.parse_args()

    langs = [x.strip() for x in args.lang.split(",") if x.strip()]
    treat_as_playlist = is_playlist_url(args.url, args.playlist)

    try:
        info = fetch_metadata(args.url, treat_as_playlist=treat_as_playlist)
    except Exception as exc:
        print(f"Erro ao obter metadados do YouTube: {exc}", file=sys.stderr)
        return 1

    entries = info.get("entries")
    is_pl = isinstance(entries, list)

    root_title = str(info.get("title") or "youtube-conteudo")
    out_dir = Path(args.out) if args.out else Path("conteudo") / "youtube" / slugify(root_title)
    out_dir.mkdir(parents=True, exist_ok=True)

    if is_pl:
        valid_entries = [e for e in entries if isinstance(e, dict)]
        total_pl = len(valid_entries)
        try:
            start_i, end_i = parse_range(args.item_range, total_pl)
        except ValueError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 2

        selected = list(enumerate(valid_entries, start=1))[start_i - 1 : end_i]
        if args.limit is not None:
            selected = selected[: max(0, args.limit)]

        pl_channel = str(info.get("channel") or info.get("uploader") or "Vários")
        pl_url = str(info.get("webpage_url") or args.url)

        results: list[VideoResult] = []
        for pos, (idx, entry) in enumerate(selected):
            if pos > 0 and not args.metadata_only and args.delay > 0:
                time.sleep(args.delay)
            r = process_single_video(
                entry=entry,
                index=idx,
                out_dir=out_dir,
                langs=langs,
                metadata_only=args.metadata_only,
                playlist_title=root_title,
                prefix_index=True,
            )
            results.append(r)

        write_playlist_index(out_dir, root_title, pl_url, pl_channel, total_pl, results)

        summary = {
            "ok": True,
            "type": "playlist",
            "title": root_title,
            "out_dir": str(out_dir),
            "total_in_playlist": total_pl,
            "processed": len(results),
            "with_transcript": sum(1 for r in results if r.status == "ok"),
            "without_transcript": sum(1 for r in results if r.status == "no_transcript"),
            "index_md": str(out_dir / "playlist-index.md"),
            "index_json": str(out_dir / "playlist-index.json"),
        }
    else:
        r = process_single_video(
            entry=info,
            index=1,
            out_dir=out_dir,
            langs=langs,
            metadata_only=args.metadata_only,
            prefix_index=False,
        )
        (out_dir / "metadata.json").write_text(
            json.dumps(asdict(r), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        summary = {
            "ok": r.status in ("ok", "metadata_only"),
            "type": "video",
            "title": r.title,
            "out_dir": str(out_dir),
            "status": r.status,
            "transcript_lang": r.transcript_lang,
            "transcript_source": r.transcript_source,
            "word_count": r.word_count,
            "file": r.file,
            "error": r.error,
        }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        if summary["type"] == "playlist":
            print(
                f"Playlist '{summary['title']}' processada: {summary['processed']}/{summary['total_in_playlist']} vídeos "
                f"(com legenda: {summary['with_transcript']}, sem legenda: {summary['without_transcript']})."
            )
            print(f"Índice salvo em: {summary['index_md']}")
        else:
            print(
                f"Vídeo '{summary['title']}' [{summary['status']}] "
                f"({summary['word_count']} palavras, idioma: {summary['transcript_lang'] or 'n/a'})."
            )
            if summary["file"]:
                print(f"Transcrição salva em: {summary['file']}")
            elif summary["error"]:
                print(f"Aviso: {summary['error']}")

    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
