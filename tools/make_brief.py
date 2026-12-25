"""Build a file-based audit brief for a project directory."""

from __future__ import annotations

import argparse
import codecs
import sys
from pathlib import Path

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "brief_template.md"
IGNORED_PARTS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules"}
KEY_SUFFIXES = {".md", ".toml", ".ini", ".cfg", ".json", ".yaml", ".yml", ".pyproject"}


def is_text_file(path: Path) -> bool:
    """Return whether a file appears to contain UTF-8 text."""
    try:
        with path.open("rb") as stream:
            sample = stream.read(8192)
        if b"\0" in sample:
            return False
        if len(sample) < 8192:
            sample.decode("utf-8")
        else:
            # A multibyte character may be split at the sample boundary;
            # decode incrementally so a partial tail is not treated as binary.
            codecs.getincrementaldecoder("utf-8")().decode(sample, final=False)
        return True
    except (OSError, UnicodeDecodeError):
        return False


def collect_files(root: Path, max_files: int, exclude: Path | None = None) -> tuple[list[Path], int]:
    """Collect sorted text files up to the requested limit."""
    excluded = exclude.resolve() if exclude is not None else None
    candidates = [
        path for path in root.rglob("*")
        if path.is_file()
        and (excluded is None or path.resolve() != excluded)
        and not any(part in IGNORED_PARTS for part in path.relative_to(root).parts)
        and is_text_file(path)
    ]
    candidates.sort(key=lambda item: item.relative_to(root).as_posix().casefold())
    return candidates[:max_files], max(0, len(candidates) - max_files)


def render_tree(root: Path, files: list[Path]) -> str:
    """Render a compact tree from the selected files."""
    lines = [f"{root.name}/"]
    seen_dirs: set[str] = set()
    for path in files:
        relative = path.relative_to(root)
        parts = relative.parts
        for depth, part in enumerate(parts[:-1], start=1):
            directory = Path(*parts[:depth]).as_posix()
            if directory not in seen_dirs:
                lines.append(f"{'  ' * depth}{part}/")
                seen_dirs.add(directory)
        lines.append(f"{'  ' * len(parts)}{parts[-1]}")
    return "\n".join(lines)


def build_brief(root: Path, max_files: int, out: Path | None = None) -> str:
    """Create a brief containing the project tree and key document list."""
    files, omitted = collect_files(root, max_files, exclude=out)
    key_files = [
        path for path in files
        if path.name.casefold() in {"readme.md", "pyproject.toml", "requirements.txt"}
        or path.suffix.casefold() in KEY_SUFFIXES
    ]
    lines = [
        f"# Audit brief: {root.name}",
        "",
        "## File tree (text files only)",
        "",
        "```text",
        render_tree(root, files),
        "```",
        f"\nIncluded {len(files)} text file(s).",
    ]
    if omitted:
        lines.append(f"Omitted {omitted} additional text file(s) because of `--max-files`.")
    lines.extend(["", "## Key documents and configuration", ""])
    if key_files:
        lines.extend(f"- `{path.relative_to(root).as_posix()}`" for path in key_files)
    else:
        lines.append("- No matching documents found in the included file list.")
    lines.extend(["", "## Brief template", "", TEMPLATE_PATH.read_text(encoding="utf-8").rstrip(), ""])
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", type=Path, help="project folder to inventory")
    parser.add_argument("--max-files", type=int, default=200, help="maximum text files to list (default: 200)")
    parser.add_argument("--out", type=Path, default=Path("brief.md"), help="output Markdown path")
    args = parser.parse_args()
    if args.max_files < 1:
        parser.error("--max-files must be at least 1")
    if not args.project_dir.is_dir():
        parser.error(f"project folder does not exist: {args.project_dir}")
    return args


def main() -> int:
    """Write the generated brief and report its location."""
    args = parse_args()
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        brief = build_brief(args.project_dir.resolve(), args.max_files, out=args.out.resolve())
        args.out.write_text(brief, encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        path = getattr(exc, "filename", None) or args.out
        print(f"error: cannot write brief {path}: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote audit brief: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
