"""0.1.4: the settings sheet is a grouped settings screen: sticky header with a close button, rows with icon + label + description + trailing control,
groups (looks, roll, app, backup, info, danger zone), inline confirmation for destructive actions, everything still reachable."""
import os, re

import pytest

from conftest import ROOT

SEED = """async()=>{ const L=window.__filmLab; await L.FL.roll.clear(false);
 for(let i=0;i<3;i++){ const c=document.createElement('canvas');c.width=192;c.height=128;const x=c.getContext('2d');x.fillStyle=['#d9687a','#2d5c6b','#c8722f'][i];x.fillRect(0,0,192,128);
  const th=await new Promise(r=>c.toBlob(r,'image/jpeg',.8));
  await L.FL.roll.add({id:'e'+i,t:Date.now()-i*1000,seq:i+1,kind:'single',n:1,name:'n'+i,film:'kodak-portra-400',filmName:'Kodak Portra 400',recipe:{film:'kodak-portra-400',seed:i},code:'',thumb:th,tw:192,th:128,tsz:th.size,hash:'h'+i,hasSrc:true,srcRaw:false,demo:false},
    {hash:'h'+i,blob:new Blob([new Uint8Array(100000)]),name:'n',type:'image/jpeg',lastModified:0,size:100000}); }
 await L.rollRefresh(); }"""
SHOWN = "document.getElementById('rollSetOv').classList.contains('show')"
GROUPS = ["לוקים", "הגליל", "האפליקציה", "גיבוי", "מידע", "אזור מסוכן"]


def boot(browser, server, w, h, reduced=False, seed=True):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, has_touch=w < 900, is_mobile=w < 900,
                              reduced_motion="reduce" if reduced else "no-preference")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append("pageerror: %s" % e))
    pg.goto(server, wait_until="load")
    ready(pg)
    if seed:
        pg.evaluate(SEED)
    pg.wait_for_timeout(700)
    return ctx, pg


def ready(pg):
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.wait_for_function("window.__filmLab.ROLL.on===true", timeout=15000)


def open_sheet(pg):
    pg.click("#rollSetBtn")
    pg.wait_for_function(SHOWN)
    pg.wait_for_timeout(450)


def lum(c):
    def f(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)


def rgb(s):
    m = re.findall(r"[\d.]+", s)
    return [float(x) for x in m[:3]], (float(m[3]) if len(m) > 3 else 1.0)


