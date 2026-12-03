# Ads, social posts and banners

Read `roles`, `plate` and `chart` from `wada.palette.json` (`wada.py export json`).

## Layout recipe (works at 1:1, 4:5, 9:16 and 16:9)

- **Background:** one plate color as a full field. Pick the plate color that suits the
  product photo, or `roles.background` for a quiet ad.
- **Text:** from `text_on[field]` in `wada.palette.json`. Body copy uses `ink`. The
  headline can use a `headline` color (prefer `as_printed: true` entries) for a
  two-Wada-color look. Every field color has both, so any plate color can be the field.
- **CTA button:** `roles.cta` fill with `roles.on_cta` text. The CTA is the only element in
  that color.
- **Accent:** `roles.accent` for one shape, sticker, price tag or underline.
- **Logo:** keep the brand logo's own colors, on a field that contrasts with it.

## Making a set

For an ad set, keep the plate and rotate which plate color is the field, so every variant
looks different but clearly belongs to one campaign. Example for a 4-color plate: variant A
field = color 1, variant B field = color 2, and so on, each with the text role that passes
contrast.

## A/B testing palettes

If the user wants to test palettes, lock each candidate to its own file
(`wada.py lock 176 --out wada.176.json`) and build one variant per file. Keep the copy and
layout identical so only the palette changes. Tell the user which file belongs to which
variant.

## Image generation prompts

When prompting an image or video model, name the colors by hex and plate name, e.g.
"palette strictly limited to Burnt Sienna #ae5224, Ivory Buff #ebd3a2 and Vandar Poel's
Blue #064f6e, flat background in Ivory Buff". Then check the result by eye; image models
drift.

Run `wada.py lint` on any HTML/SVG ad files before delivering.
