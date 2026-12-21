"""0.1.12: scanner / push explanations that never overlap the pills, a compact export bar with icon buttons, Deep process ON by default
(with an indicator next to the film name), and a "developing" state for slow exports."""
import json

import pytest

from conftest import open_image
from test_v012 import SAVE_HOOK

L = "window.__filmLab"
WIDTHS = [(360, 740), (390, 844), (430, 932)]


def ctx_page(browser, lang="he", w=390, h=844, **k):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, has_touch=True, is_mobile=True, lang=lang, **k)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append("pageerror: %s" % e))
    pg.on("console", lambda m: pg.errors.append("console.error: %s" % m.text) if m.type == "error" else None)
    return ctx, pg


def ready(pg, server, png):
    open_image(pg, server, png)
    pg.wait_for_function("!window.__filmLab.DEV.on", timeout=20000)
    pg.wait_for_function("(()=>{const L=window.__filmLab;return ['kodak-portra-400','kodak-portra-160'].every(s=>L.hasDeep(L.FILMS.findIndex(f=>f.slug===s)));})()", timeout=30000)


def film(pg, slug):
    pg.evaluate("s=>{const L=window.__filmLab; L.setTab('films'); L.selectFilm(L.FILMS.findIndex(f=>f.slug===s));}", slug)


def film_group(pg):
    pg.evaluate("%s.openDock()" % L)
    pg.evaluate("%s.dockSel('film')" % L)
    pg.wait_for_selector("#scanBtn", state="visible")


# ---------------------------------------------------------------- 1. scanner / push helper text

BOX = """()=>{ const r=e=>{const b=document.querySelector(e).getBoundingClientRect(); return {t:b.top,b:b.bottom,l:b.left,r:b.right}; };
  return {scan:r('#scanBtn'),push:r('#pushBtn'),sd:r('#scanD'),pd:r('#pushD'),fine:document.querySelector('#scanFine').hidden?null:r('#scanFine'),panel:r('#dpanel'),vw:innerWidth}; }"""


@pytest.mark.parametrize("lang", ["en", "he"])
@pytest.mark.parametrize("w,h", WIDTHS)
def test_scanner_note_never_overlaps_the_pills(browser, server, synth_png, lang, w, h):
    ctx, pg = ctx_page(browser, lang, w, h)
    try:
        ready(pg, server, synth_png)
        film_group(pg)
        pg.click("#scanBtn")          # Frontier: the disclaimer line shows too
        pg.click("#pushBtn")
        pg.wait_for_timeout(300)
        b = pg.evaluate(BOX)
        pills_bottom = max(b["scan"]["b"], b["push"]["b"])
        assert b["sd"]["t"] >= pills_bottom - 0.5, b                  # the explanation starts below the pills
        assert b["pd"]["t"] >= b["sd"]["b"] - 0.5 and b["fine"]["t"] >= b["pd"]["b"] - 0.5, b      # and the lines do not sit on each other
        # nothing is cut: the pills and every line sit inside the visible part of the panel, and inside the screen
        for k in ("scan", "push", "sd", "pd", "fine"):
            assert b[k]["b"] <= b["panel"]["b"] + 1 and b[k]["t"] >= b["panel"]["t"] - 1, (k, b)
            assert b[k]["l"] >= -0.5 and b[k]["r"] <= b["vw"] + 0.5, (k, b)
        # the pills' labels are not clipped by anything
        assert pg.evaluate("()=>['scanBtn','pushBtn'].every(i=>{const e=document.getElementById(i); return e.scrollHeight<=e.clientHeight+1 && e.scrollWidth<=e.clientWidth+1;})")
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_scanner_note_follows_the_selection_and_is_honest(browser, server, synth_png):
    for lang, words in (("en", {"frontier": "Frontier", "noritsu": "Noritsu"}), ("he", {"frontier": "Frontier", "noritsu": "Noritsu"})):
        ctx, pg = ctx_page(browser, lang)
        try:
            ready(pg, server, synth_png)
            film_group(pg)
            seen = {}
            for want in ("none", "frontier", "noritsu"):
                while pg.evaluate("%s.S.scan" % L) != want:
                    pg.click("#scanBtn")
                seen[want] = pg.inner_text("#scanD").strip()
                if want != "none":
                    assert words[want] in seen[want]                       # each line names its option
                assert (pg.locator("#scanFine").is_visible()) == (want != "none")   # the "approximate" note only when a scanner style is on
            assert len(set(seen.values())) == 3, seen
            push = {}
            for want in (0, 1, 2, -1):
                while pg.evaluate("%s.S.push" % L) != want:
                    pg.click("#pushBtn")
                push[want] = pg.inner_text("#pushD").strip()
            assert len(set(push.values())) == 4, push
            assert not pg.errors, pg.errors
        finally:
            ctx.close()


