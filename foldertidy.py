"""foldertidy: sort a messy folder into neat subfolders, with a safe undo.

Usage:
    python foldertidy.py PATH            # sort by file type
    python foldertidy.py PATH --by date  # sort into YYYY-MM folders
    python foldertidy.py PATH --dry-run  # show what would happen, move nothing
    python foldertidy.py PATH --undo     # put everything back
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

__version__ = "1.0.0"
LOG_NAME = ".foldertidy-log.json"

CATEGORIES: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".heic", ".ico", ".tiff"},
    "Videos": {".mp4", ".mkv", ".mov", ".avi", ".webm", ".wmv", ".flv"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".opus"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md", ".epub"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".ods"},
    "Presentations": {".ppt", ".pptx", ".odp", ".key"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Installers": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".apk", ".appimage"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".java", ".c", ".cpp", ".cs",
             ".go", ".rs", ".sh", ".ps1", ".bat", ".yml", ".yaml", ".toml", ".sql", ".ipynb"},
    "Fonts": {".ttf", ".otf", ".woff", ".woff2"},
}
OTHER = "Other"


def category_for(path: Path, rules: dict[str, set[str]] = CATEGORIES) -> str:
    ext = path.suffix.lower()
    for name, exts in rules.items():
        if ext in exts:
            return name
    return OTHER


def date_folder(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m")


def unique_target(target: Path) -> Path:
    """Return a free path: 'a.txt' -> 'a (1).txt' -> 'a (2).txt' ..."""
    if not target.exists():
        return target
    n = 1
    while True:
        candidate = target.with_name(f"{target.stem} ({n}){target.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def load_rules(config: Path | None) -> dict[str, set[str]]:
    if config is None:
        return CATEGORIES
    data = json.loads(config.read_text(encoding="utf-8"))
    return {name: {e.lower() if e.startswith(".") else "." + e.lower() for e in exts}
            for name, exts in data.items()}


def plan(folder: Path, by: str = "type", rules: dict[str, set[str]] = CATEGORIES) -> list[tuple[Path, Path]]:
    """Work out every move without touching the disk."""
    moves: list[tuple[Path, Path]] = []
    taken: set[Path] = set()
    for item in sorted(folder.iterdir()):
        if not item.is_file() or item.name.startswith(".") or item.name == LOG_NAME:
            continue
        sub = date_folder(item) if by == "date" else category_for(item, rules)
        target = unique_target(folder / sub / item.name)
        while target in taken:  # two files in this run want the same name
            target = target.with_name(f"{target.stem}_{len(taken)}{target.suffix}")
        taken.add(target)
        moves.append((item, target))
    return moves


def tidy(folder: Path, by: str = "type", dry_run: bool = False,
         rules: dict[str, set[str]] = CATEGORIES) -> list[tuple[Path, Path]]:
    moves = plan(folder, by, rules)
    if dry_run or not moves:
        return moves
    log_path = folder / LOG_NAME
    history = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
    done = []
    for src, dst in moves:
        dst.parent.mkdir(exist_ok=True)
        shutil.move(str(src), str(dst))
        done.append({"from": src.name, "to": str(dst.relative_to(folder))})
    history.append({"time": datetime.now().isoformat(timespec="seconds"), "moves": done})
    log_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return moves


def undo(folder: Path) -> int:
    """Reverse the most recent tidy run. Returns how many files went back."""
    log_path = folder / LOG_NAME
    if not log_path.exists():
        return 0
    history = json.loads(log_path.read_text(encoding="utf-8"))
    if not history:
        return 0
    last = history.pop()
    count = 0
    for move in reversed(last["moves"]):
        src = folder / move["to"]
        if src.exists():
            shutil.move(str(src), str(unique_target(folder / move["from"])))
            count += 1
            try:
                src.parent.rmdir()  # only removes the folder if it is now empty
            except OSError:
                pass
    if history:
        log_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
    else:
        log_path.unlink()
    return count


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="foldertidy", description="Sort a messy folder into neat subfolders.")
    p.add_argument("path", type=Path, help="folder to tidy, e.g. your Downloads")
    p.add_argument("--by", choices=["type", "date"], default="type", help="group by file type or by month")
    p.add_argument("--dry-run", action="store_true", help="show the plan, move nothing")
    p.add_argument("--undo", action="store_true", help="reverse the last tidy run")
    p.add_argument("--config", type=Path, help="JSON file with your own categories")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = p.parse_args(argv)

    folder = args.path.expanduser().resolve()
    if not folder.is_dir():
        print(f"error: {folder} is not a folder", file=sys.stderr)
        return 2

    if args.undo:
        n = undo(folder)
        print(f"Restored {n} file(s)." if n else "Nothing to undo.")
        return 0

    moves = tidy(folder, args.by, args.dry_run, load_rules(args.config))
    if not moves:
        print("Already tidy. Nothing to move.")
        return 0
    for src, dst in moves:
        print(f"  {src.name}  ->  {dst.relative_to(folder)}")
    verb = "Would move" if args.dry_run else "Moved"
    print(f"\n{verb} {len(moves)} file(s)." + ("" if args.dry_run else " Run with --undo to reverse."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
