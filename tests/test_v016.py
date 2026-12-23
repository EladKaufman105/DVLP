"""0.1.6: the new app icon (glass D with sprocket holes) everywhere: adaptive + themed + legacy Android icons, PWA icons, store icon."""
import json, os, re, xml.etree.ElementTree as ET

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app/src/main/res")
PWA = os.path.join(ROOT, "tools/pwa/icons")
A = "{http://schemas.android.com/apk/res/android}"


def size(p):
    return Image.open(p).size


def test_version():
    v = open(os.path.join(ROOT, "VERSION")).read().strip()
    assert tuple(map(int, v.split("."))) >= (0, 1, 6)


def test_sources_and_old_pipeline_gone():
    for n in ("dvlp-icon.svg", "dvlp-icon-light.svg"):
        assert os.path.exists(os.path.join(ROOT, "tools/icon", n))
    assert os.path.exists(os.path.join(ROOT, "store/graphics/dvlp-icon-light.svg"))
    assert not os.path.exists(os.path.join(ROOT, "tools/make_icon.py"))
    assert not os.path.exists(os.path.join(RES, "drawable/ic_launcher_foreground.xml"))


def test_adaptive_icon_resources():
    for n in ("ic_launcher", "ic_launcher_round"):
        root = ET.parse(os.path.join(RES, "mipmap-anydpi-v26/%s.xml" % n)).getroot()
        assert root.tag == "adaptive-icon"
        refs = {c.tag: c.get(A + "drawable") for c in root}
        assert set(refs) == {"background", "foreground", "monochrome"}
        for ref in refs.values():
            m = re.fullmatch(r"@drawable/(\w+)", ref)
            assert m, ref
            name = m.group(1)
            found = [os.path.join(RES, d, f) for d in os.listdir(RES) if d.startswith("drawable") for f in os.listdir(os.path.join(RES, d)) if f.rsplit(".", 1)[0] == name]
            assert found, "missing drawable " + name


def test_adaptive_layer_pixels():
    for d, px in (("mdpi", 108), ("hdpi", 162), ("xhdpi", 216), ("xxhdpi", 324), ("xxxhdpi", 432)):
        fg = Image.open(os.path.join(RES, "drawable-%s/ic_launcher_foreground.png" % d))
        assert fg.size == (px, px) and fg.mode == "RGBA"
        # the D (strong red, opaque) sits inside the 66dp safe circle, and the layer corners are transparent
        w = fg.load()
        c = px / 2
        for y in range(0, px, 2):
            for x in range(0, px, 2):
                r, g, b, a = w[x, y]
                if a > 200 and r > 170 and r > 2 * g:
                    assert ((x - c) ** 2 + (y - c) ** 2) ** .5 <= px * 33.5 / 108, (d, x, y)
        assert w[0, 0][3] == 0 and w[px - 1, px - 1][3] == 0
    bg = Image.open(os.path.join(RES, "drawable-nodpi/ic_launcher_background.png"))
    assert bg.size == (432, 432)
    assert all(bg.getpixel(p)[:3] != (0, 0, 0) and (len(bg.getpixel(p)) < 4 or bg.getpixel(p)[3] == 255) for p in ((0, 0), (431, 0), (0, 431), (431, 431)))   # full bleed, no rounded corners


def test_monochrome_vector():
    root = ET.parse(os.path.join(RES, "drawable/ic_launcher_monochrome.xml")).getroot()
    assert root.tag == "vector" and root.get(A + "viewportWidth") == "108" and root.get(A + "viewportHeight") == "108"
    paths = list(root.iter("path"))
    assert len(paths) == 1
    p = paths[0]
    assert p.get(A + "fillType") == "evenOdd" and re.fullmatch(r"#[0-9A-Fa-f]{6,8}", p.get(A + "fillColor"))
    d = p.get(A + "pathData")
    assert d.count("M") == 5 and d.count("z") + d.count("Z") == 5     # the D + 4 holes
    assert not list(root.iter("gradient")) and "aapt:attr" not in open(os.path.join(RES, "drawable/ic_launcher_monochrome.xml")).read()


def test_legacy_mipmaps():
    for d, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
        for n in ("ic_launcher", "ic_launcher_round"):
            im = Image.open(os.path.join(RES, "mipmap-%s/%s.png" % (d, n)))
            assert im.size == (px, px) and im.mode == "RGBA"
            assert im.getpixel((0, 0))[3] == 0          # rounded / circular: the corner is transparent


def test_pwa_icons_and_manifest():
    want = {"icon-192.png": 192, "icon-512.png": 512, "maskable-192.png": 192, "maskable-512.png": 512, "monochrome-512.png": 512, "favicon-48.png": 48, "apple-touch-icon.png": 180}
    for n, px in want.items():
        assert size(os.path.join(PWA, n)) == (px, px), n
    dist = os.path.join(ROOT, "dist/pwa")
    if os.path.exists(os.path.join(dist, "manifest.webmanifest")):
        mf = json.load(open(os.path.join(dist, "manifest.webmanifest")))
        for ic in mf["icons"]:
            p = os.path.join(dist, ic["src"])
            assert os.path.exists(p), ic["src"]
            assert "%dx%d" % size(p) == ic["sizes"]
    # apple touch icon has no transparency; icon-512 has transparent rounded corners
    assert Image.open(os.path.join(PWA, "apple-touch-icon.png")).convert("RGBA").getextrema()[3] == (255, 255)
    assert Image.open(os.path.join(PWA, "icon-512.png")).getpixel((0, 0))[3] == 0


def test_maskable_inside_safe_circle():
    for n in ("maskable-512.png", "maskable-192.png"):
        im = Image.open(os.path.join(PWA, n)).convert("RGBA")
        assert im.getextrema()[3] == (255, 255)             # full bleed
        px = im.size[0]
        w, c, cnt = im.load(), im.size[0] / 2, 0
        for y in range(px):
            for x in range(px):
                r, g, b, a = w[x, y]
                if r > 170 and r > 2 * g:                  # the red D (the dark background stays well below)
                    cnt += 1
                    assert ((x - c + .5) ** 2 + (y - c + .5) ** 2) ** .5 <= px * .4, (n, x, y)
        assert cnt > px * px * .05                          # and it is really there


def test_monochrome_png_is_white_silhouette_with_holes():
    im = Image.open(os.path.join(PWA, "monochrome-512.png")).convert("RGBA")
    assert im.getpixel((0, 0))[3] == 0
    opaque = [im.getpixel((x, y)) for x in range(0, 512, 4) for y in range(0, 512, 4) if im.getpixel((x, y))[3] > 250]
    assert opaque and all(p[:3] == (255, 255, 255) for p in opaque)


def test_store_icons():
    for n in ("icon-512.png", "icon-512-light.png"):
        p = os.path.join(ROOT, "store/graphics", n)
        im = Image.open(p)
        assert im.size == (512, 512) and im.mode in ("RGBA", "RGB") and os.path.getsize(p) <= 1024 * 1024
        assert im.convert("RGBA").getextrema()[3] == (255, 255)     # a full square: Play applies its own mask
    for lang in ("he", "en"):
        assert Image.open(os.path.join(ROOT, "store/graphics", lang, "08-private.jpg")).size == (1080, 1920)


def test_changelogs():
    for loc in ("en-US", "he-IL"):   # "what's new" is about this version: its number, within Play's 500 characters
        t = open(os.path.join(ROOT, "store/metadata/android", loc, "changelogs/default.txt"), encoding="utf-8").read()
        assert 80 < len(t) <= 500 and open(os.path.join(ROOT, "VERSION")).read().strip() in t
