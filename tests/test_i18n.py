"""0.1.8: English interface. The UI is Hebrew or English by the device language (settings: auto / עברית / English), the choice applies live, English runs
left-to-right, built-in looks have English names, look codes decode in both languages. conftest defaults every context to Hebrew (window.DVLP_LANG_DEFAULT);
new_context(lang="en") gives English and lang=None leaves real detection (navigator.language / Playwright locale=) in charge."""
import base64, io, os, re

import pytest

from conftest import ROOT, WEB, open_image
from test_phase3 import feed, png_variant
from test_v014 import SEED

HEB = re.compile("[\u0590-\u05FF]")
PHONES = [(360, 780), (412, 915)]
LANGS = ["en", "he"]

# visible text nodes and attributes that contain Hebrew (the "עברית" switch label is the one allowed exception; user content is not used here)
HEB_SCAN = """()=>{ const out=[], re=/[\\u0590-\\u05FF]/;
  const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); let n;
  while(n=w.nextNode()){ const e=n.parentElement; if(!e||e.closest('script,style,#langSeg [data-l=he]')) continue; if(re.test(n.textContent)) out.push((e.id||e.className||e.tagName)+': '+n.textContent.trim().slice(0,50)); }
  document.querySelectorAll('*').forEach(e=>{ if(e.closest('#langSeg [data-l=he]')) return; for(const a of ['aria-label','title','placeholder','alt','aria-description','aria-valuetext']){ const v=e.getAttribute(a); if(v&&re.test(v)) out.push(a+'@'+(e.id||e.className)+': '+v.slice(0,50)); } });
  if(re.test(document.title)) out.push('title: '+document.title);
  return out; }"""
OVERFLOW = """()=>{ const d=document.documentElement, bad=[];
  if(d.scrollWidth>innerWidth+1) bad.push('page '+d.scrollWidth+'>'+innerWidth);
  document.querySelectorAll('button,.chip,.tab,.sg button').forEach(b=>{ const r=b.getBoundingClientRect(); if(!r.width||!r.height||getComputedStyle(b).visibility==='hidden') return;
    for(let a=b.parentElement;a;a=a.parentElement){ const o=getComputedStyle(a).overflowX; if((o==='auto'||o==='scroll')&&a.scrollWidth>a.clientWidth) return; }     // inside a scrolling reel / tray
    if(r.left<-1||r.right>innerWidth+1) bad.push('offscreen '+(b.id||b.className)+' '+Math.round(r.left)+'..'+Math.round(r.right)); });
  return bad; }"""


def ctx_page(browser, lang="en", w=412, h=915, tour=False, **k):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, has_touch=True, is_mobile=True, lang=lang, tour=tour, **k)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append("pageerror: %s" % e))
    pg.on("console", lambda m: pg.errors.append("console.error: %s" % m.text) if m.type == "error" else None)
    return ctx, pg


def boot(pg, server):
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.wait_for_function("window.__filmLab.ROLL.on===true", timeout=15000)


def edit(pg, synth_png):
    pg.evaluate("""async ([b64,name])=>{ const bin=atob(b64), u=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
        window.DVLP_openFiles([new File([u],name,{type:'image/png'})]); }""", [base64.b64encode(synth_png).decode(), "x.png"])
    pg.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=60000)


def html_state(pg):
    return pg.evaluate("[document.documentElement.dir,document.documentElement.lang,window.__filmLab.FL.lang]")


