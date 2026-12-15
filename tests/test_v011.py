"""0.1.1: the home screen is the buttons: a big film-frame primary tile, three secondary tiles, a sample pill and the roll. No before/after demo any more."""
import pytest

from test_v141 import home

SIZES = [(360, 780), (390, 844), (412, 915)]
RECT = """s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return [r.top,r.bottom,r.left,r.right,r.width,r.height];}"""
TILES = ["#hOpen", "#hStrip", "#hCollage", "#hBatch", "#hDemo"]


@pytest.mark.parametrize("w,h", SIZES)
@pytest.mark.parametrize("fill", [False, True])
def test_no_scroll_everything_in_view(browser, server, w, h, fill):
    ctx, pg = home(browser, server, w, h, fill)
    try:
        m = pg.evaluate("()=>({sh:document.documentElement.scrollHeight,ih:innerHeight,sw:document.documentElement.scrollWidth,iw:innerWidth,hs:home.scrollHeight,hc:home.clientHeight})")
        assert m["sh"] <= m["ih"] and m["sw"] <= m["iw"] + 1 and m["hs"] <= m["hc"] + 1, m
        for s in TILES + ["#roll .rtop", "#rollSetBtn", "#rollStrip .rf[data-id]" if fill else "#rollEmpty"]:
            b = pg.evaluate(RECT, s)
            assert b and b[0] >= 0 and b[1] <= h and b[2] >= 0 and b[3] <= w, (s, b)
    finally:
        ctx.close()


def test_sizes(browser, server):
    ctx, pg = home(browser, server, 412, 915, True)
    try:
        assert pg.evaluate(RECT, "#hOpen")[5] >= 150
        for s in ["#hStrip", "#hCollage", "#hBatch"]:
            b = pg.evaluate(RECT, s)
            assert b[5] >= 96 and b[4] >= 48, (s, b)
        assert pg.evaluate(RECT, "#hDemo")[5] >= 48
        for s in ["#rollSetBtn"]:
            b = pg.evaluate(RECT, s); assert b[4] >= 44 and b[5] >= 44
    finally:
        ctx.close()


