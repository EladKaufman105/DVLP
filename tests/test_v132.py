"""1.3.2: constant stage, nothing overflowing, no auto frame, no group cells in the reel, haptics, fonts."""
import io, json, pytest
from conftest import open_image, CHROMIUM_ARGS, synthetic_image

VPS = [(360, 780), (390, 844), (412, 915)]
STAGE = "()=>{const r=document.getElementById('stage').getBoundingClientRect();return [r.x,r.y,r.width,r.height]}"


def png():
    b = io.BytesIO(); synthetic_image(600, 900).save(b, "PNG"); return b.getvalue()


def edit(browser, server, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    open_image(pg, server, png())
    pg.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)")
    pg.wait_for_function("!window.__filmLab.DEV.on", timeout=10000)
    pg.locator("#tabF").click(); pg.wait_for_timeout(300)
    return ctx, pg


def pick(pg, slug):
    pg.evaluate("s=>{const L=window.__filmLab;L.selectFilm(L.FILMS.findIndex(f=>f.slug===s),true,false)}", slug)
    pg.wait_for_timeout(700)


SLUGS = ["kodak-portra-400", "fuji-fp-100c", "kodak-gold-200-style", "fuji-pro-400h", "kodak-ektar-100", "polaroid-px-70",
         "fuji-neopan-1600", "kodak-ektachrome-100-vs", "pro-neg-std-style", "agfa-vista-200"]


@pytest.mark.parametrize("vp", VPS)
def test_stage_constant(browser, server, vp):
    ctx, pg = edit(browser, server, *vp)
    try:
        slugs = pg.evaluate("()=>window.__filmLab.FILMS.map(f=>f.slug)")
        use = [s for s in SLUGS if s in slugs]
        assert len(use) >= 8, use
        base = pg.evaluate(STAGE)
        for s in use:
            pick(pg, s)
            r = pg.evaluate(STAGE)
            assert all(abs(a - b) <= .5 for a, b in zip(r, base)), (s, r, base)
        pg.wait_for_timeout(5200)
        pg.locator("#adjBtn").click(); pg.wait_for_timeout(300)
        assert all(abs(a - b) <= .5 for a, b in zip(pg.evaluate(STAGE), base))
        for g in ["crop", "light", "film", "fx", "print", "more", "film"]:
            pg.evaluate("g=>window.__filmLab.dockSel(g)", g); pg.wait_for_timeout(120)
            assert all(abs(a - b) <= .5 for a, b in zip(pg.evaluate(STAGE), base)), g
        pg.locator("#sheetDone").click(); pg.wait_for_timeout(300)
        assert all(abs(a - b) <= .5 for a, b in zip(pg.evaluate(STAGE), base))
        # readout block + reel zone: same height for every film
        hs = set()
        for s in use:
            pick(pg, s); hs.add(pg.evaluate("()=>Math.round(document.getElementById('fz').getBoundingClientRect().height)"))
        assert len(hs) == 1, hs
    finally:
        ctx.close()


OVER = """()=>{
  const vw=innerWidth,bad=[];
  const roots=[...document.querySelectorAll('#stage,#side,.sheet,.ov.show')];
  const seen=new Set();
  for(const r of roots) for(const e of [r,...r.querySelectorAll('*')]){
    if(seen.has(e)) continue; seen.add(e);
    const cs=getComputedStyle(e); if(cs.display==='none'||cs.visibility==='hidden') continue;
    const b=e.getBoundingClientRect(); if(!b.width||!b.height) continue;
    if(e.closest('svg,canvas,.strip,.reel,.frame,.tray,.sw,.msg,[hidden]')) continue;
    if(e.closest('.zone>.fz')&&!e.closest('.ro,.tabrow')) continue;
    const scroller=/(auto|scroll)/.test(cs.overflowX)||/(auto|scroll)/.test(cs.overflowY);
    const ell=cs.textOverflow==='ellipsis';
    if(!ell&&!scroller&&e.scrollWidth>e.clientWidth+1&&e.clientWidth>0&&!e.matches('.mt,.fxline,.tabrow,.dscroll,.side,.stp,.fzh,.fz,.zone,.app')) bad.push('scrollW '+e.tagName+'.'+e.className+' '+e.textContent.slice(0,20));
    if(!e.closest('.dpanel')&&(b.left<-1||b.right>vw+1)) bad.push('clipped '+e.tagName+'.'+e.className+' '+Math.round(b.left)+','+Math.round(b.right));
    if(e.closest('.dpanel')&&!e.matches('.dpanel')&&(b.left<-1||b.right>vw+1)) bad.push('clippedP '+e.tagName+'.'+e.className);
  }
  return bad;}"""


