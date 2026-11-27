"""Flat SVG scenes (coffee shop, living room, bathroom) painted in one Wada combination.
Used by `wada.py preview` and the palette picker so people can see a palette in a room
instead of as swatches."""
from __future__ import annotations

import wada

W, H = 800, 560


def slots(cid: int):
    """Map a combination onto scene paint slots. Every plate color shows up somewhere."""
    combo = wada.load_combos()[cid]
    hx = [c["hex"] for c in combo]
    roles, _ = wada.build_roles(combo, "light")
    by_chroma = sorted(hx, key=lambda h: -wada.lch(h)[1])
    by_light = sorted(hx, key=lambda h: -wada.lch(h)[0])
    lightest = by_light[0]
    wall = lightest if wada.lch(lightest)[0] >= 0.8 else roles["background"]
    rest = [h for h in by_chroma if h != wall] or by_chroma
    main = rest[0]
    second = rest[1] if len(rest) > 1 else wada.mix_toward(main, min(0.9, wada.lch(main)[0] + 0.2))
    third = rest[2] if len(rest) > 2 else wada.mix_toward(second, max(0.2, wada.lch(second)[0] - 0.2))
    dark = roles["text"]
    return {
        "wall": wall,
        "wall2": shade(wall, -0.05),
        "floor": shade(wall, -0.28),
        "main": main, "main_d": shade(main, -0.08), "main_l": shade(main, 0.08),
        "second": second, "second_d": shade(second, -0.08),
        "third": third, "third_d": shade(third, -0.08),
        "dark": dark, "light": roles["surface"], "white": shade(wall, 0.04),
        "plate": hx,
    }


def shade(h: str, dL: float) -> str:
    L = wada.lch(h)[0]
    return wada.mix_toward(h, max(0.05, min(0.98, L + dL)))


def _svg(body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
            f'height="{H}" role="img" aria-label="{title}">{body}</svg>')


def coffee_shop(cid: int) -> str:
    c = slots(cid)
    cups = "".join(
        f'<rect x="{470 + i * 34}" y="{150}" width="22" height="26" rx="3" fill="{[c["white"], c["second"], c["third"]][i % 3]}"/>'
        for i in range(6))
    lamps = "".join(
        f'<line x1="{x}" y1="0" x2="{x}" y2="70" stroke="{c["dark"]}" stroke-width="2"/>'
        f'<path d="M{x - 26} 100 Q{x} 58 {x + 26} 100 Z" fill="{c["main"]}"/>'
        f'<circle cx="{x}" cy="104" r="7" fill="{c["white"]}"/>' for x in (150, 300, 450))
    menu = "".join(f'<rect x="90" y="{170 + i * 18}" width="{120 - (i % 2) * 40}" height="6" rx="3" fill="{c["white"]}" opacity=".8"/>'
                   for i in range(5))
    stools = "".join(
        f'<rect x="{x - 4}" y="440" width="8" height="90" fill="{c["dark"]}"/>'
        f'<ellipse cx="{x}" cy="440" rx="30" ry="9" fill="{c["second"]}"/>' for x in (190, 300, 410))
    body = f'''
<rect width="{W}" height="{H}" fill="{c["wall"]}"/>
<rect y="0" width="{W}" height="18" fill="{c["wall2"]}"/>
<rect x="70" y="140" width="170" height="130" rx="6" fill="{c["dark"]}"/>{menu}
<rect x="455" y="176" width="230" height="8" fill="{c["third_d"]}"/>{cups}
<rect x="455" y="226" width="230" height="8" fill="{c["third_d"]}"/>
<circle cx="490" cy="206" r="16" fill="{c["main_l"]}"/><rect x="520" y="196" width="40" height="30" rx="4" fill="{c["second"]}"/>
<rect x="600" y="190" width="18" height="36" rx="4" fill="{c["third"]}"/><rect x="630" y="200" width="40" height="26" rx="4" fill="{c["white"]}"/>
{lamps}
<rect x="0" y="470" width="{W}" height="{H - 470}" fill="{c["floor"]}"/>
<rect x="110" y="330" width="560" height="160" fill="{c["main"]}"/>
<rect x="110" y="330" width="560" height="14" fill="{c["main_d"]}"/>
<rect x="96" y="316" width="588" height="18" rx="3" fill="{c["dark"]}"/>
{"".join(f'<rect x="{130 + i * 70}" y="360" width="50" height="110" rx="4" fill="{c["main_l"]}" opacity=".35"/>' for i in range(8))}
<rect x="500" y="250" width="110" height="66" rx="8" fill="{c["third"]}"/>
<rect x="512" y="262" width="86" height="22" rx="4" fill="{c["third_d"]}"/>
<rect x="530" y="296" width="12" height="16" fill="{c["dark"]}"/><rect x="566" y="296" width="12" height="16" fill="{c["dark"]}"/>
<rect x="250" y="292" width="20" height="24" rx="3" fill="{c["white"]}"/><rect x="280" y="296" width="18" height="20" rx="3" fill="{c["second"]}"/>
{stools}
<rect x="712" y="380" width="44" height="60" rx="4" fill="{c["second_d"]}"/>
<path d="M734 380 C700 330 700 300 724 280 C730 320 736 340 734 380 Z M734 380 C760 330 770 300 748 270 C742 320 738 340 734 380 Z M734 380 C740 320 730 300 734 250 C746 300 742 330 734 380Z" fill="{c["third"]}"/>
'''
    return _svg(body, f"Coffee shop in Wada combination {cid}")


