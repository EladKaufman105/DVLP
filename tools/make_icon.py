#!/usr/bin/env python3
"""Builds the DVLP launcher icon: vector drawables (outlines of Barlow Condensed Bold, no text) and legacy PNG mipmaps.
Usage: python3 tools/make_icon.py   (needs fontTools, Pillow, rsvg-convert)"""
import os, subprocess, io
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app/src/main/res")
font = TTFont(os.path.join(ROOT, "tools/icon/BarlowCondensed-Bold.ttf"))
gs = font.getGlyphSet(); cmap = font.getBestCmap(); hmtx = font["hmtx"]
cap = font["OS/2"].sCapHeight

CAP = 24.5            # cap height in dp (108dp canvas, 66dp safe zone)
GAP = 6.0
TRACK = 0.8           # extra letter spacing, dp
sc = CAP / cap
GROUND, INK, ACCENT = "#0d0b0a", "#f1e8dc", "#ff5a2e"
DOT_R = 3.0

def row_width(text):
    return sum(hmtx[cmap[ord(c)]][0] * sc for c in text) + TRACK * (len(text) - 1)

rows = ["DV", "LP"]
widths = [row_width(r) for r in rows]
dot_w = DOT_R * 2 + 2.5          # dot sits after P like a full stop
total_h = CAP * 2 + GAP
block_w = max(widths[0], widths[1] + dot_w)
x0 = (108 - block_w) / 2
y_top = (108 - total_h) / 2

def letters(text, x, base_y):
    d = []
    for c in text:
        g = cmap[ord(c)]
        pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        # font units (y up) -> dp (y down)
        gs[g].draw(TransformPen(pen, (sc, 0, 0, -sc, x, base_y)))
        d.append(pen.getCommands())
        x += hmtx[g][0] * sc + TRACK
    return "".join(d), x

path = ""
# row 1: left-aligned with block, row 2: same left edge
p1, _ = letters(rows[0], x0, y_top + CAP)
p2, xe = letters(rows[1], x0, y_top + CAP * 2 + GAP)
path = p1 + p2
dot_cx = xe - TRACK + 2.5 + DOT_R
dot_cy = y_top + CAP * 2 + GAP - DOT_R
print("block", round(block_w, 1), "x", round(x0, 1), "->", round(x0 + block_w, 1), "y", round(y_top, 1), "->", round(y_top + total_h, 1))

def circle(cx, cy, r):
    return "M%.2f,%.2fa%.2f,%.2f 0 1,0 %.2f,0a%.2f,%.2f 0 1,0 %.2f,0z" % (cx - r, cy, r, r, 2 * r, r, r, -2 * r)

def vector(fill_letters, fill_dot, bg=None):
    s = '<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android"\n    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
    if bg: s += '    <path android:fillColor="%s" android:pathData="M0,0h108v108h-108z"/>\n' % bg
    s += '    <path android:fillColor="%s" android:pathData="%s"/>\n' % (fill_letters, path)
    s += '    <path android:fillColor="%s" android:pathData="%s"/>\n</vector>\n' % (fill_dot, circle(dot_cx, dot_cy, DOT_R))
    return s

os.makedirs(RES + "/drawable", exist_ok=True)
open(RES + "/drawable/ic_launcher_foreground.xml", "w").write(vector(INK, ACCENT))
open(RES + "/drawable/ic_launcher_monochrome.xml", "w").write(vector("#000000", "#000000"))
os.makedirs(RES + "/mipmap-anydpi-v26", exist_ok=True)
adaptive = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/dvlp_ground"/>
    <foreground android:drawable="@drawable/ic_launcher_foreground"/>
    <monochrome android:drawable="@drawable/ic_launcher_monochrome"/>
</adaptive-icon>
'''
for n in ("ic_launcher", "ic_launcher_round"):
    open(RES + "/mipmap-anydpi-v26/%s.xml" % n, "w").write(adaptive)

# ---- raster: SVG -> PNG via rsvg-convert
def svg(size, shape):
    body = '<path fill="%s" d="%s"/><path fill="%s" d="%s"/>' % (INK, path, ACCENT, circle(dot_cx, dot_cy, DOT_R))
    clip = {"round": '<circle cx="54" cy="54" r="32" fill="%s"/>' % GROUND,
            "squircle": '<rect x="22" y="22" width="64" height="64" rx="14" fill="%s"/>' % GROUND}[shape]
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="22 22 64 64">%s%s</svg>' % (size, size, clip, body)

def png(size, shape):
    out = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)], input=svg(size, shape).encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(out)).convert("RGBA")

# legacy icons: the 108dp canvas is shown at 108/72 scale of the 48dp icon -> crop to the 72dp centre so the mark fills the icon
def legacy(px, shape):
    big = png(px * 3, shape)           # supersample
    return big.resize((px, px), Image.LANCZOS)

for d, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
    os.makedirs(RES + "/mipmap-" + d, exist_ok=True)
    legacy(px, "squircle").save(RES + "/mipmap-%s/ic_launcher.png" % d)
    legacy(px, "round").save(RES + "/mipmap-%s/ic_launcher_round.png" % d)

# Google Play store icon: 512x512, 32-bit PNG with alpha, full-bleed square (Play applies its own mask)
def store_icon():
    body = '<path fill="%s" d="%s"/><path fill="%s" d="%s"/>' % (INK, path, ACCENT, circle(dot_cx, dot_cy, DOT_R))
    vb = (108 - 80) / 2
    svg_ = '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="%g %g 80 80"><rect x="0" y="0" width="108" height="108" fill="%s"/>%s</svg>' % (vb, vb, GROUND, body)
    out = subprocess.run(["rsvg-convert", "-w", "512", "-h", "512"], input=svg_.encode(), capture_output=True, check=True).stdout
    os.makedirs(ROOT + "/store/graphics", exist_ok=True)
    Image.open(io.BytesIO(out)).convert("RGBA").save(ROOT + "/store/graphics/icon-512.png")
store_icon()

# previews
prev = ROOT + "/../dvlp-icon-preview.png"
legacy(512, "squircle").save(os.path.abspath(prev))
legacy(48, "squircle").resize((48, 48)).save(os.path.abspath(ROOT + "/../dvlp-icon-48.png"))
print("ok")