@pytest.mark.parametrize("vp", VPS)
def test_no_overflow(browser, server, vp):
    ctx, pg = edit(browser, server, *vp)
    try:
        assert pg.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
        for s in ["kodak-portra-400", "fuji-fp-100c", "kodak-gold-200-style", "fuji-pro-400h"]:
            pick(pg, s)
            assert pg.evaluate(OVER) == [], s
        # reel names fit their frames
        bad = pg.evaluate("()=>[...document.querySelectorAll('#reel .ep')].filter(e=>e.scrollWidth>e.clientWidth+.5).map(e=>e.textContent)")
        assert bad == [], bad
        pg.locator("#adjBtn").click(); pg.wait_for_timeout(300)
        for g in ["crop", "light", "film", "fx", "print", "more"]:
            pg.evaluate("g=>window.__filmLab.dockSel(g)", g); pg.wait_for_timeout(150)
            assert pg.evaluate(OVER) == [], g
        # exactly five group chips + more + done, equal widths, all inside the viewport
        w = pg.evaluate("()=>[...document.querySelectorAll('#dchips .dchip:not(.more)')].map(b=>Math.round(b.getBoundingClientRect().width))")
        assert len(w) == 5 and max(w) - min(w) <= 1, w
        assert pg.evaluate("()=>document.getElementById('sheetDone').getAttribute('aria-label')") == "סיום"
        assert pg.evaluate("()=>[...document.querySelectorAll('#dchips .dchip')].map(b=>b.textContent)")[:5] == ["חיתוך", "אור", "פילם", "אפקטים", "מסגרת"]
        # crop ratios: all 9 + swap visible; frame options: 6 buttons
        pg.evaluate("()=>window.__filmLab.dockSel('crop')")
        assert pg.evaluate("()=>[...document.querySelectorAll('.dial[data-k=aspect] .seg button')].every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth})")
        assert pg.evaluate("()=>document.querySelectorAll('.dial[data-k=aspect] .seg button').length") == 10
        pg.evaluate("()=>window.__filmLab.dockSel('print')")
        assert pg.evaluate("()=>[...document.querySelectorAll('.dial[data-k=frame] .seg button')].map(b=>b.textContent)") == ["ללא", "35 מ״מ", "מיידי", "מיני", "שוליים", "פנורמה"]
        # one reset per group, none per slider
        assert pg.evaluate("()=>document.querySelectorAll('.dreset').length") == 0
    finally:
        ctx.close()


def test_instant_frame_chip(browser, server):
    ctx, pg = edit(browser, server, 412, 915)
    try:
        pick(pg, "polaroid-669")
        pg.wait_for_selector("#sugg:not([hidden])", timeout=3000)
        assert pg.evaluate("()=>window.__filmLab.S.fx.frame") == "none"
        assert "מיידית" in pg.locator("#sugg").inner_text()
        # chip is outside the photo
        assert pg.evaluate("()=>document.getElementById('sugg').getBoundingClientRect().top>=document.getElementById('stage').getBoundingClientRect().bottom")
        pg.locator("#sugg").click()
        assert pg.evaluate("()=>window.__filmLab.S.fx.frame") == "polaroid"
        pg.wait_for_selector("#sugg", state="hidden")
        # leaving the film removes the chip; times out after 5 s
        pick(pg, "fuji-fp-100c")
        pg.evaluate("()=>window.__filmLab.S.fx.frame='none'")
        pg.evaluate("()=>window.__filmLab.selectFilm(window.__filmLab.S.film+1,false,false)")
        pg.wait_for_timeout(700); assert pg.evaluate("()=>window.__filmLab.S.fx.frame") == "none"
        pg.wait_for_function("document.getElementById('sugg').hidden", timeout=7000)
    finally:
        ctx.close()


def test_reel_has_no_group_cells(browser, server):
    ctx, pg = edit(browser, server, 412, 915)
    try:
        assert pg.evaluate("()=>document.querySelectorAll('#reel .lead,#lreel .lead').length") == 0
        gps = pg.evaluate("()=>[...document.querySelectorAll('#reel .ep.gp')].map(e=>e.textContent)")
        assert "צבע" in gps and len(gps) >= 7
        n = pg.evaluate("()=>window.__filmLab.FILMS.length")
        for k in range(0, n, 3):
            pg.evaluate("k=>{const st=document.getElementById('strip'),f=document.querySelector('#reel .frame[data-i=\"'+k+'\"]'),r=st.getBoundingClientRect(),q=f.getBoundingClientRect();st.scrollLeft+=(q.left+q.width/2)-(r.left+r.width/2)}", k)
            pg.wait_for_timeout(120)
            c = pg.evaluate("()=>{const st=document.getElementById('strip').getBoundingClientRect(),cx=st.left+st.width/2;const e=document.elementsFromPoint(cx,st.top+60).find(x=>x.closest('.frame')||x.closest('.lead'));return e?!!e.closest('.frame'):null}")
            assert c is True
    finally:
        ctx.close()


