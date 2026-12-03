#!/usr/bin/env python3
"""wada.py: pick, lock, export and lint palettes from Sanzo Wada's
"A Dictionary of Color Combinations" (348 combinations, 159 colors).

Standard library only. Run `python3 wada.py --help`.

Commands
  find "<mood words>"   suggest combinations for a brief (warm, calm, bold, teal ...)
  match <hex...>        nearest combinations for your brand color(s)
  show <id>             print one combination
  lock <id>             write wada.palette.json, the one file every agent reads
  export <format>       print the locked palette as css | tailwind | json | pptx |
                        docx | video | chart | matplotlib | swatch-svg
  lint <paths...>       list colors in files that are not on the locked plate
  apply <file>          recolor an existing deck, document, sheet, SVG or CSS file
  preview <id>          paint a combination into SVG rooms (coffee shop, living room, bathroom)
  pick "<brief>"        HTML page to choose between 3 candidates, shown as rooms
  gallery               write an HTML page of all 348 combinations
"""
from __future__ import annotations

import argparse
import colorsys
import html
import json
import math
import os
import random
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "colors.json"
DEFAULT_FILE = "wada.palette.json"
SCHEMA = "turnwise-art-director/palette@1"
CREDIT = ('Palette: Sanzo Wada, "A Dictionary of Color Combinations" '
          "(Seigensha), combination {id}. Data: Dain Blodorn Kim & Matt DesLauriers (MIT).")

# --------------------------------------------------------------------------- data


def load_colors():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def load_combos():
    colors = load_colors()
    combos: dict[int, list[dict]] = {}
    for c in colors:
        for k in c["combinations"]:
            combos.setdefault(k, []).append(c)
    return combos


# ------------------------------------------------------------------ color math


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in rgb)