def states(pg, server, synth_png, lang):
    """Yield (name, prepare) pairs that put the app on each screen; the caller checks the DOM after each."""
    boot(pg, server)
    pg.evaluate(SEED)
    pg.wait_for_timeout(500)
    yield "home"
    pg.click("#rollSetBtn")
    pg.wait_for_function("document.getElementById('rollSetOv').classList.contains('show')")
    yield "settings"
    pg.keyboard.press("Escape")
    pg.evaluate("window.__filmLab.openRollAll()")
    pg.wait_for_timeout(300)
    yield "roll"
    pg.reload()
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    edit(pg, synth_png)
    yield "editor"
    pg.click("#tabL")
    yield "looks"
    pg.click("#adjBtn")
    for g in ["crop", "light", "film", "fx", "print"]:
        pg.evaluate("g=>window.__filmLab.dockSel(g)", g)
        pg.wait_for_timeout(120)
        yield "dock-" + g
    pg.evaluate("window.__filmLab.openShare()")
    pg.wait_for_selector("#shareOv.show")
    yield "share"
    pg.evaluate("window.__filmLab.openShare({tab:'import'})")
    pg.fill("#shIn", "hello")
    pg.click("#shImport")
    yield "import-error"


# ---------------------------------------------------------------- direction and language state

def test_default_hebrew_is_rtl(browser, server):
    ctx, pg = ctx_page(browser, "he")
    boot(pg, server)
    assert html_state(pg) == ["rtl", "he", "he"]
    ctx.close()


def test_english_is_ltr(browser, server):
    ctx, pg = ctx_page(browser, "en")
    boot(pg, server)
    assert html_state(pg) == ["ltr", "en", "en"]
    assert pg.title() == "DVLP"
    assert "A darkroom in your pocket" in pg.inner_text(".htag")
    ctx.close()


def test_auto_detect_follows_navigator_language(browser, server):
    for loc, want in [("en-US", "en"), ("he-IL", "he"), ("fr-FR", "en"), ("de-DE", "en"), ("ar-EG", "en")]:
        ctx, pg = ctx_page(browser, None, locale=loc)
        boot(pg, server)
        assert pg.evaluate("window.__filmLab.FL.lang") == want, loc
        assert pg.evaluate("document.documentElement.dir") == ("rtl" if want == "he" else "ltr"), loc
        ctx.close()


def test_system_lang_hook_from_the_apk_wins_over_navigator(browser, server):
    ctx, pg = ctx_page(browser, None, locale="en-US")
    ctx.add_init_script("window.DVLP_SYSTEM_LANG='he-IL'")
    boot(pg, server)
    assert pg.evaluate("window.__filmLab.FL.lang") == "he"
    ctx.close()


def test_switch_is_live_and_persists(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "he")
    boot(pg, server)
    assert "פתיחת תמונה" in pg.inner_text(".app")
    pg.click("#rollSetBtn")
    pg.wait_for_function("document.getElementById('rollSetOv').classList.contains('show')")
    pg.click("#langSeg [data-l=en]")                          # no reload
    assert html_state(pg) == ["ltr", "en", "en"]
    assert pg.inner_text("#rollSetOv h2,#rollSetOv .sttl,#rollSetOv header").strip().startswith("Settings")
    assert pg.evaluate("localStorage.getItem('dvlp.lang')") == "en"
    assert pg.evaluate("document.querySelector('#langSeg [data-l=en]').getAttribute('aria-pressed')||document.querySelector('#langSeg [data-l=en]').getAttribute('aria-checked')") == "true"
    pg.reload()
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    assert html_state(pg) == ["ltr", "en", "en"]              # persisted, beats the default
    assert "Open a photo" in pg.inner_text(".app")
    pg.click("#rollSetBtn")
    pg.click("#langSeg [data-l=auto]")                        # back to automatic: the stored choice is dropped
    assert pg.evaluate("localStorage.getItem('dvlp.lang')") is None
    assert html_state(pg) == ["rtl", "he", "he"]
    pg.click("#langSeg [data-l=he]")
    assert pg.evaluate("localStorage.getItem('dvlp.lang')") == "he"
    assert not pg.errors, pg.errors
    ctx.close()


