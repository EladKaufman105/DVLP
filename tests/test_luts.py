"""LUT files: format, completeness vs the film list, and GL pipeline accuracy against a numpy trilinear reference."""
import base64, glob, io, os, re

import numpy as np
import pytest
from PIL import Image

from conftest import WEB, open_image

LUT_DIR = os.path.join(WEB, "luts")
HTML = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
FILM_SLUGS = re.findall(r"\['[^']+','([a-z0-9-]+)',\d[\d,]*\]", HTML.split("const FILMS=[")[1].split("].map(")[0])
REMOVED = ["fujifilm-pro-neg-std", "fujifilm-pro-neg-hi", "fujifilm-classic-chrome"]


def load_lut(slug):
    im = Image.open(os.path.join(LUT_DIR, slug + ".png"))
    return np.asarray(im.convert("RGB")).astype(np.float64)


def test_film_list_parsed():
    assert len(FILM_SLUGS) == 26


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(LUT_DIR, "*"))))
def test_lut_file_format(path):
    assert path.endswith(".png"), "unexpected file in luts/: " + path
    im = Image.open(path)
    assert im.format == "PNG"
    assert im.size == (1024, 32), im.size
    assert im.mode in ("RGB", "RGBA"), im.mode
    assert os.path.basename(path)[:-4] in FILM_SLUGS, "LUT without a film entry"


def test_every_film_has_lut_and_removed_are_gone():
    for s in FILM_SLUGS:
        assert os.path.isfile(os.path.join(LUT_DIR, s + ".png")), s
    for s in REMOVED:
        assert s not in FILM_SLUGS and not os.path.exists(os.path.join(LUT_DIR, s + ".png"))


def test_no_reference_to_removed_films_outside_remap():
    for dirpath, _, fs in os.walk(WEB):
        for f in fs:
            if f.endswith((".html", ".js")):
                text = open(os.path.join(dirpath, f), encoding="utf-8").read()
                for s in REMOVED:
                    if s in text:
                        assert f == "looks.js" and "FILM_REMAP" in text, "%s still mentions %s" % (f, s)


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
