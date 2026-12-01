#!/usr/bin/env python3
"""Claude Code hook: after Claude writes or edits a file, check it against the locked
palette. If it uses off-palette colors, exit 2 so Claude sees the list and fixes it in
the same turn. Does nothing when the project has no wada.palette.json.

Hook config (hooks/hooks.json in the plugin does this for you):
  PostToolUse, matcher "Write|Edit|MultiEdit", command: python3 palette_guard.py
"""
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wada  # noqa: E402


def find_palette(start: Path):
    for d in [start, *start.parents]:
        p = d / wada.DEFAULT_FILE
        if p.exists():
            return p
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    path = (event.get("tool_input") or {}).get("file_path")
    if not path:
        return 0
    f = Path(path)
    if not f.is_absolute():
        f = Path(event.get("cwd") or ".") / f
    if not f.exists() or f.name == wada.DEFAULT_FILE:
        return 0
    if f.suffix.lower() not in wada.TEXT_EXT | {".pptx", ".docx", ".xlsx"}:
        return 0
    pal = find_palette(f.parent)
    if not pal:
        return 0
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = wada.main(["lint", str(f), "--palette", str(pal), "--allow-neutrals"])
    if rc == 1:
        sys.stderr.write(f"Palette check failed for {f.name} (locked: {pal}).\n{buf.getvalue()}\n"
                         "Replace these with palette colors (or explain why one must stay).\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