def test_switch_while_editing_keeps_the_photo_and_relocalizes(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "he")
    boot(pg, server)
    edit(pg, synth_png)
    pg.click("#tabL")
    pg.evaluate("window.__filmLab.FL.setLang('en')")
    pg.wait_for_timeout(300)
    assert pg.evaluate("window.__filmLab.S.mode") == "edit" and pg.evaluate("!!window.__filmLab.S.img")
    assert pg.evaluate(HEB_SCAN) == []
    names = pg.evaluate("[...document.querySelectorAll('#lookStrip .ep.he')].map(e=>e.textContent.trim())")
    assert "Summer 98" in names and "City night" in names
    pg.evaluate("window.__filmLab.FL.setLang('he')")
    pg.wait_for_timeout(300)
    names = pg.evaluate("[...document.querySelectorAll('#lookStrip .ep.he')].map(e=>e.textContent.trim())")
    assert "קיץ 98" in names
    assert not pg.errors, pg.errors
    ctx.close()


# ---------------------------------------------------------------- no Hebrew in English, no overflow in either

@pytest.mark.parametrize("w,h", PHONES)
def test_english_has_no_hebrew_and_no_overflow(browser, server, synth_png, w, h):
    ctx, pg = ctx_page(browser, "en", w, h)
    for name in states(pg, server, synth_png, "en"):
        assert pg.evaluate(HEB_SCAN) == [], name
        assert pg.evaluate("document.documentElement.dir") == "ltr", name
        assert pg.evaluate(OVERFLOW) == [], name
    assert not pg.errors, pg.errors
    ctx.close()


@pytest.mark.parametrize("w,h", PHONES)
def test_hebrew_no_overflow(browser, server, synth_png, w, h):
    ctx, pg = ctx_page(browser, "he", w, h)
    for name in states(pg, server, synth_png, "he"):
        assert pg.evaluate(OVERFLOW) == [], name
        assert pg.evaluate("document.documentElement.dir") == "rtl", name
    assert not pg.errors, pg.errors
    ctx.close()


@pytest.mark.parametrize("mode", ["neg", "collage"])
def test_english_strip_and_collage(browser, server, mode):
    ctx, pg = ctx_page(browser, "en", 360, 780)
    boot(pg, server)
    feed(pg, [png_variant(i) for i in range(4)])
    pg.wait_for_function("window.__filmLab.S.mode==='strip' && window.__filmLab.ST.photos.length===4 && !window.__filmLab.ST.busy", timeout=60000)
    pg.evaluate("s=>{const L=window.__filmLab; L.ST.style=s; L.syncStripUI();}", mode)
    pg.wait_for_timeout(300)
    assert pg.evaluate(HEB_SCAN) == []
    assert pg.evaluate(OVERFLOW) == []
    assert not pg.errors, pg.errors
    ctx.close()


@pytest.mark.parametrize("lang", LANGS)
def test_tour_text_and_card_order(browser, server, lang):
    ctx, pg = ctx_page(browser, lang, tour=True)
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.wait_for_function("document.getElementById('tourOv').classList.contains('show')", timeout=8000)
    pg.wait_for_timeout(500)
    if lang == "en":
        assert pg.evaluate(HEB_SCAN) == []
        assert "A darkroom in your pocket" in pg.inner_text("#tourOv")
    assert pg.evaluate(OVERFLOW) == []
    # the first card is at the start edge: left in English, right in Hebrew
    box = pg.evaluate("""()=>{ const c=document.querySelector('#tourCards > *'), r=c.getBoundingClientRect(); return [r.left,r.right,innerWidth]; }""")
    assert (box[0] >= -1 and box[0] < 60) if lang == "en" else (box[1] <= box[2] + 1 and box[1] > box[2] - 60), box
    pg.click("#tourNext") if pg.query_selector("#tourNext") else None
    assert not pg.errors, pg.errors
    ctx.close()


# ---------------------------------------------------------------- built-in look names, look codes