def test_hero_is_gone(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        assert pg.evaluate("()=>['hba','hbaCv','hdiv','hbaCap','hbaNext'].every(i=>!document.getElementById(i))")
        assert pg.evaluate("()=>!document.querySelector('#home .hhero,#home .hba,#home .hcap,#home .hl,#home .hdiv')")
        assert pg.evaluate("()=>typeof renderHome==='undefined'&&typeof nextHomeLook==='undefined'&&typeof HB==='undefined'&&typeof HERO_IMGS==='undefined'&&!window.__filmLab.renderHome&&!window.__filmLab.nextHomeLook")
        t = pg.inner_text("#home")
        assert "לפני" not in t and "לוק הבא" not in t
        # no frames are scheduled by the home screen: rAF stays unused while idle
        pg.evaluate("()=>{window.__raf=0;const o=window.requestAnimationFrame;window.requestAnimationFrame=f=>{window.__raf++;return o(f)};}")
        pg.wait_for_timeout(800)
        assert pg.evaluate("()=>window.__raf") <= 2
    finally:
        ctx.close()


def test_tiles_open_their_features(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        pg.evaluate("()=>{window.__clicks=[];for(const id of ['file','fileMulti','fileBatch']){const e=document.getElementById(id);e.click=()=>window.__clicks.push(id);}}")
        pg.click("#hOpen")
        assert pg.evaluate("()=>window.__clicks") == ["file"]
        pg.click("#hBatch")
        assert pg.evaluate("()=>window.__clicks") == ["file", "fileBatch"]
        pg.click("#hStrip")
        assert pg.evaluate("()=>window.__clicks.at(-1)") == "fileMulti" and pg.evaluate("()=>__filmLab.S.mode") == "strip"
        assert pg.evaluate("()=>__filmLab.ST.style") != "collage"
        pg.evaluate("()=>__filmLab.goHome()")
        pg.click("#hCollage")
        assert pg.evaluate("()=>window.__clicks.at(-1)") == "fileMulti" and pg.evaluate("()=>__filmLab.S.mode+'/'+__filmLab.ST.style") == "strip/collage"
        pg.evaluate("()=>__filmLab.goHome()")
        pg.click("#hDemo")
        pg.wait_for_function("__filmLab.S.mode==='edit' && __filmLab.S.img", timeout=30000)
    finally:
        ctx.close()


def test_aria_labels_include_hints(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        want = {"hOpen": "JPEG", "hStrip": "2 עד 6", "hCollage": "כמה תמונות", "hBatch": "לוק אחד", "hDemo": "דוגמה"}
        for i, t in want.items():
            assert pg.evaluate("i=>document.getElementById(i).tagName", i) == "BUTTON"
            assert t in pg.evaluate("i=>document.getElementById(i).getAttribute('aria-label')", i), i
    finally:
        ctx.close()


LUM = """(()=>{const lin=c=>{c/=255;return c<=.03928?c/12.92:Math.pow((c+.055)/1.055,2.4)};
 const rgb=s=>{const m=s.match(/[\\d.]+/g).map(Number);return {c:m.slice(0,3),a:m.length>3?m[3]:1}};
 const L=c=>.2126*lin(c[0])+.7152*lin(c[1])+.0722*lin(c[2]);
 const over=(f,b)=>f.c.map((v,i)=>v*f.a+b[i]*(1-f.a));
 const cr=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
 const first=s=>{const m=s.match(/rgba?\\([^)]*\\)/);return rgb(m[0])};
 const bgOf=e=>{ // the lightest stop of the gradient is the worst case for dark text, the darkest for light text
   const g=getComputedStyle(e).backgroundImage, st=g.match(/rgba?\\([^)]*\\)/g).map(rgb).map(x=>x.c); return st; };
 const out={};
 const p=document.getElementById('hOpen'), pl=p.querySelector('.ptx b'), ps=p.querySelector('.ptx span');
 const pb=bgOf(p); out.p=Math.min(...pb.flatMap(b=>[pl,ps].map(t=>cr(first(getComputedStyle(t).color).c,b))));
 const s=document.getElementById('hStrip'), sl=s.querySelector('b'), sh=s.querySelector('.sh'), sb=bgOf(s);
 out.sl=Math.min(...sb.map(b=>cr(first(getComputedStyle(sl).color).c,b))); out.sh=Math.min(...sb.map(b=>cr(first(getComputedStyle(sh).color).c,b)));
 const d=document.getElementById('hDemo'); out.d=cr(first(getComputedStyle(d).color).c,[13,11,10]);
 return out;})()"""


def test_contrast(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        r = pg.evaluate(LUM)
        for k, v in r.items():
            assert v >= 4.5, (k, v, r)
    finally:
        ctx.close()


def test_press_and_focus_states(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        for s in ["#hOpen", "#hStrip", "#hDemo"]:
            b = pg.locator(s).bounding_box()
            pg.mouse.move(b["x"] + 20, b["y"] + 20); pg.mouse.down(); pg.wait_for_timeout(250)
            tr = pg.evaluate("s=>getComputedStyle(document.querySelector(s)).transform", s)
            pg.mouse.move(2, 2); pg.mouse.up()
            assert tr.startswith("matrix(0.97"), (s, tr)
        pg.keyboard.press("Tab")
        assert pg.evaluate("()=>document.activeElement.tagName")
    finally:
        ctx.close()


def test_desktop_two_columns_no_scroll(browser, server):
    ctx, pg = home(browser, server, 1280, 800, True)
    try:
        assert pg.evaluate("()=>document.documentElement.scrollHeight<=innerHeight")
        a, r = pg.evaluate(RECT, "#hOpen"), pg.evaluate(RECT, "#roll")
        assert r[3] < a[2] and a[5] >= 150
    finally:
        ctx.close()