def _lin(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _unlin(c: float) -> float:
    c = c * 12.92 if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055
    return c * 255


def rgb_to_oklab(rgb):
    r, g, b = (_lin(v) for v in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab_to_rgb(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return tuple(_unlin(max(0.0, min(1.0, v))) for v in (r, g, bb))


def lch(hexc: str):
    L, a, b = rgb_to_oklab(hex_to_rgb(hexc))
    return L, math.hypot(a, b), (math.degrees(math.atan2(b, a)) + 360) % 360


def delta_e(h1: str, h2: str) -> float:
    a = rgb_to_oklab(hex_to_rgb(h1))
    b = rgb_to_oklab(hex_to_rgb(h2))
    return math.dist(a, b) * 100


def luminance(hexc: str) -> float:
    r, g, b = (_lin(v) for v in hex_to_rgb(hexc))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(h1: str, h2: str) -> float:
    a, b = sorted((luminance(h1), luminance(h2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def mix_toward(hexc: str, target_L: float, chroma_scale: float = 1.0) -> str:
    L, a, b = rgb_to_oklab(hex_to_rgb(hexc))
    return rgb_to_hex(oklab_to_rgb((target_L, a * chroma_scale, b * chroma_scale)))


def push_for_contrast(fg: str, bg: str, target: float) -> str:
    """Darken or lighten fg in OKLab (keeping its hue) until it meets target on bg."""
    if contrast(fg, bg) >= target:
        return fg
    L, a, b = rgb_to_oklab(hex_to_rgb(fg))
    bg_dark = luminance(bg) < 0.18
    step = 0.01 if bg_dark else -0.01
    for _ in range(100):
        L = max(0.0, min(1.0, L + step))
        cand = rgb_to_hex(oklab_to_rgb((L, a, b)))
        if contrast(cand, bg) >= target:
            return cand
    return "#ffffff" if bg_dark else "#111111"


# --------------------------------------------------------------- mood scoring

HUES = {  # OKLCH hue centres (degrees)
    "red": 25, "crimson": 15, "scarlet": 30, "coral": 40, "orange": 55, "rust": 45,
    "terracotta": 45, "brown": 60, "tan": 70, "gold": 85, "mustard": 90, "ochre": 80,
    "yellow": 100, "lime": 125, "olive": 110, "green": 145, "sage": 135, "forest": 150,
    "mint": 165, "teal": 195, "turquoise": 200, "cyan": 210, "aqua": 205, "blue": 255,
    "navy": 260, "indigo": 275, "violet": 295, "purple": 310, "lavender": 300,
    "plum": 330, "magenta": 340, "pink": 355, "rose": 5, "blush": 10, "peach": 50,
    "cream": 90, "beige": 80, "ocean": 225, "sky": 235, "forest-green": 150,
}

# mood -> list of (feature, target, weight). Features are in 0..1.
MOODS = {
    "warm": [("warm", 1, 2)], "cozy": [("warm", 1, 2), ("chroma", .3, 1)],
    "cool": [("warm", 0, 2)], "calm": [("chroma", .2, 2), ("spread", .3, 1)],
    "muted": [("chroma", .15, 2)], "soft": [("chroma", .2, 1.5), ("light", .75, 1)],
    "quiet": [("chroma", .15, 2)], "minimal": [("chroma", .15, 2), ("spread", .7, 1)],
    "bold": [("chroma", .9, 2), ("spread", .7, 1)], "vivid": [("chroma", 1, 2)],
    "energetic": [("chroma", .9, 2), ("warm", .8, 1)], "loud": [("chroma", 1, 2)],
    "playful": [("chroma", .8, 1.5), ("hue_var", 1, 1.5)],
    "fun": [("chroma", .8, 1.5), ("hue_var", 1, 1.5)],
    "dark": [("light", .25, 2)], "moody": [("light", .3, 2), ("chroma", .35, 1)],
    "light": [("light", .85, 2)], "airy": [("light", .85, 2), ("chroma", .25, 1)],
    "pastel": [("light", .85, 2), ("chroma", .35, 1.5)],
    "earthy": [("hue_near_60", 1, 2), ("chroma", .35, 1.5), ("light", .5, 1)],
    "natural": [("chroma", .35, 1), ("hue_near_145", 1, 1.5)],
    "fresh": [("light", .7, 1), ("hue_near_150", 1, 1.5)],
    "elegant": [("chroma", .25, 1.5), ("spread", .9, 1.5)],
    "luxury": [("light", .3, 1.5), ("spread", .8, 1), ("chroma", .3, 1)],
    "premium": [("light", .35, 1.5), ("spread", .8, 1)],
    "professional": [("chroma", .3, 1.5), ("spread", .8, 1.5), ("warm", .35, .5)],
    "corporate": [("chroma", .25, 1.5), ("spread", .8, 1.5), ("warm", .2, 1)],
    "trustworthy": [("warm", .2, 1), ("spread", .8, 1)],
    "serious": [("chroma", .25, 1.5), ("light", .4, 1)],
    "friendly": [("light", .7, 1), ("chroma", .55, 1), ("warm", .7, 1)],
    "cheerful": [("light", .7, 1), ("chroma", .7, 1.5), ("warm", .8, 1)],
    "retro": [("chroma", .5, 1), ("warm", .75, 1)], "vintage": [("chroma", .35, 1.5), ("warm", .7, 1)],
    "romantic": [("hue_near_355", 1, 2), ("light", .7, 1)],
    "tech": [("warm", .1, 1.5), ("spread", .85, 1)], "techy": [("warm", .1, 1.5), ("spread", .85, 1)],
    "autumn": [("warm", 1, 2), ("chroma", .5, 1), ("light", .45, 1)],
    "fall": [("warm", 1, 2), ("chroma", .5, 1), ("light", .45, 1)],
    "spring": [("light", .75, 1), ("hue_near_130", 1, 1)],
    "summer": [("chroma", .75, 1), ("light", .7, 1)],
    "winter": [("warm", .1, 1.5), ("light", .6, .5)],
    "contrast": [("spread", 1, 2)], "high-contrast": [("spread", 1, 2)],
    "japanese": [("chroma", .35, 1)], "zen": [("chroma", .15, 2), ("light", .7, 1)],
}
# Industry / use-case presets: each expands to mood words.
INDUSTRIES = {
    "restaurant": "warm earthy friendly", "cafe": "warm cozy retro", "coffee": "warm earthy cozy",
    "bakery": "warm soft cheerful", "bar": "dark moody warm", "wine": "dark luxury warm",
    "fintech": "cool professional contrast", "bank": "cool trustworthy serious",
    "insurance": "cool trustworthy calm", "saas": "cool professional tech",
    "startup": "bold friendly tech", "ai": "cool tech contrast", "crypto": "dark bold tech",
    "healthcare": "cool calm fresh", "medical": "cool calm light", "dental": "cool fresh light",
    "spa": "calm soft zen", "yoga": "calm natural soft", "fitness": "bold energetic",
    "sports": "bold energetic contrast", "kids": "playful cheerful bold", "toys": "playful vivid",
    "education": "friendly cheerful", "school": "friendly cheerful", "nonprofit": "warm friendly",
    "fashion": "elegant contrast", "beauty": "soft pink elegant", "skincare": "soft pastel calm",
    "jewelry": "luxury elegant dark", "hotel": "elegant warm calm", "travel": "fresh summer cool",
    "outdoor": "natural earthy green", "garden": "natural fresh green", "eco": "natural green earthy",
    "farm": "earthy warm natural", "real-estate": "professional calm warm",
    "architecture": "minimal contrast muted", "law": "serious professional dark",
    "consulting": "professional cool serious", "wedding": "romantic soft light",
    "music": "bold moody contrast", "gaming": "dark vivid bold", "film": "moody dark contrast",
    "art": "playful bold", "books": "vintage warm muted", "podcast": "bold warm contrast",
    "pets": "friendly cheerful warm", "holiday": "warm red green", "christmas": "red green warm",
    "halloween": "orange dark moody", "valentines": "romantic pink red",
}

SYNONYMS = {"sophisticated": "elegant", "classy": "elegant", "chill": "calm",
            "relaxed": "calm", "serene": "calm", "punchy": "bold", "bright": "vivid",
            "brand": "professional", "business": "professional", "work": "professional",
            "clean": "minimal", "simple": "minimal", "organic": "natural",
            "earth": "earthy", "luxurious": "luxury", "rich": "luxury", "happy": "cheerful",
            "young": "playful", "kids": "playful", "sad": "moody", "night": "dark",
            "warmth": "warm", "cold": "cool", "neutral": "muted", "subtle": "muted",
            "trust": "trustworthy", "finance": "trustworthy", "health": "fresh",
            "wellness": "calm", "food": "warm"}


def _hue_dist(h1, h2):
    d = abs(h1 - h2) % 360
    return min(d, 360 - d)


def features(combo):
    hx = [c["hex"] for c in combo]
    l = [lch(h) for h in hx]
    light = sum(x[0] for x in l) / len(l)
    chroma = min(1.0, (sum(x[1] for x in l) / len(l)) / 0.16)
    spread = min(1.0, (max(x[0] for x in l) - min(x[0] for x in l)) / 0.7)
    chromatic = [x for x in l if x[1] > 0.03] or l
    warm = sum(1 for x in chromatic if x[2] < 110 or x[2] > 330) / len(chromatic)
    hues = [x[2] for x in chromatic]
    hue_var = 0.0
    if len(hues) > 1:
        hue_var = min(1.0, max(_hue_dist(a, b) for a in hues for b in hues) / 150)
    return {"light": light, "chroma": chroma, "spread": spread, "warm": warm,
            "hue_var": hue_var, "lch": l}


def hue_match(f, centre):
    best = 0.0
    for L, C, H in f["lch"]:
        if C < 0.03:
            continue
        best = max(best, max(0.0, 1 - _hue_dist(H, centre) / 45) * min(1.0, C / 0.06))
    return best


def score(combo, words, include=None):
    f = features(combo)
    s, used = 0.0, 0
    for w in words:
        w = SYNONYMS.get(w, w)
        if w in MOODS:
            for feat, target, weight in MOODS[w]:
                if feat.startswith("hue_near_"):
                    val = hue_match(f, float(feat.rsplit("_", 1)[1]))
                else:
                    val = f[feat]
                s += weight * (1 - abs(val - target))
                used += weight
        elif w in HUES:
            s += 3 * hue_match(f, HUES[w])
            used += 3
    if include:
        d = min(delta_e(include, c["hex"]) for c in combo)
        s += 4 * max(0.0, 1 - d / 25)
        used += 4
    return (s / used) if used else 0.5


def parse_words(text: str):
    words = []
    for w in re.split(r"[^a-z\-]+", text.lower()):
        if not w:
            continue
        words.extend(INDUSTRIES[w].split() if w in INDUSTRIES else [w])
    return words


def tags(combo):
    """Plain-language tags describing a combination."""
    f = features(combo)
    t = []
    t.append("warm" if f["warm"] >= 0.67 else "cool" if f["warm"] <= 0.33 else "mixed")
    t.append("vivid" if f["chroma"] >= 0.7 else "muted" if f["chroma"] <= 0.3 else "medium")
    t.append("light" if f["light"] >= 0.75 else "dark" if f["light"] <= 0.4 else "mid")
    if f["spread"] >= 0.8:
        t.append("high-contrast")
    return t


# ----------------------------------------------------------------- role logic


def ink_for(fill: str, plate: list[str], target: float = 7.0) -> str:
    """Body-text color for any fill: a near-black or near-white tinted with the plate's own
    darkest or lightest color, pushed until it reads (7:1 aimed, 4.5:1 guaranteed)."""
    d = min(plate, key=lambda h: lch(h)[0])
    l = max(plate, key=lambda h: lch(h)[0])
    dark = mix_toward(d, min(lch(d)[0], 0.22), 0.7)
    light = mix_toward(l, max(lch(l)[0], 0.97), 0.4)
    ink = dark if contrast(dark, fill) >= contrast(light, fill) else light
    for t in (target, 4.5):  # keep the plate tint when 7:1 is out of reach
        pushed = push_for_contrast(ink, fill, t)
        if pushed not in ("#ffffff", "#111111") or t == 4.5:
            ink = pushed
            break
    if contrast(ink, fill) < 4.5:
        ink = max(("#ffffff", "#000000"), key=lambda c: contrast(c, fill))
    return ink


def text_on(fill: str, plate: list[str]):
    """What text may go on a fill. Nothing is forbidden: every plate color gets readable
    ink, and every other plate color can be a headline, as printed when it already reads
    at 3:1, otherwise shifted in lightness (same hue) only as far as needed."""
    heads = []
    for h in sorted((h for h in plate if h != fill), key=lambda h: -contrast(h, fill)):
        r = contrast(h, fill)
        if r >= 3.0:
            heads.append({"color": h, "as_printed": True, "ratio": round(r, 2)})
        else:
            sh = push_for_contrast(h, fill, 3.0)
            heads.append({"color": sh, "as_printed": False, "from": h,
                          "ratio": round(contrast(sh, fill), 2)})
    small = []
    for x in heads:
        src = x.get("from", x["color"])
        c = push_for_contrast(src, fill, 4.5)
        if contrast(c, fill) >= 4.5:
            small.append({"color": c, "as_printed": c == src, "from": src})
    return {"ink": ink_for(fill, plate), "headline": heads, "small_colored_text": small}


def build_roles(combo, mode="light"):
    """Assign UI / design roles. Plate colors are used as-is wherever they work;
    derived neutrals are the plate's own lightest/darkest colors pushed in OKLab."""
    hx = [c["hex"] for c in combo]
    by_L = sorted(hx, key=lambda h: lch(h)[0])
    lightest, darkest = by_L[-1], by_L[0]
    if mode == "dark":
        bg = darkest if lch(darkest)[0] <= 0.25 else mix_toward(darkest, 0.2, 0.6)
        surface = mix_toward(bg, lch(bg)[0] + 0.06)
        text = lightest if lch(lightest)[0] >= 0.92 else mix_toward(lightest, 0.94, 0.4)
    else:
        bg = lightest if lch(lightest)[0] >= 0.92 else mix_toward(lightest, 0.96, 0.35)
        surface = mix_toward(bg, max(0.0, lch(bg)[0] - 0.035))
        text = darkest if lch(darkest)[0] <= 0.3 else mix_toward(darkest, 0.24, 0.6)
    text = push_for_contrast(push_for_contrast(text, bg, 7.0), surface, 7.0)
    muted = mix_toward(text, (lch(text)[0] + lch(bg)[0]) / 2, 0.7)
    muted = push_for_contrast(push_for_contrast(muted, bg, 4.5), surface, 4.5)
    border = mix_toward(bg, lch(bg)[0] + (0.1 if mode == "dark" else -0.1), 1.5)

    # Brand colors: plate colors ranked by chroma, excluding the ones used as bg/text.
    pool = [h for h in hx if h not in (bg, text)] or hx
    pool = sorted(pool, key=lambda h: -lch(h)[1])
    # Wada colors are never altered as fills. Prefer the most saturated color that already
    # stands out from the background for the main button; readability comes from the ink
    # chosen for the text on it, never from changing the color.
    ready = [h for h in pool if contrast(h, bg) >= 3.0 and lch(h)[1] > 0.04]
    ready = ready or [h for h in pool if contrast(h, bg) >= 3.0]
    primary = ready[0] if ready else max(pool, key=lambda h: contrast(h, bg))
    pool = [primary] + [h for h in pool if h != primary]
    accent_src = pool[1] if len(pool) > 1 else pool[0]
    on_primary = ink_for(primary, hx)
    on_accent = ink_for(accent_src, hx)
    # Accent used as text (links, labels, eyebrows) must still read at 4.5:1.
    accent_text = push_for_contrast(push_for_contrast(accent_src, bg, 4.5), surface, 4.5)
    roles = {
        "background": bg, "surface": surface, "text": text, "muted_text": muted,
        "border": border, "primary": primary, "on_primary": on_primary,
        "accent": accent_src, "on_accent": on_accent, "accent_text": accent_text,
        "cta": primary, "on_cta": on_primary,
    }
    notes = []
    return roles, notes


# Text-on-fill pairs every design must respect. min is the WCAG AA ratio for body text.
PAIRS = [
    ("text", "background"), ("text", "surface"),
    ("muted_text", "background"), ("muted_text", "surface"),
    ("accent_text", "background"), ("accent_text", "surface"),
    ("on_primary", "primary"), ("on_cta", "cta"), ("on_accent", "accent"),
]

# How to color a component the palette doesn't mention. An agent inventing a new
# component picks the closest entry here instead of picking colors.
COMPONENTS = {
    "page": {"fill": "background", "text": "text"},
    "card / panel / modal / popover / dropdown / sidebar": {"fill": "surface", "text": "text", "border": "border"},
    "secondary text / captions / timestamps / placeholders": {"text": "muted_text"},
    "input / select / textarea": {"fill": "background", "text": "text", "border": "border", "focus": "primary"},
    "primary button / main CTA (one per view)": {"fill": "primary", "text": "on_primary"},
    "secondary button": {"fill": "surface", "text": "text", "border": "border"},
    "link / eyebrow label / small highlight text": {"text": "accent_text"},
    "badge / tag / chip / highlight block": {"fill": "accent", "text": "on_accent"},
    "table header": {"fill": "surface", "text": "text", "border": "border"},
    "nav bar / footer / hero band": {"fill": "surface or primary", "text": "text or on_primary"},
    "divider / outline": {"border": "border"},
    "disabled": {"fill": "surface", "text": "muted_text"},
    "toast / tooltip": {"fill": "text", "text": "background"},
}


def text_pairs(roles):
    out = []
    for fg, bg in PAIRS:
        if fg in roles and bg in roles:
            r = contrast(roles[fg], roles[bg])
            out.append({"text": fg, "on": bg, "ratio": round(r, 2),
                        "ok_for": "all text" if r >= 4.5 else "large text only (18px+ or 14px bold)"
                        if r >= 3 else "use text_on[fill].ink for the text"})
    return out


def chart_series(combo, roles):
    """Categorical series straight from the plate, ordered by chroma, any color too
    close to the background dropped."""
    hx = sorted({c["hex"] for c in combo}, key=lambda h: -lch(h)[1])
    out = []
    for h in hx:
        if h == roles["background"]:
            continue
        h = push_for_contrast(h, roles["background"], 1.8)
        if h not in out:
            out.append(h)
    if len(out) < 3 and roles["text"] not in out:
        out.append(roles["text"])
    return out


# ------------------------------------------------------------------ the file


def apply_brand(roles, notes, brand):
    brand = brand.lower() if brand.startswith("#") else "#" + brand.lower()
    roles["primary"] = roles["cta"] = brand
    notes[:] = [n for n in notes if not n.startswith("primary adjusted")]
    on = max(("#ffffff", "#111111", roles["background"], roles["text"]),
             key=lambda c: contrast(c, brand))
    roles["on_primary"] = roles["on_cta"] = on
    if contrast(brand, roles["background"]) < 3.0:
        notes.append(f"brand {brand} is below 3:1 on the background: use it for fills and "
                     "buttons, not for text or thin lines")
    if contrast(on, brand) < 4.5:
        notes.append(f"no label color reaches 4.5:1 on brand {brand}; use large bold text on it")


def build_palette(cid: int, mode: str = "light", brand: str | None = None):
    combos = load_combos()
    if cid not in combos:
        sys.exit(f"No combination {cid}. Valid ids are 1-348.")
    combo = combos[cid]
    roles, notes = build_roles(combo, mode)
    other = "dark" if mode == "light" else "light"
    roles_other, _ = build_roles(combo, other)
    if brand:
        apply_brand(roles, notes, brand)
        apply_brand(roles_other, [], brand)
    series = chart_series(combo, roles)
    checks = {
        "text_on_background": round(contrast(roles["text"], roles["background"]), 2),
        "muted_on_background": round(contrast(roles["muted_text"], roles["background"]), 2),
        "primary_on_background": round(contrast(roles["primary"], roles["background"]), 2),
        "on_primary": round(contrast(roles["on_primary"], roles["primary"]), 2),
    }
    return {
        "$schema": SCHEMA,
        "combination": cid,
        "mode": mode,
        "brand": brand,
        "plate": [{"name": c["name"], "hex": c["hex"], "rgb": c["rgb"], "cmyk": c["cmyk"]}
                  for c in combo],
        "roles": roles,
        f"roles_{other}": roles_other,
        "chart": series,
        "proportions": {"background_and_surface": 60, "text_and_secondary": 30, "accent": 10},
        "contrast": checks,
        "text_on": {c["hex"]: {"name": c["name"], **text_on(c["hex"], [x["hex"] for x in combo])}
                    for c in combo} | {
            roles["background"]: {"name": "background", **text_on(roles["background"], [x["hex"] for x in combo])},
            roles["surface"]: {"name": "surface", **text_on(roles["surface"], [x["hex"] for x in combo])}},
        "pairs": text_pairs(roles),
        "components": COMPONENTS,
        "rules": [
            "Use only colors in plate, roles, roles_" + other + " and chart.",
            "One accent color per view. Primary is for the single most important action.",
            "No gradients between plate colors unless asked. No outside hues.",
            "Keep roughly 60 / 30 / 10: background, text and secondary, accent.",
            "Color by role, not by swatch: every fill and text color comes from roles.",
            "Every plate color may be used, exactly as printed, for any fill, shape or field.",
            "Text on any fill comes from text_on[fill]: ink for body text, headline for large "
            "type, small_colored_text for colored labels and links.",
            "A component not listed under components takes the nearest listed one's roles.",
        ],
        "notes": notes,
        "credit": CREDIT.format(id=cid),
    }


def read_palette(path: str | None):
    p = Path(path or DEFAULT_FILE)
    if not p.exists():
        sys.exit(f"{p} not found. Run `wada.py lock <id>` first.")
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ exporters


def ex_css(p):
    r = p["roles"]
    out = [f"/* {p['credit']} */", ":root {"]
    out += [f"  --wada-{k.replace('_', '-')}: {v};" for k, v in r.items()]
    out += [f"  --wada-plate-{i + 1}: {c['hex']};" for i, c in enumerate(p["plate"])]
    for i, c in enumerate(p["plate"]):
        rule = p.get("text_on", {}).get(c["hex"])
        if rule:
            out.append(f"  --wada-plate-{i + 1}-ink: {rule['ink']};")
            if rule["headline"]:
                out.append(f"  --wada-plate-{i + 1}-headline: {rule['headline'][0]['color']};")
    out += [f"  --wada-chart-{i + 1}: {h};" for i, h in enumerate(p["chart"])]
    out.append("}")
    other = "roles_dark" if "roles_dark" in p else "roles_light"
    sel = '[data-theme="dark"]' if other == "roles_dark" else '[data-theme="light"]'
    out.append(f":root{sel} {{")
    out += [f"  --wada-{k.replace('_', '-')}: {v};" for k, v in p[other].items()]
    out.append("}")
    return "\n".join(out)


def ex_tailwind(p):
    r = p["roles"]
    out = [f"/* {p['credit']} */", "@theme {"]
    out += [f"  --color-{k.replace('_', '-')}: {v};" for k, v in r.items()]
    out += [f"  --color-plate-{i + 1}: {c['hex']};" for i, c in enumerate(p["plate"])]
    out.append("}")
    return "\n".join(out)


def ex_pptx(p):
    """Office theme color slots (works for PowerPoint, Word, Keynote import, python-pptx)."""
    r, ch = p["roles"], p["chart"]
    accents = (ch + [r["accent"], r["primary"], r["muted_text"]] * 3)[:6]
    slots = {"dk1": r["text"], "lt1": r["background"], "dk2": r["muted_text"],
             "lt2": r["surface"]}
    slots.update({f"accent{i + 1}": h for i, h in enumerate(accents)})
    slots.update({"hlink": r["primary"], "folHlink": r["accent"]})
    return {
        "theme_name": f"Wada {p['combination']}",
        "slots": {k: v.lstrip("#").upper() for k, v in slots.items()},
        "slide": {"background": r["background"], "title": r["text"], "body": r["text"],
                  "caption": r["muted_text"], "accent_bar": r["primary"],
                  "section_slide_background": r["primary"], "section_slide_text": r["on_primary"]},
        "chart_series": ch,
        "credit": p["credit"],
    }


def ex_docx(p):
    r = p["roles"]
    return {
        "page": r["background"] if lch(r["background"])[0] > 0.97 else "#FFFFFF",
        "body_text": r["text"], "heading_1": r["primary"], "heading_2": r["text"],
        "caption": r["muted_text"], "link": r["primary"], "rule_line": r["border"],
        "table_header_fill": r["primary"], "table_header_text": r["on_primary"],
        "table_stripe": r["surface"], "callout_fill": r["surface"],
        "callout_border": r["accent"], "chart_series": p["chart"],
        "note": "Print and PDF: keep page white unless the brief asks for a tinted page.",
        "credit": p["credit"],
    }


def ex_video(p):
    r, plate = p["roles"], p["plate"]
    dark = p.get("roles_dark", r)
    return {
        "frame_background": r["background"], "frame_background_dark": dark["background"],
        "title": r["text"], "title_on_dark": dark["text"], "subtitle": r["muted_text"],
        "highlight": r["primary"], "secondary_highlight": r["accent"],
        "lower_third": {"bar": r["primary"], "text": r["on_primary"], "tag": r["accent"]},
        "caption_box": {"fill": dark["background"], "text": dark["text"]},
        "transition_wipes": [c["hex"] for c in plate],
        "end_card": {"background": r["primary"], "text": r["on_primary"],
                     "swatches": [c["hex"] for c in plate]},
        "grade_hint": ("Tint shadows toward " + dark["background"] + " and highlights toward "
                       + r["background"] + "; keep skin tones natural."),
        "remotion": {"colors": {k: v for k, v in r.items()}},
        "credit": p["credit"],
    }


def ex_matplotlib(p):
    r = p["roles"]
    return "\n".join([
        f"# {p['credit']}",
        "import matplotlib as mpl",
        "from cycler import cycler",
        f"mpl.rcParams['axes.prop_cycle'] = cycler(color={p['chart']!r})",
        f"mpl.rcParams['figure.facecolor'] = {r['background']!r}",
        f"mpl.rcParams['axes.facecolor'] = {r['background']!r}",
        f"mpl.rcParams['axes.edgecolor'] = {r['border']!r}",
        f"mpl.rcParams['text.color'] = {r['text']!r}",
        f"mpl.rcParams['axes.labelcolor'] = {r['text']!r}",
        f"mpl.rcParams['xtick.color'] = {r['muted_text']!r}",
        f"mpl.rcParams['ytick.color'] = {r['muted_text']!r}",
    ])


def swatch_svg(cid, combo, width=1200, height=630, title=True):
    n = len(combo)
    band = width / n
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}">']
    for i, c in enumerate(combo):
        x = i * band
        txt = "#111111" if contrast(c["hex"], "#111111") > contrast(c["hex"], "#ffffff") else "#ffffff"
        parts.append(f'<rect x="{x:.1f}" y="0" width="{band + 1:.1f}" height="{height}" fill="{c["hex"]}"/>')
        parts.append(f'<text x="{x + 28:.1f}" y="{height - 70}" fill="{txt}" font-family="Georgia, serif" '
                     f'font-size="30">{html.escape(c["name"])}</text>')
        parts.append(f'<text x="{x + 28:.1f}" y="{height - 34}" fill="{txt}" font-family="Menlo, monospace" '
                     f'font-size="22" opacity="0.8">{c["hex"].upper()}</text>')
    if title:
        c0 = combo[0]["hex"]
        txt = "#111111" if contrast(c0, "#111111") > contrast(c0, "#ffffff") else "#ffffff"
        parts.append(f'<text x="28" y="70" fill="{txt}" font-family="Georgia, serif" font-size="44">'
                     f'No. {cid}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


# ---------------------------------------------------------------------- lint

HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RGB_RE = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")
OOXML_RE = re.compile(r'(?:srgbClr val|w:color w:val|w:fill)="([0-9A-Fa-f]{6})"')
TEXT_EXT = {".css", ".scss", ".sass", ".less", ".html", ".htm", ".js", ".jsx", ".ts", ".tsx",
            ".vue", ".svelte", ".svg", ".json", ".md", ".py", ".xml", ".yaml", ".yml", ".txt"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "__pycache__", ".venv"}
NEUTRALS_OK = {"#ffffff", "#000000", "#fff", "#000"}


def iter_colors(path: Path):
    suf = path.suffix.lower()
    if suf in {".pptx", ".docx", ".xlsx"}:
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if name.endswith(".xml"):
                    data = z.read(name).decode("utf-8", "ignore")
                    for m in OOXML_RE.finditer(data):
                        yield f"{path}:{name}", "#" + m.group(1).lower()
        return
    if suf not in TEXT_EXT:
        return
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return
    for i, line in enumerate(text.splitlines(), 1):
        for m in HEX_RE.finditer(line):
            h = m.group(0).lower()
            if len(h) == 4:
                h = "#" + "".join(ch * 2 for ch in h[1:])
            yield f"{path}:{i}", h
        for m in RGB_RE.finditer(line):
            yield f"{path}:{i}", rgb_to_hex(tuple(int(v) for v in m.groups()))


def walk(paths):
    for p in paths:
        p = Path(p)
        if p.is_dir():
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for f in files:
                    if f != DEFAULT_FILE:
                        yield Path(root) / f
        elif p.exists():
            yield p


def allowed_colors(p, allow_neutrals=False):
    allowed = {c["hex"].lower() for c in p["plate"]}
    for k in ("roles", "roles_dark", "roles_light"):
        allowed |= {v.lower() for v in p.get(k, {}).values()}
    allowed |= {h.lower() for h in p["chart"]}
    if allow_neutrals:
        allowed |= {"#ffffff", "#000000", "#111111"}
    return allowed


def nearest(allowed, h):
    near = min(allowed, key=lambda x: delta_e(x, h))
    return near, delta_e(near, h)


VAR_DEF_RE = re.compile(r"(--[\w-]+)\s*:\s*([^;}{]+)")
BLOCK_RE = re.compile(r"([^{}]*)\{([^{}]*)\}")
STYLE_ATTR_RE = re.compile(r'style\s*=\s*"([^"]*)"')
DECL_RE = re.compile(r"(?:^|;)\s*(color|background-color|background)\s*:\s*([^;]+)", re.I)


def _resolve(value, variables, depth=0):
    value = value.strip().lower()
    m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)", value)
    if m and depth < 5:
        if m.group(1) in variables:
            return _resolve(variables[m.group(1)], variables, depth + 1)
        return _resolve(m.group(2), variables, depth + 1) if m.group(2) else None
    m = HEX_RE.fullmatch(value)
    if m:
        h = value
        return "#" + "".join(ch * 2 for ch in h[1:]) if len(h) == 4 else h
    m = RGB_RE.match(value)
    if m and "rgba" not in value:
        return rgb_to_hex(tuple(int(v) for v in m.groups()))
    named = {"white": "#ffffff", "black": "#000000"}
    return named.get(value)


def contrast_issues(path: Path, palette, minimum=4.5):
    """Find CSS rules / inline styles that set both a text color and a background
    color, and report pairs below the minimum ratio."""
    if path.suffix.lower() not in {".css", ".scss", ".html", ".htm", ".svg", ".vue", ".svelte"}:
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    variables = {}
    for k, v in palette.get("roles", {}).items():
        variables[f"--wada-{k.replace('_', '-')}"] = v
        variables[f"--color-{k.replace('_', '-')}"] = v
    for m in VAR_DEF_RE.finditer(text):
        variables.setdefault(m.group(1), m.group(2))
    blocks = [(m.group(1).strip().split("\n")[-1][:60], m.group(2), text[: m.start()].count("\n") + 1)
              for m in BLOCK_RE.finditer(text)]
    blocks += [("style=", m.group(1), text[: m.start()].count("\n") + 1)
               for m in STYLE_ATTR_RE.finditer(text)]
    issues = []
    for selector, body, line in blocks:
        decl = {k.lower(): v for k, v in DECL_RE.findall(body)}
        fg = _resolve(decl["color"], variables) if "color" in decl else None
        bgv = decl.get("background-color") or decl.get("background")
        bg = _resolve(bgv, variables) if bgv else None
        if fg and bg:
            r = contrast(fg, bg)
            if r < minimum:
                issues.append((f"{path}:{line}", selector or "(rule)", fg, bg, r))
    return issues


def cmd_lint(a):
    p = read_palette(a.palette)
    allowed = allowed_colors(p, a.allow_neutrals)
    found: dict[str, list[str]] = {}
    low = []
    for f in walk(a.paths):
        for where, h in iter_colors(f):
            if h in allowed:
                continue
            found.setdefault(h, []).append(where)
        low += contrast_issues(f, p, a.min_contrast)
    bad = []
    for h, wheres in found.items():
        near, d = nearest(allowed, h)
        if d > a.tolerance:
            bad.append((len(wheres), h, near, d, wheres))
    if not bad and not low:
        print(f"OK: every color found is on plate {p['combination']}, and every text/background "
              f"pair checked reaches {a.min_contrast}:1.")
        return 0
    if bad:
        bad.sort(key=lambda x: -x[0])
        total = sum(x[0] for x in bad)
        print(f"{len(bad)} off-plate color(s), {total} use(s) (plate {p['combination']}):")
        for n, h, near, d, wheres in bad[: a.max]:
            uniq = list(dict.fromkeys(wheres))
            shown = ", ".join(uniq[:3]) + (f" +{len(uniq) - 3} more" if len(uniq) > 3 else "")
            print(f"  {h}  x{n:<3} -> {near}   {shown}")
        if len(bad) > a.max:
            print(f"  ... and {len(bad) - a.max} more colors (use --max to see more)")
        if any(str(w).split(":")[0].endswith((".pptx", ".docx", ".xlsx")) for x in bad for w in x[4]):
            print("\nOffice files: `wada.py apply <file>` rewrites the theme and remaps these colors.")
    if low:
        if bad:
            print()
        print(f"{len(low)} text/background pair(s) below {a.min_contrast}:1. Keep the fill and "
              "change the text: use text_on[<fill>] in the palette file (ink for body text, "
              "headline for large type):")
        for where, sel, fg, bg, r in low[: a.max]:
            fix = p.get("text_on", {}).get(bg, {}).get("ink") or ""
            print(f"  {where}  {sel}  text {fg} on {bg} = {r:.2f}:1" + (f"  -> ink {fix}" if fix else ""))
    return 1


OFFICE_THEME_RE = re.compile(r"<a:clrScheme\b[^>]*>.*?</a:clrScheme>", re.S)


def office_scheme_xml(p):
    t = ex_pptx(p)
    sl = t["slots"]
    body = "".join(f'<a:{k}><a:srgbClr val="{sl[k]}"/></a:{k}>' for k in
                   ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4",
                    "accent5", "accent6", "hlink", "folHlink"])
    return f'<a:clrScheme name="{html.escape(t["theme_name"])}">{body}</a:clrScheme>'


def remap_text(text, allowed, cache, pattern, fmt):
    def sub(m):
        raw = m.group(1)
        h = "#" + raw.lower()
        if h in allowed:
            return m.group(0)
        if h not in cache:
            pool = allowed
            if lch(h)[1] >= 0.04:
                # A colored source should land on a colored palette entry, not on a
                # derived gray (navy -> muted gray-green looks dead).
                colored = {c for c in allowed if lch(c)[1] >= 0.03}
                pool = colored or allowed
            cache[h] = nearest(pool, h)[0]
        return m.group(0).replace(raw, fmt(cache[h]))
    return pattern.sub(sub, text)


def cmd_apply(a):
    """Recolor a .pptx/.docx/.xlsx (theme + every explicit color) or a text file
    (CSS/HTML/SVG/JS) to the locked plate. Writes a new file; the original is untouched."""
    p = read_palette(a.palette)
    allowed = allowed_colors(p)
    src = Path(a.file)
    out = Path(a.out) if a.out else src.with_name(f"{src.stem}.wada-{p['combination']}{src.suffix}")
    cache: dict[str, str] = {}
    if src.suffix.lower() in {".pptx", ".docx", ".xlsx"}:
        scheme = office_scheme_xml(p)
        attr_re = re.compile(r'(?:srgbClr val|w:color w:val|w:fill)="([0-9A-Fa-f]{6})"')
        with zipfile.ZipFile(src) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename.endswith(".xml"):
                    text = data.decode("utf-8")
                    if "/theme/" in item.filename:
                        text = OFFICE_THEME_RE.sub(scheme, text, count=1)
                    text = remap_text(text, allowed, cache, attr_re, lambda h: h.lstrip("#").upper())
                    data = text.encode("utf-8")
                zout.writestr(item, data)
    else:
        text = src.read_text(encoding="utf-8")
        hex_re = re.compile(r"#([0-9a-fA-F]{6})\b")
        text = remap_text(text, allowed, cache, hex_re, lambda h: h.lstrip("#"))
        out.write_text(text, encoding="utf-8")
    print(f"Wrote {out} using plate {p['combination']}. {len(cache)} color(s) remapped:")
    for k, v in sorted(cache.items())[:20]:
        print(f"  {k} -> {v}")
    if len(cache) > 20:
        print(f"  ... and {len(cache) - 20} more")
    print("Open it and check by eye; nearest-color mapping is a starting point.")


# ------------------------------------------------------------------- commands


def fmt_combo(cid, combo):
    names = " + ".join(f"{c['name']} {c['hex']}" for c in combo)
    return f"No. {cid:>3}  {names}"


def cmd_find(a):
    combos = load_combos()
    words = parse_words(a.brief)
    include = None
    if a.include:
        if a.include.startswith("#"):
            include = a.include
        else:
            names = {c["name"].lower(): c["hex"] for c in load_colors()}
            include = names.get(a.include.lower())
            if include is None:
                words.append(a.include.lower())
    unknown = [w for w in words if SYNONYMS.get(w, w) not in MOODS and w not in HUES]
    rng = random.Random(a.seed if a.seed is not None else " ".join(words))
    ranked = []
    for cid, combo in combos.items():
        if a.size and len(combo) != a.size:
            continue
        s = score(combo, words, include) + rng.uniform(0, 0.04)
        ranked.append((s, cid, combo))
    ranked.sort(reverse=True)
    pick = ranked[: a.n]
    if a.json:
        print(json.dumps([{"combination": cid, "score": round(s, 3), "tags": tags(combo),
                           "colors": [{"name": c["name"], "hex": c["hex"]} for c in combo]}
                          for s, cid, combo in pick], indent=2))
    else:
        for s, cid, combo in pick:
            print(fmt_combo(cid, combo))
            print(f"         {', '.join(tags(combo))}")
        if unknown:
            print(f"\n(ignored words: {', '.join(unknown)})")
        print("\nLock one with:  python3 wada.py lock <No.>")


def cmd_match(a):
    """Nearest plates for one or more brand colors."""
    brand = [h if h.startswith("#") else "#" + h for h in a.hex]
    combos = load_combos()
    ranked = []
    for cid, combo in combos.items():
        if a.size and len(combo) != a.size:
            continue
        hits = []
        for b in brand:
            c = min(combo, key=lambda c: delta_e(b, c["hex"]))
            hits.append((b, c, delta_e(b, c["hex"])))
        ranked.append((sum(h[2] for h in hits) / len(hits), cid, combo, hits))
    ranked.sort(key=lambda x: x[0])
    if a.json:
        print(json.dumps([{"combination": cid, "average_delta_e": round(d, 1),
                           "matches": [{"brand": b, "plate_color": c["name"], "hex": c["hex"],
                                        "delta_e": round(e, 1)} for b, c, e in hits],
                           "colors": [{"name": c["name"], "hex": c["hex"]} for c in combo]}
                          for d, cid, combo, hits in ranked[: a.n]], indent=2))
        return
    for d, cid, combo, hits in ranked[: a.n]:
        print(fmt_combo(cid, combo))
        for b, c, e in hits:
            word = "near-identical" if e < 3 else "close" if e < 8 else "loose"
            print(f"         {b} ~ {c['name']} {c['hex']}  ({word}, dE {e:.1f})")
    print("\nTip: keep your exact brand hex as primary by locking with --brand <hex>.")


def cmd_show(a):
    combos = load_combos()
    if a.id not in combos:
        sys.exit("Valid ids are 1-348.")
    combo = combos[a.id]
    if a.json:
        print(json.dumps([{"name": c["name"], "hex": c["hex"], "rgb": c["rgb"], "cmyk": c["cmyk"]}
                          for c in combo], indent=2))
    else:
        print(fmt_combo(a.id, combo))


def cmd_lock(a):
    pal = build_palette(a.id, a.mode, a.brand)
    out = Path(a.out)
    out.write_text(json.dumps(pal, indent=2) + "\n", encoding="utf-8")
    print(f"Locked combination {a.id} ({a.mode}) -> {out}")
    for k, v in pal["roles"].items():
        print(f"  {k:<12} {v}")
    for n in pal["notes"]:
        print(f"  note: {n}")
    print(f"  contrast: {pal['contrast']}")


def cmd_export(a):
    p = read_palette(a.palette)
    f = a.format
    if f == "css":
        print(ex_css(p))
    elif f == "tailwind":
        print(ex_tailwind(p))
    elif f == "json":
        print(json.dumps(p, indent=2))
    elif f == "pptx":
        print(json.dumps(ex_pptx(p), indent=2))
    elif f == "docx":
        print(json.dumps(ex_docx(p), indent=2))
    elif f == "video":
        print(json.dumps(ex_video(p), indent=2))
    elif f == "chart":
        print(json.dumps(p["chart"]))
    elif f == "matplotlib":
        print(ex_matplotlib(p))
    elif f == "swatch-svg":
        combo = load_combos()[p["combination"]]
        print(swatch_svg(p["combination"], combo))


def _scenes():
    sys.path.insert(0, str(HERE))
    import scenes  # noqa: WPS433 (local module next to this file)
    return scenes


def cmd_preview(a):
    sc = _scenes()
    names = list(sc.SCENES) if a.scene == "all" else [a.scene]
    for n in names:
        out = Path(a.out_dir) / f"wada-{a.id}-{n}.svg"
        out.write_text(sc.SCENES[n](a.id), encoding="utf-8")
        print(f"Wrote {out}")


def cmd_pick(a):
    """Write an HTML page showing candidate combinations painted into rooms, so a person
    can choose by looking instead of by reading hex codes."""
    sc = _scenes()
    if a.ids:
        ids = [int(x) for x in a.ids.split(",")]
    else:
        ns = argparse.Namespace(brief=a.brief, n=a.n, size=a.size, include=None, seed=None, json=True)
        import io
        from contextlib import redirect_stdout
        f = io.StringIO()
        with redirect_stdout(f):
            cmd_find(ns)
        ids = [r["combination"] for r in json.loads(f.getvalue())]
    combos = load_combos()
    cols = []
    for cid in ids:
        combo = combos[cid]
        sw = "".join(f'<span style="background:{c["hex"]}"><em>{html.escape(c["name"])}</em></span>' for c in combo)
        rooms = "".join(f'<div class="room">{sc.SCENES[n](cid)}</div>' for n in sc.SCENES)
        cols.append(f'<article><h2>No. {cid}</h2><p class="tags">{", ".join(tags(combo))}</p>'
                    f'<div class="sw">{sw}</div>{rooms}'
                    f'<button data-id="{cid}">Choose No. {cid}</button></article>')
    page = PICK_TMPL.replace("{{cols}}", "".join(cols)).replace("{{brief}}", html.escape(a.brief or "")) \
        .replace("{{n}}", str(len(ids)))
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"Wrote {a.out} with combinations {', '.join(map(str, ids))}. Open it in a browser.")


PICK_TMPL = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Pick a Palette</title><style>
:root{--bg:#f4efe6;--fg:#1d1b18;--mut:#6b655c}
@media (prefers-color-scheme:dark){:root{--bg:#171512;--fg:#efe9df;--mut:#a29a8e}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.4 Georgia,serif;padding:24px 16px}
h1{font-weight:400;margin:0}p.lead{color:var(--mut);margin:4px 0 24px}
main{display:grid;grid-template-columns:repeat({{n}},minmax(0,1fr));gap:24px}
@media (max-width:900px){main{grid-template-columns:1fr}}
h2{font-weight:400;margin:0}.tags{color:var(--mut);margin:2px 0 10px}
.sw{display:flex;height:56px;border-radius:6px;overflow:hidden;margin-bottom:12px}
.sw span{flex:1;position:relative}.sw em{position:absolute;left:6px;bottom:4px;font:11px Menlo,monospace;background:rgba(255,255,255,.8);color:#111;padding:1px 4px;border-radius:3px;font-style:normal}
.room svg{width:100%;height:auto;display:block;border-radius:6px;margin-bottom:10px}
button{font:inherit;width:100%;padding:12px;border-radius:8px;border:1px solid var(--fg);background:none;color:var(--fg);cursor:pointer}
button.on{background:var(--fg);color:var(--bg)}
</style></head><body><h1>Pick a palette</h1><p class="lead">{{brief}}</p><main>{{cols}}</main>
<script>document.querySelectorAll('button').forEach(b=>b.onclick=()=>{
document.querySelectorAll('button').forEach(x=>{x.classList.remove('on');x.textContent='Choose No. '+x.dataset.id});
b.classList.add('on');const t='lock '+b.dataset.id;try{navigator.clipboard.writeText(t)}catch(e){}
b.textContent='Chosen. Tell Claude: "'+t+'"'});</script></body></html>"""


def cmd_gallery(a):
    combos = load_combos()
    cards = []
    for cid in sorted(combos):
        combo = combos[cid]
        sw = "".join(f'<span style="background:{c["hex"]}" title="{html.escape(c["name"])} {c["hex"]}"></span>'
                     for c in combo)
        names = html.escape(" · ".join(c["name"] for c in combo))
        cards.append(f'<figure data-size="{len(combo)}"><div class="sw">{sw}</div>'
                     f'<figcaption><b>No. {cid}</b> {names}<code>lock {cid}</code></figcaption></figure>')
    page = GALLERY_TMPL.replace("{{cards}}", "\n".join(cards))
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"Wrote {a.out} ({len(combos)} combinations). Open it in a browser.")


GALLERY_TMPL = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wada Plates</title><style>
:root{--bg:#f4efe6;--fg:#1d1b18;--mut:#6b655c}
@media (prefers-color-scheme:dark){:root{--bg:#171512;--fg:#efe9df;--mut:#a29a8e}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.4 Georgia,serif;padding:24px 16px}
h1{font-weight:400;margin:0 0 4px}p{color:var(--mut);margin:0 0 20px}
nav{margin-bottom:20px;display:flex;gap:8px;flex-wrap:wrap}
button{font:inherit;padding:6px 12px;border:1px solid var(--mut);background:none;color:var(--fg);border-radius:20px;cursor:pointer}
button[aria-pressed=true]{background:var(--fg);color:var(--bg)}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:20px}
figure{margin:0}.sw{display:flex;height:120px;border-radius:6px;overflow:hidden}
.sw span{flex:1}figcaption{font-size:13px;color:var(--mut);margin-top:6px}
figcaption b{color:var(--fg);display:block}code{display:block;font:12px Menlo,monospace;margin-top:4px;cursor:pointer}
</style></head><body><h1>A Dictionary of Color Combinations</h1>
<p>Sanzo Wada's 348 combinations. Click a <code style="display:inline">lock N</code> line to copy it, then tell Claude "lock N".</p>
<nav><button aria-pressed="true" data-f="all">All</button><button data-f="2">Pairs</button>
<button data-f="3">Trios</button><button data-f="4">Quartets</button></nav>
<main>{{cards}}</main><script>
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
document.querySelectorAll('nav button').forEach(x=>x.setAttribute('aria-pressed',x===b));
document.querySelectorAll('figure').forEach(f=>f.hidden=b.dataset.f!=='all'&&f.dataset.size!==b.dataset.f)});
document.querySelectorAll('figcaption code').forEach(c=>c.onclick=()=>{try{navigator.clipboard.writeText(c.textContent)}catch(e){}
c.textContent='copied';setTimeout(()=>c.textContent=c.closest('figure').querySelector('b').textContent.replace('No. ','lock '),900)});
</script></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("find", help="suggest combinations for a brief")
    f.add_argument("brief", nargs="?", default="")
    f.add_argument("--n", type=int, default=3)
    f.add_argument("--size", type=int, choices=[2, 3, 4])
    f.add_argument("--include", help="a hex like #2f6f73, or a Wada color name")
    f.add_argument("--seed", type=int)
    f.add_argument("--json", action="store_true")
    f.set_defaults(fn=cmd_find)

    m = sub.add_parser("match", help="nearest plates for brand color(s)")
    m.add_argument("hex", nargs="+")
    m.add_argument("--n", type=int, default=3)
    m.add_argument("--size", type=int, choices=[2, 3, 4])
    m.add_argument("--json", action="store_true")
    m.set_defaults(fn=cmd_match)

    s = sub.add_parser("show", help="print one combination")
    s.add_argument("id", type=int)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_show)

    l = sub.add_parser("lock", help="write wada.palette.json")
    l.add_argument("id", type=int)
    l.add_argument("--mode", choices=["light", "dark"], default="light")
    l.add_argument("--out", default=DEFAULT_FILE)
    l.add_argument("--brand", help="keep this exact brand hex as primary/CTA")
    l.set_defaults(fn=cmd_lock)

    e = sub.add_parser("export", help="print the locked palette in a format")
    e.add_argument("format", choices=["css", "tailwind", "json", "pptx", "docx", "video",
                                      "chart", "matplotlib", "swatch-svg"])
    e.add_argument("--palette")
    e.set_defaults(fn=cmd_export)

    t = sub.add_parser("lint", help="list off-plate colors in files")
    t.add_argument("paths", nargs="+")
    t.add_argument("--palette")
    t.add_argument("--tolerance", type=float, default=2.0, help="OKLab dE x100 treated as a match")
    t.add_argument("--max", type=int, default=15, help="colors to list")
    t.add_argument("--min-contrast", type=float, default=4.5,
                   help="minimum text/background ratio for CSS/HTML/SVG pairs (WCAG AA = 4.5)")
    t.add_argument("--allow-neutrals", action="store_true", help="allow pure white/black")
    t.set_defaults(fn=cmd_lint)

    ap_ = sub.add_parser("apply", help="recolor a .pptx/.docx/.xlsx/.css/.svg/.html file to the plate")
    ap_.add_argument("file")
    ap_.add_argument("--out")
    ap_.add_argument("--palette")
    ap_.set_defaults(fn=cmd_apply)

    pv = sub.add_parser("preview", help="paint a combination into SVG rooms")
    pv.add_argument("id", type=int)
    pv.add_argument("--scene", default="all", choices=["all", "coffee-shop", "living-room", "bathroom"])
    pv.add_argument("--out-dir", default=".")
    pv.set_defaults(fn=cmd_preview)

    pk = sub.add_parser("pick", help="HTML page to choose between candidates, shown as rooms")
    pk.add_argument("brief", nargs="?", default="")
    pk.add_argument("--ids", help="comma-separated combination numbers instead of a brief")
    pk.add_argument("--n", type=int, default=3)
    pk.add_argument("--size", type=int, choices=[2, 3, 4])
    pk.add_argument("--out", default="wada-pick.html")
    pk.set_defaults(fn=cmd_pick)

    g = sub.add_parser("gallery", help="write an HTML page of all combinations")
    g.add_argument("--out", default="wada-gallery.html")
    g.set_defaults(fn=cmd_gallery)

    a = ap.parse_args(argv)
    rc = a.fn(a)
    return rc or 0


if __name__ == "__main__":
    sys.exit(main())
