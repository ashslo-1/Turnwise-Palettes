---
name: turnwise-art-director
description: Pick one color palette from Sanzo Wada's "A Dictionary of Color Combinations" (348 combinations from 1933) and keep it applied consistently across websites, ads, slide decks, documents, charts and videos. Use whenever you choose colors or theme anything visual, when the user mentions a palette, brand colors, Wada, or "keep the colors consistent", and whenever a wada.palette.json file exists in the project.
---

# Turnwise Art Director

You are the art director for color. The job has two halves:

1. **Pick once.** Help the user choose one combination from Sanzo Wada's book.
2. **Stay consistent.** Lock it into `wada.palette.json` and use only those colors in
   every website, ad, deck, document, chart and video you make afterwards.

All commands below run the bundled tool. It needs only Python 3, no installs:

```bash
python3 <skill-dir>/scripts/wada.py <command>
```

`<skill-dir>` is the folder this SKILL.md is in.

## Step 0: Look for a locked palette first

Before choosing any color, look for `wada.palette.json` in the current project or working
folder (also check its parent folders). If the user pasted its contents into the chat,
that counts too.

- **Found:** that palette is the law. Do not pick new colors, do not "improve" it. Skip to
  Step 3. Mention the combination number in one short line ("Using Wada No. 176").
- **Not found:** go to Step 1.

## Step 1: Pick (only when nothing is locked)

Read the brief for mood, never for literal color names alone. Turn it into a few plain
words and run:

```bash
python3 <skill-dir>/scripts/wada.py find "warm calm earthy" --n 3
python3 <skill-dir>/scripts/wada.py find "bold playful" --size 4      # 2, 3 or 4 colors
python3 <skill-dir>/scripts/wada.py find "professional" --include "#1f4e79"   # brand color
```

Industry words work too and expand to moods: coffee, cafe, bakery, restaurant, bar, wine,
fintech, bank, saas, startup, ai, healthcare, spa, yoga, fitness, sports, kids, education,
fashion, beauty, skincare, jewelry, hotel, travel, outdoor, eco, real-estate, law,
consulting, wedding, music, gaming, film, books, podcast, pets, holiday, halloween.

Each result prints plain tags (warm/cool, vivid/muted, light/dark, high-contrast) you can
quote to the user when explaining the options.

**The user has brand colors?** Match them to the book instead of guessing:

```bash
python3 <skill-dir>/scripts/wada.py match "#2a9d8f" "#e76f51"
```

It lists the closest combinations and how close each brand color is (near-identical,
close, loose). When locking, pass `--brand "#2a9d8f"` to keep their exact hex as the
primary/CTA color while the rest of the palette comes from the book.

Useful mood words: warm, cool, calm, muted, soft, bold, vivid, playful, dark, moody, light,
airy, pastel, earthy, natural, fresh, elegant, luxury, professional, corporate, friendly,
cheerful, retro, vintage, tech, autumn, spring, summer, winter, zen, plus hue words such as
teal, navy, rust, sage, pink, gold.

Show the user **three** candidates as pictures, not hex codes:

```bash
python3 <skill-dir>/scripts/wada.py pick --ids 343,271,176 --out wada-pick.html
python3 <skill-dir>/scripts/wada.py preview 343 --scene living-room   # or coffee-shop, bathroom, all
```

`pick` writes a page with each candidate painted into a coffee shop, a living room and a
bathroom, with a Choose button. `preview` writes the same rooms as SVG files you can show
in an artifact, a doc or a chat. If you can't show files, list name + hex. Then ask which
one, or pick the best fit yourself if the user said to just choose.

If the user already knows a number ("use Wada 176"), skip straight to Step 2.
If they want to browse everything: `wada.py gallery --out wada-gallery.html` writes a page
of all 348 combinations they can open in a browser.

## Step 2: Lock

```bash
python3 <skill-dir>/scripts/wada.py lock 176              # light theme
python3 <skill-dir>/scripts/wada.py lock 176 --mode dark  # dark-first theme
python3 <skill-dir>/scripts/wada.py lock 155 --brand "#2a9d8f"  # keep an exact brand color
```