@pytest.mark.parametrize("w,h", [(360, 640), (412, 915)])
def test_header_and_close_visible_without_scrolling(browser, server, w, h):
    ctx, pg = boot(browser, server, w, h)
    try:
        open_sheet(pg)
        r = pg.evaluate("()=>{const b=s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.top,r.bottom,r.left,r.right,r.width,r.height]};return {h:b('.seth'),x:b('#rsClose'),t:b('#rsTitle'),p:b('.setp')}}")
        assert pg.inner_text("#rsTitle") == "הגדרות"
        assert pg.is_visible("#rsClose")
        assert r["x"][4] >= 44 and r["x"][5] >= 44, r
        assert r["h"][0] >= 0 and r["x"][1] <= h and r["x"][3] <= w and r["x"][2] >= 0, r
        assert r["p"][5] >= h - 1, "full height on phones"
        top0 = r["h"][0]
        # scroll the body to the bottom: the header stays where it is and the close button still works
        pg.evaluate("()=>{const b=document.getElementById('setBody');b.scrollTop=b.scrollHeight}")
        pg.wait_for_timeout(200)
        assert pg.evaluate("()=>document.getElementById('setBody').scrollTop") > 100
        assert pg.evaluate("()=>document.querySelector('.seth').getBoundingClientRect().top") == top0
        pg.click("#rsClose")
        pg.wait_for_function("!" + SHOWN)
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_sheet_opens_from_home_and_both_buttons(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        assert pg.evaluate("()=>window.__filmLab.S.mode") == "home"
        open_sheet(pg)
        pg.click("#rsClose"); pg.wait_for_function("!" + SHOWN)
        pg.evaluate("()=>window.__filmLab.openRollAll()")
        pg.wait_for_selector("#rollOv.show"); pg.wait_for_timeout(450)
        pg.click("#rollSet2"); pg.wait_for_function(SHOWN)
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


@pytest.mark.parametrize("w,h", [(360, 640), (412, 915)])
def test_groups_order_rows_height_no_overflow(browser, server, w, h):
    ctx, pg = boot(browser, server, w, h)
    try:
        open_sheet(pg)
        heads = pg.evaluate("()=>[...document.querySelectorAll('#setBody .sgh')].map(e=>e.textContent)")
        assert heads == GROUPS, heads
        # groups stack in that order, each with a rounded container
        ys = pg.evaluate("()=>[...document.querySelectorAll('#setBody .sg')].map(e=>e.getBoundingClientRect().top+document.getElementById('setBody').scrollTop)")
        assert ys == sorted(ys)
        assert pg.evaluate("()=>[...document.querySelectorAll('#setBody .sgc')].every(e=>parseFloat(getComputedStyle(e).borderRadius)>=12)")
        ids = ["hImport", "rsStor", "hapRow", "devSwapSet", "hTour", "hBackup", "hLic", "hPriv", "hVerRow", "rsClearSrc", "rsClearAll"]
        for i in ids:
            assert pg.evaluate("i=>!!document.getElementById(i)&&!document.getElementById(i).hidden", i), i
        assert pg.evaluate("()=>[...document.querySelectorAll('#sgRoll .srow[data-k]')].map(e=>e.dataset.k)") == ["src", "raw", "xmp"]
        # every visible row is at least 56px tall and starts with a 20-22px icon (not the storage meter row, which has its own icon)
        rows = pg.evaluate("()=>[...document.querySelectorAll('.srow')].filter(e=>e.offsetParent).map(e=>({id:e.id||e.dataset.k,h:e.getBoundingClientRect().height,ic:e.querySelector('.si').getBoundingClientRect().width,w:e.getBoundingClientRect().width}))")
        assert len(rows) >= 11
        for r in rows:
            assert r["h"] >= 56, r
            assert 20 <= r["ic"] <= 22, r
        # trailing control on the left, icon on the right (RTL); chevrons point left
        g = pg.evaluate("()=>{const r=document.getElementById('hBackup'),i=r.querySelector('.si').getBoundingClientRect(),c=r.querySelector('.sc').getBoundingClientRect();return {i:i.left,c:c.left}}")
        assert g["c"] < g["i"], g
        t = pg.evaluate("()=>{const r=document.querySelector('.srow[data-k=src]'),i=r.querySelector('.si').getBoundingClientRect(),c=r.querySelector('.stg').getBoundingClientRect();return {i:i.left,c:c.left}}")
        assert t["c"] < t["i"], t
        # no horizontal overflow, also with a confirmation open
        pg.click("#rsClearAll"); pg.wait_for_timeout(450)
        o = pg.evaluate("()=>{const b=document.getElementById('setBody');return {b:b.scrollWidth-b.clientWidth,d:document.documentElement.scrollWidth-innerWidth,o:document.getElementById('rollSetOv').scrollWidth-innerWidth}}")
        assert o["b"] <= 0 and o["d"] <= 0 and o["o"] <= 0, o
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_desktop_centred_panel(browser, server):
    ctx, pg = boot(browser, server, 1280, 800)
    try:
        open_sheet(pg)
        r = pg.evaluate("()=>{const r=document.querySelector('.setp').getBoundingClientRect();return {w:r.width,l:r.left,r:innerWidth-r.right,t:r.top,b:innerHeight-r.bottom}}")
        assert r["w"] <= 521 and abs(r["l"] - r["r"]) <= 1 and r["t"] >= 0 and r["b"] >= 0, r
        assert pg.is_visible("#rsClose")
    finally:
        ctx.close()


def test_storage_meter_with_three_entries(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        open_sheet(pg)
        pg.wait_for_function("document.getElementById('rsCount').textContent==='3'")
        assert pg.inner_text("#rsSum").startswith("3 הדפסות")
        assert "ק״ב" in pg.inner_text("#rsUsed") or "מ״ב" in pg.inner_text("#rsUsed")
        assert pg.inner_text("#rsSrc") == "3"
        assert "מ״ב" in pg.inner_text("#rsCap")
        assert pg.evaluate("()=>document.getElementById('rsBar').style.transform").startswith("scaleX(")
    finally:
        ctx.close()


def test_links_open_their_targets(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        for opener, target, probe in [("hImport", "shareOv", "#shIn"), ("hBackup", "bkOv", "#bkSave"), ("hLic", "licOv", "#licClose")]:
            open_sheet(pg)
            pg.click("#" + opener)
            pg.wait_for_selector("#%s.show" % target)
            assert pg.is_visible(probe), probe
            assert not pg.evaluate("()=>" + SHOWN.replace("document", "document"))
            pg.go_back(); pg.wait_for_function("t=>!document.getElementById(t).classList.contains('show')", arg=target)
        open_sheet(pg)
        pg.click("#hTour"); pg.wait_for_selector("#tourOv.show")
        pg.evaluate("()=>history.back()"); pg.wait_for_function("!document.getElementById('tourOv').classList.contains('show')")
        # the privacy policy: shipped with the web build, opened outside the app (the APK hands every other host to the system browser)
        open_sheet(pg)
        a = pg.evaluate("()=>{const a=document.getElementById('hPriv');return {tag:a.tagName,href:a.href,t:a.target,rel:a.rel,u:FL.credits.PRIVACY_URL}}")
        assert a["tag"] == "A" and a["href"] == a["u"] and a["href"].endswith("/DVLP/privacy.html") and a["t"] == "_blank" and "noopener" in a["rel"], a
        assert os.path.isfile(os.path.join(ROOT, "dist/pwa/privacy.html"))
        kt = open(os.path.join(ROOT, "app/src/main/java/com/eladkaufman/dvlp/MainActivity.kt"), encoding="utf-8").read()
        assert "Intent.ACTION_VIEW, request.url" in kt
        # the install row only exists when the browser offers it
        assert pg.is_hidden("#hInstall")
        v = pg.inner_text("#hVer")
        assert v.startswith("גרסה " + open(os.path.join(ROOT, "VERSION")).read().strip()), v
        assert pg.evaluate("()=>document.getElementById('hVerRow').tagName") == "DIV"   # not tappable
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_toggles_persist_after_reload(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        open_sheet(pg)
        sel = {"src": "#sgRoll .srow[data-k=src]", "raw": "#sgRoll .srow[data-k=raw]", "xmp": "#sgRoll .srow[data-k=xmp]", "dev": "#devSwapSet"}
        before = {k: pg.get_attribute(s, "aria-checked") for k, s in sel.items()}
        assert before == {"src": "true", "raw": "false", "xmp": "true", "dev": "false"}, before
        for s in sel.values():
            pg.click(s)
        pg.click('#hapSeg button[data-h="med"]')
        after = {k: pg.get_attribute(s, "aria-checked") for k, s in sel.items()}
        assert after == {"src": "false", "raw": "true", "xmp": "false", "dev": "true"}, after
        pg.reload(wait_until="load"); ready(pg); pg.wait_for_timeout(500)
        open_sheet(pg)
        assert {k: pg.get_attribute(s, "aria-checked") for k, s in sel.items()} == after
        assert pg.get_attribute('#hapSeg button[data-h="med"]', "aria-checked") == "true"
        assert pg.evaluate("()=>[FL.roll.cfg().src,FL.roll.cfg().raw,FL.roll.cfg().xmp,window.__filmLab.S.devAnim]") == [False, True, False, True]
        # and back
        for s in sel.values():
            pg.click(s)
        assert {k: pg.get_attribute(s, "aria-checked") for k, s in sel.items()} == before
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_toggle_knob_animates(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        open_sheet(pg)
        d = pg.evaluate("()=>{const t=document.querySelector('#devSwapSet .stg');return {k:getComputedStyle(t,'::after').transitionDuration,p:getComputedStyle(t,'::after').transitionProperty,x:getComputedStyle(document.getElementById('cfAll')).transitionDuration}}")
        assert d["k"].split(",")[0].strip() == "0.12s" and "transform" in d["p"], d
        assert d["x"].split(",")[0].strip() == "0.2s", d
    finally:
        ctx.close()
    ctx, pg = boot(browser, server, 412, 915, reduced=True)
    try:
        open_sheet(pg)
        d = pg.evaluate("()=>{const t=document.querySelector('#devSwapSet .stg');return {k:getComputedStyle(t,'::after').transitionDuration,x:getComputedStyle(document.getElementById('cfAll')).transitionDuration}}")
        assert float(d["k"].split(",")[0].replace("s", "")) <= 0.01, d
        assert d["x"] in ("0s", "none", "0s, 0s"), d
        pg.click("#rsClearAll")
        pg.wait_for_function("()=>document.getElementById('cfAll').getBoundingClientRect().height>60", timeout=1000)   # instant
    finally:
        ctx.close()


def test_danger_zone_needs_confirmation(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        open_sheet(pg)
        n = lambda: pg.evaluate("()=>window.__filmLab.FL.roll.list().then(a=>[a.length,a.filter(e=>e.hasSrc).length])")
        assert n() == [3, 3]
        # collapsed: the confirmation is not visible and not focusable
        assert pg.is_hidden("#rsAllYes") and pg.evaluate("()=>document.getElementById('cfAll').inert")
        # one tap on "empty the roll" changes nothing and asks
        pg.click("#rsClearAll"); pg.wait_for_selector("#cfAll.open"); pg.wait_for_timeout(450)
        assert n() == [3, 3]
        assert pg.get_attribute("#rsClearAll", "aria-expanded") == "true"
        assert "למחוק את כל הגליל? פעולה זו לא ניתנת לביטול" in pg.inner_text("#cfAll")
        assert pg.is_visible("#rsAllYes") and pg.is_visible("#rsAllNo")
        assert pg.evaluate("()=>document.getElementById('rsAllYes').getBoundingClientRect().height") >= 44
        # cancel collapses, still nothing deleted
        pg.click("#rsAllNo"); pg.wait_for_function("!document.getElementById('cfAll').classList.contains('open')")
        pg.wait_for_timeout(450)
        assert pg.is_hidden("#rsAllYes") and n() == [3, 3] and pg.get_attribute("#rsClearAll", "aria-expanded") == "false"
        # opening one confirmation closes the other
        pg.click("#rsClearSrc"); pg.wait_for_selector("#cfSrc.open")
        pg.click("#rsClearAll"); pg.wait_for_selector("#cfAll.open")
        assert not pg.evaluate("()=>document.getElementById('cfSrc').classList.contains('open')")
        # sources only: entries and settings stay, the stored originals go
        pg.click("#rsClearSrc"); pg.wait_for_selector("#cfSrc.open"); pg.wait_for_timeout(450)
        assert "המקורות" in pg.inner_text("#cfSrc")
        pg.click("#rsSrcYes")
        pg.wait_for_function("document.getElementById('rsSrc').textContent==='0'")
        assert n() == [3, 0]
        assert "המקורות נמחקו" in pg.inner_text("#rsStat")
        assert not pg.evaluate("()=>document.getElementById('cfSrc').classList.contains('open')")
        # whole roll
        pg.click("#rsClearAll"); pg.wait_for_selector("#cfAll.open"); pg.wait_for_timeout(450)
        pg.click("#rsAllYes")
        pg.wait_for_function("document.getElementById('rsCount').textContent==='0'")
        assert n() == [0, 0]
        assert pg.inner_text("#rsStat") == "הגליל התרוקן"
        assert pg.evaluate("()=>window.__filmLab.ROLL.entries.length") == 0
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_roll_groups_hidden_when_storage_unavailable(browser, server):
    ctx, pg = boot(browser, server, 412, 915, seed=False)
    try:
        pg.evaluate("()=>{window.__filmLab.ROLL.on=false}")
        open_sheet(pg)
        assert pg.is_hidden("#sgRoll") and pg.is_hidden("#sgDanger")
        assert pg.evaluate("()=>[...document.querySelectorAll('#setBody .sgh')].filter(e=>e.offsetParent).map(e=>e.textContent)") == ["לוקים", "האפליקציה", "גיבוי", "מידע"]
    finally:
        ctx.close()


def test_install_row_when_offered(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        pg.evaluate("()=>{window.__dvlpInstallEvt={prompt(){},userChoice:Promise.resolve({})};window.dispatchEvent(new Event('dvlp-install-ready'));}")
        open_sheet(pg)
        assert pg.is_visible("#hInstall") and "התקנה כאפליקציה" in pg.inner_text("#hInstall")
    finally:
        ctx.close()


def test_back_closes_the_sheet(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        open_sheet(pg)
        pg.go_back(); pg.wait_for_function("!" + SHOWN)
        assert pg.evaluate("()=>window.__filmLab.S.mode") == "home"
        # with a confirmation open Back still closes the whole sheet
        open_sheet(pg)
        pg.click("#rsClearAll"); pg.wait_for_selector("#cfAll.open")
        pg.go_back(); pg.wait_for_function("!" + SHOWN)
        open_sheet(pg)
        assert not pg.evaluate("()=>document.getElementById('cfAll').classList.contains('open')"), "reopens collapsed"
    finally:
        ctx.close()


def test_contrast_of_labels_and_descriptions(browser, server):
    ctx, pg = boot(browser, server, 412, 915)
    try:
        open_sheet(pg)
        pg.click("#rsClearAll"); pg.wait_for_selector("#cfAll.open"); pg.wait_for_timeout(450)
        els = pg.evaluate("""()=>{const out=[];
          const bgOf=e=>{ for(let n=e;n;n=n.parentElement){ const c=getComputedStyle(n).backgroundColor; if(c&&c!=='rgba(0, 0, 0, 0)'&&c!=='transparent') return c; } return 'rgb(8,7,6)'; };
          for(const e of document.querySelectorAll('#rollSetOv .sl,#rollSetOv .sd,#rollSetOv .sgh,#rollSetOv .scq,#rollSetOv .sst,#rollSetOv .pill,#rollSetOv .seg button,#rollSetOv h2')){
            if(!e.offsetParent&&e.tagName!=='H2') continue; const cs=getComputedStyle(e);
            out.push({t:e.textContent.slice(0,24),c:cs.color,b:bgOf(e),fs:parseFloat(cs.fontSize),cls:e.className}); }
          return out;}""")
        assert len(els) > 25
        worst = 99
        for e in els:
            fg, _ = rgb(e["c"]); bg, _ = rgb(e["b"])
            r = ratio(fg, bg)
            worst = min(worst, r)
            assert r >= 4.5, (e, r)
        sizes = {e["cls"].split()[0] if e["cls"] else "": e["fs"] for e in els}
        assert sizes["sl"] == 16 and sizes["sd"] == 13 and sizes["sgh"] == 13, sizes
    finally:
        ctx.close()
