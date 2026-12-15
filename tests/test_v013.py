"""0.1.3: the sample-photo pill is gone (home re-balanced, still no scroll) and a first-launch tour (4 swipeable cards, localStorage flag dvlp.tour.v1).

conftest sets window.DVLP_NO_TOUR on every context by default; the tests here ask for a real first launch with new_context(..., tour=True)."""
import base64

import pytest

from conftest import open_image
from test_v141 import home

FLAG = "dvlp.tour.v1"
PHONES = [(360, 780), (390, 844), (412, 915)]
RECT = """s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return [r.top,r.bottom,r.left,r.right,r.width,r.height];}"""
SHOWN = "document.getElementById('tourOv').classList.contains('show')"
TITLES = ["חדר חושך בכיס", "בוחרים פילם", "מכוונים את האווירה", "מדפיסים ושומרים"]
GO = "i=>document.querySelectorAll('#tourCards .tc')[i].scrollIntoView({behavior:'auto',inline:'center',block:'nearest'})"


def first_launch(browser, server, w=412, h=915, reduced=False, init=None, wait=True):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, has_touch=w < 900, is_mobile=w < 900,
                              reduced_motion="reduce" if reduced else "no-preference", tour=True)
    if init:
        ctx.add_init_script(init)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append("pageerror: %s" % e))
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    if wait:
        pg.wait_for_function(SHOWN, timeout=8000)
        pg.wait_for_timeout(500)
    return ctx, pg


def active(pg):
    return pg.evaluate("()=>[...document.querySelectorAll('#tourDots i')].findIndex(d=>d.classList.contains('on'))")


def settle(pg, i):
    pg.wait_for_function("i=>[...document.querySelectorAll('#tourDots i')].findIndex(d=>d.classList.contains('on'))===i", arg=i, timeout=5000)


def closed(pg):
    pg.wait_for_function("()=>!" + SHOWN, timeout=5000)


def flag(pg):
    return pg.evaluate("k=>localStorage.getItem(k)", FLAG)


# ------------------------------------------------------------------ the sample button is gone

