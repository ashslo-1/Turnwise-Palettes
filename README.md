# Wada Art Director

**Pick a color palette once. Keep it on everything Claude makes.**

A free, open-source skill for Claude. It picks a palette from Sanzo Wada's
*A Dictionary of Color Combinations* (1933), saves it to one small file, and then
keeps every website, ad, slide deck, document, chart and video Claude makes for you
on that palette.

![The same three Wada palettes applied to a website, an ad, a slide, a document and a video lower third](examples/hero.png)

## Why

Picking a good palette is slow, and keeping it consistent is worse. The deck uses
one blue, the website another, and the video a third. Sanzo Wada solved the first
half in 1933: 348 hand-made color combinations that still look good today. This
skill solves the second half. Your choice goes into `wada.palette.json`, and Claude
(or any other agent) reads that file before it uses any color.

## Install

**Claude app (claude.ai, desktop):**
1. Download [`wada-art-director.zip`](https://github.com/ashslo-1/wada-art-director/releases/latest/download/wada-art-director.zip).
2. In Claude, open **Settings**, find **Skills** (under Capabilities), and upload the zip.

**Claude Code:**

```
/plugin marketplace add ashslo-1/wada-art-director
/plugin install wada-art-director@wada-art-director
```

or, for any agent that reads `SKILL.md` files (Claude Code, Codex, Cursor and others):

```
npx skills add ashslo-1/wada-art-director
```

It needs nothing else. The helper script uses only Python 3, which Claude already has.

## Use it

Just talk to Claude:

- "Pick a Wada palette for my coffee brand. Warm, calm, a bit retro."
- "Our brand colors are #2a9d8f and #e76f51. Which Wada palettes fit?"
- "Show me three bold options with four colors."
- "Lock in 343."
- "Build the landing page." / "Make a 10-slide deck from these notes." / "Write the
  Q3 report as a Word doc." / "Make three Instagram ads." All of these use the locked palette.
- "Recolor this old deck to our palette." (attach a .pptx or .docx)
- "Check the site for colors that aren't on our palette."
- "Switch us to 271." Claude updates the file and offers to re-apply it everywhere.

Want to browse? Open [`examples/gallery.html`](examples/gallery.html) to see all 348
combinations, then tell Claude the number.

## What it does

| | |
| --- | --- |
| **Find** | Turns a brief ("calm, earthy, premium") or an industry ("fintech", "bakery", "spa") into three matching combinations, each tagged warm/cool, vivid/muted, light/dark. |
| **Match** | Finds the combinations closest to your brand colors and can keep your exact brand hex as the main color. |
| **Lock** | Writes `wada.palette.json`: the book's colors plus roles (background, text, primary, accent, CTA...), light and dark versions, and chart colors. Every role meets WCAG AA contrast; when a book color is too light to read, it is darkened in OKLab, keeping its hue, only as far as needed. Tested on all 348 combinations in both modes. (If you force an exact brand color that fails, it tells you how to use it safely.) |
| **Apply** | Medium-specific guides and exports for websites (CSS, Tailwind, shadcn), ads, PowerPoint and Google Slides themes, Word documents, charts and video (Remotion, lower thirds, end cards). |
| **Recolor** | Takes an existing .pptx, .docx, .xlsx, CSS, HTML or SVG file and maps every color to the nearest palette color. |
| **Lint** | Lists every color in a project or file that isn't on the palette, with the color to use instead. |

## For agent builders

`wada.palette.json` is a plain JSON contract (`"$schema": "wada-art-director/palette@1"`).
Any agent in a pipeline (site builder, ad generator, deck generator, video renderer)
can read `roles`, `chart` and `plate` from it without this skill installed. See
[`examples/wada.palette.json`](examples/wada.palette.json).

The CLI, if you want it directly:

```bash
python3 skills/wada-art-director/scripts/wada.py find "warm calm earthy"
python3 skills/wada-art-director/scripts/wada.py match "#2a9d8f"
python3 skills/wada-art-director/scripts/wada.py lock 343            # --mode dark, --brand "#hex"
python3 skills/wada-art-director/scripts/wada.py export css      # tailwind, pptx, docx, video, chart, matplotlib, swatch-svg
python3 skills/wada-art-director/scripts/wada.py apply old-deck.pptx
python3 skills/wada-art-director/scripts/wada.py lint ./site
```

Tests: `python3 -m unittest discover tests`

## Credits

- **Sanzo Wada** (1883–1967) made the color combinations, first published as
  *Haishoku Sōkan* in the 1930s. The modern edition, *A Dictionary of Color
  Combinations*, is published by [Seigensha](https://www.seigensha.com/). Buy the book.
  It's beautiful.
- **Dain Blodorn Kim** built the interactive [sanzo-wada.dmbk.io](https://sanzo-wada.dmbk.io/)
  and compiled the original dataset ([dblodorn/sanzo-wada](https://github.com/dblodorn/sanzo-wada), MIT).
- **Matt DesLauriers** cleaned and packaged it as
  [dictionary-of-colour-combinations](https://github.com/mattdesl/dictionary-of-colour-combinations) (MIT).
  This skill bundles that `colors.json`.

See [NOTICE.md](NOTICE.md) for the license texts. This project is not affiliated with
Seigensha or the Wada estate.

## License

MIT. Free to use, change and share.
