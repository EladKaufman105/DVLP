#!/usr/bin/env python3
"""Regenerates EVERY DVLP icon from tools/icon/dvlp-icon.svg (dark, default) and dvlp-icon-light.svg (alternate), rendered with Chromium.

  python3 tools/make_icon_v2.py        (needs playwright + chromium, Pillow)

Writes
  Android   app/src/main/res/drawable-*dpi/ic_launcher_foreground.png   adaptive foreground, 108dp canvas (mdpi 108 px ... xxxhdpi 432 px)
            app/src/main/res/drawable-nodpi/ic_launcher_background.png  full-bleed brown gradient + glow, no corners (the launcher masks it)
            app/src/main/res/drawable/ic_launcher_monochrome.xml        themed icon: the D with 4 holes, one colour, even-odd
            app/src/main/res/mipmap-anydpi-v26/ic_launcher[_round].xml  adaptive icon
            app/src/main/res/mipmap-*dpi/ic_launcher[_round].png        legacy (minSdk is 26, so only a fallback)
  PWA       tools/pwa/icons/*.png  (same file names as before, so the manifest is unchanged)
  Store     store/graphics/icon-512.png (full-bleed square, Play adds its own mask), icon-512-light.png, dvlp-icon-light.svg
  Web UI    tools/icon/ui-icon.b64  (112 px tile, inlined by hand into web/index.html as DVLP_ICON)

The D is not centred in the original tile (it is optically weighted), so the adaptive / maskable / monochrome variants re-centre it:
the D's outline is fitted into a circle of radius R around a centre that is a compromise between its bounding-box centre and its
minimum-enclosing-circle centre, so it never touches a circle mask."""
import io, math, os, re, sys, base64
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app/src/main/res")
PWA = os.path.join(ROOT, "tools/pwa/icons")
STORE = os.path.join(ROOT, "store/graphics")
SRC = os.path.join(ROOT, "tools/icon")

# ---- geometry of the D (512 space): outline samples, holes
DPATH = "M150 92 H262 A164 164 0 0 1 262 420 H150 a30 30 0 0 1 -30 -30 V122 a30 30 0 0 1 30 -30 Z"
HOLES = [(140, y, 30, 36, 9) for y in (124, 196, 268, 340)]   # x, y, w, h, r (as in the SVG mask)


def outline():
    pts = [(150 + 112 * t, 92) for t in np.linspace(0, 1, 40)]
    pts += [(262 + 164 * math.cos(math.radians(a)), 256 + 164 * math.sin(math.radians(a))) for a in np.linspace(-90, 90, 300)]
    pts += [(262 - 112 * t, 420) for t in np.linspace(0, 1, 40)]
    pts += [(150 + 30 * math.cos(math.radians(a)), 390 + 30 * math.sin(math.radians(a))) for a in np.linspace(90, 180, 40)]
    pts += [(120, 390 - 268 * t) for t in np.linspace(0, 1, 40)]
    pts += [(150 + 30 * math.cos(math.radians(a)), 122 + 30 * math.sin(math.radians(a))) for a in np.linspace(180, 270, 40)]
    return np.array(pts)


OUT = outline()
CX = 255.0                      # compromise between bbox centre (273) and enclosing-circle centre (236.5)
CY = 256.0
ADAPT = 25 / 108                # D radius in the 108dp adaptive canvas (was 33/108: too big next to the other apps)
TILE = 0.335                    # D radius in the 512 tile (store, PWA, legacy): about 55% of the tile tall
RAD = float(np.hypot(OUT[:, 0] - CX, OUT[:, 1] - CY).max())   # radius of the circle (round CX,CY) that holds the whole D


def fit(canvas, r_frac):
    """transform that puts the D's circle (CX,CY,RAD) at the canvas centre with radius r_frac*canvas"""
    s = r_frac * canvas / RAD
    return s, canvas / 2 - CX * s, canvas / 2 - CY * s


# ---- pieces of the source svg
def parts(svg):
    defs = re.search(r"<defs>.*</defs>", svg, re.S).group(0)
    body = svg[svg.index("</defs>") + 7: svg.rindex("</svg>")]
    m = re.match(r"\s*(<rect.*?/>\s*<rect.*?/>)\s*(<g mask=.*</g>)\s*(<rect x=\"1\.5\".*?/>)\s*$", body, re.S)
    bg, dg, rim = m.groups()
    return defs, bg, dg, rim


def wrap(inner, vb=512, defs=""):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s">%s%s</svg>' % (vb, vb, defs, inner)


class R:
    def __init__(self, p):
        self.b = p.chromium.launch()

    def png(self, svg, size, transparent=True):
        pg = self.b.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
        pg.set_content('<html><body style="margin:0;background:transparent">%s</body></html>' % svg.replace("<svg ", '<svg width="%d" height="%d" ' % (size, size), 1))
        pg.wait_for_timeout(120)
        data = pg.screenshot(omit_background=transparent, clip={"x": 0, "y": 0, "width": size, "height": size})
        pg.close()
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        return im


