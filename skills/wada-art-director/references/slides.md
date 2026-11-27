# Slide decks (PowerPoint, Keynote, Google Slides)

`wada.py export pptx` prints a theme with the 12 Office color slots
(`dk1`, `lt1`, `dk2`, `lt2`, `accent1`..`accent6`, `hlink`, `folHlink`) plus slide roles.

## python-pptx

Set every color from the export; never use python-pptx defaults or Office blue.

```python
import json, subprocess
from pptx.dml.color import RGBColor
theme = json.loads(subprocess.check_output(
    ["python3", SKILL_DIR + "/scripts/wada.py", "export", "pptx"]))
S = theme["slide"]
rgb = lambda h: RGBColor.from_string(h.lstrip("#").upper())

slide.background.fill.solid(); slide.background.fill.fore_color.rgb = rgb(S["background"])
title.text_frame.paragraphs[0].runs[0].font.color.rgb = rgb(S["title"])
# chart series
for i, series in enumerate(chart.plots[0].series):
    series.format.fill.solid()
    series.format.fill.fore_color.rgb = rgb(theme["chart_series"][i % len(theme["chart_series"])])
```

To make the theme stick for the user's own later edits, also write the slots into the
deck's `ppt/theme/theme1.xml` `<a:clrScheme>` (replace each `<a:srgbClr val="...">` or
`<a:sysClr>` under the matching slot with the hex from `slots`). Name the scheme
`theme_name`.

## Deck rules

- Content slides: `background` field, `title`/`body` text, `accent_bar` for one thin rule or
  number per slide.
- Section dividers: `section_slide_background` with `section_slide_text`. This is where the
  bold plate color goes.
- Charts: `chart_series` in order; gridlines in `caption` color at low weight.
- Put `credit` in the notes of the last slide, not on the slide.

For Google Slides or Keynote, give the user the slots as a small table of hexes they can
paste into Theme colors, or apply them through whatever API you have.

Run `wada.py lint deck.pptx` before delivering.
