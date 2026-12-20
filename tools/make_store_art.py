#!/usr/bin/env python3
"""Google Play marketing art for DVLP: 8 portrait images (1080x1920) per language + the 1024x500 feature graphic.

  python3 tools/make_store_art.py [--photos DIR] [--lang he|en|both] [--keep WORKDIR]

Needs: dist/pwa (run tools/build.sh pwa first), playwright + chromium, numpy, opencv, scipy, Pillow.
Output: store/graphics/he/01-*.jpg ... 08-*.jpg, store/graphics/en/..., store/graphics/feature-graphic-1024x500.png

Pipeline
  1. photos     the input pictures: your own (--photos DIR) or procedural scenes (tools/store_scenes.py, no third-party content).
  2. capture    the real app (dist/pwa, 360 px wide phone viewport at 3x = 1080 px wide) is driven with playwright; photos go in through
                window.DVLP_openFiles, so every screen and every print is genuinely rendered by DVLP (looks, RAW light panel, strips, frames, roll).
                Two cosmetic touches only: the small film-brand caption above the look name and the "hold to see the original" hint are hidden.
  3. compose    HTML/CSS (Allo Hebrew, Barlow Condensed, Cousine from tools/fonts) rendered by chromium, then saved without metadata.

--photos DIR: files are matched to roles by name (first match wins, case-insensitive), or give DIR/roles.json, e.g.
  {"hero": "cat.jpg", "sunset": "sunset.jpg", "land": "mountains.jpg", "sky": "tree.jpg", "mono": "statue.jpg"}
Name hints: hero = cat|hero|portrait|person ; sunset = sunset|sea|beach ; land = mountain|land|valley|turbine ; sky = tree|sky|desert ;
mono = statue|still|mono|bw|street. Roles without a file fall back to the procedural scene; with --photos, extra pictures are ignored.
Photos are re-encoded without EXIF/GPS before they enter the app. The photos themselves are never copied into the repo."""
import argparse, base64, glob, functools, http.server, io, json, os, re, shutil, sys, tempfile, threading
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PWA = os.path.join(ROOT, "dist", "pwa")
FONTS = os.path.join(ROOT, "tools", "fonts")
OUT = os.path.join(ROOT, "store", "graphics")
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]

ROLES = ["hero", "sunset", "land", "sky", "mono"]
HINTS = {"hero": r"cat|hero|portrait|person", "sunset": r"sunset|sea|beach", "land": r"mountain|land|valley|turbine",
         "sky": r"tree|sky|desert", "mono": r"statue|still|mono|bw|street"}
PROC = {"hero": "still", "sunset": "beach", "land": "valley", "sky": "desert", "mono": "city"}
VW, VH = 360, 750          # phone viewport (CSS px); captured at 3x = 1080 x 2250


# ------------------------------------------------------------------ photos
def load_photos(folder):
    """-> {role: PIL.Image RGB}. Re-encoding drops all metadata."""
    out = {}
    if folder:
        files = sorted(f for f in os.listdir(folder) if re.search(r"\.(jpe?g|png|webp)$", f, re.I))
        mp = {}
        jp = os.path.join(folder, "roles.json")
        if os.path.exists(jp):
            mp = json.load(open(jp))
        for role in ROLES:
            f = mp.get(role) or next((f for f in files if re.search(HINTS[role], f, re.I)), None)
            if f:
                im = Image.open(os.path.join(folder, f))
                from PIL import ImageOps
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((2400, 2400), Image.LANCZOS)
                out[role] = im
    import store_scenes
    for role in ROLES:
        if role not in out:
            print("  procedural scene for role", role)
            out[role] = store_scenes.render(PROC[role])
    return out


def crop_ar(im, ar, fx=0.5, fy=0.5, zoom=1.0):
    """Crop to aspect ratio ar (w/h) around focal point (fx, fy) in 0..1, optional zoom-in."""
    w, h = im.size
    cw, ch = (h * ar, h) if w / h > ar else (w, w / ar)
    cw, ch = cw / zoom, ch / zoom
    x0 = min(max(fx * w - cw / 2, 0), w - cw)
    y0 = min(max(fy * h - ch / 2, 0), h - ch)
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))


def jpeg_bytes(im, q=93):
    b = io.BytesIO(); im.save(b, "JPEG", quality=q, subsampling=0); return b.getvalue()


# ------------------------------------------------------------------ capture
CSS_CLEAN = ("#curBr,#hint,#origChip,#toast,#resume{display:none!important}.ep.nmx{visibility:hidden!important}"
             ".rf .ep:first-child,#rollBody .rf .ep:first-child,#rollBody .rt{visibility:hidden!important}")
JS_OPEN = """async(list)=>{const fs=[];for(const [n,b] of list){const r=await fetch('data:image/jpeg;base64,'+b);fs.push(new File([await r.blob()],n,{type:'image/jpeg'}));}
  window.DVLP_openFiles(fs);}"""
JS_BLOB = """async(args)=>{const L=window.__filmLab;const b=await (args.kind==='strip'?L.renderStripBlobs().then(a=>a[0].blob):L.renderFull('image/jpeg',0.92));
  return await new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result.split(',')[1]);f.readAsDataURL(b);});}"""