def living_room(cid: int) -> str:
    c = slots(cid)
    stripes = "".join(f'<rect x="{560 + i * (120 / len(c["plate"]))}" y="120" width="{120 / len(c["plate"]) + 0.5}" height="150" fill="{h}"/>'
                      for i, h in enumerate(c["plate"]))
    body = f'''
<rect width="{W}" height="{H}" fill="{c["wall"]}"/>
<rect x="0" y="430" width="{W}" height="{H - 430}" fill="{c["floor"]}"/>
<rect x="0" y="420" width="{W}" height="12" fill="{c["wall2"]}"/>
<rect x="70" y="90" width="200" height="230" fill="{c["light"]}"/>
<rect x="70" y="90" width="200" height="230" fill="none" stroke="{c["dark"]}" stroke-width="8"/>
<line x1="170" y1="90" x2="170" y2="320" stroke="{c["dark"]}" stroke-width="6"/>
<line x1="70" y1="200" x2="270" y2="200" stroke="{c["dark"]}" stroke-width="6"/>
<rect x="552" y="112" width="136" height="166" fill="{c["dark"]}"/>{stripes}
<ellipse cx="400" cy="500" rx="300" ry="38" fill="{c["second"]}"/>
<ellipse cx="400" cy="500" rx="240" ry="26" fill="{c["second_d"]}" opacity=".5"/>
<rect x="250" y="300" width="330" height="70" rx="22" fill="{c["main_d"]}"/>
<rect x="230" y="350" width="370" height="80" rx="20" fill="{c["main"]}"/>
<rect x="215" y="330" width="44" height="110" rx="18" fill="{c["main_d"]}"/>
<rect x="572" y="330" width="44" height="110" rx="18" fill="{c["main_d"]}"/>
<rect x="290" y="326" width="70" height="56" rx="14" fill="{c["third"]}" transform="rotate(-8 325 354)"/>
<rect x="240" y="430" width="10" height="26" fill="{c["dark"]}"/><rect x="580" y="430" width="10" height="26" fill="{c["dark"]}"/>
<line x1="110" y1="470" x2="110" y2="240" stroke="{c["dark"]}" stroke-width="5"/>
<path d="M76 240 L144 240 L128 190 L92 190 Z" fill="{c["third"]}"/>
<ellipse cx="110" cy="472" rx="30" ry="7" fill="{c["dark"]}"/>
<rect x="640" y="380" width="90" height="10" rx="3" fill="{c["dark"]}"/>
<rect x="650" y="390" width="8" height="66" fill="{c["dark"]}"/><rect x="712" y="390" width="8" height="66" fill="{c["dark"]}"/>
<rect x="660" y="340" width="30" height="40" rx="6" fill="{c["second"]}"/>
<path d="M675 340 C650 300 655 280 672 262 C676 300 678 320 675 340 Z M675 340 C700 300 702 282 686 258 C682 300 680 320 675 340Z" fill="{c["third_d"]}"/>
'''
    return _svg(body, f"Living room in Wada combination {cid}")


