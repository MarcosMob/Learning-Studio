#!/usr/bin/env python3
"""Generate a two-host conversational MP3 podcast from a JSON dialogue script using edge-tts."""

import argparse
import asyncio
import json
import pathlib
import sys
import tempfile

import edge_tts

# Valid 24 kHz, 48 kbps, mono MPEG-2 Layer III silent frame (144 bytes = 24 ms).
# Matches edge-tts default output format (audio-24khz-48kbitrate-mono-mp3).
SILENT_FRAME_24KHZ_48KBPS = b"\xff\xf3\x64\xc4" + (b"\x00" * 140)
FRAME_MS = 24.0


def strip_id3(data: bytes) -> bytes:
    """Remove leading ID3v2 and trailing ID3v1 tags so MP3 segments concatenate cleanly."""
    start = 0
    if len(data) >= 10 and data[:3] == b"ID3":
        size = (
            ((data[6] & 0x7F) << 21)
            | ((data[7] & 0x7F) << 14)
            | ((data[8] & 0x7F) << 7)
            | (data[9] & 0x7F)
        )
        start = min(len(data), 10 + size)
    end = len(data)
    if end - start >= 128 and data[end - 128 : end - 125] == b"TAG":
        end -= 128
    return data[start:end]


def make_silence(ms: int) -> bytes:
    if ms <= 0:
        return b""
    frames = max(1, round(ms / FRAME_MS))
    return SILENT_FRAME_24KHZ_48KBPS * frames


async def synth_turn(index: int, text: str, cfg: dict, tmp_dir: pathlib.Path, sem: asyncio.Semaphore) -> pathlib.Path:
    out_file = tmp_dir / f"turn_{index:04d}.mp3"
    async with sem:
        communicate = edge_tts.Communicate(
            text=text,
            voice=cfg["voice"],
            rate=cfg.get("rate", "+0%"),
            pitch=cfg.get("pitch", "+0Hz"),
        )
        await communicate.save(str(out_file))
    return out_file


async def build_podcast(script_path: pathlib.Path, out_path: pathlib.Path, concurrency: int) -> dict:
    data = json.loads(script_path.read_text(encoding="utf-8"))
    voices = data["voices"]
    turns = data["turns"]
    pause_ms = int(data.get("pause_ms", 350))
    silence = make_silence(pause_ms)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(concurrency)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        tasks = [
            synth_turn(i, t["text"].strip(), voices[t["speaker"]], tmp_dir, sem)
            for i, t in enumerate(turns)
        ]
        part_files = await asyncio.gather(*tasks)

        chunks = []
        for i, pf in enumerate(part_files):
            raw = strip_id3(pf.read_bytes())
            if not raw:
                raise RuntimeError(f"Empty audio generated for turn {i}")
            chunks.append(raw)
            if i < len(part_files) - 1 and silence:
                chunks.append(silence)

        merged = b"".join(chunks)
        out_path.write_bytes(merged)

    # Estimate duration from 48 kbps bitrate (6000 bytes/sec)
    est_seconds = round(len(merged) / 6000.0, 1)

    # Also write a readable Markdown transcript alongside the MP3
    transcript_path = out_path.with_suffix(".md")
    lines = [
        f"# {data.get('title', 'Podcast')}",
        "",
        f"- **Áudio:** [`{out_path.name}`](./{out_path.name})",
        f"- **Turnos:** {len(turns)} · **Duração estimada:** ~{int(est_seconds // 60)}m {int(est_seconds % 60):02d}s",
        "",
        "---",
        "",
    ]
    for i, t in enumerate(turns, 1):
        who = voices[t["speaker"]].get("name", t["speaker"])
        lines.append(f"**{who}:** {t['text'].strip()}")
        lines.append("")
    transcript_path.write_text("\n".join(lines), encoding="utf-8")

    return {
        "ok": True,
        "output": str(out_path),
        "transcript": str(transcript_path),
        "turns": len(turns),
        "bytes": len(merged),
        "estimated_seconds": est_seconds,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate conversational MP3 podcast via edge-tts.")
    parser.add_argument("script", help="Path to roteiro-podcast.json")
    parser.add_argument("--out", required=True, help="Output .mp3 path")
    parser.add_argument("--concurrency", type=int, default=4, help="Parallel TTS requests (default: 4)")
    args = parser.parse_args()

    result = asyncio.run(build_podcast(pathlib.Path(args.script), pathlib.Path(args.out), args.concurrency))
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