def test_scanner_descriptions_match_the_code(browser, server, synth_png):
    """The words are based on what the tone step actually does: Frontier is punchier than neutral, Noritsu softer and lifted."""
    ctx, pg = ctx_page(browser, "en")
    try:
        ready(pg, server, synth_png)
        t = {}
        for sc in ("frontier", "noritsu"):
            pg.evaluate("s=>{const S=window.__filmLab.S; S.scan=s; S.push=0;}", sc)
            t[sc] = pg.evaluate("%s.toneArr()" % L)       # [k, sat, lift, r, g, b]
        assert t["frontier"][0] > 0 and t["frontier"][1] > 1 and t["frontier"][2] < 0      # more contrast, more colour, deeper blacks
        assert t["noritsu"][0] < 0 and t["noritsu"][1] < 1 and t["noritsu"][2] > 0         # gentler contrast, calmer colour, lifted shadows
        fr, no = pg.evaluate("()=>['scan.d.frontier','scan.d.noritsu'].map(k=>window.__filmLab.FL.t(k))")
        en = {"frontier": fr, "noritsu": no}
        assert "contrast" in en["frontier"] and "deeper blacks" in en["frontier"]
        assert "lifted shadows" in en["noritsu"] and "gentler contrast" in en["noritsu"]
    finally:
        ctx.close()


# ---------------------------------------------------------------- 2. the export bar

@pytest.mark.parametrize("lang", ["he", "en"])
def test_done_bar_fits_at_360_with_icon_buttons(browser, server, synth_png, lang):
    ctx, pg = ctx_page(browser, lang, 360, 740)
    try:
        ready(pg, server, synth_png)
        long_ = {"he": "3 שקופיות נשמרו בגלריה", "en": "3 slides saved to gallery"}[lang]
        for text in (pg.evaluate("l=>window.__filmLab.FL.t(l)", "save.gallery"), long_):
            pg.evaluate("""t=>{ window.DVLPNative={openSaved(){},shareSaved(){}}; window.__filmLab.showDone({blob:new Blob(['x']),filename:'a.jpg',uri:'content://x/1',text:t,dims:'4032×3024'}); }""", text)
            pg.wait_for_selector("#done.show")
            m = pg.evaluate("""()=>{ const q=s=>document.querySelector(s), R=e=>e.getBoundingClientRect(), d=R(q('#done')), dm=q('#done .dm');
              return {d:{l:d.left,r:d.right,t:d.top,b:d.bottom}, vw:innerWidth, txt:q('#doneTxt').textContent, dims:q('#doneDims').textContent,
                dmClipped:dm.scrollWidth>dm.clientWidth+1||dm.scrollHeight>dm.clientHeight+1, ellip:getComputedStyle(q('#doneTxt')).textOverflow, ws:getComputedStyle(q('#doneTxt')).whiteSpace,
                btns:['doneShare','doneOpen','doneX'].map(i=>{const e=q('#'+i),b=R(e); return {id:i,vis:!!b.width,l:b.left,r:b.right,w:b.width,h:b.height,al:e.getAttribute('aria-label'),ti:e.title,svg:!!e.querySelector('svg'),text:e.textContent.trim()};}),
                tb:(()=>{const b=R(q('#doneTxt')); return {l:b.left,r:b.right};})()}; }""")
            assert m["txt"] == text and m["dims"].strip().endswith("4032×3024"), m           # the whole message, never "Saved…"
            assert m["ellip"] != "ellipsis" and m["ws"] != "nowrap" and not m["dmClipped"], m
            for b in m["btns"]:
                assert b["vis"] and b["al"] and b["ti"] and b["svg"] and b["text"] == "", b      # icon buttons with an accessible name and a tooltip
                assert b["w"] >= 44 and b["h"] >= 44, b
                assert b["l"] >= -0.5 and b["r"] <= m["vw"] + 0.5, b
            assert m["btns"][0]["al"] == pg.evaluate("()=>window.__filmLab.FL.t('share')") and m["btns"][1]["al"] == pg.evaluate("()=>window.__filmLab.FL.t('done.openGallery')")
            assert m["tb"]["l"] >= -0.5 and m["tb"]["r"] <= m["vw"] + 0.5
            ordered = sorted([b for b in m["btns"]], key=lambda b: b["l"])
            for a, c in zip(ordered, ordered[1:]):
                assert a["r"] <= c["l"] + 0.5, (a, c)                                            # no button on top of another
            txt_r = (m["tb"]["l"], m["tb"]["r"])
            for b in m["btns"]:
                assert b["r"] <= txt_r[0] + 0.5 or b["l"] >= txt_r[1] - 0.5, (b, txt_r)         # and none on top of the message
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