# film names are drawn into the exported strips / contact sheets as edge print: print "DVLP" instead (capture-time patch, web/ is untouched)
JS_NO_BRANDS = """()=>{const L=window.__filmLab, esc=s=>s.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&');
  const names=L.FILMS.map(f=>f.name.replace(/ Style$/i,'')).sort((a,b)=>b.length-a.length);
  const re=new RegExp(names.map(esc).join('|'),'ig'), clean=t=>String(t).replace(re,'DVLP');
  const e=FL.edgeText; FL.edgeText=function(c,t,...r){return e.call(this,c,clean(t),...r);};
  if(FL.collage&&FL.collage._text){const q=FL.collage._text; FL.collage._text=function(c,t,...r){return q.call(this,c,clean(t),...r);};}
  return names.length;}"""


LOOK_EN = {"קיץ 98": "Summer 98", "לילה בעיר": "City night", "דיספוזבל": "Disposable", "רגע מיידי": "Instant moment", "שקופית קלאסית": "Classic slide",
           "רחוב": "Street", "פורטרט": "Portrait", "שקופית": "Slide", "סינמה": "Cinema", "אפור עדין": "Soft grey", "שעה כחולה": "Blue hour",
           "כרטיס מיני": "Mini card", "יום יום": "Everyday", "שחור-לבן רך": "Soft B&W"}   # web/js/looks.js
SLIDER_EN = {"הילה": "Halation", "גרעין": "Grain"}   # web/js/i18n.js


class Cap:
    def __init__(self, p, base, lang="he"):
        self.lang = lang
        self.b = p.chromium.launch(args=ARGS)
        ctx = self.b.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=3, is_mobile=True, has_touch=True, accept_downloads=True, reduced_motion="reduce")
        ctx.add_init_script("window.DVLP_LANG_DEFAULT=%r" % lang)  # the app picks its interface language from this (Settings stays on auto)
        ctx.add_init_script("window.DVLP_NO_TOUR=true")  # fresh storage would otherwise show the first-launch tour over every capture
        self.pg = ctx.new_page()
        self.pg.goto(base)
        self.pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=60000)
        self.pg.add_style_tag(content=CSS_CLEAN)
        self.pg.evaluate(JS_NO_BRANDS)
        self.pg.wait_for_timeout(1200)

    def close(self):
        self.b.close()

    def shot(self, path, wait=700):
        self.pg.wait_for_timeout(wait); self.pg.screenshot(path=path)

    def open(self, ims, wait=3200):
        ims = ims if isinstance(ims, list) else [ims]
        self.pg.evaluate(JS_OPEN, [["p%d.jpg" % i, base64.b64encode(jpeg_bytes(im)).decode()] for i, im in enumerate(ims)])
        if len(ims) == 1:
            self.pg.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=90000)
        else:
            self.pg.wait_for_function("window.__filmLab.S.mode==='strip' && window.__filmLab.ST.photos.length===%d && !window.__filmLab.ST.busy" % len(ims), timeout=120000)
        self.pg.wait_for_timeout(wait)

    def add(self, ims, total, wait=2500):
        """more photos into the open strip/collage session (DVLP_openFiles takes at most 6 at once)"""
        self.pg.evaluate("""async(list)=>{const fs=[];for(const [n,b] of list){const r=await fetch('data:image/jpeg;base64,'+b);fs.push(new File([await r.blob()],n,{type:'image/jpeg'}));}
            await window.__filmLab.addPhotos(fs);}""", [["q%d.jpg" % i, base64.b64encode(jpeg_bytes(im)).decode()] for i, im in enumerate(ims)])
        self.pg.wait_for_function("window.__filmLab.ST.photos.length===%d && !window.__filmLab.ST.busy" % total, timeout=120000)
        self.pg.wait_for_timeout(wait)

    def look(self, he, wait=2200):
        if self.pg.locator("#sheetDone").is_visible():
            self.undock()
        self.pg.click("#tabL"); self.pg.wait_for_timeout(300)
        name = LOOK_EN[he] if self.lang == "en" else he
        self.pg.locator("#lookStrip .ep.he").filter(has_text=re.compile("^%s$" % re.escape(name))).first.click()
        self.pg.wait_for_timeout(wait)

    def slider(self, label, value):
        if self.lang == "en": label = SLIDER_EN[label]
        ok = self.pg.evaluate("""([lab,v])=>{for(const d of document.querySelectorAll('#dpanel .dial')){ if(!d.textContent.includes(lab)) continue;
            const i=d.querySelector('input[type=range]'); if(!i) continue; i.value=v; i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new Event('change',{bubbles:true})); return true;} return false;}""", [label, value])
        if not ok: print("  slider not found:", label)
        self.pg.wait_for_timeout(900)

    def dock(self, key):
        if not self.pg.locator("#sheetDone").is_visible():
            self.pg.locator("#adjBtn").click(); self.pg.wait_for_timeout(500)
        self.pg.evaluate("k=>window.__filmLab.dockSel(k)", key); self.pg.wait_for_timeout(900)

    def undock(self):
        if self.pg.locator("#sheetDone").is_visible():
            self.pg.locator("#sheetDone").click(); self.pg.wait_for_timeout(400)

    def hold(self, on):
        js = "on=>{const s=document.getElementById('stage');s.dispatchEvent(new PointerEvent(on?'pointerdown':'pointerup',{pointerId:7,bubbles:true,clientX:180,clientY:260,isPrimary:true}));}"
        self.pg.evaluate(js, on); self.pg.wait_for_timeout(600)

    def set_fx(self, **kw):
        self.pg.evaluate("o=>{const S=window.__filmLab.S;Object.assign(S.fx,o);}", kw)

    def render(self, kind="single", wait=800):
        self.pg.wait_for_timeout(wait)
        return Image.open(io.BytesIO(base64.b64decode(self.pg.evaluate(JS_BLOB, {"kind": kind})))).convert("RGB")

    def save_to_roll(self, wait=2500):
        self.pg.locator("#saveBtn").click()
        self.pg.wait_for_function("!window.__filmLab.S.exporting", timeout=60000)
        self.pg.wait_for_timeout(wait)
        try:
            self.pg.locator("#doneX").click(timeout=1500)
        except Exception:
            pass

    def home(self):
        self.pg.evaluate("window.__filmLab.goHome()")
        self.pg.wait_for_function("window.__filmLab.S.mode==='home'"); self.pg.wait_for_timeout(1200)


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a, **k): super().__init__(*a, directory=PWA, **k)
        def log_message(s, *a): pass
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Q)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, "http://127.0.0.1:%d/" % httpd.server_address[1]