def bathroom(cid: int) -> str:
    c = slots(cid)
    tiles = "".join(
        f'<rect x="{x}" y="{y}" width="38" height="38" fill="{c["light"] if (x // 40 + y // 40) % 2 else c["white"]}"/>'
        for x in range(0, W, 40) for y in range(220, 440, 40))
    body = f'''
<rect width="{W}" height="{H}" fill="{c["wall"]}"/>
<rect x="0" y="218" width="{W}" height="222" fill="{c["wall2"]}"/>{tiles}
<rect x="0" y="440" width="{W}" height="{H - 440}" fill="{c["floor"]}"/>
<rect x="60" y="330" width="380" height="120" rx="40" fill="{c["main"]}"/>
<rect x="50" y="318" width="400" height="26" rx="13" fill="{c["main_d"]}"/>
<rect x="90" y="446" width="16" height="30" rx="6" fill="{c["dark"]}"/><rect x="394" y="446" width="16" height="30" rx="6" fill="{c["dark"]}"/>
<path d="M120 318 L120 230 Q120 210 140 210 L170 210" fill="none" stroke="{c["dark"]}" stroke-width="7"/>
<circle cx="176" cy="214" r="10" fill="{c["dark"]}"/>
<rect x="560" y="70" width="150" height="190" rx="75" fill="{c["light"]}" stroke="{c["third"]}" stroke-width="10"/>
<rect x="540" y="300" width="190" height="140" rx="6" fill="{c["second"]}"/>
<line x1="635" y1="310" x2="635" y2="430" stroke="{c["second_d"]}" stroke-width="3"/>
<circle cx="620" cy="370" r="5" fill="{c["dark"]}"/><circle cx="650" cy="370" r="5" fill="{c["dark"]}"/>
<rect x="580" y="282" width="110" height="22" rx="11" fill="{c["white"]}"/>
<rect x="631" y="262" width="8" height="24" fill="{c["dark"]}"/>
<rect x="470" y="160" width="60" height="6" rx="3" fill="{c["dark"]}"/>
<rect x="478" y="166" width="44" height="90" rx="4" fill="{c["third"]}"/>
<rect x="478" y="236" width="44" height="8" fill="{c["third_d"]}"/>
<ellipse cx="300" cy="510" rx="110" ry="20" fill="{c["second"]}"/>
<rect x="745" y="370" width="36" height="70" rx="6" fill="{c["main_d"]}"/>
<path d="M763 370 C740 330 745 300 760 285 C764 320 766 340 763 370 Z M763 370 C786 330 788 305 772 280 C768 320 766 340 763 370Z" fill="{c["third_d"]}"/>
<rect x="250" y="80" width="140" height="100" rx="8" fill="{c["white"]}" stroke="{c["dark"]}" stroke-width="6"/>
<line x1="320" y1="80" x2="320" y2="180" stroke="{c["dark"]}" stroke-width="4"/>
'''
    return _svg(body, f"Bathroom in Wada combination {cid}")


SCENES = {"coffee-shop": coffee_shop, "living-room": living_room, "bathroom": bathroom}
