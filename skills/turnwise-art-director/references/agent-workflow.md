# Using Turnwise Art Director in long, multi-step builds

A long build is anything Claude (or several agents) works on over many steps: a website
with dozens of pages, a campaign with 30 ads, a 40-slide deck, a video with many scenes.
Colors drift in long builds because each step makes its own choices. This setup stops that.

## The idea in one sentence

The palette is chosen once, saved in one file, read at the start of every step, and
checked at the end of every step.

## 1. Choosing (with the person)

1. The agent turns the brief into candidates: `find_palettes` ("warm cozy coffee") or
   `match_brand_colors` (["#2a9d8f"]).
2. It shows them as pictures, not hex codes: `make_picker` writes a page with each
   candidate painted into a coffee shop, a living room and a bathroom, with a
   **Choose** button. `preview_palette` returns a single room as SVG for chat or design
   tools.
3. The person picks. The agent calls `lock_palette`, which writes `wada.palette.json`
   into the project folder.

The agent never locks a palette on its own unless the person said "just pick one".

## 2. Building (every step, every agent)

- **Start of each step:** call `get_palette` in the format that step needs (`css` for
  the site, `pptx` for the deck, `docx` for documents, `video` for motion, `chart` for
  data). Never carry colors over from memory or an earlier step.
- **End of each step:** call `check_colors` on what the step produced. Fix anything it
  lists before moving on.
- **Handoffs:** when one agent passes work to another (site builder to ad builder to video
  renderer), the only color information it passes is the path to `wada.palette.json`.

In Claude Code, the plugin does the end-of-step check automatically: after every file
Claude writes or edits, a hook checks it, and if an off-palette color appears Claude is
told immediately and fixes it in the same turn.

## 3. Gate before shipping

Add the same check to CI so nothing off-palette reaches the main branch:

```yaml
# .github/workflows/palette.yml
name: Palette check
on: [pull_request]
jobs:
  palette:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 path/to/turnwise-art-director/scripts/wada.py lint src public --allow-neutrals
```

## 4. Changing the palette mid-build

Only when the person asks. `lock_palette` with the new number, then `recolor_file` for
existing decks, documents and stylesheets, then `check_colors` on the whole project to
find anything left over.

## Tools at a glance

| Tool | When |
| --- | --- |
| `find_palettes` | Start, from a brief or industry |
| `match_brand_colors` | Start, when there are brand colors |
| `make_picker`, `preview_palette` | Showing options to the person |
| `lock_palette` | After the person chooses |
| `get_palette` | Start of every step |
| `check_colors` | End of every step, and in CI |
| `recolor_file` | Bringing old files onto the palette |

## Connecting the server

Claude Code: installing the plugin connects it. Anything else that speaks MCP
(Claude Desktop, Cursor, other agent frameworks):

```json
{
  "mcpServers": {
    "wada": {
      "command": "python3",
      "args": ["/path/to/Turnwise-Palettes/skills/turnwise-art-director/scripts/mcp_server.py"]
    }
  }
}
```

The server needs only Python 3 and works offline.