def capture_all(photos, work, lang="he"):
    """Drives the app; writes screens (png) and rendered prints (jpg) into `work`."""
    from playwright.sync_api import sync_playwright
    httpd, base = serve()
    work = os.path.join(work, lang); os.makedirs(work, exist_ok=True)   # captures of each interface language live in their own folder
    P = lambda n: os.path.join(work, n)
    AR = 1.05   # the editor's picture area is about square on a phone-sized viewport
    hero = crop_ar(photos["hero"], AR, 0.55, 0.5)
    sunset = crop_ar(photos["sunset"], AR, 0.5, 0.5)
    land = crop_ar(photos["land"], AR, 0.55, 0.5)
    sky = crop_ar(photos["sky"], AR, 0.5, 0.55)
    mono = crop_ar(photos["mono"], AR, 0.5, 0.45)
    with sync_playwright() as p:
        c = Cap(p, base, lang)
        # 1 hero: the same screen with the look and with the original held down
        c.open(hero); c.look("קיץ 98"); c.shot(P("s1_after.png"))
        c.hold(True); c.shot(P("s1_before.png"), 300); c.hold(False)
        # 2 reel of looks
        c.open(sunset); c.look("סינמה"); c.shot(P("s2.png"))
        # 3 RAW light panel
        c.open(land); c.look("יום יום"); c.dock("light"); c.shot(P("s3.png"))
        # 4 grain / halation / light leak
        c.open(sky); c.look("דיספוזבל"); c.dock("film"); c.slider("הילה", 60); c.slider("גרעין", 65); c.shot(P("s4.png"), 1500)
        # 6 share a look as a text code (sheet with the name field, the code and the copy button)
        c.open(sunset); c.look("סינמה")
        for nm in ({"he": "קיץ בים", "en": "Golden hour"}[lang],):
            c.pg.locator("#lkMore").click(); c.pg.wait_for_timeout(900)
            c.pg.locator("#lkShare").click(); c.pg.wait_for_timeout(1200)
            c.pg.fill("#shName", nm); c.pg.wait_for_timeout(1500); c.shot(P("s6.png"), 500)
            c.pg.locator("#shClose").click(); c.pg.wait_for_timeout(900)
        # looks of one picture for the feature graphic
        for i, he in enumerate(["קיץ 98", "שעה כחולה", "לילה בעיר", "שחור-לבן רך", "שקופית"]):
            c.open(sunset, 1500); c.look(he, 1800)
            c.render().save(P("look%d.jpg" % i), quality=92)
        # 5 35 mm strip and contact sheet
        rr = lambda r, fx, fy, z=1.0: crop_ar(photos[r], 1.5, fx, fy, z)
        nine = [rr("hero", .6, .45), rr("sunset", .5, .6), rr("land", .5, .5), rr("sky", .5, .5), rr("mono", .5, .3, 1.6), rr("hero", .3, .3, 1.4),
                rr("sunset", .5, .4, 1.5), rr("land", .6, .55, 1.6), rr("sky", .45, .4, 1.5)]
        c.open(nine[:4], 2500); c.look("סינמה", 1500) if False else None
        c.render("strip", 1500).save(P("strip.jpg"), quality=93)
        c.home()
        c.open(nine[:6], 2500)
        c.pg.evaluate("()=>{const L=window.__filmLab;L.ST.style='collage';L.ST.ctpl='contact';L.syncStripUI();}"); c.pg.wait_for_timeout(1000)
        c.add(nine[6:], 9)
        c.render("strip", 1500).save(P("contact.jpg"), quality=93)
        c.home()
        # 6 frames + date stamps
        pt = lambda r, fx, fy: crop_ar(photos[r], 0.78, fx, fy)   # prints are portrait
        c.open(pt("hero", .6, .5)); c.look("רגע מיידי"); c.set_fx(date=True)
        c.render().save(P("frame_instant.jpg"), quality=93)
        c.open(pt("sky", .5, .55)); c.look("דיספוזבל")
        c.render().save(P("frame_dispo.jpg"), quality=93)
        # 7 the roll: save a dozen prints, then open the full roll
        combos = [("hero", "קיץ 98"), ("sky", "שקופית"), ("sunset", "לילה בעיר"), ("land", "יום יום"), ("mono", "שחור-לבן רך"), ("hero", "רגע מיידי"),
                  ("sunset", "שעה כחולה"), ("sky", "דיספוזבל"), ("land", "שקופית"), ("hero", "פורטרט"), ("sunset", "קיץ 98"), ("sky", "סינמה")]
        crops = {"hero": hero, "sky": sky, "sunset": sunset, "land": land, "mono": mono}
        for role, he in combos:
            c.open(crops[role], 1500); c.look(he, 1200); c.save_to_roll(1500)
        c.home()
        c.pg.mouse.move(2, 2); c.pg.evaluate("document.activeElement&&document.activeElement.blur()")   # no hover/focus ring on a tile
        c.shot(P("s7_home.png"), 1500)   # the home screen: open-photo tile, three tiles, the roll
        c.pg.evaluate("window.__filmLab.openRollAll()"); c.shot(P("s7.png"), 1800)
        c.close()
    httpd.shutdown()