def save(im, path, flatten=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if flatten:
        im = im.convert("RGB")
    im.save(path, "PNG", optimize=True)


def rrect_path(x, y, w, h, r):
    return ("M%g,%gh%ga%g,%g 0 0 1 %g,%gv%ga%g,%g 0 0 1 %g,%gh%ga%g,%g 0 0 1 %g,%gv%ga%g,%g 0 0 1 %g,%gz"
            % (x + r, y, w - 2 * r, r, r, r, r, h - 2 * r, r, r, -r, r, -(w - 2 * r), r, r, -r, -r, -(h - 2 * r), r, r, r, -r))


def mono_xml():
    s, tx, ty = fit(108, ADAPT)
    path = "M150,92H262A164,164 0 0 1 262,420H150a30,30 0 0 1 -30,-30V122a30,30 0 0 1 30,-30Z" + "".join(rrect_path(*h) for h in HOLES)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
            '    <group android:pivotX="0" android:pivotY="0" android:scaleX="%.5f" android:scaleY="%.5f" android:translateX="%.4f" android:translateY="%.4f">\n'
            '        <path android:fillColor="#FF000000" android:fillType="evenOdd" android:pathData="%s"/>\n    </group>\n</vector>\n' % (s, s, tx, ty, path))


def main():
    dark = open(os.path.join(SRC, "dvlp-icon.svg"), encoding="utf-8").read()
    light = open(os.path.join(SRC, "dvlp-icon-light.svg"), encoding="utf-8").read()
    defs, bg, dg, rim = parts(dark)
    ldefs, lbg, ldg, lrim = parts(light)
    bleed = lambda s: s.replace('rx="112"', 'rx="0"')
    place = lambda dg_, canvas, rf: '<g transform="translate(%.3f %.3f) scale(%.5f)">%s</g>' % (fit(canvas, rf)[1], fit(canvas, rf)[2], fit(canvas, rf)[0], dg_)
    with sync_playwright() as p:
        r = R(p)
        tile = wrap(bg + place(dg, 512, TILE) + rim, defs=defs)   # rounded tile + rim, transparent corners
        full = wrap(bleed(bg) + place(dg, 512, TILE), defs=defs)  # full-bleed, no rim
        full_l = wrap(bleed(lbg) + place(ldg, 512, TILE), defs=ldefs)
        # ---- Android adaptive
        os.makedirs(RES, exist_ok=True)
        for d, px in (("mdpi", 108), ("hdpi", 162), ("xhdpi", 216), ("xxhdpi", 324), ("xxxhdpi", 432)):
            fg = wrap(place(dg, 108, ADAPT), vb=108, defs=defs)
            save(r.png(fg, px), os.path.join(RES, "drawable-%s/ic_launcher_foreground.png" % d))
        # the background layer is the tile background only, scaled to the 108dp canvas
        bgsvg = wrap(bleed(bg), vb=512, defs=defs)
        save(r.png(bgsvg, 432, transparent=False), os.path.join(RES, "drawable-nodpi/ic_launcher_background.png"), flatten=True)
        open(os.path.join(RES, "drawable/ic_launcher_monochrome.xml"), "w").write(mono_xml())
        adaptive = ('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                    '    <background android:drawable="@drawable/ic_launcher_background"/>\n'
                    '    <foreground android:drawable="@drawable/ic_launcher_foreground"/>\n'
                    '    <monochrome android:drawable="@drawable/ic_launcher_monochrome"/>\n</adaptive-icon>\n')
        os.makedirs(os.path.join(RES, "mipmap-anydpi-v26"), exist_ok=True)
        for n in ("ic_launcher", "ic_launcher_round"):
            open(os.path.join(RES, "mipmap-anydpi-v26/%s.xml" % n), "w").write(adaptive)
        # ---- legacy
        for d, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
            save(r.png(tile, px), os.path.join(RES, "mipmap-%s/ic_launcher.png" % d))
            big = r.png(full, px * 4, transparent=False).convert("RGBA")
            m = Image.new("L", big.size, 0)
            from PIL import ImageDraw
            ImageDraw.Draw(m).ellipse((0, 0, big.size[0] - 1, big.size[1] - 1), fill=255)
            big.putalpha(m)
            save(big.resize((px, px), Image.LANCZOS), os.path.join(RES, "mipmap-%s/ic_launcher_round.png" % d))
        # ---- PWA
        for n in (192, 512):
            save(r.png(tile, n), os.path.join(PWA, "icon-%d.png" % n))
            mk = wrap(bleed(bg) + place(dg, 512, 0.31), defs=defs)
            save(r.png(mk, n, transparent=False), os.path.join(PWA, "maskable-%d.png" % n), flatten=True)
        mono = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><g transform="translate(%.3f %.3f) scale(%.5f)"><path fill="#fff" fill-rule="evenodd" d="%s%s"/></g></svg>' % (
            fit(512, ADAPT)[1], fit(512, ADAPT)[2], fit(512, ADAPT)[0], DPATH, "".join(rrect_path(*h) for h in HOLES))
        save(r.png(mono, 512), os.path.join(PWA, "monochrome-512.png"))
        save(r.png(tile, 48), os.path.join(PWA, "favicon-48.png"))
        save(r.png(full, 180, transparent=False), os.path.join(PWA, "apple-touch-icon.png"), flatten=True)
        # ---- store
        save(r.png(full, 512, transparent=False), os.path.join(STORE, "icon-512.png"))
        save(r.png(full_l, 512, transparent=False), os.path.join(STORE, "icon-512-light.png"))
        # ---- web UI: small paletted tile
        ui = r.png(tile, 112)
        b = io.BytesIO(); ui.save(b, "PNG", optimize=True)
        open(os.path.join(SRC, "ui-icon.b64"), "w").write(base64.b64encode(b.getvalue()).decode())
        print("ui icon bytes", len(b.getvalue()), "RAD", round(RAD, 1), "adaptive D height dp", round(328 * 33 / RAD, 1))
        r.b.close()


if __name__ == "__main__":
    main()