def test_builtin_look_names_in_english(browser, server):
    ctx, pg = ctx_page(browser, "en")
    boot(pg, server)
    names = pg.evaluate("window.__filmLab.FL.LOOKS.map(L=>window.__filmLab.FL.lookName(L))")
    assert names == ["Summer 98", "City night", "Disposable", "Instant moment", "Classic slide", "Street", "Portrait", "Slide", "Cinema", "Soft grey",
                     "Blue hour", "Mini card", "Everyday", "Soft B&W"]
    assert pg.evaluate("window.__filmLab.FL.LOOKS.every(L=>L.he&&L.en)")
    pg.evaluate("window.__filmLab.FL.setLang('he')")
    assert pg.evaluate("window.__filmLab.FL.lookName(window.__filmLab.FL.LOOKS[0])") == "קיץ 98"
    ctx.close()


def test_saved_look_names_stay_as_typed(browser, server):
    ctx, pg = ctx_page(browser, "he")
    boot(pg, server)
    pg.evaluate("""()=>{ const f=window.__filmLab; f.S.saved.push({id:'u1',he:'הלוק שלי',film:f.FILMS[0].slug,strength:80,grain:10,leak:0,dust:0,seed:3,frame:'none',date:false}); }""")
    for lang in ("en", "he"):
        pg.evaluate("l=>window.__filmLab.FL.setLang(l)", lang)
        assert pg.evaluate("window.__filmLab.FL.lookName(window.__filmLab.S.saved[0])") == "הלוק שלי"
    ctx.close()


def test_look_code_format_is_language_independent(browser, server):
    ctx, pg = ctx_page(browser, "he")
    boot(pg, server)
    js = """()=>{ const {FL,FILMS}=window.__filmLab; const L={he:'Soft',film:FILMS[0].slug,strength:80,grain:35,hal:40,leak:20,dust:10,seed:77,frame:'polaroid',date:true,dfmt:'classic',scan:'frontier',push:1};
      return FL.look.encode(L); }"""
    code_he = pg.evaluate(js)
    pg.evaluate("window.__filmLab.FL.setLang('en')")
    assert pg.evaluate(js) == code_he
    ctx.close()


@pytest.mark.parametrize("src,dst", [("he", "en"), ("en", "he")])
def test_look_code_made_in_one_language_imports_in_the_other(browser, server, src, dst):
    ctx, pg = ctx_page(browser, src)
    boot(pg, server)
    name = "לוק קיץ" if src == "he" else "Summer film"
    code = pg.evaluate("""n=>{ const {FL,FILMS}=window.__filmLab; return FL.look.encode({he:n,film:FILMS[1].slug,strength:66,grain:20,hal:10,leak:5,dust:0,seed:9,frame:'none',date:false}); }""", name)
    pg.evaluate("l=>window.__filmLab.FL.setLang(l)", dst)
    pg.evaluate("()=>window.__filmLab.openShare({tab:'import'})")
    pg.wait_for_selector("#shareOv.show")
    pg.fill("#shIn", code)
    pg.click("#shImport")
    pg.wait_for_function("window.__filmLab.S.saved.length===1")
    s = pg.evaluate("window.__filmLab.S.saved[0]")
    assert s["he"] == name and s["strength"] == 66 and s["seed"] == 9
    if dst == "en":
        assert pg.evaluate(HEB_SCAN.replace("document.body", "document.getElementById('shareOv')")) == [
            x for x in pg.evaluate(HEB_SCAN.replace("document.body", "document.getElementById('shareOv')")) if name in x]
    # a nameless code takes the default name of the language it is imported in
    assert not pg.errors, pg.errors
    ctx.close()


def test_import_status_messages_follow_language(browser, server):
    ctx, pg = ctx_page(browser, "en")
    boot(pg, server)
    pg.evaluate("window.__filmLab.openShare({tab:'import'})")
    pg.wait_for_selector("#shareOv.show")
    pg.fill("#shIn", "hello")
    pg.click("#shImport")
    t = pg.inner_text("#shStat")
    assert t and not HEB.search(t)
    pg.evaluate("window.__filmLab.FL.setLang('he')")
    pg.fill("#shIn", "hello")
    pg.click("#shImport")
    assert pg.inner_text("#shStat") == "זה לא קוד לוק של DVLP"
    ctx.close()


# ---------------------------------------------------------------- direction-specific behaviour