# ------------------------------------------------------------------ compose
HE_TXT = [
    ("חדר חושך *בכיס*", "מראות פילם, פיתוח RAW והדפסה. הכול בטלפון"),
    ("*37* מראות פילם", "גללו על גליל הפילם ובחרו את האווירה"),
    ("פיתוח *RAW* אמיתי", "חשיפה, ניגודיות, אורות וצללים בשליטה מלאה"),
    ("גרעין, *הילה* ומסגרות", "דליפות אור, חותמת תאריך ועוד, הכול ניתן לכוונון"),
    ("סטריפים *וקולאז'ים*", "פס פילם 35 מ״מ ודף מגע מוכנים לשיתוף"),
    ("שתפו לוק *בקוד*", "מעתיקים ושולחים לחברים, והם מדביקים באפליקציה"),
    ("הגליל *שלך*", "כל הדפסה נשמרת בגליל, ואפשר לחזור ולערוך"),
    ("בלי חשבון. בלי פרסומות.|*הכול במכשיר.*", "התמונות שלכם לא עוזבות את הטלפון"),
]
EN_TXT = [
    ("A darkroom|in your *pocket*", "Film looks, RAW and prints. All on your phone"),
    ("*37* film-inspired|looks", "Scroll the film reel and pick your mood"),
    ("Real *RAW*|development", "Exposure, contrast, highlights and shadows"),
    ("Grain, *halation*|& frames", "Light leaks, date stamps and more, all adjustable"),
    ("Strips &|*collages*", "35 mm strips and contact sheets to share"),
    ("Share looks|as a *code*", "Copy it, send it, and your friends paste it in"),
    ("Your *roll*", "Every print is saved to your roll"),
    ("No account. No ads.|*All on device.*", "Your photos never leave your phone"),
]
CARDS = {
    "he": [("user", "בלי חשבון", "אין הרשמה ואין התחברות"), ("ad", "בלי פרסומות", "אין פרסומות, אין מעקב ואין כלי ניתוח"),
           ("phone", "הכול במכשיר", "העיבוד מתבצע בטלפון ועובד גם במצב טיסה")],
    "en": [("user", "No account", "No sign-up, no login"), ("ad", "No ads", "No ads, no tracking, no analytics"),
           ("phone", "All on device", "Everything runs on your phone, even in airplane mode")],
}
NAMES = ["darkroom", "looks", "raw", "effects", "strips", "share", "roll", "private"]
LAB = {"he": ("לפני", "אחרי"), "en": ("Before", "After")}
TAGLINE = {"he": "חדר חושך בכיס", "en": "A darkroom in your pocket"}
GLOWS = [(50, 66, .34), (30, 62, .30), (70, 64, .30), (50, 70, .36), (45, 62, .30), (55, 60, .30), (40, 66, .30), (50, 58, .30)]

ICONS = {
    "user": '<circle cx="32" cy="22" r="11"/><path d="M10 54c2-12 11-18 22-18s20 6 22 18"/><path d="M10 10l44 44"/>',
    "ad": '<rect x="8" y="14" width="48" height="36" rx="7"/><text x="32" y="39" text-anchor="middle" font-family="Barlow" font-weight="600" font-size="19" fill="#ff5a2e" stroke="none">AD</text><path d="M8 10l48 48"/>',
    "phone": '<rect x="18" y="5" width="28" height="54" rx="7"/><path d="M32 22l9 3.5v7c0 6-4 10-9 12-5-2-9-6-9-12v-7z"/><path d="M28 32l3 3 5-6"/>',
}


