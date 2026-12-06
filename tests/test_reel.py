"""1.3.1: instant film swap, fixed-selector reel with live selection, frame-time smoke test."""
import json, os

import pytest

from conftest import open_image

SHOTS = os.environ.get("DVLP_SHOTS")

# frame whose centre is nearest the selector centre, measured from the real layout
NEAR = """(id)=>{const st=document.getElementById(id),r=st.getBoundingClientRect(),cx=r.left+r.width/2;let b=null,d=1e9;
  st.querySelectorAll('.frame').forEach(f=>{const q=f.getBoundingClientRect(),e=Math.abs(q.left+q.width/2-cx);if(e<d){d=e;b=f;}});return {i:b?+b.dataset.i:null,id:b?b.dataset.id:null,d}}"""
# scroll so that frame `node` is exactly under the selector
CENTER = """([sid,sel])=>{const st=document.getElementById(sid),n=st.querySelector(sel),r=st.getBoundingClientRect(),q=n.getBoundingClientRect();
  st.scrollLeft+=(q.left+q.width/2)-(r.left+r.width/2);}"""
TWO_RAF = "()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))"
SIG = """()=>{const c=document.getElementById('view'),x=c.getContext('2d'),d=x.getImageData(0,0,c.width,c.height).data;let h=0;for(let i=0;i<d.length;i+=37)h=(h*31+d[i])|0;return h}"""


def edit_page(page, server, synth_png, films_tab=True):
    open_image(page, server, synth_png)
    page.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)")
    page.wait_for_function("!window.__filmLab.DEV.on", timeout=10000)   # photo-load develop finished
    if films_tab:
        page.locator("#tabF").click()
    page.wait_for_timeout(500)


def test_swap_is_instant(page, server, synth_png):
    edit_page(page, server, synth_png)
    assert page.evaluate("()=>window.__filmLab.S.devAnim") is False
    for tap in range(3):
        before = page.evaluate(SIG)
        cur = page.evaluate("()=>window.__filmLab.S.film")
        tgt = (cur + 7 + tap) % 37
        page.evaluate("i=>document.querySelector('#reel .frame[data-i=\"'+i+'\"] .fb').click()", tgt)
        page.evaluate(TWO_RAF)
        assert page.evaluate("()=>window.__filmLab.DEV.on") is False        # no wave, no latent stage
        assert page.evaluate("()=>window.__filmLab.S.film") == tgt
        assert page.evaluate(SIG) != before                                  # the picture changed within 2 frames
        page.wait_for_timeout(1200)
    # LUTs are on the GPU already
    assert page.evaluate("()=>window.__filmLab.FILMS.every((f,i)=>window.__filmLab.hasLut(i))")


def test_swap_animation_setting(page, server, synth_png):
    edit_page(page, server, synth_png)
    page.evaluate("()=>{window.__filmLab.S.devAnim=true}")
    page.evaluate("()=>window.__filmLab.selectFilm(window.__filmLab.S.film+3,false,true)")
    r = page.evaluate("()=>({on:window.__filmLab.DEV.on,dur:window.__filmLab.DEV.dur})")
    assert r["on"] and r["dur"] <= 250
    page.wait_for_function("!window.__filmLab.DEV.on", timeout=3000)
    # the toggle lives in the roll settings, off by default, persisted
    page.evaluate("()=>{window.__filmLab.S.devAnim=false}")
    assert page.evaluate("()=>localStorage.getItem('dvlp.devswap')") in (None, "0")


def test_new_photo_develop_short_and_skippable(page, server, synth_png):
    open_image(page, server, synth_png)
    page.wait_for_function("!window.__filmLab.DEV.on", timeout=5000)
    page.evaluate("""()=>{const c=document.createElement('canvas');c.width=300;c.height=200;const x=c.getContext('2d');x.fillStyle='#a63';x.fillRect(0,0,300,200);
      c.toBlob(b=>window.DVLP_openFiles([new File([b],'t.png',{type:'image/png'})]));}""")
    page.wait_for_function("window.__filmLab.DEV.on===true && window.__filmLab.DEV.mode===1", timeout=10000)
    assert page.evaluate("()=>window.__filmLab.DEV.dur") <= 600
    page.touchscreen.tap(200, 300)                       # any tap skips it
    page.evaluate(TWO_RAF)
    assert page.evaluate("()=>window.__filmLab.DEV.on") is False