def test_arrow_keys_follow_reading_direction(browser, server, synth_png):
    """"Forward" is ArrowRight in English and ArrowLeft in Hebrew (the reels run right to left there)."""
    res = {}
    for lang in LANGS:
        for key in ("ArrowRight", "ArrowLeft"):
            ctx, pg = ctx_page(browser, lang)
            boot(pg, server)
            edit(pg, synth_png)
            start = pg.evaluate("window.__filmLab.S.film")
            pg.keyboard.press(key)
            pg.wait_for_timeout(400)
            res[(lang, key)] = pg.evaluate("window.__filmLab.S.film") - start
            ctx.close()
    assert res[("en", "ArrowRight")] == res[("he", "ArrowLeft")] and res[("en", "ArrowLeft")] == res[("he", "ArrowRight")], res
    assert res[("en", "ArrowRight")] > 0 > res[("en", "ArrowLeft")] or res[("en", "ArrowRight")] != res[("en", "ArrowLeft")], res


def test_ltr_overrides_mirror_the_chevrons_and_reel_start(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "en")
    boot(pg, server)
    edit(pg, synth_png)
    pg.click("#tabL")
    pg.wait_for_timeout(300)
    # the looks reel starts at its left edge in English
    first = pg.evaluate("""()=>{ const s=document.getElementById('lookStrip'), c=s.querySelector('.ep'), r=c.getBoundingClientRect(); return [r.left, innerWidth]; }""")
    assert first[0] < first[1] / 2, first
    assert pg.evaluate("getComputedStyle(document.documentElement).direction") == "ltr"
    ctx.close()


# ---------------------------------------------------------------- Hebrew only where it is allowed

ALLOWED = {
    "js/i18n.js",           # the dictionary
    "privacy.html",         # the published privacy policy is bilingual
    "films.json",           # film group names and the Hebrew vibes; each has an English counterpart (vibeEn / dictionary group.*)
}


def test_hebrew_text_lives_only_in_the_dictionary_and_data():
    bad = []
    for root, _, files in os.walk(WEB):
        for f in files:
            if not f.endswith((".html", ".js", ".json", ".css", ".txt", ".md")):
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, WEB).replace(os.sep, "/")
            if rel in ALLOWED:
                continue
            for n, line in enumerate(open(p, encoding="utf8").read().splitlines(), 1):
                if HEB.search(line):
                    if rel == "js/looks.js" and re.match(r"\s*\{id:'[\w-]+',he:'", line):     # built-in look names data
                        continue
                    bad.append("%s:%d: %s" % (rel, n, line.strip()[:80]))
    assert not bad, "\n".join(bad)


def test_every_builtin_look_has_an_english_name_and_every_film_an_english_vibe():
    import json
    js = open(os.path.join(WEB, "js", "looks.js"), encoding="utf8").read()
    ids = re.findall(r"\{id:'([\w-]+)',he:'([^']+)',en:'([^']+)'", js)
    assert len(ids) == len(re.findall(r"\{id:'b-", js)) == 14
    assert all(not HEB.search(en) for _, _, en in ids)
    films = json.load(open(os.path.join(WEB, "films.json"), encoding="utf8"))
    films = films["films"] if isinstance(films, dict) and "films" in films else films
    for f in films:
        assert f.get("vibeEn") and not HEB.search(f["vibeEn"]), f.get("slug")


def test_dictionary_has_both_languages_for_every_key():
    src = open(os.path.join(WEB, "js", "i18n.js"), encoding="utf8").read()
    entries = re.findall(r'^\s*"([\w.\-]+)":\[(".*"),(".*")\],?\s*$', src, re.M)
    assert len(entries) > 400
    import json
    for k, he, en in entries:
        he, en = json.loads(he), json.loads(en)
        assert k == "lang.he" or not HEB.search(en), k
        if k != "lang.he" and k not in ("lic.noticeEn", "roll.kind.single") and not k.startswith(("lic.", "brand")):
            assert en.strip() != "" and he.strip() != "", k