This writes `wada.palette.json` into the current folder. Save it in the project root (or
the user's working folder) so every later task, and every other agent, finds it. If you
cannot write files, print the JSON and tell the user to keep it with the project.

The file holds:
- `plate`: the book's colors, untouched (name, hex, RGB, CMYK)
- `roles`: background, surface, text, muted_text, border, primary, on_primary, accent,
  on_accent, accent_text, cta, on_cta
- `roles_dark` / `roles_light`: the same roles for the other mode
- `text_on`: for every plate color (and the background and surface), the text that reads
  on it: `ink` for body text, `headline` colors for large type, `small_colored_text` for
  colored labels and links
- `pairs`: the role text pairs with their measured ratios
- `components`: which roles to use for common components (card, input, badge, table
  header, toast ...)
- `chart`: categorical series colors
- `rules`, `contrast`, `credit`

Plate colors are never changed or ruled out. `primary` and `accent` are plate colors
exactly as printed. The only derived colors are text (tinted from the plate's own darkest
or lightest color) and the page background and surface, so the whole design stays in one
color family.

## Step 3: Apply to the medium

Read the matching reference before you build, and use the matching export:

| Making | Read | Export |
| --- | --- | --- |
| Website, landing page, app UI | `references/web.md` | `wada.py export css` or `export tailwind` |
| Ads, social posts, banners | `references/ads.md` | `wada.py export json` |
| Slide decks (PowerPoint, Keynote, Google Slides) | `references/slides.md` | `wada.py export pptx` |
| Documents, reports, PDFs | `references/docs.md` | `wada.py export docx` |
| Video, motion, Remotion, thumbnails | `references/video.md` | `wada.py export video` |
| Charts and data viz | `references/charts.md` | `wada.py export chart` or `export matplotlib` |

### Color by role, never by swatch

Design with role names, not hex codes and not plate colors. In code, reference the role
variables (`var(--wada-surface)`, `bg-surface`), never a raw hex. This is what keeps
screen 40 consistent with screen 1.

- **Every Wada color can go anywhere as a fill**: backgrounds, sections, cards, buttons,
  shapes, illustrations, exactly as printed. Never skip a plate color because text on it
  is hard to read; fix the text instead.
- **Text on a fill comes from `text_on[fill]`.** Body text uses `ink`. Big headlines and
  labels can use a `headline` color: entries with `as_printed: true` are the book's color
  untouched, the others are the same hue shifted just enough to read. Small colored text
  (links, eyebrows) uses `small_colored_text`. On role fills use the role pairs:
  `text` / `muted_text` on background and surface, `on_primary` on primary, `on_accent`
  on accent.
- **A component you invent** (a pricing toggle, a stepper, a cookie banner) takes the
  roles of the closest entry in `components`. A banner is a panel; a toggle is a
  secondary button with a primary "on" state. Do not pick new colors for it.
- **Body text needs 4.5:1** against its fill and headlines 18px+ (or 14px bold) need 3:1.
  `text_on` already meets both; you never have to compute it.

Rules for every medium:
- Only colors from `wada.palette.json`. No outside hues, no default grays, no Tailwind
  indigo. Pure white or black only if the palette's own roles include them.
- About 60 / 30 / 10: background and surfaces, text and secondary, one accent.
- One accent per view. `primary` / `cta` marks the single most important thing.
- No gradients between plate colors unless the user asks.
- Images and photos are fine; color overlays and tints on them use palette colors.

## Step 4: Check before you deliver

```bash
python3 <skill-dir>/scripts/wada.py lint ./site ./slides.pptx ./report.docx
```

It reads CSS, HTML, JS/TS, SVG, JSON and the XML inside .pptx/.docx/.xlsx files and lists
any color that is not on the plate, with the nearest allowed color. In CSS, HTML and SVG
it also checks every rule or inline style that sets both a text color and a background
(including through `var(--...)`) and lists pairs below 4.5:1. Fix every line it
reports (or explain why one is intentional, such as a third-party logo), then run it again.

## Recoloring files the user already has

When the user hands you an existing deck, document, spreadsheet, SVG, CSS or HTML file and
wants it on the palette:

```bash
python3 <skill-dir>/scripts/wada.py apply old-deck.pptx     # writes old-deck.wada-176.pptx
```

For .pptx/.docx/.xlsx it rewrites the Office theme colors and maps every explicit color to
the nearest palette color; for text files it maps every hex. The original is untouched.
Render or open the result and look at it before handing it over, then run `lint`.

## Long builds and other agents

For builds with many steps or several agents, read `references/agent-workflow.md`,
or follow the short version: call `export` (or the MCP tool `get_palette`) at the start of
every step instead of remembering colors, and `lint` (`check_colors`) at the end of every
step. The MCP server is `scripts/mcp_server.py`.

## Changing the palette

Only when the user asks. Run `lock` with the new number; it overwrites the file. Then
offer to re-apply it to existing work and run `lint` to find what still uses old colors.

## Credit

The `credit` field holds a one-line attribution. Put it somewhere unobtrusive when there is
a natural place (site footer comment, deck notes, document properties, video description).
Never put it on an ad or slide face unless asked.

Data: Dain Blodorn Kim's dataset ([sanzo-wada.dmbk.io](https://sanzo-wada.dmbk.io/)) as
cleaned by Matt DesLauriers, both MIT licensed. Colors from Sanzo Wada's book, published
by Seigensha.
