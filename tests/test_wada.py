"""Run with: python3 -m unittest discover tests"""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "turnwise-art-director" / "scripts"))
import wada  # noqa: E402


def run(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = wada.main(list(args))
    return rc, buf.getvalue()


class DataTest(unittest.TestCase):
    def test_dataset_shape(self):
        combos = wada.load_combos()
        self.assertEqual(len(wada.load_colors()), 159)
        self.assertEqual(sorted(combos), list(range(1, 349)))
        self.assertTrue(all(2 <= len(c) <= 4 for c in combos.values()))


class RolesTest(unittest.TestCase):
    def test_every_combination_is_legible_in_both_modes(self):
        for cid in range(1, 349):
            for mode in ("light", "dark"):
                p = wada.build_palette(cid, mode)
                r = p["roles"]
                with self.subTest(cid=cid, mode=mode):
                    self.assertGreaterEqual(wada.contrast(r["text"], r["background"]), 7.0)
                    self.assertGreaterEqual(wada.contrast(r["muted_text"], r["background"]), 4.5)
                    # Wada colors are used exactly as printed: primary and accent are plate colors.
                    plate = {c["hex"] for c in p["plate"]}
                    self.assertIn(r["primary"], plate)
                    self.assertIn(r["accent"], plate)
                    self.assertGreaterEqual(wada.contrast(r["on_accent"], r["accent"]), 4.5)
                    # Nothing is forbidden: every plate color has readable ink, and every
                    # other plate color is offered as a headline color on it.
                    for fill, rule in p["text_on"].items():
                        self.assertGreaterEqual(wada.contrast(rule["ink"], fill), 4.5, fill)
                        for h in rule["headline"]:
                            self.assertGreaterEqual(h["ratio"], 3.0, (fill, h))
                    for c in p["plate"]:
                        self.assertIn(c["hex"], p["text_on"])
                        self.assertEqual(len(p["text_on"][c["hex"]]["headline"]), len(plate) - 1)
                    self.assertGreaterEqual(wada.contrast(r["on_primary"], r["primary"]), 4.5)
                    for fg in ("text", "muted_text", "accent_text"):
                        for bg in ("background", "surface"):
                            self.assertGreaterEqual(wada.contrast(r[fg], r[bg]), 4.5, (fg, bg))
                    self.assertTrue(p["chart"])


class CliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name)
        self.pal = str(self.path / "wada.palette.json")
        run("lock", "343", "--out", self.pal)

    def tearDown(self):
        self.dir.cleanup()

    def test_find_returns_three(self):
        rc, out = run("find", "warm earthy", "--json")
        self.assertEqual(len(json.loads(out)), 3)

    def test_find_include_brand_color(self):
        rc, out = run("find", "", "--include", "#ae5224", "--json")
        hexes = {c["hex"] for c in json.loads(out)[0]["colors"]}
        self.assertIn("#ae5224", hexes)

    def test_industry_words_expand(self):
        rc, out = run("find", "coffee", "--json")
        self.assertTrue(all("warm" in r["tags"] for r in json.loads(out)))

    def test_match_brand_hex(self):
        rc, out = run("match", "#00978d", "--json")
        best = json.loads(out)[0]
        self.assertLess(best["average_delta_e"], 1.0)

    def test_lock_with_brand_keeps_exact_hex(self):
        out = str(self.path / "b.json")
        run("lock", "155", "--brand", "#2a9d8f", "--out", out)
        p = json.loads(Path(out).read_text())
        self.assertEqual(p["roles"]["primary"], "#2a9d8f")
        self.assertEqual(p["brand"], "#2a9d8f")

    def test_every_palette_is_suggestible(self):
        """Readability must never filter palettes out of suggestions."""
        seen = set()
        for words in ("", "warm", "cool", "bold", "muted", "dark", "light", "pastel"):
            rc, out = run("find", words, "--n", "348", "--json")
            seen |= {r["combination"] for r in json.loads(out)}
        self.assertEqual(seen, set(range(1, 349)))

    def test_palette_has_role_pairs_and_component_recipes(self):
        p = json.loads(Path(self.pal).read_text())
        pairs = {(x["text"], x["on"]): x for x in p["pairs"]}
        self.assertEqual(pairs[("text", "background")]["ok_for"], "all text")
        self.assertIn("card / panel / modal / popover / dropdown / sidebar", p["components"])

    def test_lint_flags_low_contrast_pair_even_with_palette_colors(self):
        p = json.loads(Path(self.pal).read_text())
        r = p["roles"]
        css = self.path / "low.css"
        # Both colors are on the palette, but muted text on the primary fill is unreadable.
        css.write_text(f":root{{--x:{r['primary']}}}\n.badge {{ color: {r['accent']}; background: var(--x); }}\n"
                       f".ok {{ color: var(--wada-text); background-color: var(--wada-background); }}")
        rc, out = run("lint", str(css), "--palette", self.pal)
        if wada.contrast(r["accent"], r["primary"]) < 4.5:
            self.assertEqual(rc, 1)
            self.assertIn(".badge", out)
        self.assertNotIn(".ok", out)

    def test_exports(self):
        for fmt in ("css", "tailwind", "json", "pptx", "docx", "video", "chart",
                    "matplotlib", "swatch-svg"):
            rc, out = run("export", fmt, "--palette", self.pal)
            self.assertTrue(out.strip(), fmt)

    def test_lint_flags_off_plate_and_passes_on_plate(self):
        bad = self.path / "bad.css"
        bad.write_text(".a { color: #ff00aa; background: rgb(0, 0, 255); }")
        good = self.path / "good.css"
        good.write_text(".a { color: #ae5224; }")
        self.assertEqual(run("lint", str(bad), "--palette", self.pal)[0], 1)
        self.assertEqual(run("lint", str(good), "--palette", self.pal)[0], 0)

    def test_apply_text_file_then_lint_clean(self):
        css = self.path / "site.css"
        css.write_text("body{color:#333333;background:#fafafa} a{color:#3366ff}")
        out = self.path / "site.wada.css"
        run("apply", str(css), "--out", str(out), "--palette", self.pal)
        self.assertEqual(run("lint", str(out), "--palette", self.pal)[0], 0)

    def test_apply_office_file(self):
        theme = ('<a:theme xmlns:a="x"><a:themeElements><a:clrScheme name="Office">'
                 '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
                 '</a:clrScheme></a:themeElements></a:theme>')
        doc = '<w:document><w:r><w:rPr><w:color w:val="FF0000"/></w:rPr></w:r></w:document>'
        src = self.path / "r.docx"
        with zipfile.ZipFile(src, "w") as z:
            z.writestr("word/theme/theme1.xml", theme)
            z.writestr("word/document.xml", doc)
        out = self.path / "r.wada.docx"
        run("apply", str(src), "--out", str(out), "--palette", self.pal)
        with zipfile.ZipFile(out) as z:
            self.assertIn('name="Wada 343"', z.read("word/theme/theme1.xml").decode())
            self.assertNotIn("FF0000", z.read("word/document.xml").decode())
        self.assertEqual(run("lint", str(out), "--palette", self.pal)[0], 0)


