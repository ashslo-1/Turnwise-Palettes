# Wada Art Director

A free Claude skill that picks a color palette from Sanzo Wada's
*A Dictionary of Color Combinations* (1933) and keeps everything Claude makes on it:
websites, ads, slide decks, documents, charts and videos.

![Three Wada palettes painted into a coffee shop, a living room and a bathroom](examples/hero.png)

## How it works

1. **Choose.** Describe the mood or the business, or give your brand colors. Claude shows
   three palettes from the book, painted into rooms so you can see them.
2. **Lock.** Your pick is saved to one small file, `wada.palette.json`.
3. **Build.** Every site, ad, deck, doc and video Claude makes reads that file. Text and
   buttons are adjusted to stay readable.
4. **Check.** Claude checks its work for colors that aren't on the palette and fixes them.

## Install

**Claude app:** download
[`wada-art-director.zip`](https://github.com/ashslo-1/wada-art-director/releases/latest/download/wada-art-director.zip),
then in Claude open **Settings**, find **Skills**, and upload it.

**Claude Code:**

```
/plugin marketplace add ashslo-1/wada-art-director
/plugin install wada-art-director@wada-art-director
```

This also connects the MCP server and turns on the automatic palette check after every
file edit.

**Other agents** that read `SKILL.md` files:

```
npx skills add ashslo-1/wada-art-director
```

Nothing else to install. It runs on Python 3, which Claude already has.

## Things to ask

- "Pick a Wada palette for my coffee shop. Warm and a bit retro."
- "Our brand colors are #2a9d8f and #e76f51. Which Wada palettes fit?"
- "Show me three options as rooms."
- "Lock in 343."
- "Make a 10-slide deck from these notes." / "Build the landing page." / "Make three
  Instagram ads." / "Write the report as a Word doc."
- "Put this old deck on our palette." (attach a .pptx or .docx)
- "Check the site for off-palette colors."

To browse all 348 combinations, open [`examples/gallery.html`](examples/gallery.html).

## For agents and long builds

The palette file is plain JSON, so any agent can read it. The repo includes an MCP server
with eight tools (`find_palettes`, `match_brand_colors`, `preview_palette`, `make_picker`,
`lock_palette`, `get_palette`, `check_colors`, `recolor_file`). See
[docs/agent-workflow.md](docs/agent-workflow.md) for how to use it across a long,
multi-agent build.

Command line:

```bash
S=skills/wada-art-director/scripts
python3 $S/wada.py find "coffee warm retro"
python3 $S/wada.py match "#2a9d8f"
python3 $S/wada.py pick --ids 343,271,176
python3 $S/wada.py lock 343                 # --mode dark, --brand "#hex"
python3 $S/wada.py export css               # tailwind, pptx, docx, video, chart, matplotlib
python3 $S/wada.py apply old-deck.pptx
python3 $S/wada.py lint ./site
```

Tests: `python3 -m unittest discover tests`

## Credits

- **Sanzo Wada** (1883–1967) made the color combinations. *A Dictionary of Color
  Combinations* is published by [Seigensha](https://www.seigensha.com/).
- **Dain Blodorn Kim** built [sanzo-wada.dmbk.io](https://sanzo-wada.dmbk.io/) and compiled
  the original dataset ([dblodorn/sanzo-wada](https://github.com/dblodorn/sanzo-wada), MIT).
- **Matt DesLauriers** cleaned and packaged it as
  [dictionary-of-colour-combinations](https://github.com/mattdesl/dictionary-of-colour-combinations) (MIT).

License texts are in [NOTICE.md](NOTICE.md). Not affiliated with Seigensha or the Wada estate.

## License

MIT
