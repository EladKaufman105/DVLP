"""1.4.1: the home screen is one grid (single edge set), licence split (originals: all rights reserved). Hero tests removed in 0.1.1 (no more before/after demo)."""
import json, os

import pytest

from conftest import ROOT

FILL = """async()=>{ const L=window.__filmLab, mk=async(i)=>{const c=document.createElement('canvas');c.width=192;c.height=128;const x=c.getContext('2d');x.fillStyle=['#d9687a','#2d5c6b','#c8722f'][i];x.fillRect(0,0,192,128);return await new Promise(r=>c.toBlob(r,'image/jpeg',.8));};
 const es=[];for(let i=0;i<3;i++) es.push({id:'f'+i,kind:'photo',seq:i+1,filmName:'Kodak Portra 400',t:Date.now()-i*1000,tw:192,th:128,thumb:await mk(i)});
 L.FL.roll.list=async()=>es; await L.rollRefresh(); }"""


def home(browser, server, w, h, fill=False, reduced=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, has_touch=w < 900, is_mobile=w < 900,
                              reduced_motion="reduce" if reduced else "no-preference")
    pg = ctx.new_page()
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.wait_for_function("window.__filmLab.ROLL.on===true", timeout=15000)
    if fill:
        pg.evaluate(FILL)
        pg.wait_for_selector("#rollStrip .rf[data-id]")
    pg.wait_for_timeout(900)  # entry animation
    return ctx, pg


@pytest.mark.parametrize("w,h", [(360, 780), (412, 915), (1280, 800), (900, 600), (800, 1280)])
@pytest.mark.parametrize("fill", [False, True])
def test_home_no_overflow_one_edge_set(browser, server, w, h, fill):
    ctx, pg = home(browser, server, w, h, fill)
    try:
        assert pg.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
        r = pg.evaluate("""()=>{const q=s=>{const b=document.querySelector(s).getBoundingClientRect();return [Math.round(b.left*2)/2,Math.round(b.right*2)/2];};
          return {hhead:q('.hhead'),hOpen:q('#hOpen'),hsec:q('.hsec'),hDemo:q('#hDemo'),roll:q('#roll')};}""")
        if w < 900:
            edges = {tuple(v) for k, v in r.items()}
            assert len(edges) == 1, r
        else:
            right = {tuple(r[k]) for k in ["hhead", "hOpen", "hsec", "hDemo"]}
            assert len(right) == 1, r
            assert r["roll"][1] < r["hOpen"][0]  # roll left, actions right
    finally:
        ctx.close()


def test_home_first_viewport_412(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        for s in ["#hOpen", "#hStrip", "#hCollage", "#hBatch"]:
            b = pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.top,r.bottom,r.left,r.right]}", s)
            assert b[0] >= 0 and b[1] <= 915 and b[2] >= 0 and b[3] <= 412, (s, b)
        cells = pg.evaluate("()=>[...document.querySelectorAll('.stile')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.width*10)/10,Math.round(r.height*10)/10]})")
        assert len(cells) == 3 and max(abs(c[0] - cells[0][0]) for c in cells) <= 1 and len({c[1] for c in cells}) == 1, cells
    finally:
        ctx.close()






def test_credits_split(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        pg.click("#rollSetBtn"); pg.click("#hLic"); pg.wait_for_selector("#licOv.show")
        own = pg.locator(".lic-c", has_text="DVLP original looks").locator("summary").first.inner_text()
        rt = pg.locator(".lic-c", has_text="RawTherapee Film Simulation Collection").locator("summary").first.inner_text()
        assert "All rights reserved" in own and "CC BY-SA 4.0" not in own and "CC BY-SA 4.0" in rt
        assert "All rights reserved" in pg.inner_text("#licOwnLic")
    finally:
        ctx.close()