class ScenesAndMcpTest(unittest.TestCase):
    def test_scenes_use_every_plate_color(self):
        import scenes
        for cid in (1, 176, 271, 343):
            svg = "".join(f(cid) for f in scenes.SCENES.values())
            for c in wada.load_combos()[cid]:
                self.assertIn(c["hex"], svg.lower(), (cid, c["name"]))

    def test_pick_page(self):
        with tempfile.TemporaryDirectory() as d:
            out = str(Path(d) / "p.html")
            run("pick", "--ids", "1,2,3", "--out", out)
            self.assertEqual(Path(out).read_text().count("<svg"), 9)

    def test_mcp_roundtrip(self):
        import subprocess
        server = Path(wada.__file__).parent / "mcp_server.py"
        with tempfile.TemporaryDirectory() as d:
            msgs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                    "name": "lock_palette", "arguments": {"id": 343, "project_dir": d}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
                    "name": "get_palette", "arguments": {"format": "chart", "project_dir": d}}},
            ]
            out = subprocess.run([sys.executable, str(server)], input="\n".join(map(json.dumps, msgs)),
                                 capture_output=True, text=True, timeout=30).stdout.splitlines()
            res = [json.loads(x) for x in out]
            self.assertEqual(len(res), 4)
            self.assertEqual(len(res[1]["result"]["tools"]), 8)
            self.assertIn("#ae5224", res[3]["result"]["content"][0]["text"])


class ZipTest(unittest.TestCase):
    """The zip in the repo root is what Claude app users upload. Keep it in step with the folder."""

    def test_zip_matches_skill_folder(self):
        root = Path(__file__).resolve().parents[1]
        skill = root / "skills" / "turnwise-art-director"
        on_disk = {
            "turnwise-art-director/" + p.relative_to(skill).as_posix(): p.read_bytes()
            for p in skill.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        }
        with zipfile.ZipFile(root / "turnwise-art-director.zip") as z:
            in_zip = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
        hint = ("Rebuild it: cd skills && rm -f ../turnwise-art-director.zip && "
                "zip -r -X ../turnwise-art-director.zip turnwise-art-director -x '*__pycache__*'")
        self.assertEqual(sorted(in_zip), sorted(on_disk), hint)
        for name, data in on_disk.items():
            self.assertEqual(in_zip[name], data, f"{name} differs. {hint}")


if __name__ == "__main__":
    unittest.main()