# ---------------------------------------------------------------- 3. Deep process on by default

def test_deep_defaults_on_for_a_new_user_and_off_persists(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "he")
    try:
        ready(pg, server, synth_png)
        assert pg.evaluate("%s.S.deep" % L) is True
        film(pg, "kodak-portra-400")
        # the reel scrolls to the film; until it has settled, its scroll handler can still commit a neighbour: wait until the film has held for 700 ms
        pg.wait_for_function("""()=>{ const L=window.__filmLab,i=L.FILMS.findIndex(f=>f.slug==='kodak-portra-400'),w=window.__held=window.__held||{t:performance.now()};
            if(L.S.film!==i){ w.t=performance.now(); return false; } return performance.now()-w.t>700; }""", timeout=15000)
        assert pg.evaluate("%s.deepOn(%s.S.film)" % (L, L)) is True
        film_group(pg)
        assert pg.get_attribute("#deepSw", "aria-checked") == "true"
        pg.click("#deepSw")                                          # an explicit off ...
        assert pg.get_attribute("#deepSw", "aria-checked") == "false"
        stored = json.loads(pg.evaluate("()=>localStorage.getItem('dvlp.v1')"))
        assert stored["deep"] is False and stored["dm"] == 2
        pg.reload(wait_until="load")
        pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
        assert pg.evaluate("%s.S.deep" % L) is False                 # ... is kept after a restart
        assert pg.evaluate("%s.S.film===%s.FILMS.findIndex(f=>f.slug==='kodak-portra-400')" % (L, L))
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_prefs_saved_by_0111_migrate_to_on_once(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "he")
    try:
        # 0.1.11 wrote deep:false for everybody who never touched the switch (no marker): it cannot be told from an explicit off, so it becomes ON once
        ctx.add_init_script("try{ if(!localStorage.getItem('seeded')){ localStorage.setItem('seeded','1'); localStorage.setItem('dvlp.v1',JSON.stringify({film:'kodak-portra-400',strength:100,grain:25,hal:0,deep:false})); } }catch(e){}")
        open_image(pg, server, synth_png)
        assert pg.evaluate("%s.S.deep" % L) is True
        film_group(pg)
        pg.click("#deepSw")                                          # the user turns it off after the migration: now it is explicit
        pg.reload(wait_until="load")
        pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
        assert pg.evaluate("%s.S.deep" % L) is False
    finally:
        ctx.close()


