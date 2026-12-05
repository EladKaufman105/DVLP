#!/usr/bin/env python3
"""Renders the PWA icons into tools/pwa/icons/ (committed, so CI needs no fonts/rsvg).
Same artwork as make_icon.py, but full-bleed and sized for the maskable safe zone (centre 80% circle).
Usage: python3 tools/make_pwa_icons.py   (needs fontTools, rsvg-convert)"""
import os, subprocess
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools/pwa/icons"); os.makedirs(OUT, exist_ok=True)
font = TTFont(os.path.join(ROOT, "tools/icon/BarlowCondensed-Bold.ttf"))
gs = font.getGlyphSet(); cmap = font.getBestCmap(); hmtx = font["hmtx"]
CAP, GAP, TRACK, DOT_R = 24.5, 6.0, 0.8, 3.0
sc = CAP / font["OS/2"].sCapHeight
GROUND, INK, ACCENT = "#0d0b0a", "#f1e8dc", "#ff5a2e"
rw = lambda t: sum(hmtx[cmap[ord(c)]][0] * sc for c in t) + TRACK * (len(t) - 1)
dot_w = DOT_R * 2 + 2.5
block_w = max(rw("DV"), rw("LP") + dot_w); x0 = (108 - block_w) / 2; y_top = (108 - (CAP * 2 + GAP)) / 2
def letters(text, x, base):
    d = []
    for c in text:
        g = cmap[ord(c)]; pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        gs[g].draw(TransformPen(pen, (sc, 0, 0, -sc, x, base))); d.append(pen.getCommands()); x += hmtx[g][0] * sc + TRACK
    return "".join(d), x
p1, _ = letters("DV", x0, y_top + CAP); p2, xe = letters("LP", x0, y_top + CAP * 2 + GAP)
path = p1 + p2
cx = xe - TRACK + 2.5 + DOT_R; cy = y_top + CAP * 2 + GAP - DOT_R
dot = "M%.2f,%.2fa%.2f,%.2f 0 1,0 %.2f,0a%.2f,%.2f 0 1,0 %.2f,0z" % (cx - DOT_R, cy, DOT_R, DOT_R, 2 * DOT_R, DOT_R, DOT_R, -2 * DOT_R)
def svg(vb, bg, ink, acc):
    r = '<rect x="0" y="0" width="108" height="108" fill="%s"/>' % bg if bg else ""
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s">%s<path fill="%s" d="%s"/><path fill="%s" d="%s"/></svg>' % (vb, r, ink, path, acc, dot)
def png(name, size, s):
    data = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)], input=s.encode(), capture_output=True, check=True).stdout
    open(os.path.join(OUT, name), "wb").write(data)
for n in (192, 512):
    png("icon-%d.png" % n, n, svg("18 18 72 72", GROUND, INK, ACCENT))            # any: mark fills more of the tile
    png("maskable-%d.png" % n, n, svg("0 0 108 108", GROUND, INK, ACCENT))        # mark is 55dp tall in 108: inside the 80% circle
png("monochrome-512.png", 512, svg("0 0 108 108", None, "#000", "#000"))
png("apple-touch-icon.png", 180, svg("10 10 88 88", GROUND, INK, ACCENT))
png("favicon-48.png", 48, svg("18 18 72 72", GROUND, INK, ACCENT))
print("ok", round(block_w, 1))