def test_sample_button_is_gone(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        assert pg.evaluate("()=>!document.getElementById('hDemo') && !document.querySelector('.hdemo')")
        t = pg.inner_text("#home")
        assert "דוגמה" not in t and "נסו עם" not in t
        assert pg.evaluate("()=>![...document.styleSheets].some(s=>[...s.cssRules].some(r=>(r.selectorText||'').includes('hdemo')))")
        assert "hDemo" not in pg.content()
    finally:
        ctx.close()


@pytest.mark.parametrize("w,h", PHONES)
@pytest.mark.parametrize("fill", [False, True])
def test_home_no_scroll_and_tiles_not_smaller(browser, server, w, h, fill):
    ctx, pg = home(browser, server, w, h, fill)
    try:
        m = pg.evaluate("()=>({sh:document.documentElement.scrollHeight,ih:innerHeight,sw:document.documentElement.scrollWidth,iw:innerWidth,hs:home.scrollHeight,hc:home.clientHeight})")
        assert m["sh"] <= m["ih"] and m["sw"] <= m["iw"] + 1 and m["hs"] <= m["hc"] + 1, m
        p = pg.evaluate(RECT, "#hOpen")
        assert p[5] >= 150, p
        for s in ["#hStrip", "#hCollage", "#hBatch"]:
            b = pg.evaluate(RECT, s)
            assert b[5] >= 112 and b[4] >= 96, (s, b)
        roll = pg.evaluate(RECT, "#roll")
        assert roll[1] <= h and h - roll[1] <= 24, roll   # still pinned to the bottom edge
        if (w, h) == (412, 915):
            # 0.1.1 measured 409 / 392 (primary) and 170 (secondary) here: the freed pill height must not make anything smaller
            assert p[5] >= (392 if fill else 409), p
            assert pg.evaluate(RECT, "#hStrip")[5] >= 170
    finally:
        ctx.close()


# ------------------------------------------------------------------ first launch

def test_first_launch_shows_tour(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        t = pg.evaluate("""()=>({cards:document.querySelectorAll('#tourCards .tc').length, titles:[...document.querySelectorAll('#tourCards h2')].map(h=>h.textContent),
          next:document.getElementById('tourNext').textContent, skip:document.getElementById('tourSkip').textContent, dots:document.querySelectorAll('#tourDots i').length,
          role:document.getElementById('tourOv').getAttribute('role'), modal:document.getElementById('tourOv').getAttribute('aria-modal'), flag:localStorage.getItem('dvlp.tour.v1')})""")
        assert t["cards"] == 4 and t["titles"] == TITLES and t["dots"] == 4
        assert t["next"] == "הבא" and t["skip"] == "דילוג" and t["role"] == "dialog" and t["modal"] == "true"
        assert t["flag"] is None   # nothing is stored until the tour is left
        assert active(pg) == 0
        # RTL: the first card is on the right, the first dot is the right-most one
        r = pg.evaluate("()=>[...document.querySelectorAll('#tourCards .tc')].map(c=>Math.round(c.getBoundingClientRect().left))")
        assert r[0] > r[1] > r[2] > r[3], r
        d = pg.evaluate("()=>[...document.querySelectorAll('#tourDots i')].map(i=>i.getBoundingClientRect().left)")
        assert d[0] > d[3]
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_content_is_accurate_to_the_app(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        txt = pg.evaluate("()=>[...document.querySelectorAll('#tourCards .tc')].map(c=>c.querySelector('p').textContent)")
        assert "בלי חשבון ובלי העלאה" in txt[0] and "JPEG" in txt[0] and "RAW" in txt[0]
        assert "לחיצה ארוכה על התמונה" in txt[1] and "המקור" in txt[1]
        for w in ["גרעין", "הילה", "דליפות אור", "מסגרות", "חותמת תאריך"]:
            assert w in txt[2], w
        assert "הדפסה" in txt[3] and "בגליל" in txt[3] and "קוד טקסט" in txt[3]
        # every claim has a real counterpart in the app: hold = original, the print button saves, the effect controls exist
        assert pg.evaluate("()=>document.getElementById('stage').getAttribute('aria-label')").endswith("מציגה את המקור")
        assert "שמירה לגלריה" in pg.evaluate("()=>document.getElementById('saveBtn').getAttribute('aria-label')")
        src = pg.content()
        for w in ["גרעין", "הילה", "דליפת אור", "חותמת תאריך"]:
            assert w in src
        # the save target follows the build: browser = downloads, APK = gallery
        assert pg.inner_text("#tourWhere") == "בהורדות"
    finally:
        ctx.close()


def test_next_advances_and_dots_follow(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        for i in range(1, 4):
            pg.click("#tourNext")
            settle(pg, i)
            assert pg.inner_text("#tourNext") == ("מתחילים" if i == 3 else "הבא")
            assert pg.evaluate("i=>document.querySelectorAll('#tourCards .tc')[i].classList.contains('on')", i)
            pg.wait_for_timeout(500)
            c = pg.evaluate("i=>{const r=document.querySelectorAll('#tourCards .tc')[i].getBoundingClientRect();return (r.left+r.right)/2}", i)
            assert abs(c - 206) <= 2, c   # the active card is really centred in the viewport
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_swipe_advances(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        # scrolling by the browser itself (what a swipe does): the active card follows
        pg.evaluate(GO, 2); settle(pg, 2)
        assert pg.inner_text("#tourNext") == "הבא"
        pg.evaluate(GO, 3); settle(pg, 3)
        assert pg.inner_text("#tourNext") == "מתחילים"
        pg.evaluate(GO, 0); settle(pg, 0)
        pg.wait_for_timeout(300)
        # a real touch swipe through the browser: in RTL the finger moves to the right to reach the next card
        cdp = ctx.new_cdp_session(pg)
        send = lambda t, pts: cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": pts})
        send("touchStart", [{"x": 100, "y": 420}])
        for k in range(1, 9):
            send("touchMove", [{"x": 100 + 230 * k / 8, "y": 420}]); pg.wait_for_timeout(16)
        send("touchEnd", [])
        settle(pg, 1)
    finally:
        ctx.close()


def test_haptic_tick_on_page_change(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        pg.evaluate("()=>{window.__vib=[];navigator.vibrate=p=>{window.__vib.push(p);return true}}")
        pg.click("#tourNext"); settle(pg, 1)
        assert pg.evaluate("()=>window.__vib.length>=1 && window.__vib.every(p=>p.length===1&&p[0]===3)"), pg.evaluate("()=>window.__vib")
    finally:
        ctx.close()


def test_last_card_starts_and_sets_flag(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        for i in range(1, 4):
            pg.click("#tourNext"); settle(pg, i)
        assert pg.inner_text("#tourNext") == "מתחילים"
        pg.wait_for_timeout(500)
        pg.click("#tourNext")
        closed(pg)
        assert flag(pg) == "1"
        assert pg.evaluate("()=>__filmLab.S.mode") == "home"
        assert pg.evaluate("()=>__filmLab.NAV.ents.length") == 0
        pg.wait_for_timeout(400)   # the standard overlay close motion has finished
        assert pg.evaluate("()=>getComputedStyle(document.getElementById('tourOv')).visibility") == "hidden"
        # reload: no tour any more
        pg.reload(wait_until="load")
        pg.wait_for_function("window.DVLP_ready===true && window.__filmLab")
        pg.wait_for_timeout(1600)
        assert not pg.evaluate(SHOWN)
        assert flag(pg) == "1"
    finally:
        ctx.close()


def test_skip_closes_and_sets_flag(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        b = pg.evaluate(RECT, "#tourSkip")
        assert b[4] >= 44 and b[5] >= 44, b
        assert b[0] < 80 and b[2] < 206   # top corner (the end side in RTL = left)
        pg.click("#tourNext"); settle(pg, 1)
        pg.click("#tourSkip")
        closed(pg)
        assert flag(pg) == "1" and pg.evaluate("()=>__filmLab.NAV.ents.length") == 0
    finally:
        ctx.close()


def test_android_back_closes_like_skip(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        assert pg.evaluate("()=>__filmLab.NAV.ents.some(e=>e.kind==='layer'&&e.name==='tour')")
        pg.evaluate("()=>history.back()")
        closed(pg)
        assert flag(pg) == "1" and pg.evaluate("()=>__filmLab.NAV.ents.length") == 0
        assert pg.evaluate("()=>__filmLab.S.mode") == "home"
    finally:
        ctx.close()


def test_escape_closes(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        pg.keyboard.press("Escape")
        closed(pg)
        assert flag(pg) == "1"
    finally:
        ctx.close()


def test_replay_from_settings(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        pg.click("#tourSkip"); closed(pg)
        pg.wait_for_timeout(400)
        pg.click("#rollSetBtn")
        pg.wait_for_function("document.getElementById('rollSetOv').classList.contains('show')")
        row = pg.locator("#hTour")
        assert row.locator(".sl").inner_text().strip() == "סיור היכרות"
        assert pg.evaluate(RECT, "#hTour")[5] >= 44
        row.click()
        pg.wait_for_function(SHOWN, timeout=5000)
        assert not pg.evaluate("document.getElementById('rollSetOv').classList.contains('show')")
        assert active(pg) == 0 and pg.inner_text("#tourNext") == "הבא"
        # Back from the replay returns to home, not out of the app
        pg.click("#tourNext"); settle(pg, 1)
        pg.evaluate("()=>history.back()")
        closed(pg)
        assert pg.evaluate("()=>__filmLab.S.mode") == "home" and pg.evaluate("()=>__filmLab.NAV.ents.length") == 0
        pg.wait_for_timeout(400)
        # and a second replay starts at the first card again
        pg.click("#rollSetBtn"); pg.wait_for_function("document.getElementById('rollSetOv').classList.contains('show')")
        pg.click("#hTour"); pg.wait_for_function(SHOWN)
        assert active(pg) == 0
    finally:
        ctx.close()


def test_no_tour_when_the_flag_is_set(browser, server):
    ctx, pg = first_launch(browser, server, wait=False, init="try{localStorage.setItem('dvlp.tour.v1','1')}catch(e){}")
    try:
        pg.wait_for_timeout(1600)
        assert not pg.evaluate(SHOWN)
    finally:
        ctx.close()


def test_storage_throwing_shows_it_once_per_session(browser, server):
    boom = "for(const m of ['getItem','setItem']) Storage.prototype[m]=function(){throw new Error('blocked')};"
    ctx, pg = first_launch(browser, server, init=boom)
    try:
        assert pg.evaluate("()=>__filmLab.TOUR.seen===false")
        pg.click("#tourSkip"); closed(pg)
        assert pg.evaluate("()=>__filmLab.TOUR.seen===true")
        assert pg.evaluate("()=>__filmLab.tourWanted()") is False   # same session: not again
        assert not [e for e in pg.errors if "blocked" in e], pg.errors
    finally:
        ctx.close()


# ------------------------------------------------------------------ files at launch win

def test_share_target_launch_is_not_blocked(browser, server, synth_png):
    ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=1, has_touch=True, is_mobile=True, tour=True)
    try:
        pg = ctx.new_page()
        open_image(pg, server, synth_png)          # DVLP_openFiles right after load, like the share intent
        pg.wait_for_timeout(1600)
        assert not pg.evaluate(SHOWN)
        assert pg.evaluate("()=>__filmLab.S.mode") == "edit"
        assert flag(pg) is None                    # not consumed: it shows on the next plain launch
        pg.goto(server, wait_until="load")
        pg.wait_for_function(SHOWN, timeout=8000)
    finally:
        ctx.close()


def test_files_arriving_while_the_tour_is_open_close_it_quietly(browser, server, synth_png):
    ctx, pg = first_launch(browser, server)
    try:
        pg.evaluate("""async b64=>{const bin=atob(b64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);
          window.DVLP_openFiles([new File([u],'a.png',{type:'image/png'})]);}""", base64.b64encode(synth_png).decode())
        closed(pg)
        pg.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=60000)
        assert flag(pg) is None
        assert pg.evaluate("()=>__filmLab.NAV.ents.some(e=>e.name==='tour')") is False
    finally:
        ctx.close()


# ------------------------------------------------------------------ layout

@pytest.mark.parametrize("w,h", [(360, 640), (412, 915), (1280, 800)])
def test_every_card_fits(browser, server, w, h):
    ctx, pg = first_launch(browser, server, w, h)
    try:
        for i in range(4):
            if i:
                pg.evaluate(GO, i)
                settle(pg, i)
                pg.wait_for_timeout(250)
            m = pg.evaluate("""i=>{const q=s=>document.querySelector(s), card=document.querySelectorAll('#tourCards .tc')[i], r=e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]};
              const h2=card.querySelector('h2'), p=card.querySelector('p'), svg=card.querySelector('svg'), tart=card.querySelector('.tart');
              return {vw:innerWidth,vh:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,
                h2:r(h2),p:r(p),svg:r(svg),next:r(q('#tourNext')),skip:r(q('#tourSkip')),dots:r(q('#tourDots')),card:r(card),tart:r(tart),
                h2fs:parseFloat(getComputedStyle(h2).fontSize),pfs:parseFloat(getComputedStyle(p).fontSize),
                h2clip:h2.scrollWidth>h2.clientWidth+1||h2.scrollHeight>h2.clientHeight+1,cardScroll:card.scrollHeight>card.clientHeight+1,
                nextTxt:q('#tourNext').scrollWidth<=q('#tourNext').clientWidth, tw:r(q('.tw'))};}""", i)
            assert m["sw"] <= m["vw"] + 1 and m["sh"] <= m["vh"] + 1, m
            for k in ["h2", "p", "svg", "next", "skip", "dots"]:
                l, t, rr, b = m[k]
                assert l >= -0.5 and t >= -0.5 and rr <= m["vw"] + 0.5 and b <= m["vh"] + 0.5, (k, m[k])
            cl, ct, cr, cb = m["card"]   # text and art sit inside their card, never cut off
            for k in ["h2", "p", "svg"]:
                l, t, rr, b = m[k]
                assert l >= cl - 0.5 and rr <= cr + 0.5 and t >= ct - 0.5 and b <= cb + 0.5, (k, m[k], m["card"])
            assert not m["h2clip"] and not m["cardScroll"] and m["nextTxt"], m
            assert 26 <= m["h2fs"] <= 30 and m["pfs"] >= 16, m
            assert m["next"][3] - m["next"][1] >= 44 and m["skip"][3] - m["skip"][1] >= 44 and m["skip"][2] - m["skip"][0] >= 44
            ratio = (m["tart"][3] - m["tart"][1]) / (cb - ct)   # the illustration takes about 45% of the card
            assert 0.40 <= ratio <= 0.50, ratio
            tw = m["tw"]   # centred column, max ~440px (desktop)
            assert tw[2] - tw[0] <= 441 and abs((tw[0] + tw[2]) / 2 - m["vw"] / 2) <= 2
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


def test_works_with_reduced_motion(browser, server):
    ctx, pg = first_launch(browser, server, reduced=True)
    try:
        for i in range(1, 4):
            pg.click("#tourNext")
            pg.wait_for_function("i=>[...document.querySelectorAll('#tourDots i')].findIndex(d=>d.classList.contains('on'))===i", arg=i, timeout=1500)
        assert pg.evaluate("()=>getComputedStyle(document.querySelector('#tourC3 .paper')).animationName") == "none"
        pg.wait_for_timeout(300)
        pg.click("#tourNext")
        closed(pg)
        assert flag(pg) == "1" and not pg.errors, pg.errors
    finally:
        ctx.close()


def test_illustrations_are_inline_and_self_made(browser, server):
    ctx, pg = first_launch(browser, server)
    try:
        r = pg.evaluate("""()=>({svgs:document.querySelectorAll('#tourCards .tart > svg').length, imgs:document.querySelectorAll('#tourOv img, #tourOv image, #tourOv use').length,
          ext:document.querySelectorAll('#tourOv [href],#tourOv [src]').length})""")
        assert r == {"svgs": 4, "imgs": 0, "ext": 0}, r
        html = pg.evaluate("()=>document.getElementById('tourOv').outerHTML")
        for brand in ["Kodak", "Fuji", "Portra", "Ilford", "Polaroid", "Instax"]:
            assert brand not in html, brand
    finally:
        ctx.close()