def test_share_codes_without_the_flag_decode_as_off(browser, server, synth_png):
    """A code made before 0.1.11 (or with the switch off) has no Deep process flag: it keeps rendering as it did when it was shared (off),
    even though the default for the user's own edits is now on. A code made with it on carries the flag."""
    ctx, pg = ctx_page(browser, "en")
    try:
        ready(pg, server, synth_png)
        r = pg.evaluate("""()=>{ const F=window.__filmLab.FL, a=F.look.encode({he:'x',film:'kodak-portra-400',strength:100,grain:25,leak:0,dust:0,seed:1,frame:'none',date:false}),
            b=F.look.encode({he:'x',film:'kodak-portra-400',strength:100,grain:25,leak:0,dust:0,seed:1,frame:'none',date:false,deep:true}), S=window.__filmLab.FILMS.map(f=>f.slug);
          return {off:F.look.decodeEx(a,S).L, on:F.look.decodeEx(b,S).L}; }""")
        assert not r["off"].get("deep") and r["on"].get("deep") is True, r
        # applying the no-flag look on a Deep film switches it off for that look (as shared) ...
        pg.evaluate("""()=>{ const L=window.__filmLab; L.applyLook({id:'t1',he:'x',film:'kodak-portra-400',strength:100,grain:25},false,null,true); }""")
        assert pg.evaluate("%s.S.deep" % L) is False
        # ... but a look on a film without Deep process leaves the user's switch alone
        pg.evaluate("%s.S.deep=true" % L)
        pg.evaluate("""()=>{ const L=window.__filmLab; L.applyLook({id:'t2',he:'x',film:'ilford-hp5-plus-400',strength:100,grain:25},false,null,true); }""")
        assert pg.evaluate("%s.S.deep" % L) is True
    finally:
        ctx.close()


# ---------------------------------------------------------------- 3b. the indicator

IND = """()=>{ const L=window.__filmLab, q=s=>[...document.querySelectorAll(s)];
  return {strip:q('#reel .frame .ep.nmx .dpi').length, stripIn:q('#reel .frame.cur .ep.nmx .dpi').length, big:q('#curTi .dpi').length, all:q('.dpi').length,
    label:(q('.dpi')[0]||{getAttribute:()=>null}).getAttribute('aria-label'), vis:q('#reel .frame .ep.nmx .dpi').map(e=>{const b=e.getBoundingClientRect(); return b.width>0&&b.height>0;})}; }"""


@pytest.mark.parametrize("lang,label", [("he", "עיבוד עמוק פעיל"), ("en", "Deep process on")])
def test_indicator_only_when_deep_is_active_on_a_supported_film(browser, server, synth_png, lang, label):
    ctx, pg = ctx_page(browser, lang)
    try:
        ready(pg, server, synth_png)
        film(pg, "kodak-portra-160")
        pg.wait_for_timeout(300)
        r = pg.evaluate(IND)
        assert r["strip"] == 1 and r["big"] == 1 and r["label"] == label and all(r["vis"]), r      # the selected film's label under its thumbnail, and the big name
        assert pg.evaluate("()=>document.querySelector('#reel .frame .ep.nmx .dpi').closest('.frame').querySelector('.ep.nmx').textContent.trim().toUpperCase().includes('PORTRA')")
        film(pg, "ilford-hp5-plus-400")                                 # a film without deep data never shows it, whatever the switch says
        pg.wait_for_timeout(200)
        assert pg.evaluate("%s.S.deep" % L) is True
        r = pg.evaluate(IND)
        assert r["all"] == 0, r
        film(pg, "kodak-portra-400")
        film_group(pg)
        pg.click("#deepSw")                                              # switched off: gone
        pg.wait_for_timeout(200)
        assert pg.evaluate(IND)["all"] == 0
        pg.click("#deepSw")                                              # on again: back
        pg.wait_for_timeout(200)
        r = pg.evaluate(IND)
        assert r["strip"] == 1 and r["big"] == 1, r
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


# ---------------------------------------------------------------- 4. slow exports feel like developing

SAMPLE = """()=>{ window.__dev={max:0,seen:false,btn:false,t:[]}; const t0=performance.now();
  window.__devT=setInterval(()=>{ const d=document.getElementById('prDev'), cs=getComputedStyle(d), o=cs.display==='none'?0:parseFloat(cs.opacity); const sd=getComputedStyle(document.querySelector('#saveBtn .sdev'));
    if(o>window.__dev.max) window.__dev.max=o; if(o>.5&&!window.__dev.seen){ window.__dev.seen=true; window.__dev.at=Math.round(performance.now()-t0); } if(sd.display!=='none'&&parseFloat(sd.opacity)>.5) window.__dev.btn=true; },40); }"""