def test_haptics(browser, server):
    ctx, pg = edit(browser, server, 412, 915)
    try:
        pg.evaluate("""()=>{window.__v=[];window.__n=[];navigator.vibrate=p=>{window.__v.push(p);return true};
          window.DVLPNative={haptic:k=>window.__n.push(k),hapticLevel:v=>window.__n.push('lvl'+v)}}""")
        pg.evaluate("()=>{DVLP.haptic('tick');DVLP.haptic('tick');DVLP.haptic('click');DVLP.haptic('detent');DVLP.haptic('shutter')}")
        assert pg.evaluate("()=>window.__n.filter(x=>!x.startsWith('lvl'))") == ["tick", "click", "detent", "shutter"]   # second tick rate-limited
        assert "lvl0.7" in pg.evaluate("()=>window.__n")
        assert pg.evaluate("()=>window.__v.length") == 0
        pg.evaluate("()=>{delete window.DVLPNative;window.__v=[]}")
        pg.wait_for_timeout(60)
        pg.evaluate("()=>{DVLP.haptic('tick');DVLP.haptic('click');DVLP.haptic('detent');DVLP.haptic('shutter')}")
        assert pg.evaluate("()=>window.__v") == [[3], [5], [6], [8, 40, 6]]
        pg.evaluate("()=>{window.__v=[];window.__filmLab.S}")
        # setting: medium scales web durations x1.6, off is silent; persisted in prefs + backup
        pg.evaluate("()=>{window.__setH=l=>document.querySelector('#hapSeg button[data-h=\"'+l+'\"]').click()}")
        pg.evaluate("()=>{const f=window.__filmLab;f.openRollSet&&f.openRollSet()}")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>window.__setH('med')"); pg.wait_for_timeout(60)
        pg.evaluate("()=>{window.__v=[]}"); pg.wait_for_timeout(60)
        pg.evaluate("()=>DVLP.haptic('shutter')")
        assert pg.evaluate("()=>window.__v") == [[13, 40, 10]]
        assert pg.evaluate("()=>JSON.parse(localStorage.getItem('dvlp.v1')).hapt") == "med"
        assert pg.evaluate("()=>window.__filmLab.backupObj().prefs.hapt") == "med"
        pg.evaluate("()=>window.__setH('off')"); pg.evaluate("()=>{window.__v=[]}")
        pg.evaluate("()=>DVLP.haptic('click')")
        assert pg.evaluate("()=>window.__v.length") == 0
        # a slider crossing its default gives a detent; a button press a click
        pg.evaluate("()=>window.__setH('soft')")
        pg.evaluate("()=>{window.__v=[];window.DVLPNative={haptic:k=>window.__n.push(k),hapticLevel:()=>{}};window.__n=[]}")
        pg.evaluate("()=>document.getElementById('rsClose').click()"); pg.wait_for_timeout(300)
        assert "click" in pg.evaluate("()=>window.__n")
    finally:
        ctx.close()


def test_fonts(browser, server):
    ctx, pg = edit(browser, server, 412, 915)
    try:
        pg.locator("#adjBtn").click(); pg.wait_for_timeout(300)
        res = {}
        for g in [None, "crop", "light", "film", "fx", "print", "more"]:
            if g: pg.evaluate("g=>window.__filmLab.dockSel(g)", g); pg.wait_for_timeout(100)
            bad = pg.evaluate("""()=>{
              const bad=[],he=/[\\u0590-\\u05FF]/,num=/^[\\s\\d.,:%×·+−\\-/°'⁦⁩]+$/;
              const w=document.createTreeWalker(document.getElementById('app'),NodeFilter.SHOW_TEXT);
              while(w.nextNode()){const n=w.currentNode,t=n.textContent.trim(); if(!t) continue; const p=n.parentElement; if(!p||p.closest('script,style,svg,.hmark,.mark')) continue;
                const cs=getComputedStyle(p); if(cs.display==='none'||p.closest('[hidden]')) continue; if(p.getBoundingClientRect().width===0) continue;
                const f=cs.fontFamily.split(',')[0].replace(/["']/g,'').trim();
                if(he.test(t)&&f!=='IBM Plex Sans Hebrew') bad.push('he:'+t.slice(0,20)+' '+f);
                else if(!he.test(t)&&num.test(t)&&/\\d/.test(t)&&f!=='Cousine'&&!p.closest('.nm,.ep,.fn,.bcnt,.tt')) bad.push('num:'+t+' '+f);}
              return bad;}""")
            assert bad == [], (g, bad)
        assert pg.evaluate("()=>getComputedStyle(document.querySelector('.dial .val')).fontFamily.startsWith('Cousine')")
        assert pg.evaluate("()=>getComputedStyle(document.getElementById('curTi')).fontFamily.startsWith('\"Barlow Condensed\"')")
    finally:
        ctx.close()
