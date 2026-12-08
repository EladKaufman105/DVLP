"""Procedural photographic scenes for the store art (numpy / OpenCV / Pillow only; no third-party photos).
Every scene is rendered at W x H (default 2700 x 1800) as float32 sRGB, then dithered to 8 bit (triangular noise) so the
smooth gradients do not band. Used by tools/make_store_art.py when no --photos folder is given."""
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw

W, H = 2700, 1800


def rng(seed):
    return np.random.default_rng(seed)


def blur(a, s):
    if s <= 0:
        return a
    return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def blur_xy(a, sx, sy):
    return cv2.GaussianBlur(a, (0, 0), sigmaX=max(sx, 0.01), sigmaY=max(sy, 0.01), borderType=cv2.BORDER_REPLICATE)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def ramp(t, stops):
    """Piecewise-linear colour ramp. t: array in 0..1, stops: [(pos,'#hex'),...] -> array (...,3)."""
    pos = np.array([p for p, _ in stops], np.float32)
    cols = np.stack([hexc(c) for _, c in stops])
    t = np.clip(t, pos[0], pos[-1])
    out = np.empty(t.shape + (3,), np.float32)
    for k in range(3):
        out[..., k] = np.interp(t, pos, cols[:, k])
    return out


def grid(w=W, h=H):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x / w, y / h


def fbm(w, h, seed, base=4, octaves=5, aspect=1.0, persist=0.55):
    """Smooth value noise 0..1 (aspect > 1 stretches features horizontally)."""
    r = rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gx = max(2, int(base * (2 ** o) / aspect) + 2)
        gy = max(2, int(base * (2 ** o)) + 2)
        n = r.random((gy, gx)).astype(np.float32)
        out += amp * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= persist
    out /= tot
    return np.clip((out - out.min()) / (out.max() - out.min() + 1e-6), 0, 1)


def glow(x, y, cx, cy, rad, power=2.0):
    d2 = ((x - cx) ** 2 + (y - cy) ** 2) / (rad * rad)
    return np.exp(-d2 * power).astype(np.float32)


