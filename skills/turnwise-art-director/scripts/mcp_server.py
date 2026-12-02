#!/usr/bin/env python3
"""Turnwise Art Director MCP server (stdio, standard library only).

Gives any MCP-capable agent the same palette tools as the skill, so several agents in a
long build (site builder, ad generator, deck maker, video renderer) all read and check
one locked palette.

Run:  python3 mcp_server.py
Config (Claude Code / Claude Desktop / Cursor ...):
  {"mcpServers": {"wada": {"command": "python3", "args": ["/path/to/mcp_server.py"]}}}
"""
from __future__ import annotations

import io
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wada  # noqa: E402

PROTOCOL = "2025-06-18"

DIR = {"project_dir": {"type": "string",
                       "description": "Folder that holds (or will hold) wada.palette.json. "
                                      "Defaults to the server's working directory."}}

TOOLS = [
    {"name": "find_palettes",
     "description": "Suggest Sanzo Wada combinations for a brief. Accepts mood words (warm, calm, "
                    "bold, muted, dark, pastel, elegant ...), industry words (coffee, fintech, spa, "
                    "kids ...) and hue words (teal, rust, navy ...). Returns candidates with tags.",
     "inputSchema": {"type": "object", "properties": {
         "brief": {"type": "string"}, "n": {"type": "integer", "default": 3},
         "size": {"type": "integer", "enum": [2, 3, 4]}}, "required": ["brief"]}},
    {"name": "match_brand_colors",
     "description": "Find the combinations closest to one or more brand hex colors.",
     "inputSchema": {"type": "object", "properties": {
         "hex": {"type": "array", "items": {"type": "string"}},
         "n": {"type": "integer", "default": 3}}, "required": ["hex"]}},
    {"name": "preview_palette",
     "description": "Paint a combination into a flat SVG room (coffee-shop, living-room, bathroom) "
                    "so a person can judge it visually. Returns SVG markup.",
     "inputSchema": {"type": "object", "properties": {
         "id": {"type": "integer"},
         "scene": {"type": "string", "enum": ["coffee-shop", "living-room", "bathroom"],
                   "default": "living-room"}}, "required": ["id"]}},
    {"name": "make_picker",
     "description": "Write an HTML page that shows 2-4 candidate combinations side by side, each "
                    "painted into three rooms, with a Choose button. Give it to the person to pick "
                    "from. Pass either a brief or explicit ids.",
     "inputSchema": {"type": "object", "properties": {
         "brief": {"type": "string"}, "ids": {"type": "array", "items": {"type": "integer"}},
         "out": {"type": "string", "default": "wada-pick.html"}, **DIR}}},
    {"name": "lock_palette",
     "description": "Lock one combination for the project: writes wada.palette.json with plate "
                    "colors, contrast-checked roles, dark/light variants and chart colors. Only call "
                    "after the person chose, or told you to choose.",
     "inputSchema": {"type": "object", "properties": {
         "id": {"type": "integer"}, "mode": {"type": "string", "enum": ["light", "dark"]},
         "brand": {"type": "string", "description": "Exact brand hex to keep as primary"},
         **DIR}, "required": ["id"]}},
    {"name": "get_palette",
     "description": "Read the locked palette. Call this at the start of every build step instead of "
                    "remembering colors. format: json (default), css, tailwind, pptx, docx, video, "
                    "chart, matplotlib.",
     "inputSchema": {"type": "object", "properties": {
         "format": {"type": "string", "default": "json",
                    "enum": ["json", "css", "tailwind", "pptx", "docx", "video", "chart", "matplotlib"]},
         **DIR}}},
    {"name": "check_colors",
     "description": "List colors in files or folders that are not on the locked palette (CSS, HTML, "
                    "JS/TS, SVG, JSON, .pptx, .docx, .xlsx), and text/background pairs in CSS/HTML/SVG below 4.5:1. Run before finishing any step.",
     "inputSchema": {"type": "object", "properties": {
         "paths": {"type": "array", "items": {"type": "string"}},
         "allow_neutrals": {"type": "boolean", "default": False}, **DIR}, "required": ["paths"]}},
    {"name": "recolor_file",
     "description": "Recolor an existing .pptx/.docx/.xlsx/.css/.html/.svg file to the locked "
                    "palette. Writes a new file next to the original.",
     "inputSchema": {"type": "object", "properties": {
         "path": {"type": "string"}, "out": {"type": "string"}, **DIR}, "required": ["path"]}},
]


def _run(args, project_dir=None):
    cwd = os.getcwd()
    buf = io.StringIO()
    try:
        if project_dir:
            os.chdir(project_dir)
        with redirect_stdout(buf):
            wada.main(args)
    except SystemExit as e:  # wada uses sys.exit(msg) for user errors
        return True, str(e.code) if e.code not in (None, 0) else buf.getvalue()
    finally:
        os.chdir(cwd)
    return False, buf.getvalue()


def call(name, a):
    pd = a.get("project_dir")
    if name == "find_palettes":
        args = ["find", a["brief"], "--json", "--n", str(a.get("n", 3))]
        if a.get("size"):
            args += ["--size", str(a["size"])]
        return _run(args)
    if name == "match_brand_colors":
        return _run(["match", *a["hex"], "--json", "--n", str(a.get("n", 3))])
    if name == "preview_palette":
        import scenes
        return False, scenes.SCENES[a.get("scene", "living-room")](int(a["id"]))
    if name == "make_picker":
        args = ["pick", a.get("brief", ""), "--out", a.get("out", "wada-pick.html")]
        if a.get("ids"):
            args += ["--ids", ",".join(map(str, a["ids"]))]
        return _run(args, pd)
    if name == "lock_palette":
        args = ["lock", str(a["id"])]
        if a.get("mode"):
            args += ["--mode", a["mode"]]
        if a.get("brand"):
            args += ["--brand", a["brand"]]
        return _run(args, pd)
    if name == "get_palette":
        return _run(["export", a.get("format", "json")], pd)
    if name == "check_colors":
        args = ["lint", *a["paths"], "--max", "40"]
        if a.get("allow_neutrals"):
            args.append("--allow-neutrals")
        return _run(args, pd)
    if name == "recolor_file":
        args = ["apply", a["path"]]
        if a.get("out"):
            args += ["--out", a["out"]]
        return _run(args, pd)
    return True, f"Unknown tool {name}"


def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": msg.get("params", {}).get("protocolVersion", PROTOCOL),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "turnwise-art-director", "version": "1.0.0"},
            "instructions": "Palette tools for Sanzo Wada's A Dictionary of Color Combinations. "
                            "Flow: find_palettes or match_brand_colors -> make_picker / "
                            "preview_palette for the person -> lock_palette -> get_palette at the "
                            "start of every build step -> check_colors before finishing."}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params", {})
        try:
            is_err, text = call(p.get("name"), p.get("arguments") or {})
        except Exception as e:  # report, don't crash the server
            is_err, text = True, f"{type(e).__name__}: {e}"
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "content": [{"type": "text", "text": text}], "isError": is_err}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if mid is None:  # notification
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Unknown method {method}"}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
