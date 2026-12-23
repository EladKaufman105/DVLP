#!/usr/bin/env python3
"""Bakes the "Deep process" LUT strips (web/luts/deep/<slug>.png) with an EXTERNAL spectral film simulator.

The simulator is not part of this repo and no code of it is vendored or imported: this script only runs its command line tool and reads
the .cube files it writes. Its code is GPLv3 and its film profiles / LUTs are CC BY-SA 4.0 (see web/luts/deep/LICENSE).

Install the tool (build machine only, Python 3.13):
    uv venv --python 3.13 .venv-deep && uv pip install --python .venv-deep/bin/python numpy Pillow \
        "git+https://github.com/andreavolpato/spektrafilm.git"
    (the simulator pulls in numpy, scipy, colour-science, numba, OpenImageIO ... see its README)
Run:
    python tools/bake_deep.py --bin .venv-deep/bin/spektrafilm-lut [--only kodak-portra-400]

What it does per film: bakes sRGB -> sRGB cubes, picks the input exposure ("stops above grey") so that 18 % grey (sRGB 118) comes out at 118,
then normalises the result per channel in linear light (paper white -> 255, film black -> 6/255) and writes a 32x32x32 strip in DVLP's strip layout
(1024x32, pixel x = B*32+R, y = G, sRGB in and out). These two steps (calibration + normalisation) are the "modified by DVLP" changes listed in CHANGELOG.txt.
Note: the simulator's --stops-above-gray flag is ignored in v0.3.4 (a dest mismatch), so the exposure is passed through a TOML spec instead.
Reversal (slide) films have no paper print, and the simulator's LUT tool always runs one. They are baked by tools/deep_slide_cube.py (a stand-alone GPL program,
run with the Python next to --bin), and their shadows are opened a little (open_shadows): a phone photo already carries contrast of its own under the slide's.
"""
import argparse, glob, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "web", "luts", "deep")
# DVLP slug -> (simulator film, its matching print stock)
FILMS = {
    "kodak-portra-160": ("kodak_portra_160", "kodak_portra_endura"),
    "kodak-portra-400": ("kodak_portra_400", "kodak_portra_endura"),
    "kodak-portra-800": ("kodak_portra_800", "kodak_portra_endura"),
    "kodak-ektar-100": ("kodak_ektar_100", "kodak_portra_endura"),
    "fuji-400h": ("fujifilm_pro_400h", "fujifilm_crystal_archive_typeii"),
    # slides: no print
    "fuji-provia-100f": ("fujifilm_provia_100f", None),
    "kodak-kodachrome-64": ("kodak_kodachrome_64", None),
    "kodak-ektachrome-e100-style": ("kodak_ektachrome_100", None),
}
N = 32
BLACK = 6 / 255.0


def load_cube(path):
    n, rows = None, []
    for l in open(path):
        l = l.strip()
        if not l or l[0] == "#" or l.startswith(("TITLE", "DOMAIN")):
            continue
        if l.startswith("LUT_3D_SIZE"):
            n = int(l.split()[1]); continue
        rows.append([float(v) for v in l.split()])
    return np.array(rows, np.float64).reshape(n, n, n, 3)      # [b][g][r][ch], red fastest


def lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def enc(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def trilinear(rgb, cube):
    n = cube.shape[0]; c = np.clip(rgb, 0, 1) * (n - 1)
    i0 = np.minimum(np.floor(c).astype(int), n - 2); f = c - i0
    out = 0
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (f[..., 2] if db else 1 - f[..., 2]) * (f[..., 1] if dg else 1 - f[..., 1]) * (f[..., 0] if dr else 1 - f[..., 0])
                out = out + w[..., None] * cube[i0[..., 2] + db, i0[..., 1] + dg, i0[..., 0] + dr]
    return out


def normalise(c):
    """per channel, linear light: film black -> BLACK, paper white -> 1"""
    w = trilinear(np.ones(3), c); k = trilinear(np.zeros(3), c); lb = lin(BLACK)
    return enc(np.clip(lb + (lin(c) - lin(k)) * (1 - lb) / (lin(w) - lin(k)), 0, 1))


def open_shadows(c, amount=0.65, grey=118 / 255.0):
    """Tone only: lifts the range between film black (BLACK, kept) and mid grey (kept). The three channels get one common gain, so the colours stay the film's."""
    y = enc(lin(c) @ np.array([0.2126, 0.7152, 0.0722])); t = np.clip((y - BLACK) / (grey - BLACK), 0, 1)
    return np.clip(c * ((y + amount * (y - BLACK).clip(0) * (1 - t) ** 2) / np.maximum(y, 1e-6))[..., None], 0, 1)


def bake(exe, film, prt, stops, res, name, tmp):
    if prt is None:
        out = os.path.join(tmp, name + ".cube")
        subprocess.run([os.path.join(os.path.dirname(os.path.abspath(exe)), "python"), os.path.join(ROOT, "tools", "deep_slide_cube.py"), film, str(stops), str(res), out], check=True, capture_output=True)
        return load_cube(out)
    spec = os.path.join(tmp, name + ".toml")
    open(spec, "w").write('film_profile="%s"\nprint_profiles=["%s"]\ninput_color_space="sRGB"\noutput_color_space="sRGB"\nresolution=%d\nstops_above_midgray=%s\n' % (film, prt, res, stops))
    subprocess.run([exe, "build", "--from", spec, "--name", name, "--out", tmp], check=True, capture_output=True)
    return load_cube(glob.glob(os.path.join(tmp, name, "*.cube"))[0])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bin", default="spektrafilm-lut"); ap.add_argument("--only")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for slug, (film, prt) in FILMS.items():
            if a.only and a.only != slug: continue
            xs = [0.5, 1.0, 1.5, 2.0, 2.5]; ys = []
            for s in xs:
                g = trilinear(np.full(3, 118 / 255.0), normalise(bake(a.bin, film, prt, s, 17, "cal_%s_%s" % (slug, s), tmp)))
                ys.append(g[1] * 255)
            if not (ys[0] < 118 < ys[-1]): sys.exit("%s: calibration out of range %s" % (slug, ys))
            stops = round(float(np.interp(118, ys, xs)), 2)
            cube = normalise(bake(a.bin, film, prt, stops, N, "final_" + slug, tmp))
            if prt is None: cube = open_shadows(cube)
            strip = np.clip(np.rint(cube * 255), 0, 255).astype(np.uint8).transpose(1, 0, 2, 3).reshape(N, N * N, 3)
            Image.fromarray(strip).save(os.path.join(OUT, slug + ".png"), optimize=True)
            print("%-18s stops %.2f  grey118 -> %.1f  -> %s.png" % (slug, stops, trilinear(np.full(3, 118 / 255.0), cube)[1] * 255, slug))


if __name__ == "__main__":
    main()
