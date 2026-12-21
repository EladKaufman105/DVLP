"""Halation: red-layer glow on the OUTER edge of near-clipped highlights (orange-red fringe, clean highlight core), GPU + CPU + export."""
import base64, io

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter

from conftest import open_image

W, H = 960, 540
# shapes of the synthetic scene (reference-like: a bright cream roof slab on dark foliage, plus a small specular)
SLAB = [(60, 330), (200, 250), (900, 330), (900, 380), (60, 420)]
SPEC = (200, 120, 6)          # cx, cy, r
CINE, NEUTRAL = "cinestill-800t-style", "kodak-portra-400"


def halation_scene():
    rng = np.random.default_rng(7)
    base = np.zeros((H, W, 3), np.float32)
    base[:] = (14, 30, 18)
    noise = rng.random((H // 12, W // 12)).astype(np.float32)
    nz = np.asarray(Image.fromarray((noise * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    base *= (0.45 + 1.1 * nz)[..., None]
    base[:, :, 1] += 10 * nz
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 440, W, H], fill=(38, 58, 60))                    # teal panel under the slab
    d.polygon(SLAB, fill=(252, 247, 238))                              # near-white cream slab
    d.ellipse([SPEC[0] - SPEC[2], SPEC[1] - SPEC[2], SPEC[0] + SPEC[2], SPEC[1] + SPEC[2]], fill=(255, 255, 255))   # specular
    return img.filter(ImageFilter.GaussianBlur(0.8))


def scene_png():
    b = io.BytesIO(); halation_scene().save(b, "PNG"); return b.getvalue()


def decode(url):
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB")).astype(np.float32)


def render(pg, film, hal, w=None, h=None):
    js = """([slug,hal,w,h])=>{ const L=window.__filmLab; const i=L.FILMS.findIndex(f=>f.slug===slug);
        return w? L.rawPNGat(i,w,h,{strength:1,hal}) : L.rawPNG(i,{strength:1,hal}); }"""
    return decode(pg.evaluate(js, [film, hal / 100, w, h]))


@pytest.fixture()
def scene(page, server):
    open_image(page, server, scene_png(), "halation.png")
    assert page.evaluate("window.__filmLab.engineKind()") == "webgl"
    assert page.evaluate("[window.__filmLab.S.img.w,window.__filmLab.S.img.h]") == [W, H]
    return page


def px(a, x, y):
    return a[y, x]


# a point just above the slab's top edge (the edge runs from (200,250) to (900,330)): the edge at x=500 is y=250+80*(300/700)=284
OUT = (500, 276)
CORE = (500, 340)
FAR = (700, 60)


@pytest.mark.parametrize("film", [CINE, NEUTRAL])
def test_fringe_outside_core_clean_far_unchanged(scene, film):
    off, on = render(scene, film, 0), render(scene, film, 60)
    o0, o1 = px(off, *OUT), px(on, *OUT)
    assert o1[0] > o1[1] > o1[2], o1
    assert o1[0] - o0[0] > 40, (o0, o1)                       # red clearly up compared with no halation
    assert np.abs(px(on, *CORE) - px(off, *CORE)).max() <= 3  # the highlight stays clean
    assert np.abs(px(on, *FAR) - px(off, *FAR)).max() <= 3    # far away: untouched


def test_zero_is_off_and_strength_grows(scene):
    off = render(scene, NEUTRAL, 0)
    a, b = render(scene, NEUTRAL, 50), render(scene, NEUTRAL, 100)
    assert px(a, *OUT)[0] > px(off, *OUT)[0] + 10 and px(b, *OUT)[0] > px(a, *OUT)[0]
    assert (b <= 255).all() and (b >= 0).all()
    # film default: CineStill brings halation 35 by itself, Portra none
    assert scene.evaluate("(()=>{const L=window.__filmLab;L.S.halT=false;L.selectFilm(L.FILMS.findIndex(f=>f.slug==='%s'));return L.effHal();})()" % CINE) == 35
    assert scene.evaluate("(()=>{const L=window.__filmLab;L.selectFilm(L.FILMS.findIndex(f=>f.slug==='%s'));return L.effHal();})()" % NEUTRAL) == 0


def test_specular_gets_a_halo_not_a_wash(scene):
    off, on = render(scene, NEUTRAL, 0), render(scene, NEUTRAL, 100)
    x, y = SPEC[0], SPEC[1] - SPEC[2] - 4
    p = px(on, x, y)
    assert p[0] > px(off, x, y)[0] + 15 and p[0] > p[2]
    assert np.abs(px(on, SPEC[0], SPEC[1]) - px(off, SPEC[0], SPEC[1])).max() <= 3


def test_gpu_and_cpu_agree(scene):
    gpu = render(scene, CINE, 100)
    scene.evaluate("window.__filmLab.toCPU()")
    assert scene.evaluate("window.__filmLab.engineKind()") == "cpu"
    scene.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=20000)
    cpu = render(scene, CINE, 100)
    d = np.abs(gpu - cpu)
    assert d.mean() < 3.0, d.mean()
    # the fringe itself (the band along the slab edge) must match closely
    for x, y in [OUT, (400, 270), (700, 304), (800, 316), (200, 244)]:
        assert np.abs(gpu[y, x] - cpu[y, x]).max() < 30, (x, y, gpu[y, x], cpu[y, x])
    assert cpu[OUT[1], OUT[0]][0] > cpu[OUT[1], OUT[0]][1] > cpu[OUT[1], OUT[0]][2]


def test_export_matches_preview(scene):
    scene.evaluate("(()=>{const L=window.__filmLab;L.S.grainT=true;L.S.grain=0;L.S.halT=true;L.S.hal=70;L.selectFilm(L.FILMS.findIndex(f=>f.slug==='%s'));})()" % CINE)
    full = scene.evaluate("""async()=>{ const b=await window.__filmLab.renderFull('image/png'); const u=new Uint8Array(await b.arrayBuffer()); let s=''; for(const c of u) s+=String.fromCharCode(c); return 'data:image/png;base64,'+btoa(s); }""")
    full = Image.open(io.BytesIO(base64.b64decode(full.split(",", 1)[1]))).convert("RGB")
    assert full.size == (W, H)
    pw, ph = W // 2, H // 2
    prev = scene.evaluate("""([w,h])=>{ const L=window.__filmLab; return L.rawPNGat(L.S.film,w,h,{strength:1,hal:L.effHal()/100}); }""", [pw, ph])
    prev = decode(prev)
    small = np.asarray(full.resize((pw, ph), Image.BOX), np.float32)
    d = np.abs(small - prev)
    assert d.mean() < 2.0, d.mean()
    x, y = OUT[0] // 2, OUT[1] // 2
    assert np.abs(small[y, x] - prev[y, x]).max() < 25