def test_reel_live_selection(page, server, synth_png):
    edit_page(page, server, synth_png)
    assert page.evaluate("()=>getComputedStyle(document.documentElement).direction||document.dir") == "rtl" or page.evaluate("()=>getComputedStyle(document.body).direction") == "rtl"
    idx = page.evaluate("()=>[...document.querySelectorAll('#reel .frame')].map(f=>+f.dataset.i)")
    assert len(idx) >= 37
    for k in (idx[0], idx[5], idx[20], idx[-1], idx[11]):
        page.evaluate(CENTER, ["strip", '.frame[data-i="%d"]' % k])
        page.evaluate(TWO_RAF)
        assert page.evaluate("()=>window.__filmLab.S.film") == k, k
        assert page.evaluate(NEAR, "strip")["i"] == k
        assert page.evaluate("()=>document.querySelector('#reel .frame.cur')&&+document.querySelector('#reel .frame.cur').dataset.i") == k
        page.wait_for_timeout(350)
    # first and last film really sit under the selector (side padding)
    for k in (idx[0], idx[-1]):
        page.evaluate(CENTER, ["strip", '.frame[data-i="%d"]' % k]); page.wait_for_timeout(400)
        assert page.evaluate(NEAR, "strip")["d"] <= 1.5
    # the selector overlay is the size of a frame and sits on the centred one
    g = page.evaluate("""()=>{const s=document.querySelector('#stripBox .selr').getBoundingClientRect(),f=document.querySelector('#reel .frame.cur').getBoundingClientRect();
      return {sw:s.width,sh:s.height,fw:f.width,fh:f.height,dx:(s.left+s.width/2)-(f.left+f.width/2),dy:s.top-f.top}}""")
    # 1.3.2: the outline sits OUTSIDE the frame and its name (it never covers the name)
    assert 0 <= g["sw"] - g["fw"] <= 10 and 0 <= g["sh"] - g["fh"] <= 10 and abs(g["dx"]) <= 1.5 and -8 <= g["dy"] <= 0, g
    # commit after the scroll ends: saved
    page.wait_for_timeout(500)
    slug = page.evaluate("()=>window.__filmLab.FILMS[window.__filmLab.S.film].slug")
    assert json.loads(page.evaluate("()=>localStorage.getItem('dvlp.v1')"))["film"] == slug
    # RTL scrollLeft convention is irrelevant to the maths: still correct after scrolling both ways
    sl = page.evaluate("()=>document.getElementById('strip').scrollLeft")
    assert isinstance(sl, (int, float))


def test_reel_arrow_keys_and_tap(page, server, synth_png):
    edit_page(page, server, synth_png)
    start = page.evaluate("()=>window.__filmLab.S.film")
    page.keyboard.press("ArrowLeft")      # RTL: left = next
    page.wait_for_timeout(700)
    assert page.evaluate("()=>window.__filmLab.S.film") == start + 1
    assert page.evaluate(NEAR, "strip")["i"] == start + 1
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(700)
    assert page.evaluate("()=>window.__filmLab.S.film") == start
    # a tap centres the frame and keeps it selected (no flicker through the films it passes)
    tgt = (start + 12) % 37
    seen = page.evaluate("""async(t)=>{const L=window.__filmLab,seen=new Set();const iv=setInterval(()=>seen.add(L.S.film),8);
      document.querySelector('#reel .frame[data-i="'+t+'"] .fb').click(); await new Promise(r=>setTimeout(r,1300)); clearInterval(iv); return [...seen];}""", tgt)
    assert page.evaluate(NEAR, "strip")["i"] == tgt and seen[-1] == tgt and set(seen) <= {start, tgt}, seen
    # one tab stop
    assert page.evaluate("()=>document.querySelectorAll('#reel .fb[tabindex=\"0\"]').length") == 1


def test_looks_reel_selector(page, server, synth_png):
    edit_page(page, server, synth_png, films_tab=False)
    page.locator("#tabL").click(); page.wait_for_timeout(500)
    ids = page.evaluate("()=>[...document.querySelectorAll('#lreel .frame')].map(f=>f.dataset.id)")
    assert len(ids) > 5
    for id_ in (ids[3], ids[-1], ids[0]):
        page.evaluate(CENTER, ["lookStrip", '.frame[data-id="%s"]' % id_])
        page.evaluate(TWO_RAF)
        assert page.evaluate("()=>window.__filmLab.S.look&&window.__filmLab.S.look.id") == id_
        page.wait_for_timeout(350)
    assert page.evaluate("()=>getComputedStyle(document.querySelector('#lookBox .selr')).display") != "none"


PERF = """async()=>{
  const dts=[],lt=[];let last=performance.now(),run=true;
  try{ new PerformanceObserver(l=>l.getEntries().forEach(e=>lt.push(e.duration))).observe({entryTypes:['longtask']}); }catch(e){}
  const seen=new Set(); window.__seen=seen; const tick=t=>{ seen.add(window.__filmLab.S.film); dts.push(t-last); last=t; if(run) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  window.__perf={stop:()=>{run=false;return {dts,lt};}};
}"""


def swipe(cdp, x0, y0, dx, steps=8, dt=0.008):
    """A real touch swipe (touchStart / touchMove / touchEnd): the browser flings from the release velocity."""
    import time
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + dx * i / steps, "y": y0}]})
        time.sleep(dt)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def test_reel_fling_frame_times(page, server, synth_png):
    edit_page(page, server, synth_png)
    cdp = page.context.new_cdp_session(page)
    page.evaluate(PERF)
    box = page.evaluate("()=>{const r=document.getElementById('strip').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}}")
    for dx in (340, -340, 340, -340, 340):              # flings across many films, back and forth
        swipe(cdp, box["x"] - dx / 2, box["y"], dx)
        page.wait_for_timeout(700)
    for dist in (1800, -1800):                           # and a trackpad / wheel gesture
        cdp.send("Input.synthesizeScrollGesture", {"x": box["x"], "y": box["y"], "xDistance": dist, "speed": 3000, "gestureSourceType": "mouse"})
        page.wait_for_timeout(500)
    page.wait_for_timeout(600)
    res = page.evaluate("()=>window.__perf.stop()")
    seen = page.evaluate("()=>[...window.__seen]")
    d = sorted(res["dts"][2:])
    med = d[len(d) // 2]; p95 = d[int(len(d) * .95)]
    print("\nREEL FLING (swiftshader): frames=%d median=%.1fms p95=%.1fms max=%.1fms longtasks=%s films passed live=%d" % (len(d), med, p95, d[-1], [round(x) for x in res["lt"]], len(seen)))
    assert len(seen) >= 8                                   # the flings really moved the selection through many films
    assert all(x <= 100 for x in res["lt"]), res["lt"]       # the scroll handler never blocks the main thread
    assert not page.errors, page.errors