def css(lang):
    f = lambda n: "file://" + os.path.join(FONTS, n)
    return """
@font-face{font-family:'Plex';font-weight:100 900;src:url(%s) format('woff2')}  /* Allo Hebrew, the app's own font (kept under the old family name) */
@font-face{font-family:'PlexFallback';font-weight:500;src:url(%s)}
@font-face{font-family:'Barlow';font-weight:500;src:url(%s)}
@font-face{font-family:'Barlow';font-weight:600;src:url(%s)}
@font-face{font-family:'Cousine';font-weight:400;src:url(%s)}
:root{--bg:#0d0b0a;--ink:#f1e8dc;--mute:#bfb3a3;--acc:#ff5a2e}
*{box-sizing:border-box;margin:0}
html,body{width:1080px;height:1920px;background:var(--bg);overflow:hidden}
#c{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg);color:var(--ink);font-family:'Plex'}
.glow{position:absolute;inset:0}
.rail{position:absolute;top:0;bottom:0;width:54px;background:#15100d;opacity:.8;
 background-image:url("data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' width='54' height='72'%%3E%%3Crect x='15' y='19' width='24' height='34' rx='6' fill='%%230a0807'/%%3E%%3C/svg%%3E");}
.rail.l{left:0;border-right:1px solid rgba(241,232,220,.05)}.rail.r{right:0;border-left:1px solid rgba(241,232,220,.05);background-position:0 36px}
.grain{position:absolute;inset:0;opacity:.07;mix-blend-mode:overlay;pointer-events:none;
 background-image:url("data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' width='300' height='300'%%3E%%3Cfilter id='n'%%3E%%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%%3E%%3C/filter%%3E%%3Crect width='300' height='300' filter='url(%%23n)'/%%3E%%3C/svg%%3E")}
.kick{position:absolute;top:58px;left:0;right:0;text-align:center;font:600 30px/1 'Barlow';letter-spacing:.2em;color:var(--ink);direction:ltr}
.kick i{display:inline-block;width:13px;height:13px;border-radius:50%%;background:var(--acc);margin-inline-start:12px;box-shadow:0 0 18px 4px rgba(255,90,46,.65);vertical-align:2px}
.hd{position:absolute;top:104px;left:70px;right:70px;height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
h1{white-space:nowrap;width:max-content;font-weight:500;font-size:92px;line-height:1.06;letter-spacing:0;color:var(--ink);text-wrap:balance}
h1 em{font-style:normal;color:var(--acc)}
.sub{white-space:nowrap;width:max-content;margin-top:22px;font-weight:400;font-size:38px;line-height:1.3;color:var(--mute);text-wrap:balance}
h1.two{font-size:84px;line-height:1.08}.en h1{font:600 118px/.94 'Barlow';text-transform:uppercase;letter-spacing:.005em}.en h1.two{font-size:104px}
.en .sub{font-size:36px}
.phone{position:absolute;left:170px;top:402px;width:740px;padding:14px;border-radius:100px;
 background:linear-gradient(150deg,#4a423d,#1b1715 35%%,#0b0a09 70%%,#2a2420);
 box-shadow:0 0 0 1.5px #5d544d inset,0 0 0 3px #0a0908 inset,0 70px 120px rgba(0,0,0,.75),0 0 0 1px rgba(0,0,0,.6),0 0 180px rgba(255,90,46,.12)}
.phone:before,.phone:after{content:"";position:absolute;right:-5px;width:6px;border-radius:3px;background:#2c2622}
.phone:before{top:300px;height:110px}.phone:after{top:450px;height:70px}
.scr{position:relative;border-radius:88px;overflow:hidden;background:#000;aspect-ratio:1080/2250}
.scr img{display:block;width:100%%;height:100%%}
.scr:after{content:"";position:absolute;inset:0;background:linear-gradient(115deg,rgba(255,255,255,.06),rgba(255,255,255,0) 35%%);pointer-events:none}
.cam{position:absolute;top:34px;left:50%%;width:22px;height:22px;margin-left:-11px;border-radius:50%%;background:radial-gradient(circle at 35%% 35%%,#2b3340,#050607 60%%);box-shadow:0 0 0 3px #0b0a09;z-index:3}
.print{position:absolute;box-shadow:0 30px 60px rgba(0,0,0,.65),0 6px 14px rgba(0,0,0,.5)}
.print img{display:block;width:100%%}
""" % ("file://" + os.path.join(ROOT, "web", "type", "AlloHebrew.woff2"), f("IBMPlexSansHebrew-Medium.ttf"), f("BarlowCondensed-Medium.ttf"), f("BarlowCondensed-SemiBold.ttf"), f("Cousine-Regular.ttf"))


def hl(t):
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", t).replace("|", "<br>")