def run_export(pg, delay):
    pg.evaluate(SAVE_HOOK)
    pg.evaluate("d=>{ window.__dvlpExportDelay=d; window.__adds=0; const F=window.__filmLab.FL, o=F.addExif; F.addExif=function(){ window.__adds++; return o.apply(this,arguments); }; }", delay)
    pg.evaluate(SAMPLE)
    pg.click("#saveBtn")


def test_slow_export_shows_a_developing_state_and_blocks_double_taps(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "en")
    try:
        ready(pg, server, synth_png)
        run_export(pg, 3200)
        pg.wait_for_selector("#pr.busy", timeout=5000)
        assert pg.get_attribute("#saveBtn", "aria-busy") == "true" and pg.is_disabled("#saveBtn")
        pg.evaluate("()=>document.getElementById('saveBtn').click()")      # a second tap while exporting does nothing
        pg.wait_for_timeout(500)
        assert pg.evaluate("window.__dev.max") == 0, "the progress UI must not flash during the first second"
        pg.wait_for_function("window.__dev.seen", timeout=6000)
        assert pg.inner_text("#prDev").strip().startswith("Developing"), pg.inner_text("#prDev")
        assert pg.evaluate("()=>getComputedStyle(document.querySelector('#pr .paper canvas')).animationName") != "none"      # the print dims while it develops
        assert pg.evaluate("document.querySelector('#saveBtn .sdev').textContent.trim()") == "Developing…"
        assert pg.evaluate("window.__dev.btn") is True
        pg.wait_for_selector("#done.show", timeout=30000)
        assert pg.evaluate("window.__adds") == 1                           # exactly one export ran
        pg.wait_for_function("!document.getElementById('pr').classList.contains('show')", timeout=5000)
        assert pg.get_attribute("#saveBtn", "aria-busy") is None and not pg.is_disabled("#saveBtn")
        assert pg.evaluate("!document.getElementById('pr').classList.contains('busy')")
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_fast_export_never_flashes_the_progress_ui(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "en")
    try:
        ready(pg, server, synth_png)
        run_export(pg, 0)
        pg.wait_for_selector("#done.show", timeout=30000)
        # a normal export finishes inside the print animation; the developing state is delayed past it (>= 300 ms, 1 s on the first print)
        dev = pg.evaluate("window.__dev")
        if dev["seen"]:
            assert dev["at"] >= 300, dev                                    # only on a very slow machine, and never before the delay
        assert pg.evaluate("window.__adds") == 1
    finally:
        ctx.close()


def test_developing_state_respects_reduced_motion(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "he", reduced_motion="reduce")
    try:
        ready(pg, server, synth_png)
        run_export(pg, 2500)
        pg.wait_for_selector("#pr.busy", timeout=5000)
        pg.wait_for_function("window.__dev.seen", timeout=6000)
        assert pg.evaluate("window.__dev.at") >= 300
        names = pg.evaluate("()=>[getComputedStyle(document.querySelector('#pr .pbar b')).animationName, getComputedStyle(document.querySelector('#pr .paper canvas')).animationName]")
        assert names[0] == "none" and "devbreathe" not in names[1], names          # no moving fill, no pulsing
        assert pg.inner_text("#prDev").strip().startswith("מפתח")
        pg.wait_for_selector("#done.show", timeout=30000)
    finally:
        ctx.close()


# ---------------------------------------------------------------- 5. frame tiles

def frame_group(pg):
    pg.evaluate("%s.openDock()" % L)
    pg.evaluate("%s.dockSel('print')" % L)
    pg.wait_for_selector(".fseg", state="visible")
    pg.wait_for_function("document.querySelectorAll('.fseg canvas.ok').length===6", timeout=15000)


HASH = "()=>[...document.querySelectorAll('.fseg button')].map(b=>{const c=b.querySelector('canvas'); return c.width+'x'+c.height+':'+c.toDataURL().length+':'+c.toDataURL().slice(-60);})"


