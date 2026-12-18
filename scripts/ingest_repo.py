#!/usr/bin/env python3
"""Ingestão de repositórios GitHub para estudo no Learning Studio.

Faz clone raso (--depth 1) — ou sparse-checkout (--subdir) para repositórios
grandes — dentro de `conteudo/repos/<owner>-<repo>/repo/` (pasta ignorada no
Git) e gera `repo-map.md` + `repo-map.json` prontos para o `study-planner`
montar um roadmap dedicado por módulo/fluxo e o `research-assistant` gerar
notas citando arquivos reais.

Uso:
  python3 scripts/ingest_repo.py "pallets/flask"
  python3 scripts/ingest_repo.py "fastapi/fastapi" --subdir fastapi/routing --focus routing
  python3 scripts/ingest_repo.py "meu-usuario/repo-privado" --private
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".next",
    ".nuxt",
    "dist",
    "build",
    "target",
    "vendor",
    ".idea",
    ".vscode",
    "coverage",
    ".tox",
}

ENTRYPOINT_NAMES = {
    "readme.md",
    "readme.rst",
    "readme.txt",
    "pyproject.toml",
    "setup.py",
    "requirements.txt",
    "package.json",
    "tsconfig.json",
    "cargo.toml",
    "go.mod",
    "makefile",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "main.py",
    "app.py",
    "cli.py",
    "__init__.py",
    "index.ts",
    "index.js",
    "main.ts",
    "main.js",
    "main.go",
    "main.rs",
    "lib.rs",
}

EXT_LANG = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript (JSX)",
    ".js": "JavaScript",
    ".jsx": "JavaScript (JSX)",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".kt": "Kotlin",
    ".c": "C",
    ".h": "C/C++ Header",
    ".cpp": "C++",
    ".cs": "C#",
    ".rb": "Ruby",
    ".php": "PHP",
    ".sh": "Shell",
    ".sql": "SQL",
    ".md": "Markdown",
    ".rst": "reStructuredText",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".html": "HTML",
    ".css": "CSS",
}

LARGE_REPO_THRESHOLD = 150


def parse_repo_spec(spec: str) -> dict[str, str | None]:
    """Aceita 'owner/repo', URL HTTPS (incluindo /tree/<branch>/<subdir>) ou SSH."""
    raw = spec.strip()

    ssh_match = re.fullmatch(r"git@github\.com:([^/]+)/([^/]+?)(?:\.git)?/?", raw)
    if ssh_match:
        owner, repo = ssh_match.group(1), ssh_match.group(2)
        return {
            "owner": owner,
            "repo": repo,
            "clone_url": f"https://github.com/{owner}/{repo}.git",
            "web_url": f"https://github.com/{owner}/{repo}",
            "branch": None,
            "subdir": None,
        }

    short_match = re.fullmatch(r"([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?", raw)
    if short_match:
        owner, repo = short_match.group(1), short_match.group(2)
        return {
            "owner": owner,
            "repo": repo,
            "clone_url": f"https://github.com/{owner}/{repo}.git",
            "web_url": f"https://github.com/{owner}/{repo}",
            "branch": None,
            "subdir": None,
        }

    parsed = urlparse(raw)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        parts = [p for p in parsed.path.strip("/").split("/") if p]
        if len(parts) >= 2:
            owner = parts[0]
            repo = re.sub(r"\.git$", "", parts[1])
            branch = None
            subdir = None
            if len(parts) >= 4 and parts[2] == "tree":
                branch = parts[3]
                if len(parts) > 4:
                    subdir = "/".join(parts[4:])
            return {
                "owner": owner,
                "repo": repo,
                "clone_url": f"https://{parsed.netloc}/{owner}/{repo}.git",
                "web_url": f"https://{parsed.netloc}/{owner}/{repo}",
                "branch": branch,
                "subdir": subdir,
            }

    raise ValueError(
        f"Referência de repositório inválida: '{spec}'. Use 'owner/repo' ou URL do GitHub."
    )


def slugify(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip().lower()).strip("-") or "repo"


def load_gh_token(env_path: Path | None = None) -> str | None:
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "gh_token"):
        val = os.environ.get(key)
        if val and val.strip():
            return val.strip()

    candidates = [env_path] if env_path else [Path(".env")]
    for p in candidates:
        if p and p.is_file():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip().lower() in ("gh_token", "github_token"):
                    cleaned = v.strip().strip('"').strip("'")
                    if cleaned:
                        return cleaned
    return None


def run_git(
    args: list[str],
    cwd: Path | None = None,
    token: str | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    askpass_file: Path | None = None
    cmd = ["git"]
    try:
        if token:
            cmd.extend(["-c", "credential.helper="])
            fd, tmp_name = tempfile.mkstemp(prefix="ls-askpass-", suffix=".sh")
            askpass_file = Path(tmp_name)
            os.close(fd)
            askpass_file.write_text(
                "#!/usr/bin/env bash\n"
                'case "$1" in\n'
                '  *Username*) echo "x-access-token" ;;\n'
                '  *Password*) printf "%s\\n" "$LS_GIT_TOKEN" ;;\n'
                "esac\n",
                encoding="utf-8",
            )
            askpass_file.chmod(stat.S_IRWXU)
            env["GIT_ASKPASS"] = str(askpass_file)
            env["LS_GIT_TOKEN"] = token

        cmd.extend(args)
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip()
            if token:
                err = err.replace(token, "***")
            raise RuntimeError(f"git {' '.join(args[:3])} falhou: {err}")
        return proc
    finally:
        if askpass_file and askpass_file.exists():
            try:
                askpass_file.unlink()
            except OSError:
                pass


def clone_or_update(
    clone_url: str,
    repo_dir: Path,
    branch: str | None,
    subdirs: list[str],
    update: bool,
    token: str | None,
) -> dict[str, Any]:
    mode = "sparse" if subdirs else "shallow"

    if (repo_dir / ".git").exists():
        if update:
            run_git(["pull", "--ff-only", "--depth", "1"], cwd=repo_dir, token=token)
            action = "updated"
        else:
            action = "reused"
        if subdirs:
            run_git(["sparse-checkout", "set", "--cone", *subdirs], cwd=repo_dir, token=token)
    else:
        repo_dir.parent.mkdir(parents=True, exist_ok=True)
        clone_args = ["clone", "--depth", "1", "--single-branch"]
        if branch:
            clone_args.extend(["--branch", branch])
        if subdirs:
            clone_args.extend(["--filter=blob:none", "--sparse"])
        clone_args.extend([clone_url, str(repo_dir)])
        run_git(clone_args, token=token)
        if subdirs:
            run_git(["sparse-checkout", "set", "--cone", *subdirs], cwd=repo_dir, token=token)
        action = "cloned"

    cur_branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_dir).stdout.strip()
    commit_sha = run_git(["rev-parse", "--short", "HEAD"], cwd=repo_dir).stdout.strip()
    return {"action": action, "mode": mode, "branch": cur_branch, "commit": commit_sha}


def scan_repository(repo_dir: Path, focus: str | None, max_depth: int, max_files: int) -> dict[str, Any]:
    all_files: list[Path] = []
    ext_counter: Counter[str] = Counter()
    top_dir_counter: Counter[str] = Counter()
    entrypoints: list[str] = []

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        rel_root = Path(root).relative_to(repo_dir)
        for fname in sorted(files):
            rel = (rel_root / fname) if str(rel_root) != "." else Path(fname)
            all_files.append(rel)

            ext = rel.suffix.lower()
            lang = EXT_LANG.get(ext, ext if ext else "(sem extensão)")
            ext_counter[lang] += 1

            top = rel.parts[0] if len(rel.parts) > 1 else "(raiz)"
            top_dir_counter[top] += 1

            if fname.lower() in ENTRYPOINT_NAMES and len(rel.parts) <= 3:
                entrypoints.append(rel.as_posix())

    # Arquivos correspondentes ao foco (se informado)
    focus_matches: list[str] = []
    if focus:
        terms = [t.lower() for t in re.split(r"[\s,]+", focus.strip()) if t]
        for rel in all_files:
            low = rel.as_posix().lower()
            if any(t in low for t in terms):
                focus_matches.append(rel.as_posix())

    # Árvore resumida respeitando max_depth e max_files
    tree_lines: list[str] = []
    omitted = 0
    for rel in all_files:
        if len(rel.parts) > max_depth:
            omitted += 1
            continue
        if len(tree_lines) >= max_files:
            omitted += 1
            continue
        indent = "  " * (len(rel.parts) - 1)
        tree_lines.append(f"{indent}- `{rel.as_posix()}`")

    # Prévia do README
    readme_preview = ""
    for name in ("README.md", "readme.md", "README.rst", "README.txt", "README"):
        rp = repo_dir / name
        if rp.is_file():
            raw_lines = rp.read_text(encoding="utf-8", errors="ignore").splitlines()
            readme_preview = "\n".join(raw_lines[:50]).strip()
            break

    return {
        "total_files": len(all_files),
        "is_large": len(all_files) > LARGE_REPO_THRESHOLD,
        "languages": ext_counter.most_common(10),
        "top_modules": top_dir_counter.most_common(20),
        "entrypoints": entrypoints[:40],
        "focus_matches": focus_matches[:80],
        "focus_total": len(focus_matches),
        "tree_lines": tree_lines,
        "tree_omitted": omitted,
        "readme_preview": readme_preview,
    }


def write_repo_map(
    base_dir: Path,
    owner: str,
    repo: str,
    web_url: str,
    git_meta: dict[str, Any],
    subdirs: list[str],
    focus: str | None,
    scan: dict[str, Any],
) -> tuple[Path, Path]:
    md_path = base_dir / "repo-map.md"
    json_path = base_dir / "repo-map.json"

    lines = [
        f"# Mapa do Repositório — `{owner}/{repo}`",
        "",
        f"- **URL:** {web_url}",
        f"- **Branch / Commit:** `{git_meta['branch']}` (`{git_meta['commit']}`)",
        f"- **Modo de clone:** `{git_meta['mode']}` (`--depth 1`, ação: `{git_meta['action']}`)",
        f"- **Diretório local do código:** `{base_dir / 'repo'}`",
        f"- **Arquivos indexados:** {scan['total_files']}",
    ]
    if subdirs:
        lines.append(f"- **Subdiretórios (sparse-checkout):** {', '.join(f'`{s}`' for s in subdirs)}")
    if focus:
        lines.append(f"- **Foco de estudo:** `{focus}` ({scan['focus_total']} arquivos correspondentes)")
    lines.append(f"- **Gerado em:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")

    if scan["is_large"] and not subdirs:
        lines.extend([
            "",
            f"> **Aviso de escopo (repositório grande — {scan['total_files']} arquivos):** evite tentar ler o repositório inteiro de uma vez. Escolha 1 módulo/fluxo específico na tabela abaixo e monte um **roadmap dedicado** com o `study-planner` (ou reexecute com `--subdir <pasta>` e `--focus <tema>`).",
        ])

    lines.extend(["", "## Linguagens e Extensões (Top 10)", "", "| Linguagem / Extensão | Arquivos |", "| :--- | :---: |"])
    for lang, count in scan["languages"]:
        lines.append(f"| {lang} | {count} |")

    lines.extend(["", "## Módulos / Pastas de Topo (insumo para roadmap)", "", "| Pasta / Módulo | Arquivos |", "| :--- | :---: |"])
    for mod, count in scan["top_modules"]:
        lines.append(f"| `{mod}` | {count} |")

    if scan["entrypoints"]:
        lines.extend(["", "## Manifestos e Pontos de Entrada Detectados", ""])
        for ep in scan["entrypoints"]:
            lines.append(f"- `{ep}`")

    if focus:
        lines.extend(["", f"## Arquivos Relacionados ao Foco (`{focus}`)", ""])
        if scan["focus_matches"]:
            for fm in scan["focus_matches"]:
                lines.append(f"- `{fm}`")
            if scan["focus_total"] > len(scan["focus_matches"]):
                lines.append(f"- *(… +{scan['focus_total'] - len(scan['focus_matches'])} arquivos adicionais)*")
        else:
            lines.append("- Nenhum caminho de arquivo casou diretamente com o termo informado; tente outro termo ou verifique os módulos de topo.")

    lines.extend(["", "## Árvore Resumida de Arquivos", ""])
    lines.extend(scan["tree_lines"])
    if scan["tree_omitted"] > 0:
        lines.append(
            f"\n*(+{scan['tree_omitted']} arquivos omitidos pelo limite de profundidade/contagem; use `--subdir` ou `--focus` para inspecionar um módulo específico.)*"
        )

    if scan["readme_preview"]:
        lines.extend(["", "## Prévia do README (primeiras 50 linhas)", "", "```markdown", scan["readme_preview"], "```"])

    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")

    payload = {
        "owner": owner,
        "repo": repo,
        "web_url": web_url,
        "repo_dir": str(base_dir / "repo"),
        "map_md": str(md_path),
        "git": git_meta,
        "subdirs": subdirs,
        "focus": focus,
        "total_files": scan["total_files"],
        "is_large": scan["is_large"],
        "languages": scan["languages"],
        "top_modules": scan["top_modules"],
        "entrypoints": scan["entrypoints"],
        "focus_matches": scan["focus_matches"],
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return md_path, json_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Clona de forma rasa um repositório GitHub em conteudo/repos/ e gera repo-map.md para estudo modular."
    )
    parser.add_argument(
        "repo",
        help="Repositório no formato 'owner/repo' ou URL do GitHub (inclusive /tree/<branch>/<subdir>).",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Diretório base de saída (padrão: conteudo/repos/<owner>-<repo>/).",
    )
    parser.add_argument("--branch", default=None, help="Branch ou tag específica para clonar.")
    parser.add_argument(
        "--subdir",
        action="append",
        default=[],
        help="Ativa sparse-checkout apenas para este subdiretório (pode repetir a flag).",
    )
    parser.add_argument(
        "--focus",
        default=None,
        help="Destaca no repo-map.md arquivos ligados a um módulo ou fluxo (ex.: 'auth', 'routing').",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=3,
        help="Profundidade máxima da árvore exibida em repo-map.md (padrão: 3).",
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=200,
        help="Limite de entradas na árvore resumida de repo-map.md (padrão: 200).",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Se o clone local já existir, executa git pull --ff-only --depth 1.",
    )
    parser.add_argument(
        "--private",
        action="store_true",
        help="Autentica usando gh_token do .env (ou GH_TOKEN/GITHUB_TOKEN) sem gravar o segredo no Git.",
    )
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Caminho do arquivo .env para ler gh_token quando --private estiver ativo (padrão: .env).",
    )
    parser.add_argument("--json", action="store_true", help="Imprime resumo final em JSON.")
    args = parser.parse_args()

    try:
        parsed = parse_repo_spec(args.repo)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2

    owner = str(parsed["owner"])
    repo = str(parsed["repo"])
    clone_url = str(parsed["clone_url"])
    web_url = str(parsed["web_url"])
    branch = args.branch or parsed["branch"]

    subdirs = [s.strip().strip("/") for s in args.subdir if s.strip()]
    if parsed["subdir"] and parsed["subdir"] not in subdirs:
        subdirs.append(str(parsed["subdir"]).strip("/"))

    token: str | None = None
    if args.private:
        token = load_gh_token(Path(args.env_file))
        if not token:
            print(
                f"Erro: --private informado, mas 'gh_token' não foi encontrado em {args.env_file} nem nas variáveis de ambiente.",
                file=sys.stderr,
            )
            return 1

    base_dir = Path(args.out) if args.out else Path("conteudo") / "repos" / f"{slugify(owner)}-{slugify(repo)}"
    repo_dir = base_dir / "repo"

    try:
        git_meta = clone_or_update(
            clone_url=clone_url,
            repo_dir=repo_dir,
            branch=branch,
            subdirs=subdirs,
            update=args.update,
            token=token,
        )
    except Exception as exc:
        print(f"Erro ao clonar/atualizar repositório: {exc}", file=sys.stderr)
        return 1

    scan = scan_repository(repo_dir, focus=args.focus, max_depth=args.max_depth, max_files=args.max_files)
    md_path, json_path = write_repo_map(
        base_dir=base_dir,
        owner=owner,
        repo=repo,
        web_url=web_url,
        git_meta=git_meta,
        subdirs=subdirs,
        focus=args.focus,
        scan=scan,
    )

    summary = {
        "ok": True,
        "repo": f"{owner}/{repo}",
        "web_url": web_url,
        "branch": git_meta["branch"],
        "commit": git_meta["commit"],
        "mode": git_meta["mode"],
        "action": git_meta["action"],
        "total_files": scan["total_files"],
        "is_large": scan["is_large"],
        "subdirs": subdirs,
        "focus": args.focus,
        "focus_matches": scan["focus_total"],
        "repo_dir": str(repo_dir),
        "map_md": str(md_path),
        "map_json": str(json_path),
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            f"Repositório '{summary['repo']}' ({summary['branch']}@{summary['commit']}, modo {summary['mode']}) "
            f"— {summary['total_files']} arquivos indexados."
        )
        if summary["is_large"] and not subdirs:
            print("Aviso: repositório grande — monte um roadmap dedicado por módulo/fluxo (--subdir / --focus).")
        print(f"Mapa salvo em: {summary['map_md']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
