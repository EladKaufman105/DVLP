# DVLP third-party notices

DVLP (c) Elad Kaufman. DVLP's own code is not licensed for reuse: all rights reserved. The 10 original DVLP film looks are, from v1.4.1, (c) Elad Kaufman, all rights reserved (releases up to v1.4.0 remain available under CC BY-SA 4.0). The RawTherapee-based looks stay under CC BY-SA 4.0. Version numbering restarted at 0.1.0 after v1.4.4; all 0.x releases are covered too.

The same information is shown in the app under "רישיונות וקרדיטים" (home screen footer and the roll settings). Full licence texts, as published, are in [`web/licenses/`](web/licenses/) and are shipped in the APK/AAB, the PWA and the claude.ai artifact.
Privacy policy: https://eladkaufman105.github.io/DVLP/privacy.html

## Film looks

| Component | Version | Author / copyright | Licence | Texts |
|---|---|---|---|---|
| RawTherapee Film Simulation Collection | 2015-09-20 | Pat David, Pavlov Dmitry, Michael Ezra | CC BY-SA 4.0 | `CC-BY-SA-4.0.txt`, `RawTherapee-Film-Simulation-README.txt`, `DVLP-LUTs-SOURCES.txt` |
| DVLP original looks (10) | 1.4.1 | (c) Elad Kaufman | All rights reserved (v1.4.0 and earlier: CC BY-SA 4.0) | `DVLP-LUTs-SOURCES.txt` |

Source: https://rawpedia.rawtherapee.com/Film_Emulation (obtained from the mirror https://github.com/cedeber/hald-clut). Licence: https://creativecommons.org/licenses/by-sa/4.0/ , legal code https://creativecommons.org/licenses/by-sa/4.0/legalcode .
**Changes:** the original Hald CLUTs were converted to 32x32x32 lookup tables; some were adjusted by DVLP (marked "מכויל" in the app: Kodak Ektar 100, Polaroid PX-70, Fuji Superia 200 XPRO, Kodak Elite 100 XPRO). 27 of the 37 looks are based on the collection; the other 10 are original DVLP approximations (Gold 200 Style, Kodak UltraMax 400 Style, Kodak ColorPlus 200 Style, Kodak Ektachrome E100 Style, Pro Neg Std Style, Pro Neg Hi Style, Classic Chrome Style, CineStill 800T Style, Kodak Vision3 500T Style, Fujifilm Instax Mini Style). Adaptations of the collection are shared under the same licence, CC BY-SA 4.0. The 10 original looks are not part of the collection: from v1.4.1 they are (c) Elad Kaufman, all rights reserved; copies published in earlier releases stay under CC BY-SA 4.0. The DVLP Lightroom pack is no longer distributed.
Earlier looks converted from Stuart Sowerby's X-Trans III HaldCLUTs had no stated licence and were removed; the GitHub releases v1.0.1 and v1.0.2, which still contained them, were deleted by the owner on 2026-12-08.

## Deep process (web/luts/deep)

| Component | Version | Author | Licence | Texts |
|---|---|---|---|---|
| Spectral film profiles and LUTs (8 film strips) | 0.3.4 | Andrea Volpato, https://github.com/andreavolpato/spektrafilm | CC BY-SA 4.0 | `web/luts/deep/LICENSE`, `CHANGELOG.txt`, `SPEKTRAFILM_LICENSE.txt` (also in `web/licenses/Deep-process-*.txt`) |

The eight strips were baked with the author's simulator, run as an external program by `tools/bake_deep.py`: Portra 160/400/800, Ektar 100 and Pro 400H with his command-line tool, and the slide films Provia 100F, Kodachrome 64 and Ektachrome 100 (no print stage, shadows lifted a little) through `tools/deep_slide_cube.py`, a build-time script under the GPL that is not part of the app; none of its code is part of DVLP. **Changes by DVLP:** exposure calibration and black/white normalisation, converted to 1024x32 PNG strips. The strips are shared under the same licence, CC BY-SA 4.0.

## RAW decoding (web/raw, unmodified)

| Component | Version | Copyright | Licence | Source |
|---|---|---|---|---|
| libraw-wasm | 1.6.0 | ybouane and contributors | ISC | https://github.com/ybouane/LibRaw-Wasm/tree/v1.6.0 , https://www.npmjs.com/package/libraw-wasm/v/1.6.0 |
| LibRaw | 0.22.1 | (C) 2008-2025 LibRaw LLC | CDDL-1.0 **or** LGPL-2.1 (DVLP uses it under CDDL-1.0, alternatively LGPL-2.1) | https://github.com/LibRaw/LibRaw/tree/0.22.1 |
| Little CMS (lcms2) | 2.19.1 | (c) 2023 Marti Maria Saguer | MIT | https://github.com/mm2/Little-CMS/tree/lcms2.19.1 |
| libjpeg (Independent JPEG Group) | 9 (Emscripten port) | (C) 1991-2024 Thomas G. Lane, Guido Vollbeding | IJG License | https://www.ijg.org |
| Emscripten runtime, musl libc | | Emscripten authors; musl contributors | MIT | https://emscripten.org , https://musl.libc.org |
| LLVM libc++ / libc++abi | | LLVM Project contributors | Apache-2.0 with LLVM Exception | https://libcxx.llvm.org |

`web/raw/wasm.js` embeds the unmodified `libraw.wasm` of libraw-wasm 1.6.0, whose build script (tag v1.6.0) compiles LibRaw 0.22.1 with Little CMS 2.19.1 and libjpeg. LibRaw is used unmodified; its exact source is linked above. This software is based in part on the work of the Independent JPEG Group.

## Code and fonts

| Component | Version | Copyright | Licence |
|---|---|---|---|
| qrcode-generator (`web/js/qrcode.js`) | 1.4.4 | (c) 2009 Kazuhiko Arase | MIT |
| Barlow Condensed | | 2017 The Barlow Project Authors | SIL OFL 1.1 |
| Cousine | | 2026 The Cousine Project Authors | SIL OFL 1.1 |
| Allo Hebrew | 1.006 | (c) 2026 Josh Puckett; portions (c) 2016 The Inter Project Authors | SIL OFL 1.1 |
| IBM Plex Sans Hebrew | | (c) 2017 IBM Corp., Reserved Font Name "Plex" | SIL OFL 1.1 |

## Trademarks

The names of film stocks appear in DVLP for informational purposes only. They serve only to inform the user which film stock a look is designed to approximate. As there is no other way to convey this information than by using the trademarked name, we believe this constitutes fair use. The looks are approximations, not official profiles. DVLP is not affiliated with or endorsed by Kodak, Fujifilm, Ilford / Harman, Agfa, Polaroid, CineStill or any other owner of these trademarks. (Modeled on the RawTherapee collection's disclaimer.)

## Build and test tooling (not shipped)

Playwright (Apache-2.0), pytest (MIT), NumPy (BSD-3), Pillow (HPND), OpenCV (Apache-2.0), Android Gradle Plugin / Kotlin / AndroidX (Apache-2.0, linked into the Android app: AndroidX core-ktx, activity-ktx, webkit and core-splashscreen are Apache-2.0).
