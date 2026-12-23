#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Bakes ONE sRGB -> sRGB .cube of a reversal (slide) film with the external simulator "spektrafilm" (https://github.com/andreavolpato/spektrafilm, GPLv3).

A slide has no paper print: the developed film itself is looked at, so the print stage is skipped (io.scan_film). The simulator's own LUT tool cannot do that.
This file imports the simulator, so this file alone is under the GPL; it is a stand-alone program that runs on the build machine, called by tools/bake_deep.py as a
separate process. It is not part of the app, and what it writes is covered by the film profiles' licence (CC BY-SA 4.0), like every other Deep process strip.

Usage: <python of the simulator's venv> tools/deep_slide_cube.py FILM STOPS_ABOVE_GREY RESOLUTION OUT.cube
"""
import sys
import numpy as np
from spektrafilm.runtime.api import digest_params, init_params, simulate


def main():
    film, stops, n, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    p = init_params(film)
    p.io.input_color_space, p.io.input_cctf_decoding = "sRGB", False
    p.io.output_color_space, p.io.output_cctf_encoding = "sRGB", True
    p.io.scan_film = True
    p.debug.lut_mode = True
    a = np.linspace(0, 1, n)
    b, g, r = np.meshgrid(a, a, a, indexing="ij")                      # red fastest, as in a .cube
    x = np.stack([r, g, b], -1).reshape(n * n, n, 3)
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    y = np.clip(np.asarray(simulate(lin * 0.18 * 2 ** stops, digest_params(p)), float).reshape(-1, 3), 0, 1)
    with open(out, "w") as f:
        f.write('TITLE "%s"\nLUT_3D_SIZE %d\n' % (film, n))
        f.writelines("%.6f %.6f %.6f\n" % tuple(v) for v in y)


main()
