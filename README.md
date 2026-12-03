# Turnwise Art Director

A free Claude skill that picks a color palette from Sanzo Wada's
*A Dictionary of Color Combinations* (1933) and keeps everything Claude makes on that
palette: websites, slide decks, ads, documents, charts and videos.

<p align="center">
  <img src="assets/demo.webp" width="800"
       alt="Three files Claude made in mismatched colors. Claude picks a Wada palette for a coffee shop, and the slides and charts switch to it.">
</p>

<p align="center"><sub>The colors in this video are Wada No. 328, locked with the skill.</sub></p>

## Install

**Claude Code**

```
/plugin marketplace add ashslo-1/Turnwise-Palettes
/plugin install turnwise-art-director@turnwise-palettes
```

This adds the skill, an MCP server with eight palette tools, and a check that runs after
every file Claude writes or edits.

**Claude app** (web and desktop)

Download [`turnwise-art-director.zip`](https://github.com/ashslo-1/Turnwise-Palettes/raw/main/turnwise-art-director.zip),
open **Settings**, find **Skills**, and upload the zip.

**Other agents** that read `SKILL.md` files

```
npx skills add ashslo-1/Turnwise-Palettes
```

It needs Python 3 and nothing else.

## How it works

![Three Wada palettes painted into a coffee shop, a living room and a bathroom](assets/hero.png)

1. Describe the mood or the business, or give your brand colors. Claude shows you three
   palettes from the book, painted into rooms.
2. Pick one. Claude saves it to `wada.palette.json` in your project.
3. The file stores the palette as roles (background, surface, text, accent and so on),
   not just a list of colors, plus a recipe for common components. Every site, deck, ad,
   doc and video Claude makes after that reads it, so even new parts Claude invents
   use the same roles.
   Every Wada color stays usable exactly as printed. When text sits on a color, Claude
   picks a readable text color for it (a dark or light ink tinted from the palette, or
   another Wada color for big headlines) instead of avoiding that color.
4. Claude checks its files for colors that aren't on the palette, and for text that has
   less than 4.5:1 contrast with its background, and fixes them.

## Things to ask

- "Pick a Wada palette for my coffee shop. Warm and a bit retro."
- "Our brand colors are #2a9d8f and #e76f51. Which Wada palettes fit?"
- "Show me three options as rooms."
- "Lock in 343."
- "Make a 10-slide deck from these notes."
- "Build the landing page."
- "Make three Instagram ads."
- "Write the report as a Word doc."
- "Put this old deck on our palette." (attach a .pptx or .docx)
- "Check the site for off-palette colors."

[Browse all 348 combinations](https://ashslo-1.github.io/Turnwise-Palettes/examples/gallery.html)

## What's in the repo

```
skills/turnwise-art-director/     the skill: SKILL.md, references, scripts, color data
.claude-plugin/marketplace.json   Claude Code plugin: skill, MCP server, palette check
turnwise-art-director.zip         the skill folder, zipped for the Claude app
examples/                         gallery of all 348, a sample picker, a locked palette file
assets/                           images for this page
tests/                            python3 -m unittest discover tests
```

## For agents and long builds

The palette file is plain JSON, so any agent can read it. The MCP server has eight tools:
`find_palettes`, `match_brand_colors`, `preview_palette`, `make_picker`, `lock_palette`,
`get_palette`, `check_colors` and `recolor_file`.
[agent-workflow.md](skills/turnwise-art-director/references/agent-workflow.md) shows how
to keep several agents on one palette across a long build.

Command line:

```bash
S=skills/turnwise-art-director/scripts
python3 $S/wada.py find "coffee warm retro"
python3 $S/wada.py match "#2a9d8f"
python3 $S/wada.py pick --ids 343,271,176
python3 $S/wada.py lock 343                 # --mode dark, --brand "#hex"
python3 $S/wada.py export css               # tailwind, pptx, docx, video, chart, matplotlib
python3 $S/wada.py apply old-deck.pptx
python3 $S/wada.py lint ./site
```

## Credits

- Sanzo Wada (1883 to 1967) made the color combinations. *A Dictionary of Color
  Combinations* is published by [Seigensha](https://www.seigensha.com/).
- Dain Blodorn Kim built [sanzo-wada.dmbk.io](https://sanzo-wada.dmbk.io/) and compiled
  the original dataset ([dblodorn/sanzo-wada](https://github.com/dblodorn/sanzo-wada), MIT).
- Matt DesLauriers cleaned and packaged it as
  [dictionary-of-colour-combinations](https://github.com/mattdesl/dictionary-of-colour-combinations) (MIT).

License texts are in [NOTICE.md](NOTICE.md). Not affiliated with Seigensha or the Wada estate.

## License

[MIT](LICENSE)