def test_frame_tiles_render_and_select(browser, server, synth_png):
    ctx, pg = ctx_page(browser, "en")
    try:
        ready(pg, server, synth_png)
        frame_group(pg)
        r = pg.evaluate("""()=>[...document.querySelectorAll('.fseg button')].map(b=>({f:b.dataset.f,role:b.getAttribute('role'),al:b.getAttribute('aria-label'),lbl:b.querySelector('.fl').textContent,
          cw:b.querySelector('canvas').width,ch:b.querySelector('canvas').height,px:(()=>{const c=b.querySelector('canvas'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i]+d[i+1]+d[i+2]>30)n++;return n;})()}))""")
        assert [x["f"] for x in r] == ["none", "neg35", "polaroid", "instax", "print", "pan"]
        assert [x["lbl"] for x in r] == ["None", "35 mm", "Instant", "Mini", "Border", "Pano"]
        assert all(x["role"] == "radio" and x["al"] and x["px"] > 200 for x in r), r        # a real picture in every tile
        assert len({(x["cw"], x["ch"]) for x in r}) >= 4, r                                  # each frame has its own shape
        assert pg.get_attribute('.fseg [data-f="none"]', "aria-checked") == "true"
        pg.click('.fseg [data-f="print"]')
        assert pg.evaluate("%s.S.fx.frame" % L) == "print"
        assert pg.get_attribute('.fseg [data-f="print"]', "aria-checked") == "true" and pg.get_attribute('.fseg [data-f="none"]', "aria-checked") == "false"
        # the date stamp shows in the previews once it is on (a PNG has no capture date, so give the photo one the way a JPEG's EXIF would)
        pg.evaluate("()=>{ const f=window.__filmLab; f.S.fx.dateStr='2024-05-17'; f.syncDock(); }")
        before = pg.evaluate(HASH)
        pg.click("#dateSw")
        pg.wait_for_function("(b=>JSON.stringify([...document.querySelectorAll('.fseg button')].map(b=>{const c=b.querySelector('canvas'); return c.width+'x'+c.height+':'+c.toDataURL().length+':'+c.toDataURL().slice(-60);}))!==b)(%s)" % json.dumps(json.dumps(before)), timeout=10000)
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


@pytest.mark.parametrize("lang", ["he", "en"])
def test_frame_tiles_do_not_overlap_at_360(browser, server, synth_png, lang):
    ctx, pg = ctx_page(browser, lang, 360, 740)
    try:
        ready(pg, server, synth_png)
        frame_group(pg)
        m = pg.evaluate("""()=>{ const R=e=>{const b=e.getBoundingClientRect(); return {l:b.left,r:b.right,t:b.top,b:b.bottom};}, row=document.querySelector('.fseg');
          return {row:R(row), scroll:row.scrollWidth>row.clientWidth, vw:innerWidth, sw:R(document.getElementById('dateSw')), panel:R(document.getElementById('dpanel')),
            tiles:[...row.querySelectorAll('button')].map(b=>({b:R(b),fth:R(b.querySelector('.fth')),cv:R(b.querySelector('canvas')),lbl:R(b.querySelector('.fl')),lclip:b.querySelector('.fl').scrollWidth>b.querySelector('.fl').clientWidth+1}))}; }""")
        assert m["scroll"] and m["row"]["l"] >= -0.5 and m["row"]["r"] <= m["vw"] + 0.5
        t = sorted(m["tiles"], key=lambda x: x["b"]["l"])
        for a, c in zip(t, t[1:]):
            assert a["b"]["r"] <= c["b"]["l"] + 0.5
        for x in t:
            assert not x["lclip"], x                                               # labels are never cut
            assert x["cv"]["l"] >= x["fth"]["l"] - 0.5 and x["cv"]["r"] <= x["fth"]["r"] + 0.5 and x["cv"]["t"] >= x["fth"]["t"] - 0.5 and x["cv"]["b"] <= x["fth"]["b"] + 0.5
            assert x["lbl"]["t"] >= x["fth"]["b"] - 0.5 and x["lbl"]["b"] <= x["b"]["b"] + 0.5   # the label sits under the picture, inside the tile
        assert m["sw"]["t"] >= max(x["b"]["b"] for x in t) - 0.5                       # the date stamp row starts below the tiles
        assert not pg.errors, pg.errors
    finally:
        ctx.close()