def frame_html(lang, i, body, work, table=False):
    title, sub = (HE_TXT if lang == "he" else EN_TXT)[i]
    gx, gy, ga = GLOWS[i]
    dirn = "rtl" if lang == "he" else "ltr"
    bg = ""
    if table:
        bg = ("background:radial-gradient(ellipse 80%% 55%% at 50%% 60%%,#2a1d14,#120d0a 70%%,#0a0807);")
    return """<!doctype html><html lang="%s" dir="%s"><meta charset="utf-8"><style>%s</style><body>
<div id="c" class="%s" style="%s">
<div class="glow" style="background:radial-gradient(ellipse 75%% 38%% at %d%% %d%%,rgba(255,90,46,%.2f),rgba(255,90,46,0) 70%%),radial-gradient(ellipse 60%% 30%% at 50%% -5%%,rgba(255,90,46,.10),rgba(255,90,46,0) 70%%)"></div>
<div class="rail l"></div><div class="rail r"></div>
<div class="kick">DVLP<i></i></div>
<div class="hd"><h1 class="%s">%s</h1><div class="sub">%s</div></div>
%s
<div class="grain"></div></div><script>for(const [q,m] of [["h1",900],[".sub",920]]){const e=document.querySelector(q),w=e.getBoundingClientRect().width;if(w>m)e.style.fontSize=(parseFloat(getComputedStyle(e).fontSize)*m/w)+"px";}</script></body></html>""" % (lang, dirn, css(lang), lang, bg, gx, gy, ga, "two" if "|" in title else "", hl(title), sub, body)


def phone_html(img, extra="", style=""):
    return '<div class="phone" style="%s"><div class="cam"></div><div class="scr"><img src="file://%s">%s</div></div>' % (style, img, extra)


def build_bodies(lang, work):
    work = os.path.join(work, lang)
    P = lambda n: "file://" + os.path.join(work, n)
    pimg = lambda n: os.path.join(work, n)
    bodies = []
    bef, aft = LAB[lang]
    lab = lambda txt, side: ('<div style="position:absolute;top:150px;%s:34px;padding:12px 26px;border-radius:40px;background:rgba(13,11,10,.78);'
                             'border:1.5px solid rgba(241,232,220,.25);font:500 30px/1 %s;color:%s;direction:%s;letter-spacing:%s">%s</div>'
                             % (side, "Plex" if lang == "he" else "Barlow", "#f1e8dc" if side == "right" else "#ff5a2e", "rtl" if lang == "he" else "ltr", "0" if lang == "he" else ".06em", txt))
    split = ('<div style="position:absolute;left:50%;top:122px;width:4px;height:500px;margin-left:-2px;background:#f1e8dc;box-shadow:0 0 18px rgba(0,0,0,.6)"></div>'
             '<div style="position:absolute;left:50%;top:330px;width:76px;height:76px;margin:-38px 0 0 -38px;border-radius:50%;background:#f1e8dc;box-shadow:0 6px 24px rgba(0,0,0,.6);display:grid;place-items:center">'
             '<svg width="44" height="44" viewBox="0 0 44 44" fill="none" stroke="#0d0b0a" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><path d="M16 12L7 22l9 10M28 12l9 10-9 10"/></svg></div>')
    bodies.append(phone_html(pimg("s1.png"), lab(aft, "left") + lab(bef, "right") + split))
    bodies += [phone_html(pimg("s2.png")), phone_html(pimg("s3.png"))]
    # 4: film effects: the film panel next to two prints (frame + date stamp, light leak)
    bodies.append(
        phone_html(pimg("s4.png"), style="left:36px;top:480px;width:600px;border-radius:84px;padding:12px")
        + '<div class="print" style="left:662px;top:520px;width:356px;transform:rotate(5deg)"><img src="%s"></div>'
        '<div class="print" style="left:668px;top:1070px;width:356px;transform:rotate(-4deg)"><img src="%s"></div>' % (P("frame_instant.jpg"), P("frame_dispo.jpg")))
    # 5: contact sheet + 35 mm strip as prints on the table
    bodies.append(
        '<div class="print" style="left:62px;top:545px;width:950px;transform:rotate(-3deg)"><img src="%s"></div>'
        '<div class="print" style="left:-60px;top:1440px;width:1220px;transform:rotate(2.4deg)"><img src="%s"></div>' % (P("contact_crop.jpg"), P("strip.jpg")))
    # 6: share a look as a code
    bodies.append(phone_html(pimg("s6.png")))
    bodies.append(phone_html(pimg("s7_home.png")))   # new home screen: open-photo tile, three tiles, the roll (s7.png = full roll, kept as capture)
    # 8: privacy cards
    cards = ""
    for k, (ic, t, d) in enumerate(CARDS[lang]):
        cards += ('<div style="position:absolute;left:96px;right:96px;top:%dpx;height:250px;border-radius:44px;background:linear-gradient(135deg,rgba(241,232,220,.08),rgba(241,232,220,.03));'
                  'border:1.5px solid rgba(241,232,220,.12);display:flex;align-items:center;gap:40px;padding:0 48px;box-shadow:0 30px 60px rgba(0,0,0,.4)">'
                  '<div style="flex:none;width:136px;height:136px;border-radius:36px;background:rgba(255,90,46,.12);border:1.5px solid rgba(255,90,46,.45);display:grid;place-items:center;box-shadow:0 0 50px rgba(255,90,46,.2)">'
                  '<svg width="84" height="84" viewBox="0 0 64 64" fill="none" stroke="#ff5a2e" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">%s</svg></div>'
                  '<div style="min-width:0"><div style="font:500 56px/1.1 %s;letter-spacing:0%s">%s</div><div style="margin-top:12px;font:400 33px/1.3 Plex;color:#bfb3a3">%s</div></div></div>'
                  % (480 + k * 290, ICONS[ic], "Plex" if lang == "he" else "Barlow", "" if lang == "he" else ";text-transform:uppercase;font-size:66px", t, d))
    icon = "file://" + os.path.join(ROOT, "tools", "pwa", "icons", "icon-512.png")   # the rounded tile with its own rim (tools/make_icon_v2.py)
    cards += ('<div style="position:absolute;left:0;right:0;top:1400px;text-align:center"><img src="%s" style="width:190px;height:190px;filter:drop-shadow(0 26px 40px rgba(0,0,0,.6)) drop-shadow(0 0 50px rgba(255,59,47,.25))">'
              '<div style="margin-top:26px;font:600 56px/1 Barlow;letter-spacing:.22em;direction:ltr;padding-left:.22em">DVLP</div>'
              '<div style="margin-top:14px;font:400 32px/1.2 Plex;color:#bfb3a3">%s</div></div>' % (icon, TAGLINE[lang]))
    bodies.append(cards)
    return bodies


