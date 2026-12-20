"""Shared fixtures: synthetic test image (generated, no third-party photos), static server for dist/pwa, headless Chromium."""
import functools, http.server, io, os, threading

import numpy as np
import pytest
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PWA = os.path.join(ROOT, "dist", "pwa")
WEB = os.path.join(ROOT, "web")

CHROMIUM_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]


def synthetic_image(w=384, h=256):
    """Deterministic RGB test image: grey ramp, RGB ramps, hue/lightness sweep, colour patches and skin tones."""
    img = np.zeros((h, w, 3), np.uint8)
    x = np.linspace(0, 1, w)
    band = h // 8
    # 0: grey ramp
    img[0:band] = (x[None, :, None] * 255 + 0.5).astype(np.uint8)
    # 1-3: R, G, B ramps
    for k in range(3):
        img[band * (1 + k):band * (2 + k), :, k] = (x * 255 + 0.5).astype(np.uint8)
    # 4-5: hue sweep, full and pastel, vertical lightness gradient inside the band
    for k, (sat_lo, sat_hi) in enumerate([(1.0, 1.0), (0.35, 0.35)]):
        y0, y1 = band * (4 + k), band * (5 + k)
        hue = x[None, :] * 6
        for yy in range(y0, y1):
            v = 0.35 + 0.65 * (yy - y0) / max(1, y1 - y0 - 1)
            s = sat_lo
            c = v * s
            hp = hue[0]
            xx = c * (1 - np.abs(hp % 2 - 1))
            z = np.zeros_like(hp)
            idx = np.floor(hp).astype(int) % 6
            r = np.choose(idx, [c * np.ones_like(hp), xx, z, z, xx, c * np.ones_like(hp)])
            g = np.choose(idx, [xx, c * np.ones_like(hp), c * np.ones_like(hp), xx, z, z])
            b = np.choose(idx, [z, z, xx, c * np.ones_like(hp), c * np.ones_like(hp), xx])
            m = v - c
            img[yy, :, 0] = ((r + m) * 255 + 0.5).astype(np.uint8)
            img[yy, :, 1] = ((g + m) * 255 + 0.5).astype(np.uint8)
            img[yy, :, 2] = ((b + m) * 255 + 0.5).astype(np.uint8)
    # 6: colour patches (primaries, secondaries, greys, shadows/highlights)
    patches = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255), (255, 0, 255),
               (0, 0, 0), (32, 32, 32), (96, 96, 96), (128, 128, 128), (192, 192, 192), (255, 255, 255)]
    # 7: skin tones, light to dark
    skins = [(255, 224, 196), (241, 194, 160), (224, 172, 135), (198, 134, 99), (160, 104, 72), (141, 85, 54),
             (108, 64, 40), (80, 48, 30), (56, 34, 22), (233, 190, 170), (205, 150, 120), (176, 120, 90)]
    for row, pl in ((6, patches), (7, skins)):
        y0, y1 = band * row, h if row == 7 else band * (row + 1)
        pw = w // len(pl)
        for i, col in enumerate(pl):
            img[y0:y1, i * pw:(i + 1) * pw if i < len(pl) - 1 else w] = col
    return Image.fromarray(img, "RGB")


@pytest.fixture(scope="session")
def synth_png():
    buf = io.BytesIO()
    synthetic_image().save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture(scope="session")
def synth_array():
    return np.asarray(synthetic_image())


@pytest.fixture(scope="session")
def server():
    if not os.path.isfile(os.path.join(PWA, "index.html")):
        pytest.fail("dist/pwa is missing: run tools/build.sh first")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def guess_type(self, path):
            if path.endswith(".webmanifest"):
                return "application/manifest+json"
            return super().guess_type(path)

    handler = functools.partial(Quiet, directory=PWA)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield "http://127.0.0.1:%d/" % httpd.server_address[1]
    httpd.shutdown()


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=CHROMIUM_ARGS)
        # Fresh storage means a first launch, which shows the tour over the home screen. Every context gets window.DVLP_NO_TOUR=true by default
        # (the app honours it); the tour tests ask for the real first launch with new_context(..., tour=True).
        raw_new_context = b.new_context

        # The UI is Hebrew or English by the device language; the existing tests assume Hebrew, so every context defaults to lang="he"
        # (window.DVLP_LANG_DEFAULT, honoured while the language setting is "auto"). new_context(lang="en") gives English; lang=None leaves the
        # real detection (navigator.language, Playwright's locale=) in charge.
        def new_context(*a, tour=False, lang="he", **k):
            ctx = raw_new_context(*a, **k)
            if not tour:
                ctx.add_init_script("window.DVLP_NO_TOUR=true")
            if lang:
                ctx.add_init_script("window.DVLP_LANG_DEFAULT=%r" % lang)
            return ctx

        b.new_context = new_context
        yield b
        b.close()


@pytest.fixture()
def page(browser, server):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append("pageerror: %s" % e))
    pg.on("console", lambda m: pg.errors.append("console.error: %s" % m.text) if m.type == "error" else None)
    yield pg
    ctx.close()


def open_image(pg, server, png_bytes, name="synthetic.png"):
    """Load the app and open the synthetic image through the public DVLP_openFiles hook."""
    import base64
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.evaluate("""async ([b64,name])=>{
        const bin=atob(b64), u=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
        window.DVLP_openFiles([new File([u],name,{type:'image/png'})]);
    }""", [base64.b64encode(png_bytes).decode(), name])
    pg.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=60000)
