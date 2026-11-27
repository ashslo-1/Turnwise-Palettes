# Video, motion graphics and thumbnails

`wada.py export video` prints roles for motion work: frame backgrounds, title colors,
lower third, caption box, transition wipes, end card, a grade hint, and a `remotion.colors`
object.

## Remotion / code-driven video

Load the palette once and pass it down; never hard-code hexes in compositions.

```tsx
import palette from "../wada.palette.json";
const C = palette.roles;
<AbsoluteFill style={{ backgroundColor: C.background, color: C.text }}>
```

- Title cards: `frame_background` + `title`. Dark scenes: `frame_background_dark` +
  `title_on_dark`.
- Lower thirds: `lower_third.bar`, `lower_third.text`, `lower_third.tag`.
- Captions: `caption_box.fill` and `caption_box.text`.
- Transitions: wipe through `transition_wipes` in order; it plays the whole plate.
- End card: `end_card.background`, `end_card.text`, and a row of `end_card.swatches`.

## Recoloring existing footage or a finished edit

Keep footage natural and recolor the graphics layer (titles, shapes, captions, overlays)
to the palette. For a stronger look, follow `grade_hint`: tint shadows toward the dark
background and highlights toward the light background at low strength (10 to 25 percent).
With ffmpeg, a gentle version is:

```bash
ffmpeg -i in.mp4 -vf "colorbalance=rs=.05:gs=.0:bs=-.03:rh=.03:gh=.01:bh=-.02" out.mp4
```

Adjust the signs so shadows move toward the palette's dark color and highlights toward its
light color. Show the user a still before rendering the whole thing.

## Thumbnails

One plate color as the field, title in the text role that passes contrast, one accent
shape. Same rules as `ads.md`.

Put `credit` in the video description.