FEATURE = {"he": ("חדר חושך בכיס", "לוקים של פילם  ·  פיתוח RAW  ·  הכול בטלפון"),
           "en": ("A darkroom in your pocket", "Film looks  ·  RAW  ·  100% on your device")}


def feature_html(work, lang="he"):
    """one feature graphic per store language (Play lets each listing language have its own)"""
    P = lambda n: "file://" + os.path.join(work, lang, n)
    he_names = ["קיץ 98", "שעה כחולה", "לילה בעיר", "שחור-לבן רך", "שקופית"]
    names = he_names if lang == "he" else [LOOK_EN.get(n, n) for n in he_names]
    head, lang_line = FEATURE[lang]
    frames = ""
    for k, n in enumerate(names):
        frames += ('<div class="fr"><span class="ep">%s</span><img src="%s"><span class="ep n">&#9656; %d</span></div>' % (n, P("look%d.jpg" % k), 21 + k))
    f = lambda n: "file://" + os.path.join(FONTS, n)
    return """<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><style>
@font-face{font-family:'Plex';font-weight:100 900;src:url(%s) format('woff2')}  /* Allo Hebrew, the app's own font (kept under the old family name) */
@font-face{font-family:'PlexFallback';font-weight:500;src:url(%s)}
@font-face{font-family:'Barlow';font-weight:500;src:url(%s)}
@font-face{font-family:'Barlow';font-weight:600;src:url(%s)}
*{box-sizing:border-box;margin:0}html,body{width:1024px;height:500px;overflow:hidden;background:#0d0b0a}
#c{position:relative;width:1024px;height:500px;overflow:hidden;background:#0d0b0a;color:#f1e8dc}
.glow{position:absolute;inset:0;background:radial-gradient(ellipse 55%% 90%% at 12%% 110%%,rgba(255,90,46,.5),rgba(255,90,46,0) 70%%),radial-gradient(ellipse 45%% 70%% at 100%% -10%%,rgba(160,50,20,.38),rgba(0,0,0,0) 70%%)}
.strip{position:absolute;left:468px;top:-70px;width:262px;height:690px;transform:rotate(9deg);background:#171009;box-shadow:0 20px 60px rgba(0,0,0,.7);padding:0 0;display:flex;flex-direction:column;gap:10px;justify-content:center;border-radius:3px}
.strip:before,.strip:after{content:"";position:absolute;top:0;bottom:0;width:20px;background:repeating-linear-gradient(180deg,#0a0705 0 20px,transparent 20px 38px);opacity:.95;-webkit-mask:linear-gradient(#000,#000)}
.strip:before{left:5px}.strip:after{right:5px}
.strip.b{left:760px;top:-110px;transform:rotate(9deg)}
.fr{position:relative;margin:0 32px;text-align:center}
.fr img{display:block;width:100%%;height:116px;object-fit:cover;border-radius:2px}
.ep{display:block;font:500 12px/16px 'Plex';color:#f08a30;direction:%s;letter-spacing:0}.ep.n{font:500 13px/16px 'Barlow';direction:ltr;letter-spacing:.06em}
.t{position:absolute;right:560px;top:0;bottom:0;left:60px;display:flex;flex-direction:column;justify-content:center;direction:ltr;align-items:flex-start}
.w{font:600 168px/.82 'Barlow';letter-spacing:.015em;display:flex;align-items:flex-end;gap:14px}
.w i{width:26px;height:26px;border-radius:50%%;background:#ff5a2e;margin-bottom:14px;box-shadow:0 0 34px 8px rgba(255,90,46,.7)}
.h{font:500 44px/1.2 'Plex';direction:rtl;margin-top:22px}
.u{font:400 21px/1.3 'Plex';color:#c4b8a8;margin-top:10px;letter-spacing:.01em}
</style><div id="c"><div class="glow"></div>
<div class="strip">%s</div><div class="strip b">%s</div>
<div class="t"><div class="w">DVLP<i></i></div><div class="h" dir="%s" style="%s">%s</div><div class="u" dir="%s">%s</div></div></div></html>""" % (
        "file://" + os.path.join(ROOT, "web", "type", "AlloHebrew.woff2"), f("IBMPlexSansHebrew-Medium.ttf"), f("BarlowCondensed-Medium.ttf"), f("BarlowCondensed-SemiBold.ttf"), "rtl" if lang == "he" else "ltr",
        frames, "".join('<div class="fr"><span class="ep">%s</span><img src="%s"><span class="ep n">&#9656; %d</span></div>' % (names[(k + 2) % 5], P("look%d.jpg" % ((k + 2) % 5)), 31 + k) for k in range(5)), "rtl" if lang == "he" else "ltr", "" if lang == "he" else "font-size:35px;white-space:nowrap;text-align:left", head, "rtl" if lang == "he" else "ltr", lang_line)


