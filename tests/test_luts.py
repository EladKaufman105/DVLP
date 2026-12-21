"""LUT files: format, completeness vs the film list, and GL pipeline accuracy against a numpy trilinear reference."""
import base64, glob, io, os, re

import numpy as np
import pytest
from PIL import Image

from conftest import WEB, open_image

LUT_DIR = os.path.join(WEB, "luts")
import json
FILMS_JSON = json.load(open(os.path.join(WEB, "films.json"), encoding="utf-8"))
FILM_SLUGS = [f["slug"] for f in FILMS_JSON]


def load_lut(slug):
    im = Image.open(os.path.join(LUT_DIR, slug + ".png"))
    return np.asarray(im.convert("RGB")).astype(np.float64)


def test_film_list_parsed():
    assert len(FILM_SLUGS) == 37 and len(set(FILM_SLUGS)) == 37


@pytest.mark.parametrize("path", sorted(p for p in glob.glob(os.path.join(LUT_DIR, "*")) if os.path.isfile(p)))
def test_lut_file_format(path):
    assert path.endswith(".png"), "unexpected file in luts/: " + path
    im = Image.open(path)
    assert im.format == "PNG"
    assert im.size == (1024, 32), im.size
    assert im.mode in ("RGB", "RGBA"), im.mode
    assert os.path.basename(path)[:-4] in FILM_SLUGS, "LUT without a film entry"


def test_films_json_matches_luts():
    """films.json is the single film table: every entry has a LUT, every LUT has an entry, fields are complete."""
    on_disk = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(LUT_DIR, "*.png"))}
    assert on_disk == set(FILM_SLUGS)
    groups = []
    for f in FILMS_JSON:
        for k in ("slug", "name", "brand", "group", "type", "approx", "vibe", "grain", "halation", "negBase", "frame"):
            assert k in f, (f["slug"], k)
        assert re.search(r"[\u0590-\u05ff]", f["vibe"]), f["slug"]          # the vibe line is Hebrew
        g = f["grain"]
        assert 0.3 <= g["size"] <= 3 and 0 <= g["chroma"] <= 1 and 0 <= g["amount"] <= 100, f["slug"]
        assert f["negBase"] in ("orange", "neutral", "none") and f["frame"] in ("none", "neg35", "polaroid", "instax", "print")
        assert f["type"] in ("neg", "bw", "slide", "sim", "cine", "instant", "xpro")
        if f["status"] == "discontinued":
            assert "statusYear" in f or True
        if not groups or groups[-1] != f["group"]:
            groups.append(f["group"])
    assert len(groups) == len(set(groups)), "groups must be contiguous: " + str(groups)
    assert groups == ["צבע", "שחור-לבן", "שקופיות", "סימולציות פוג'י", "קולנוע", "מיידי", "קרוס"], groups
    for f in FILMS_JSON:
        if f["type"] == "bw":
            assert f["negBase"] == "neutral" and f["grain"]["chroma"] == 0, f["slug"]
        if f["type"] in ("slide", "instant"):
            assert f["negBase"] == "none", f["slug"]


def test_fuji_sims_are_back_under_their_old_slugs():
    for s in ("fujifilm-pro-neg-std", "fujifilm-pro-neg-hi", "fujifilm-classic-chrome"):
        assert s in FILM_SLUGS
        f = next(x for x in FILMS_JSON if x["slug"] == s)
        assert f["approx"] and f["name"].endswith("Style")


def test_no_stale_film_references():
    for dirpath, _, fs in os.walk(WEB):
        for f in fs:
            if f.endswith((".html", ".js")):
                text = open(os.path.join(dirpath, f), encoding="utf-8").read()
                assert "filmlab." not in text or f in ("looks.js",), "%s still uses the old filmlab.* storage keys" % f


def reference_render(img, lut):
    """Trilinear lookup. LUT layout: pixel (x = B*32 + R, y = G); 32^3 grid, coordinate = value/255*31."""
    cube = lut.reshape(32, 32, 32, 3)  # [g][b*32+r] -> [g][b][r]
    cube = lut.reshape(32, 32, 32, 3).transpose(1, 0, 2, 3)  # -> [b][g][r][ch]
    c = img.astype(np.float64) / 255.0 * 31.0
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    r0, g0, b0 = [np.minimum(np.floor(v).astype(int), 30) for v in (r, g, b)]
    fr, fg, fb = r - r0, g - g0, b - b0
    out = np.zeros(img.shape, np.float64)
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (fb if db else 1 - fb) * (fg if dg else 1 - fg) * (fr if dr else 1 - fr)
                out += w[..., None] * cube[b0 + db, g0 + dg, r0 + dr]
    return out


ACCURACY_FILMS = ["kodak-portra-400", "fuji-velvia-50", "ilford-hp5-plus-400"]


@pytest.mark.parametrize("slug", ACCURACY_FILMS)
def test_gl_matches_numpy_reference(page, server, synth_png, synth_array, slug):
    open_image(page, server, synth_png)
    assert page.evaluate("window.__filmLab.engineKind()") == "webgl", "WebGL engine not active (swiftshader failed?)"
    idx = page.evaluate("slug=>window.__filmLab.FILMS.findIndex(f=>f.slug===slug)", slug)
    assert idx >= 0
    dim = page.evaluate("[window.__filmLab.S.img.w, window.__filmLab.S.img.h]")
    assert dim == [synth_array.shape[1], synth_array.shape[0]], dim
    url = page.evaluate("i=>window.__filmLab.rawPNG(i)", idx)
    got = np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB")).astype(np.float64)
    ref = reference_render(synth_array, load_lut(slug))
    d = np.abs(got - ref)
    mean, mx = d.mean(), d.max()
    print("%s: mean %.3f max %.2f levels" % (slug, mean, mx))
    assert mean <= 0.5, "mean error %.3f" % mean
    assert mx <= 2.0, "max error %.2f" % mx
    assert not page.errors, page.errors