def mask(draw_fn, w=W, h=H, ss=2):
    im = Image.new("L", (w * ss, h * ss), 0)
    draw_fn(ImageDraw.Draw(im), ss)
    im = im.resize((w, h), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def capsule(dr, p0, p1, r0, r1):
    """Tapered limb: two discs joined by a quad (all coordinates in supersampled px)."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    dr.polygon([(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1), (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)], fill=255)
    dr.ellipse([x0 - r0, y0 - r0, x0 + r0, y0 + r0], fill=255)
    dr.ellipse([x1 - r1, y1 - r1, x1 + r1, y1 + r1], fill=255)


def over(base, color, m):
    m = m[..., None] if m.ndim == 2 else m
    return base * (1 - m) + np.asarray(color, np.float32) * m


def filmic(a, exposure=1.0, shoulder=0.9):
    """Soft highlight roll-off so blooms do not clip into flat white."""
    a = np.maximum(a * exposure, 0)
    return a / (1 + (a / (1 + shoulder)) ** 3) ** (1 / 3) if False else np.where(a < 0.8, a, 0.8 + 0.2 * np.tanh((a - 0.8) / 0.2))


def to_u8(a, seed=1):
    r = rng(seed)
    n = (r.random(a.shape[:2], dtype=np.float32) + r.random(a.shape[:2], dtype=np.float32) - 1.0)[..., None]
    return np.clip(np.rint(np.clip(a, 0, 1) * 255 + n * 0.9), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- (a) golden-hour beach
def beach(w=W, h=H):
    x, y = grid(w, h)
    hz = 0.52
    sx, sy = 0.64, 0.47
    # sky
    t = np.clip(y / hz, 0, 1)
    sky = ramp(t ** 0.9, [(0, "#274a6e"), (0.35, "#6b86a0"), (0.62, "#e6a584"), (0.82, "#ffbe78"), (1.0, "#ffd9a0")])
    # streaky clouds, lit from below by the sun
    cl = fbm(w, h, 11, base=3, octaves=6, aspect=3.2)
    cl = np.clip((cl - 0.5) * 3.0 + 0.5, 0, 1) * np.clip(1 - (y / hz) * 0.9, 0, 1) ** 0.6
    lit = np.clip(1 - np.sqrt(((x - sx) * 1.2) ** 2 + (y - sy) ** 2) * 1.6, 0, 1)
    cloud_col = ramp(lit, [(0, "#5a5f78"), (0.4, "#c58a86"), (0.75, "#ffb27a"), (1, "#ffe0a8")])
    img = sky * (1 - cl[..., None] * 0.85) + cloud_col * cl[..., None] * 0.85
    # sun bloom
    d = np.sqrt(((x - sx) * w / h) ** 2 + (y - sy) ** 2)
    img += hexc("#ff9a50") * (np.exp(-d * 5.0) * 0.55)[..., None]
    img += hexc("#ffd9a0") * (np.exp(-d * 14.0) * 0.8)[..., None]
    img += hexc("#fff3dc") * (np.exp(-(d / 0.028) ** 2) * 1.6)[..., None]
    # sea
    sea_t = np.clip((y - hz) / (0.80 - hz), 0, 1)
    sea = ramp(sea_t, [(0, "#d7906c"), (0.12, "#7a6f80"), (0.5, "#2c5470"), (1, "#1c4560")])
    rip = fbm(w, h, 21, base=40, octaves=4, aspect=14.0)
    rip = blur_xy(rip, 1, 0.5)
    spread = 0.025 + 0.20 * sea_t
    refl = np.exp(-((x - sx) / spread) ** 2) * (0.35 + 0.9 * np.clip(rip * 1.6 - 0.2, 0, 1))
    refl *= np.clip(1 - sea_t * 0.9, 0, 1)
    sea = sea + hexc("#ffcf8c") * refl[..., None] * 1.05
    sea = sea + hexc("#ff9a60") * (np.exp(-d * 6) * 0.25)[..., None]
    # layered long waves: thin bright lines catching the light
    for i, (yy, amp, ph) in enumerate([(0.585, 0.0016, 1.1), (0.625, 0.0026, 2.3), (0.675, 0.004, 0.4), (0.73, 0.006, 3.0)]):
        wave = yy + amp * np.sin(x * 22 + ph) + amp * 0.6 * np.sin(x * 51 + ph * 2)
        line = np.exp(-((y - wave) / (0.0016 + 0.0016 * i)) ** 2)
        line = blur_xy(line, 6, 1.6) * 1.6
        line *= 0.35 + 0.65 * np.clip(np.sin(x * 9 + ph) * 0.5 + 0.8, 0, 1)
        sea += hexc("#ffd8b0") * (line * (0.22 + 0.25 * np.exp(-((x - sx) / 0.35) ** 2)))[..., None] * (i + 2) / 5
    sea_mask = np.clip((y - hz) / 0.0015, 0, 1)
    # shore: foam + wet sand
    shore = 0.80 + 0.02 * np.sin(x * 7 + 0.5) + 0.012 * np.sin(x * 19) + 0.5 * (fbm(w, h, 5, base=6, octaves=3, aspect=4) - 0.5) * 0.03
    sand_t = np.clip((y - shore) / (1 - shore), 0, 1)
    sand = ramp(sand_t, [(0, "#5d5560"), (0.15, "#b68a78"), (0.5, "#cfa27a"), (1, "#a17a5c")])
    # wet-sand mirror of the sky glow (stretched vertically)
    wet = np.exp(-((x - sx) / (0.07 + 0.25 * sand_t)) ** 2) * np.exp(-sand_t * 2.2)
    wetfade = np.clip(1 - sand_t * 2.5, 0, 1)
    sand = sand + hexc("#ffc88a") * (wet * 0.75 * wetfade)[..., None]
    grain_sand = fbm(w, h, 9, base=200, octaves=2) - 0.5
    sand += (grain_sand * 0.06)[..., None]
    # foam band at the shoreline
    foam_edge = np.exp(-((y - shore) / 0.006) ** 2) * (0.5 + 0.5 * fbm(w, h, 17, base=60, octaves=3, aspect=8))
    foam_edge2 = np.exp(-((y - (shore - 0.032 - 0.01 * np.sin(x * 11))) / 0.004) ** 2) * 0.55 * fbm(w, h, 18, base=50, octaves=3, aspect=8)
    sand_m = np.clip((y - shore) / 0.004, 0, 1)[..., None]
    land = sea * (1 - sand_m) + sand * sand_m
    img = np.where((y > hz)[..., None], land, img)
    img += hexc("#fff0e0") * (np.clip(foam_edge + foam_edge2, 0, 1) * 0.75 * (1 - 0.5 * np.exp(-((x - sx) / 0.5) ** 2) * 0 ))[..., None] * (y > hz)[..., None]
    # silhouette: a person with a surfboard on the wet sand, with a reflection
    px, py = 0.31, 0.915

    def person(dr, ss):
        u = 0.0040 * w * ss
        cx, base = px * w * ss, py * h * ss
        P = lambda dx, dy: (cx + dx * u, base - dy * u)
        cap = lambda a, b, r0, r1: capsule(dr, a, b, r0 * u, r1 * u)
        # board planted in the sand, leaning a little
        bx = 7.0
        dr.polygon([P(bx - 1.5, 0), P(bx + 1.3, 0.3), P(bx + 2.4, 24), P(bx + 1.6, 31), P(bx + 0.4, 33.5), P(bx - 0.8, 31), P(bx - 1.9, 24)], fill=255)
        cap(P(-1.2, 15), P(-1.8, 1.0), 1.5, 1.1)      # legs
        cap(P(1.2, 15), P(1.9, 0.6), 1.5, 1.1)
        cap(P(0, 14), P(0.1, 25), 3.0, 3.1)           # torso
        cap(P(2.4, 24.2), P(5.5, 21.0), 1.15, 0.9)    # arm to the board
        cap(P(5.5, 21.0), P(7.2, 21.6), 0.9, 0.8)
        cap(P(-2.5, 24.2), P(-3.6, 17.0), 1.1, 0.8)   # free arm
        cap(P(0.2, 25.0), P(0.3, 26.2), 1.0, 1.0)     # neck
        dr.ellipse([P(0, 0)[0] - 1.9 * u, base - 30.2 * u, cx + 1.9 * u, base - 26.0 * u], fill=255)

    pm = mask(person, w, h)
    refl_m = np.roll(pm[::-1], 0, axis=0)
    # mirror about the foot line
    foot = int(py * h)
    mir = np.zeros_like(pm)
    n = min(foot, h - foot)
    mir[foot:foot + n] = pm[foot - n:foot][::-1]
    mir = blur_xy(mir, 4, 14) * 0.45 * (1 - np.clip((y - py) / 0.07, 0, 1))
    img = over(img, hexc("#3a2b30"), mir)
    sil_col = hexc("#1b1216")
    img = over(img, sil_col, pm)
    # rim light on the silhouette edge facing the sun
    edge = np.clip(blur(pm, 2.0) - pm, 0, 1) * 1.2
    img += hexc("#ffb878") * edge[..., None] * 0.35
    # gulls
    def birds(dr, ss):
        for (bx, by, sz) in [(0.20, 0.20, 0.014), (0.255, 0.165, 0.010), (0.16, 0.255, 0.008)]:
            cx, cy, r = bx * w * ss, by * h * ss, sz * w * ss
            dr.line([(cx - r, cy + r * 0.1), (cx - r * 0.45, cy - r * 0.35), (cx, cy)], fill=255, width=int(2.2 * ss))
            dr.line([(cx, cy), (cx + r * 0.45, cy - r * 0.35), (cx + r, cy + r * 0.1)], fill=255, width=int(2.2 * ss))
    img = over(img, hexc("#3c2c3a"), birds_m := mask(birds, w, h) * 0.8)
    # vignette + warm haze
    vig = 1 - 0.28 * np.clip(((x - 0.5) ** 2 * 1.3 + (y - 0.5) ** 2) * 2.2, 0, 1)
    img *= vig[..., None]
    return filmic(img)


# ---------------------------------------------------------------- (b) rainy city night
def city_night(w=W, h=H):
    r = rng(31)
    x, y = grid(w, h)
    hz = 0.60                                    # street level (reflections start here)
    top = ramp(np.clip(y / hz, 0, 1), [(0, "#090c1d"), (0.45, "#1a1636"), (1, "#42244a")]).astype(np.float32)
    # two depth layers of buildings (far = lighter, hazier; near = darker)
    def blds(seed, hmin, hmax, wmin, wmax):
        rr = rng(seed)
        def f(dr, ss):
            xx = -0.02
            while xx < 1.05:
                bw = rr.uniform(wmin, wmax); bh = rr.uniform(hmin, hmax)
                dr.rectangle([xx * w * ss, (hz - bh) * h * ss, (xx + bw) * w * ss, (hz + 0.02) * h * ss], fill=255)
                if rr.random() < 0.5:   # stepped crown / antenna
                    dr.rectangle([(xx + bw * 0.25) * w * ss, (hz - bh - 0.03) * h * ss, (xx + bw * 0.75) * w * ss, (hz - bh) * h * ss], fill=255)
                    dr.rectangle([(xx + bw * 0.5 - 0.002) * w * ss, (hz - bh - 0.09) * h * ss, (xx + bw * 0.5 + 0.002) * w * ss, (hz - bh) * h * ss], fill=255)
                xx += bw * rr.uniform(0.6, 0.98)
        return mask(f, w, h)
    far_m = blds(3, 0.25, 0.60, 0.05, 0.11)
    near_m = blds(7, 0.14, 0.40, 0.08, 0.17)
    haze = ramp(np.clip(y / hz, 0, 1), [(0, "#2a2150"), (1, "#693a63")])
    top = over(top, haze, far_m * 0.75)
    top = over(top, ramp(np.clip(y / hz, 0, 1), [(0, "#120f27"), (1, "#2b1a3a")]), near_m * 0.96)
    # lit windows, on a grid per building layer
    wc = np.zeros((h, w, 3), np.float32)
    pal = [hexc("#ffc774"), hexc("#ffb05a"), hexc("#9fd4ff"), hexc("#ffe2a8")]
    for gy in range(int(0.22 * h), int(hz * h), 66):
        for gx in range(0, w - 40, 46):
            if r.random() < 0.16 and near_m[gy, gx] > 0.9 and near_m[gy + 20, gx + 14] > 0.9:
                wc[gy:gy + 20, gx:gx + 14] = pal[r.integers(0, len(pal))] * r.uniform(0.3, 0.8)
    top = top + wc + blur(wc, 9) * 1.2
    far_w = np.zeros((h, w, 3), np.float32)
    for gy in range(int(0.12 * h), int(hz * h), 40):
        for gx in range(0, w - 20, 30):
            if r.random() < 0.18 and far_m[gy, gx] > 0.9 and near_m[gy, gx] < 0.1:
                far_w[gy:gy + 10, gx:gx + 7] = pal[r.integers(0, len(pal))] * r.uniform(0.15, 0.45)
    top = top + far_w + blur(far_w, 5)
    top += hexc("#d0507a") * (np.exp(-((y - hz) / 0.12) ** 2) * 0.28)[..., None]
    # neon signs
    neon = np.zeros((h, w, 3), np.float32)
    def tube(cx, cy, sw, sh, col, rr_seed, lines=3):
        rr = rng(rr_seed)
        x0, x1, y0, y1 = int((cx - sw / 2) * w), int((cx + sw / 2) * w), int((cy - sh / 2) * h), int((cy + sh / 2) * h)
        m = np.zeros((h, w), np.float32)
        t = 5
        m[y0:y0 + t, x0:x1] = 1; m[y1 - t:y1, x0:x1] = 1; m[y0:y1, x0:x0 + t] = 1; m[y0:y1, x1 - t:x1] = 1
        if sh > sw:   # vertical blade: stacked blocky glyph bars
            for k in range(1, lines + 1):
                yy = y0 + int((y1 - y0) * k / (lines + 1))
                m[yy:yy + 5, x0 + 10:x1 - 10 - int(rr.integers(0, max(int(sw * w * 0.4), 2)))] = 1
        else:
            for k in range(1, lines + 1):
                xx = x0 + int((x1 - x0) * k / (lines + 1))
                m[y0 + 10:y1 - 10, xx:xx + 5] = 1
        neon[...] += m[..., None] * np.asarray(col, np.float32)
    tube(0.12, 0.30, 0.050, 0.26, hexc("#ff3d7f"), 1, 4)
    tube(0.74, 0.30, 0.046, 0.30, hexc("#38e1ff"), 2, 5)
    tube(0.43, 0.185, 0.15, 0.055, hexc("#ff8a3a"), 3, 8)
    tube(0.30, 0.50, 0.04, 0.10, hexc("#a08bff"), 4, 2)
    tube(0.90, 0.47, 0.07, 0.045, hexc("#ff3d7f"), 5, 4)
    top = top + neon * 0.9 + blur(neon, 6) * 1.0 + blur(neon, 34) * 1.6
    # bokeh: few and varied, mostly just above the street, soft
    bok = np.zeros((h, w, 3), np.float32)
    cols = [hexc(c) for c in ("#ff5d8f", "#ffb347", "#59d8ff", "#ffe08a", "#ff7a3a")]
    for _ in range(52):
        cx = r.uniform(0, w); cy = hz * h - abs(r.normal(0, 0.12)) * h * 1.2 + r.uniform(-30, 40)
        rad = float(np.clip(r.lognormal(3.9, 0.55), 22, 150))
        c = cols[r.integers(0, len(cols))] * r.uniform(0.12, 0.55)
        x0, x1, y0, y1 = int(max(cx - rad - 2, 0)), int(min(cx + rad + 2, w)), int(max(cy - rad - 2, 0)), int(min(cy + rad + 2, h))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dd = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rad
        disc = np.clip((1 - dd) * rad * 0.28, 0, 1) * (0.8 + 0.4 * np.clip(dd - 0.7, 0, 1) * 3)
        bok[y0:y1, x0:x1] += disc[..., None] * c
    top = top + bok
    # ground: wet street with mirror of everything above
    street_t = np.clip((y - hz) / (1 - hz), 0, 1)
    z = int(hz * h); n = min(z, h - z)
    mirror = np.zeros_like(top)
    mirror[z:z + n] = top[z - n:z][::-1]
    mirror[z + n:] = mirror[z + n - 1:z + n]
    dx = ((fbm(w, h, 77, base=16, octaves=3, aspect=0.18) - 0.5) * 60).astype(np.float32)
    mapx = (np.arange(w, dtype=np.float32)[None, :] + dx).astype(np.float32)
    mapy = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, axis=1)
    mirror = cv2.remap(mirror, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    mirror = blur_xy(mirror, 6, 20)
    asphalt = ramp(street_t, [(0, "#1d1828"), (1, "#0b0a12")])
    fres = (0.80 - 0.45 * street_t)[..., None]
    street = asphalt * (1 - fres) + mirror * fres * 1.1
    pud = np.clip((fbm(w, h, 91, base=5, octaves=4, aspect=2.2) - 0.5) * 6 + 0.5, 0, 1)
    street = street + mirror * pud[..., None] * 0.35
    streak = np.zeros((h, w, 3), np.float32)
    for (yy, x0, x1, col, th) in [(0.64, 0.05, 0.62, "#ff2e2e", 4), (0.665, 0.12, 0.75, "#ff5a3a", 6), (0.70, 0.0, 0.5, "#ff2a4a", 8),
                                 (0.628, 0.38, 0.95, "#fff0d0", 3), (0.675, 0.52, 1.0, "#ffe6b8", 5)]:
        ym = int(yy * h); xs = np.arange(int(x0 * w), int(x1 * w))
        fade = np.sin(np.linspace(0, math.pi, len(xs))) ** 0.7
        for k in range(-th * 2, th * 2 + 1):
            streak[ym + k, xs] += hexc(col)[None, :] * (fade * math.exp(-(k / th) ** 2))[:, None]
    street = street + blur(streak, 2.5) * 0.7 + blur(streak, 22) * 0.7
    img = np.where((y >= hz)[..., None], street, top)
    # rain
    rain = np.zeros((h, w), np.float32)
    for _ in range(700):
        sx, sy = r.integers(0, w), r.integers(0, h - 140)
        ln = int(r.integers(40, 120))
        ks = np.arange(ln)
        xx = np.clip((sx + ks * 0.22).astype(int), 0, w - 1)
        rain[sy + ks, xx] = np.maximum(rain[sy + ks, xx], 0.1 * (1 - ks / ln))
    img += blur(rain, 0.8)[..., None] * hexc("#c8d0ff")
    # a walker under an umbrella
    def umb(dr, ss):
        u = 0.0040 * w * ss
        cx, base = 0.585 * w * ss, 0.675 * h * ss
        P = lambda dx, dy: (cx + dx * u, base - dy * u)
        cap = lambda a, b, r0, r1: capsule(dr, a, b, r0 * u, r1 * u)
        cap(P(-1.0, 13), P(-1.4, 0.6), 1.4, 1.0)
        cap(P(1.0, 13), P(1.6, 0.4), 1.4, 1.0)
        cap(P(0, 13), P(0, 26), 2.9, 2.9)
        cap(P(2.2, 25), P(3.6, 31), 1.0, 0.8)
        dr.ellipse([cx - 1.8 * u, base - 30.8 * u, cx + 1.8 * u, base - 26.8 * u], fill=255)
        dr.line([P(3.5, 31), P(3.5, 40)], fill=255, width=max(int(0.55 * u), 2))
        dr.pieslice([cx + 3.5 * u - 11 * u, base - 50 * u, cx + 3.5 * u + 11 * u, base - 30 * u], 180, 360, fill=255)
    um = mask(umb, w, h)
    img = over(img, hexc("#09060f"), um)
    z2 = int(0.675 * h); mir = np.zeros_like(um); nn = min(z2, h - z2)
    mir[z2:z2 + nn] = um[z2 - nn:z2][::-1]
    img = over(img, hexc("#05030a"), blur_xy(mir, 5, 16) * 0.7)
    img += hexc("#ff9ac0") * (np.clip(blur(um, 3) - um, 0, 1) * 0.5)[..., None]
    vig = 1 - 0.35 * np.clip(((x - 0.5) ** 2 * 1.2 + (y - 0.5) ** 2) * 2.4, 0, 1)
    return filmic(img * vig[..., None] * 1.05)


# ---------------------------------------------------------------- (c) misty valley at dawn
def valley(w=W, h=H):
    r = rng(5)
    x, y = grid(w, h)
    sx, sy = 0.34, 0.37
    sky = ramp(np.clip(y / 0.6, 0, 1), [(0, "#6b7cb0"), (0.35, "#c7a0bb"), (0.7, "#ffc9a2"), (1, "#ffe6bf")])
    d = np.sqrt(((x - sx) * w / h) ** 2 + (y - sy) ** 2)
    img = sky + hexc("#ffd9a0") * (np.exp(-d * 3.2) * 0.5)[..., None] + hexc("#fff4de") * (np.exp(-(d / 0.045) ** 2) * 1.5)[..., None]
    # high cloud streaks
    cl = np.clip((fbm(w, h, 8, base=3, octaves=5, aspect=4) - 0.52) * 3.2, 0, 1) * np.clip(1 - y / 0.42, 0, 1)
    img = over(img, hexc("#ffcfb2") * 0.9 + hexc("#8a7aa8") * 0.1, cl * 0.5)
    fogc = hexc("#f4d2bd")
    layers = 6
    prof_last = None
    for i in range(layers):
        t = i / (layers - 1)
        base = 0.42 + 0.34 * t ** 1.1
        amp = 0.045 + 0.08 * t
        n1 = fbm(w, 8, 100 + i, base=3 + 2 * i, octaves=5)[4]
        prof = base - amp * (n1 - 0.5) * 2 - amp * 0.35 * np.sin(np.linspace(0, 3 + 2 * i, w) + i * 1.7)
        profm = prof[None, :]
        m = np.clip((y - profm) / 0.0016, 0, 1)
        far_col = ramp(1 - t, [(0, "#363a4c"), (0.4, "#5b5a74"), (0.75, "#9a89a0"), (1, "#c9a7b0")])
        # ridge body: light on the sun-facing side, slow darkening downward is hidden by mist
        lit = np.exp(-((x - sx) / 0.30) ** 2) * (0.28 * (1 - 0.6 * t)) * np.exp(-np.clip(y - profm, 0, 1) / 0.035)
        col = np.broadcast_to(far_col, (h, w, 3)).copy() if far_col.ndim == 1 else far_col
        col = col + hexc("#ffb88a") * lit[..., None]
        img = over(img, col, m)
        mist = np.exp(-((y - (base + 0.06 + 0.012 * i)) / (0.07 + 0.02 * (1 - t))) ** 2) * (0.5 + 0.5 * fbm(w, h, 200 + i, base=5, octaves=4, aspect=4))
        img = over(img, fogc, np.clip(mist * (0.85 - 0.3 * t), 0, 0.9))
        if i >= layers - 2:
            rr = rng(40 + i)
            def pines(dr, ss, prof_row=prof, i=i, rr=rr):
                cnt = 150 if i == layers - 1 else 110
                for _ in range(cnt):
                    px = rr.uniform(0, w); py = prof_row[int(px)] * h + rr.uniform(0, 30)
                    s = rr.uniform(10, 26) * (1.35 if i == layers - 1 else 0.9)
                    X, Y, S = px * ss, py * ss, s * ss
                    for k, (ht, wd) in enumerate([(3.4, 0.55), (2.5, 0.8), (1.5, 1.05)]):
                        dr.polygon([(X, Y - ht * S), (X - wd * S, Y - (ht - 1.4) * S), (X + wd * S, Y - (ht - 1.4) * S)], fill=255)
                    dr.rectangle([X - 0.08 * S, Y - 0.2 * S, X + 0.08 * S, Y + 0.6 * S], fill=255)
            pm = mask(pines, w, h)
            tree_col = col * 0.62 + hexc("#2a2a3a") * 0.2
            img = over(img, tree_col, pm)
    # a lone mid-ground ridge of meadow in the corner, dark
    ground = np.clip((y - 0.93) / 0.07, 0, 1)
    img = over(img, hexc("#2b2d36"), ground ** 1.6)
    vig = 1 - 0.22 * np.clip(((x - 0.5) ** 2 + (y - 0.5) ** 2) * 2.2, 0, 1)
    return filmic(img * vig[..., None])


# ---------------------------------------------------------------- (d) still life by a window
def still_life(w=W, h=H):
    r = rng(8)
    x, y = grid(w, h)
    tab = 0.66
    wall = ramp(1 - x, [(0, "#4a3a30"), (0.4, "#8e7461"), (1, "#c9ab8c")])
    wall = wall * (0.85 + 0.3 * blur(fbm(w, h, 3, base=3, octaves=3), 20))[..., None] * 0.95
    img = wall
    wx0, wx1, wy0, wy1 = 0.05, 0.31, 0.08, 0.60
    wm = mask(lambda dr, ss: dr.rectangle([wx0 * w * ss, wy0 * h * ss, wx1 * w * ss, wy1 * h * ss], fill=255), w, h)
    outside = ramp(np.clip((y - wy0) / (wy1 - wy0), 0, 1), [(0, "#c9d6e6"), (0.5, "#f1ecde"), (1, "#fff6e2")])
    leaves = blur(fbm(w, h, 44, base=8, octaves=3), 55)
    leaves = np.clip((leaves - 0.42) * 3.0, 0, 1) * np.clip((y - 0.25) / 0.4, 0, 1)
    outside = over(outside, hexc("#a9bb86"), leaves * 0.55)
    img = over(img, outside * 0.97, wm)
    def frame(dr, ss):
        t = 0.006 * w * ss
        for (a, b, c, d) in [(wx0, wy0, wx1, wy0), (wx0, wy1, wx1, wy1), (wx0, wy0, wx0, wy1), (wx1, wy0, wx1, wy1), ((wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1)]:
            dr.rectangle([a * w * ss - t, b * h * ss - t, c * w * ss + t, d * h * ss + t], fill=255)
        mid = (wy0 + wy1) / 2
        dr.rectangle([wx0 * w * ss, mid * h * ss - t * 0.7, wx1 * w * ss, mid * h * ss + t * 0.7], fill=255)
    fm = mask(frame, w, h)
    img = over(img, hexc("#efe6d8"), fm)
    sill = mask(lambda dr, ss: dr.rectangle([(wx0 - 0.01) * w * ss, wy1 * h * ss, (wx1 + 0.012) * w * ss, (wy1 + 0.014) * h * ss], fill=255), w, h)
    img = over(img, hexc("#f4ece0"), sill)
    img += hexc("#ffe2b8") * (np.exp(-(((x - 0.18) / 0.34) ** 2 + ((y - 0.33) / 0.5) ** 2)) * 0.22)[..., None]
    tm = np.clip((y - tab) / 0.002, 0, 1)
    gr = fbm(w, h, 61, base=30, octaves=4, aspect=16)
    wood = ramp(np.clip((y - tab) / (1 - tab), 0, 1), [(0, "#a8764a"), (0.5, "#7d5233"), (1, "#4c2f1d")])
    wood = wood * (0.84 + 0.3 * gr)[..., None]
    wood += hexc("#ffd9a0") * (np.exp(-((x - 0.28) / 0.3) ** 2) * np.exp(-((y - tab) / 0.12)) * 0.25)[..., None]
    img = over(img, wood, tm)
    lp = blur(mask(lambda dr, ss: dr.polygon([(0.10 * w * ss, tab * h * ss), (0.36 * w * ss, tab * h * ss), (0.64 * w * ss, 0.96 * h * ss), (0.20 * w * ss, 0.98 * h * ss)], fill=255), w, h), 18)
    def mull(dr, ss):
        for cx in (0.18 + 0.045, 0.18 - 0.002):
            dr.polygon([(cx * w * ss, tab * h * ss), ((cx + 0.012) * w * ss, tab * h * ss), ((cx + 0.35) * w * ss, 1.0 * h * ss), ((cx + 0.30) * w * ss, 1.0 * h * ss)], fill=255)
    mu = blur(mask(mull, w, h), 10)
    img += hexc("#ffd9a0") * (lp * (1 - 0.55 * mu) * np.clip((y - tab) / 0.05, 0, 1) * 0.5)[..., None]
    def shadows(dr, ss):
        dr.ellipse([0.47 * w * ss, 0.775 * h * ss, 0.78 * w * ss, 0.835 * h * ss], fill=255)
        dr.ellipse([0.80 * w * ss, 0.72 * h * ss, 0.98 * w * ss, 0.77 * h * ss], fill=255)
        dr.ellipse([0.30 * w * ss, 0.775 * h * ss, 0.50 * w * ss, 0.81 * h * ss], fill=255)
    sm = blur(mask(shadows, w, h), 26)
    img = over(img, hexc("#1f120a"), sm * 0.55 * tm)
    bm1 = mask(lambda dr, ss: dr.polygon([(0.30 * w * ss, 0.735 * h * ss), (0.50 * w * ss, 0.735 * h * ss), (0.515 * w * ss, 0.775 * h * ss), (0.29 * w * ss, 0.775 * h * ss)], fill=255), w, h)
    img = over(img, ramp(np.clip((x - 0.29) / 0.22, 0, 1), [(0, "#8b3f2a"), (1, "#5b2418")]), bm1)
    pm2 = mask(lambda dr, ss: dr.rectangle([0.292 * w * ss, 0.757 * h * ss, 0.512 * w * ss, 0.773 * h * ss], fill=255), w, h)
    img = over(img, hexc("#e8dcc4"), pm2 * bm1)
    spine = mask(lambda dr, ss: dr.rectangle([0.30 * w * ss, 0.742 * h * ss, 0.50 * w * ss, 0.746 * h * ss], fill=255), w, h)
    img = over(img, hexc("#d9a24a"), spine * 0.9)
    cx, cw = 0.595, 0.115
    sc = mask(lambda dr, ss: dr.ellipse([(cx - cw * 1.05) * w * ss, 0.775 * h * ss, (cx + cw * 1.05) * w * ss, 0.825 * h * ss], fill=255), w, h)
    img = over(img, ramp(np.clip((x - (cx - cw)) / (2 * cw), 0, 1), [(0, "#7c6f66"), (0.35, "#f1e7da"), (1, "#a79b90")]), sc)
    def cup(dr, ss):
        dr.polygon([((cx - cw * 0.78) * w * ss, 0.705 * h * ss), ((cx + cw * 0.78) * w * ss, 0.705 * h * ss), ((cx + cw * 0.55) * w * ss, 0.800 * h * ss), ((cx - cw * 0.55) * w * ss, 0.800 * h * ss)], fill=255)
        dr.ellipse([(cx - cw * 0.78) * w * ss, 0.690 * h * ss, (cx + cw * 0.78) * w * ss, 0.722 * h * ss], fill=255)
        dr.ellipse([(cx - cw * 0.55) * w * ss, 0.787 * h * ss, (cx + cw * 0.55) * w * ss, 0.813 * h * ss], fill=255)
    cm = mask(cup, w, h)
    cupcol = ramp(np.clip((x - (cx - cw * 0.78)) / (cw * 1.56), 0, 1), [(0, "#c9bcae"), (0.18, "#fff8ee"), (0.5, "#e3d6c6"), (0.85, "#8e8176"), (1, "#6d6158")])
    img = over(img, cupcol, cm)
    hm = mask(lambda dr, ss: dr.arc([(cx + cw * 0.6) * w * ss, 0.712 * h * ss, (cx + cw * 1.12) * w * ss, 0.784 * h * ss], 270, 100, fill=255, width=int(0.011 * w * ss)), w, h)
    img = over(img, hexc("#b9ad9f"), hm)
    cf = mask(lambda dr, ss: dr.ellipse([(cx - cw * 0.70) * w * ss, 0.695 * h * ss, (cx + cw * 0.70) * w * ss, 0.719 * h * ss], fill=255), w, h)
    img = over(img, ramp(np.clip((y - 0.695) / 0.024, 0, 1), [(0, "#2a160c"), (1, "#5a3118")]), cf)
    img += hexc("#ffe7c4") * (np.exp(-(((x - (cx - 0.02)) / 0.03) ** 2 + ((y - 0.703) / 0.004) ** 2)) * 0.6)[..., None] * cf[..., None]
    st = np.zeros((h, w), np.float32)
    for k in range(3):
        xx = cx - 0.02 + k * 0.02 + 0.012 * np.sin((y - 0.5) * 30 + k * 2)
        st += np.exp(-((x - xx) / 0.007) ** 2) * np.clip((0.69 - y) / 0.12, 0, 1) * np.clip((y - 0.54) / 0.05, 0, 1)
    img += hexc("#fff3e2") * (blur(st, 8) * 0.18)[..., None]
    def pot(dr, ss):
        dr.polygon([(0.835 * w * ss, 0.60 * h * ss), (0.945 * w * ss, 0.60 * h * ss), (0.925 * w * ss, 0.735 * h * ss), (0.855 * w * ss, 0.735 * h * ss)], fill=255)
        dr.ellipse([0.83 * w * ss, 0.585 * h * ss, 0.95 * w * ss, 0.615 * h * ss], fill=255)
    pm3 = mask(pot, w, h)
    img = over(img, ramp(np.clip((x - 0.835) / 0.11, 0, 1), [(0, "#e9a37a"), (0.3, "#d98458"), (1, "#8d4a2e")]), pm3)
    leaf_total = np.zeros((h, w), np.float32)
    leaf_col = np.zeros((h, w, 3), np.float32)
    for k in range(15):
        ang = r.uniform(-1.15, 1.15)
        ln = r.uniform(0.15, 0.27)
        bx, by = 0.89 + r.uniform(-0.01, 0.01), 0.595
        tipx, tipy = bx + math.sin(ang) * ln * h / w, by - math.cos(ang) * ln
        def leaf(dr, ss, bx=bx, by=by, tipx=tipx, tipy=tipy, ang=ang):
            pts, back = [], []
            for t in np.linspace(0, 1, 18):
                px_ = bx + (tipx - bx) * t; py_ = by + (tipy - by) * t
                off = math.sin(t * math.pi) ** 0.8 * 0.05 * (h / w)
                pts.append(((px_ + math.cos(ang) * off) * w * ss, (py_ + math.sin(ang) * off * 0.2) * h * ss))
                back.append(((px_ - math.cos(ang) * off) * w * ss, (py_ - math.sin(ang) * off * 0.2) * h * ss))
            dr.polygon(pts + back[::-1], fill=255)
        lm = mask(leaf, w, h)
        shade = r.uniform(0.55, 1.15)
        lc = ramp(np.clip((x - 0.7) / 0.3 * 0.5 + shade * 0.4, 0, 1), [(0, "#1f3a22"), (0.5, "#44703a"), (1, "#8fb35a")])
        leaf_col = leaf_col * (1 - lm[..., None]) + lc * lm[..., None]
        leaf_total = np.maximum(leaf_total, lm)
    img = over(img, leaf_col, leaf_total)
    img += hexc("#ffe8a8") * (np.clip(blur(leaf_total, 3) - leaf_total, 0, 1) * 0.5 * np.exp(-((x - 0.78) / 0.12) ** 2))[..., None]
    vig = 1 - 0.3 * np.clip(((x - 0.45) ** 2 + (y - 0.55) ** 2) * 2.0, 0, 1)
    return filmic(img * vig[..., None] * 1.05)


# ---------------------------------------------------------------- (e) desert road & palms, noon
def _palm(dr, ss, w, h, bx, by, ht, lean, fr, seed):
    rr = rng(seed)
    S = ss
    pts = []
    for t in np.linspace(0, 1, 40):
        pts.append(((bx + lean * t ** 1.8 * ht * (h / w)) * w * S, (by - ht * t) * h * S))
    for i in range(len(pts) - 1):
        wd = (1.0 - i / len(pts) * 0.55) * 0.0135 * (ht / 0.5) * w * S
        dr.line([pts[i], pts[i + 1]], fill=255, width=max(int(wd), 2))
        dr.ellipse([pts[i][0] - wd / 2, pts[i][1] - wd / 2, pts[i][0] + wd / 2, pts[i][1] + wd / 2], fill=255)
    tx, ty = pts[-1]
    unit = ht * h * S
    for k in range(fr):
        a0 = math.pi * (0.08 + 0.84 * k / (fr - 1)) + rr.uniform(-0.1, 0.1)
        ln = unit * rr.uniform(0.40, 0.55)
        dirx, diry = math.cos(a0), -math.sin(a0)
        rib = []
        for t in np.linspace(0, 1, 22):
            rib.append((tx + dirx * ln * t * 1.15, ty + diry * ln * t * 0.5 + ln * 0.75 * t ** 2.1 - ln * 0.0))
        for i in range(len(rib) - 1):
            dr.line([rib[i], rib[i + 1]], fill=255, width=max(int(3.0 * S), 2))
        for i in range(2, len(rib)):
            t = i / (len(rib) - 1)
            px_, py_ = rib[i]
            fl = ln * 0.22 * math.sin(min(t * 1.1, 1) * math.pi) + 4 * S
            sgn = 1 if dirx >= 0 else -1
            dr.line([(px_, py_), (px_ + sgn * fl * 0.35, py_ + fl * 0.95)], fill=255, width=max(int(2.4 * S), 2))
            dr.line([(px_, py_), (px_ - sgn * fl * 0.1, py_ + fl * 1.05)], fill=255, width=max(int(2.4 * S), 2))
            dr.line([(px_, py_), (px_ + sgn * fl * 0.65, py_ + fl * 0.55)], fill=255, width=max(int(2.2 * S), 2))
    dr.ellipse([tx - 0.012 * w * S, ty - 0.008 * w * S, tx + 0.012 * w * S, ty + 0.016 * w * S], fill=255)


def desert(w=W, h=H):
    x, y = grid(w, h)
    hz = 0.50
    sky = ramp(np.clip(y / hz, 0, 1) ** 0.7, [(0, "#1c5fb0"), (0.5, "#4f97da"), (1, "#c3e1f3")])
    sx, sy = 0.78, 0.12
    d = np.sqrt(((x - sx) * w / h) ** 2 + (y - sy) ** 2)
    img = sky + hexc("#fff6e0") * (np.exp(-d * 3.5) * 0.2)[..., None] + hexc("#ffffff") * (np.exp(-(d / 0.03) ** 2) * 1.5)[..., None]
    ci = fbm(w, h, 70, base=3, octaves=5, aspect=5)
    ci = np.clip((ci - 0.55) * 3, 0, 1) * np.clip(1 - y / 0.4, 0, 1)
    img = over(img, hexc("#f4f8ff"), ci * 0.5)
    xs = np.linspace(0, 1, w)
    prof = hz - 0.03 - 0.055 * np.clip(np.sin(xs * 9 + 1) * 3 - 1.2, 0, 1) - 0.02 * fbm(w, 8, 3, base=10)[4]
    img = over(img, hexc("#b7a3a9"), np.clip((y - prof[None, :]) / 0.0015, 0, 1) * 0.8)
    prof2 = hz - 0.010 - 0.016 * fbm(w, 8, 9, base=14, octaves=4)[4]
    img = over(img, hexc("#c9a58f"), np.clip((y - prof2[None, :]) / 0.0015, 0, 1))
    # ground with dunes (sun from the upper right: lit slopes face right)
    gt = np.clip((y - hz) / (1 - hz), 0, 1)
    dune = blur(fbm(w, h, 33, base=5, octaves=4, aspect=3.0), 6)
    gx = np.gradient(dune, axis=1) * w * 0.02
    sand = ramp(gt ** 0.8, [(0, "#ebcaa0"), (0.4, "#e0b680"), (1, "#c98f58")])
    sand = sand * (1 + np.clip(gx * 1.6, -0.35, 0.35))[..., None] * (0.92 + 0.14 * dune)[..., None]
    img = over(img, sand, np.clip((y - hz) / 0.0015, 0, 1))
    # winding road: centre line x(k)
    k = np.clip((y - hz) / (1 - hz), 0, 1)
    cxr = 0.50 + 0.17 * np.sin(k * 3.2 + 0.2) * k ** 0.9 - 0.10 * k
    half = 0.004 + 0.23 * k ** 1.25
    L, R = cxr - half, cxr + half
    road_m = np.clip(np.minimum(x - L, R - x) / 0.0012, 0, 1) * (y > hz)
    asph = ramp(k, [(0, "#8c8a89"), (0.1, "#5b5a5c"), (1, "#323135")]) * (0.9 + 0.2 * fbm(w, h, 51, base=60, octaves=3))[..., None]
    img = over(img, asph, road_m)
    edge = np.exp(-((x - (L + 0.010 * (0.2 + k))) / (0.0016 + 0.0035 * k)) ** 2) + np.exp(-((x - (R - 0.010 * (0.2 + k))) / (0.0016 + 0.0035 * k)) ** 2)
    img = over(img, hexc("#e9e2cf"), np.clip(edge, 0, 1) * road_m * 0.75 * np.clip(k * 6, 0, 1))
    dash = (np.sin(1.0 / np.maximum(k, 0.01) * 5.0) > 0.35).astype(np.float32)
    cen = np.exp(-((x - cxr) / (0.0012 + 0.0045 * k)) ** 2) * dash * np.clip(k * 5, 0, 1)
    img = over(img, hexc("#f2c43c"), np.clip(cen, 0, 1) * road_m * 0.95)
    mir = np.exp(-((y - hz - 0.012) / 0.012) ** 2)
    img += hexc("#eaf4ff") * (mir * 0.18 * road_m * np.clip(1 - k * 12, 0, 1))[..., None]
    shim = (np.sin(x * 400 + y * 80) * mir * 5).astype(np.float32)
    mapx = (np.arange(w, dtype=np.float32)[None, :] + shim).astype(np.float32)
    mapy = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, axis=1)
    img = cv2.remap(img.astype(np.float32), mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    palm_m = mask(lambda dr, ss: (_palm(dr, ss, w, h, 0.10, 1.03, 0.80, 0.05, 11, 1), _palm(dr, ss, w, h, 0.22, 0.80, 0.40, -0.03, 10, 2)), w, h)
    palm_m2 = mask(lambda dr, ss: _palm(dr, ss, w, h, 0.93, 1.04, 0.66, -0.07, 11, 3), w, h)
    palm_col = hexc("#1b2216")
    pm_all = np.maximum(palm_m, palm_m2)
    img = over(img, palm_col, pm_all)
    img += hexc("#d6efff") * (np.clip(blur(pm_all, 2.2) - pm_all, 0, 1) * 0.35)[..., None]
    img = np.clip((img - 0.5) * 1.08 + 0.5, 0, 1.2)
    vig = 1 - 0.2 * np.clip(((x - 0.5) ** 2 + (y - 0.5) ** 2) * 2.0, 0, 1)
    return filmic(img * vig[..., None])


SCENES = {"beach": beach, "city": city_night, "valley": valley, "still": still_life, "desert": desert}


def render(name, w=W, h=H):
    a = SCENES[name](w, h)
    return Image.fromarray(to_u8(a, seed=len(name)), "RGB")


if __name__ == "__main__":
    import sys, time
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for n in SCENES:
        t = time.time()
        render(n).save("%s/%s.jpg" % (out, n), quality=94)
        print(n, round(time.time() - t, 1), "s")