def shoot(pw_browser, html, path, size, work, name):
    hp = os.path.join(work, name + ".html")
    open(hp, "w", encoding="utf-8").write(html)
    ctx = pw_browser.new_context(viewport={"width": size[0], "height": size[1]}, device_scale_factor=1)
    pg = ctx.new_page(); pg.goto("file://" + hp); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(900)
    pg.screenshot(path=path); ctx.close()


def prepare_assets(work):
    work = work  # called once per language folder
    """derived images used by the layouts"""
    a, b = Image.open(os.path.join(work, "s1_after.png")).convert("RGB"), Image.open(os.path.join(work, "s1_before.png")).convert("RGB")
    w = a.width // 2
    s1 = a.copy(); s1.paste(b.crop((w, 0, b.width, b.height)), (w, 0)); s1.save(os.path.join(work, "s1.png"))
    for n in ("s2", "s3", "s4", "s7"):
        pass
    c = Image.open(os.path.join(work, "contact.jpg"))
    c.crop((0, int(c.height * .19), c.width, int(c.height * .85))).save(os.path.join(work, "contact_crop.jpg"), quality=93)


def finish(png, dst):
    """no alpha, no metadata; JPEG for the portrait set, PNG for the feature graphic"""
    im = Image.open(png).convert("RGB")
    if dst.endswith(".jpg"):
        im.save(dst, "JPEG", quality=92, subsampling=0, optimize=True, progressive=True)
    else:
        im.save(dst, "PNG", optimize=True)


def compose_all(work, langs, outdir, only=None):
    """only: set of 1-based slide numbers to redo (needs no captures unless the slide uses them; the feature graphic is skipped)"""
    from playwright.sync_api import sync_playwright
    if not only:
        for lang in langs:
            prepare_assets(os.path.join(work, lang))
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        for lang in langs:
            os.makedirs(os.path.join(outdir, lang), exist_ok=True)
            if not only:
                for old in glob.glob(os.path.join(outdir, lang, "*.jpg")):
                    os.remove(old)
            bodies = build_bodies(lang, work)
            for i, body in enumerate(bodies):
                if only and (i + 1) not in only:
                    continue
                html = frame_html(lang, i, body, work, table=i == 4)
                png = os.path.join(work, "out_%s_%d.png" % (lang, i + 1))
                shoot(b, html, png, (1080, 1920), work, "slide_%s_%d" % (lang, i + 1))
                finish(png, os.path.join(outdir, lang, "%02d-%s.jpg" % (i + 1, NAMES[i])))
        if only:
            b.close()
            return
        for lang in ("he", "en"):
            png = os.path.join(work, "feature_%s.png" % lang)
            shoot(b, feature_html(work, lang), png, (1024, 500), work, "feature_" + lang)
            finish(png, os.path.join(outdir, "feature-graphic-1024x500%s.png" % ("" if lang == "he" else "-en")))
        b.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma list of slide numbers to recompose, e.g. 8 (implies --compose-only; no captures needed for slide 8)"); ap.add_argument("--photos"); ap.add_argument("--lang", default="both", choices=["he", "en", "both"]); ap.add_argument("--keep", help="work dir for intermediate captures (kept)"); ap.add_argument("--compose-only", action="store_true", help="reuse captures already in --keep")
    a = ap.parse_args()
    work = a.keep or tempfile.mkdtemp(prefix="dvlp-art-")
    os.makedirs(work, exist_ok=True)
    only = {int(x) for x in a.only.split(",")} if a.only else None
    if not a.compose_only and not only:
        ph = load_photos(a.photos)
        for lg in (["he", "en"] if a.lang == "both" else [a.lang]):
            capture_all(ph, work, lg)
        print("captured into", work)
    compose_all(work, ["he", "en"] if a.lang == "both" else [a.lang], OUT, only)
    print("wrote", OUT)
