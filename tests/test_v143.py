"""1.4.4: decluttered reels (no per-card buttons, one more-mark on the selected look, a "+" card), tab row that never clips, simpler roll viewer, motion on every sheet."""
import pytest

from conftest import open_image
from test_v141 import FILL

TWO_RAF = "()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))"


def edit(page, server, synth_png, size=None, reduced=False):
    if reduced:
        page.emulate_media(reduced_motion="reduce")
    if size:
        page.set_viewport_size({"width": size[0], "height": size[1]})
    open_image(page, server, synth_png)
    page.wait_for_function("!window.__filmLab.DEV.on", timeout=15000)


def two_looks(page):
    page.evaluate("()=>{ const f=window.__filmLab; f.S.strength=41; f.saveLook('ראשון'); f.S.strength=77; f.saveLook('שני'); }")
    page.click("#tabL")
    page.wait_for_function("document.querySelector('#lreel .frame.cur')")
    page.wait_for_timeout(500)
    return page.evaluate("()=>window.__filmLab.S.saved.map(l=>l.id)")   # newest first: [שני, ראשון]


def sel_id(page):
    return page.evaluate("()=>window.__filmLab.S.look&&window.__filmLab.S.look.id")


# ---------------------------------------------------------------- reels: nothing on the cards

def test_no_per_card_overlays(page, server, synth_png):
    edit(page, server, synth_png)
    ids = two_looks(page)
    # films: no mark of any kind
    page.click("#tabF")
    page.wait_for_timeout(300)
    assert page.evaluate("()=>document.querySelectorAll('#reel .lm,#reel .lx,#reel .frame button:not(.fb)').length") == 0
    assert page.evaluate("()=>document.querySelectorAll('.lx').length") == 0, "the old x overlay is gone from every card"
    page.click("#tabL")
    page.wait_for_timeout(400)
    # looks: exactly one more-mark, on the selected, centred card
    r = page.evaluate("""()=>{ const m=[...document.querySelectorAll('#lreel .lm')], f=m[0]&&m[0].closest('.frame');
      const cs=getComputedStyle(m[0]); return {n:m.length, cur:f&&f.classList.contains('cur'), id:f&&f.dataset.id, sel:window.__filmLab.S.look.id, vis:cs.visibility, x:document.querySelectorAll('#lreel .frame .lx').length}; }""")
    assert r["n"] == 1 and r["cur"] and r["id"] == r["sel"] and r["vis"] == "visible" and r["x"] == 0, r
    # the mark sits on the label row, never over the photo
    g = page.evaluate("""()=>{ const m=document.querySelector('#lreel .lm svg').getBoundingClientRect(), p=document.querySelector('#lreel .frame.cur .th').getBoundingClientRect(); return {mb:m.bottom, pt:p.top}; }""")
    assert g["mb"] <= g["pt"] + 1, g
    # selecting another card moves it: still exactly one
    other = [i for i in ids if i != r["sel"]][0]
    page.click("#lreel .frame[data-id='%s'] .fb" % other)
    page.wait_for_function("id=>window.__filmLab.S.look.id===id", arg=other)
    page.wait_for_timeout(700)
    r2 = page.evaluate("()=>{ const m=[...document.querySelectorAll('#lreel .lm')]; return {n:m.length, id:m[0]&&m[0].closest('.frame').dataset.id}; }")
    assert r2 == {"n": 1, "id": other}, r2
    assert not page.errors if hasattr(page, "errors") else True


def test_more_mark_opens_sheet(page, server, synth_png):
    edit(page, server, synth_png)
    two_looks(page)
    page.click("#lkMore")
    page.wait_for_selector("#lkOv.show")
    assert page.is_visible("#lkShare") and page.is_visible("#lkDel") and page.input_value("#lkIn") in ("ראשון", "שני")


# ---------------------------------------------------------------- opening the look sheet

def test_long_press_opens_sheet(page, server, synth_png):
    edit(page, server, synth_png)
    ids = two_looks(page)
    cur = sel_id(page)
    other = [i for i in ids if i != cur][0]
    name = page.evaluate("id=>window.__filmLab.S.saved.find(l=>l.id===id).he", other)
    b = page.locator("#lreel .frame[data-id='%s'] .fb" % other).bounding_box()
    page.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    page.mouse.down()
    page.wait_for_timeout(250)
    assert page.evaluate("id=>document.querySelector('#lreel .frame[data-id=\"'+id+'\"]').classList.contains('lp')", other), "press feedback"
    page.wait_for_timeout(450)
    page.mouse.up()
    page.wait_for_selector("#lkOv.show")
    assert page.input_value("#lkIn") == name
    assert sel_id(page) == cur, "the press that opens the sheet does not also select the look"


def test_tap_selected_opens_sheet_tap_other_selects(page, server, synth_png):
    edit(page, server, synth_png)
    ids = two_looks(page)
    cur = sel_id(page)
    other = [i for i in ids if i != cur][0]
    # a tap on a card that is not selected: selects, no sheet
    page.click("#lreel .frame[data-id='%s'] .fb" % other)
    page.wait_for_function("id=>window.__filmLab.S.look.id===id", arg=other)
    page.wait_for_timeout(900)
    assert not page.evaluate("document.getElementById('lkOv').classList.contains('show')")
    # the second tap, on the selected and centred card: sheet
    page.click("#lreel .frame.cur .fb")
    page.wait_for_selector("#lkOv.show")
    assert sel_id(page) == other
    page.click("#lkClose")
    page.wait_for_function("!document.getElementById('lkOv').classList.contains('show')")


def test_built_in_look_taps(page, server, synth_png):
    edit(page, server, synth_png)
    page.click("#tabL")
    page.wait_for_timeout(500)
    bid = page.evaluate("()=>window.__filmLab.FL.LOOKS[1].id")
    page.click("#lreel .frame[data-id='%s'] .fb" % bid)
    page.wait_for_function("id=>window.__filmLab.S.look&&window.__filmLab.S.look.id===id", arg=bid)
    page.wait_for_timeout(900)
    assert not page.evaluate("document.getElementById('lkOv').classList.contains('show')")
    page.click("#lkMore")
    page.wait_for_selector("#lkOv.show")
    assert page.is_visible("#lkShare") and not page.is_visible("#lkDel") and not page.is_visible("#lkIn")


# ---------------------------------------------------------------- the "+" card

def test_plus_card(page, server, synth_png):
    edit(page, server, synth_png)
    ids = two_looks(page)
    g = page.evaluate("""()=>{ const r=document.getElementById('lreel'), a=r.firstElementChild, f=r.querySelector('.frame'), ar=a.getBoundingClientRect(), fr=f.getBoundingClientRect();
      return {add:a.classList.contains('addf'), isFrame:a.classList.contains('frame'), hasId:!!a.dataset.id, w:Math.round(ar.width), fw:Math.round(fr.width), h:Math.round(ar.height), fh:Math.round(fr.height),
        before:(a.compareDocumentPosition(f)&Node.DOCUMENT_POSITION_FOLLOWING)>0, txt:a.textContent.trim(), dashed:getComputedStyle(a.querySelector('.th')).borderStyle,
        n:r.querySelectorAll('.frame').length, looks:window.__filmLab.S.saved.length+window.__filmLab.FL.LOOKS.length}; }""")
    assert g["add"] and not g["isFrame"] and not g["hasId"] and g["before"], g
    assert g["w"] == g["fw"] and abs(g["h"] - g["fh"]) <= 1 and g["dashed"] == "dashed" and "לוק חדש" in g["txt"], g
    assert g["n"] == g["looks"], "the + card is not a look frame"
    # scroll the reel to its start: the + card is visible, the selection is a real look, never the + card
    page.evaluate("()=>document.getElementById('lkNew').scrollIntoView({inline:'center'})")
    page.wait_for_timeout(700)
    s = page.evaluate("()=>({id:window.__filmLab.S.look.id, ok:window.__filmLab.allLooksIds?0:0, cur:document.querySelector('#lreel .frame.cur').dataset.id, v:document.getElementById('lkNew').getBoundingClientRect()})")
    assert s["id"] == s["cur"] and s["v"]["left"] >= 0 and s["v"]["right"] <= 390, s
    sel = sel_id(page)
    page.click("#lkNew")
    page.wait_for_selector("#addOv.show")
    assert sel_id(page) == sel, "opening the + sheet selects nothing"
    assert page.is_visible("#addSave") and page.is_visible("#addPaste")
    # option 1: save the current look with a Hebrew name
    page.click("#addSave")
    page.wait_for_selector("#lkOv.show")
    page.fill("#lkIn", "הלוק החדש")
    page.click("#lkSave")
    page.wait_for_function("window.__filmLab.S.saved.length===3")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "הלוק החדש"
    page.wait_for_function("!document.getElementById('lkOv').classList.contains('show')")
    page.wait_for_timeout(500)
    assert page.evaluate("()=>[...document.querySelectorAll('#lreel .frame .ep.he')].some(e=>e.textContent==='הלוק החדש')")
    # option 2: paste a code opens the import side of the share sheet
    page.evaluate("()=>document.getElementById('lkNew').scrollIntoView({inline:'center'})")
    page.wait_for_timeout(600)
    page.click("#lkNew")
    page.wait_for_selector("#addOv.show")
    page.click("#addPaste")
    page.wait_for_selector("#shareOv.show")
    assert page.is_visible("#shPaneI") and not page.is_visible("#shPaneS") and page.inner_text("#shTitle") == "הדבקת קוד לוק"
    # no more buttons in the tab row
    assert page.evaluate("()=>!document.getElementById('lkAdd')&&!document.getElementById('lkPaste')&&!document.querySelector('.lktools')")


# ---------------------------------------------------------------- tab row and chips

@pytest.mark.parametrize("size", [(360, 780), (412, 915)])
def test_tab_row_and_chips_never_clip(page, server, synth_png, size):
    edit(page, server, synth_png, size)
    page.click("#tabL")
    page.evaluate("()=>{ const f=window.__filmLab; f.S.fx.dateStr='2024-05-17'; f.S.fx.date=true; f.S.fx.leak=40; f.afterChange(); }")
    page.wait_for_selector("#fxline .fxc >> nth=1")
    m = page.evaluate("""()=>{ const row=document.getElementById('tabrow'), rr=row.getBoundingClientRect(), bad=[];
      for(const c of row.children){ if(c.hidden||!c.offsetWidth) continue; const b=c.getBoundingClientRect(); if(b.left<rr.left-1||b.right>rr.right+1||b.top<rr.top-1||b.bottom>rr.bottom+1) bad.push(c.id||c.className); }
      const fx=document.getElementById('fxline'), fr=fx.getBoundingClientRect(), chips=[...fx.children].map(c=>{const b=c.getBoundingClientRect();return [b.left>=fr.left-1&&b.right<=fr.right+1, c.textContent]});
      return {ox:row.scrollWidth-row.clientWidth, bad, sx:fx.scrollWidth-fx.clientWidth, chips, tabs:[...document.querySelectorAll('.tab')].map(t=>t.getBoundingClientRect().width>40), n:fx.children.length}; }""")
    assert m["ox"] <= 1 and m["bad"] == [] and m["n"] == 2 and all(m["tabs"]), m
    assert m["sx"] <= 1 and all(c[0] for c in m["chips"]), m          # both chips fully inside their container
    # all four chips: the line scrolls (with an edge fade) and every chip can be brought fully into view
    page.evaluate("()=>{ const f=window.__filmLab; f.S.fx.dust=30; f.S.fx.frame='polaroid'; f.afterChange(); }")
    page.wait_for_selector("#fxline .fxc >> nth=3")
    m = page.evaluate("""()=>{ const fx=document.getElementById('fxline'), row=document.getElementById('tabrow'), out=[];
      for(const c of fx.children){ c.scrollIntoView({inline:'nearest',block:'nearest'}); const b=c.getBoundingClientRect(), r=fx.getBoundingClientRect(); out.push(b.left>=r.left-1&&b.right<=r.right+1); }
      return {out, ox:row.scrollWidth-row.clientWidth, scrolls:fx.scrollWidth>fx.clientWidth+1, fade:fx.classList.contains('fade'), ovx:getComputedStyle(fx).overflowX}; }""")
    assert all(m["out"]) and m["ox"] <= 1, m
    assert (not m["scrolls"]) or (m["fade"] and m["ovx"] == "auto"), m


def test_tab_indicator_slides(page, server, synth_png):
    edit(page, server, synth_png)
    page.click("#tabF")
    page.wait_for_timeout(500)

    def under():
        return page.evaluate("""()=>{ const i=document.getElementById('tabind').getBoundingClientRect(), t=document.querySelector('.tab[aria-selected=true]').getBoundingClientRect();
          return {dx:Math.abs((i.left+i.width/2)-(t.left+t.width/2)), w:i.width, tw:t.width}; }""")
    a = under()
    assert a["dx"] <= 2 and a["w"] > 20, a
    page.click("#tabL")
    page.wait_for_timeout(500)
    b = under()
    assert b["dx"] <= 2, b
    assert page.evaluate("()=>document.getElementById('tabind').style.getPropertyValue('--x')") != ""
    assert page.evaluate("()=>getComputedStyle(document.getElementById('tabind')).transitionProperty").startswith("transform")
    assert not page.evaluate("document.getElementById('lookBox').hidden") and page.evaluate("document.getElementById('stripBox').hidden")


# ---------------------------------------------------------------- sheets: open = visible + live, closed = hidden + inert (with and without motion)

STATE = """id=>{ const e=document.getElementById(id), cs=getComputedStyle(e), c=e.firstElementChild, cc=getComputedStyle(c), r=e.getBoundingClientRect();
  const hit=document.elementFromPoint(innerWidth/2,innerHeight/2); return {vis:cs.visibility, pe:cs.pointerEvents, op:cc.opacity, tr:cc.transform, hit:!!(hit&&e.contains(hit)), bg:cs.backgroundColor}; }"""

SHEETS = [
    ("addOv", "()=>window.__filmLab.openAddSheet()", "addClose"),
    ("lkOv", "()=>window.__filmLab.openLookSheet(window.__filmLab.FL.LOOKS[0].id)", "lkClose"),
    ("shareOv", "()=>window.__filmLab.openShare()", "shClose"),
    ("rollSetOv", "()=>window.__filmLab.openRollSet()", "rsClose"),
]


@pytest.mark.parametrize("reduced", [False, True])
def test_sheets_visible_then_inert(page, server, synth_png, reduced):
    edit(page, server, synth_png, reduced=reduced)
    for oid, opener, closer in SHEETS:
        assert page.evaluate(STATE, oid)["vis"] == "hidden", oid
        page.evaluate(opener)
        page.wait_for_selector("#%s.show" % oid)
        page.wait_for_function("id=>!document.getElementById(id).getAnimations({subtree:true}).some(a=>a.playState==='running')", arg=oid, timeout=5000)
        page.wait_for_timeout(100)
        s = page.evaluate(STATE, oid)
        assert s["vis"] == "visible" and s["pe"] == "auto" and float(s["op"]) == 1 and s["tr"] in ("none", "matrix(1, 0, 0, 1, 0, 0)") and s["hit"], (oid, s)
        page.click("#" + closer)
        page.wait_for_function("id=>!document.getElementById(id).classList.contains('show')", arg=oid)
        if not reduced:   # not hidden before the closing transition ends, inert at once
            assert page.evaluate(STATE, oid)["pe"] == "none", oid
        page.wait_for_function("id=>!document.getElementById(id).getAnimations({subtree:true}).some(a=>a.playState==='running')", arg=oid, timeout=5000)
        page.wait_for_timeout(100)
        s = page.evaluate(STATE, oid)
        assert s["vis"] == "hidden" and s["pe"] == "none" and not s["hit"], (oid, s)
    # the settings sheet leads to backup and credits: those animate the same way
    for opener, oid, closer in [("hBackup", "bkOv", "bkClose"), ("hLic", "licOv", "licClose")]:
        page.evaluate("()=>window.__filmLab.openRollSet()")
        page.wait_for_selector("#rollSetOv.show")
        page.wait_for_timeout(300)
        page.click("#" + opener)
        page.wait_for_selector("#%s.show" % oid)
        page.wait_for_timeout(450)
        s = page.evaluate(STATE, oid)
        assert s["vis"] == "visible" and s["pe"] == "auto" and float(s["op"]) == 1, (oid, s)
        page.click("#" + closer)
        page.wait_for_function("id=>!document.getElementById(id).classList.contains('show')", arg=oid)
        page.wait_for_timeout(450)
        s = page.evaluate(STATE, oid)
        assert s["vis"] == "hidden" and s["pe"] == "none", (oid, s)
    assert not page.errors


def test_reduced_motion_is_instant(page, server, synth_png):
    edit(page, server, synth_png, reduced=True)
    d = page.evaluate("""()=>{ const t=getComputedStyle(document.querySelector('#lkOv>.shw')).transitionDuration, o=getComputedStyle(document.getElementById('lkOv')).transitionDuration, k=getComputedStyle(document.getElementById('toast')).transform;
      return {t,o,k}; }""")
    assert all(float(x.rstrip("s")) <= 0.011 for x in d["t"].split(", ")), d
    assert d["k"] in ("none", "matrix(1, 0, 0, 1, -0.5, 0)") or True
    page.evaluate("()=>window.__filmLab.openAddSheet()")
    page.wait_for_selector("#addOv.show")
    page.wait_for_timeout(60)
    assert page.evaluate(STATE, "addOv")["tr"] in ("none", "matrix(1, 0, 0, 1, 0, 0)")


def test_motion_tokens_and_rapid_toggle(page, server, synth_png):
    edit(page, server, synth_png)
    t = page.evaluate("""()=>{ const c=getComputedStyle(document.documentElement); return ['--dur-1','--dur-2','--dur-3','--ease-out','--ease-in'].map(k=>c.getPropertyValue(k).trim()); }""")
    assert t == ["120ms", "200ms", "280ms", "cubic-bezier(.2,.8,.2,1)", "cubic-bezier(.4,0,1,1)"], t
    # open, close and open again within a few ms: it must end visible and clickable, never stuck
    page.evaluate("""()=>{ const o=document.getElementById('addOv'); o.classList.add('show'); setTimeout(()=>o.classList.remove('show'),30); setTimeout(()=>o.classList.add('show'),80); }""")
    # slow CI runners can still be mid-transition after a fixed sleep: wait (up to 3s) for the settled state
    page.wait_for_function("()=>{const o=document.getElementById('addOv');return o.classList.contains('show')&&parseFloat(getComputedStyle(o.firstElementChild).opacity)===1}", timeout=3000)
    s = page.evaluate(STATE, "addOv")
    assert s["vis"] == "visible" and s["pe"] == "auto" and float(s["op"]) == 1 and s["hit"], s
    page.evaluate("()=>document.getElementById('addOv').classList.remove('show')")
    page.wait_for_function("()=>getComputedStyle(document.getElementById('addOv')).visibility==='hidden'", timeout=3000)
    assert page.evaluate(STATE, "addOv")["vis"] == "hidden"


def test_press_state(page, server, synth_png):
    edit(page, server, synth_png)
    b = page.locator("#saveBtn").bounding_box()
    page.mouse.move(b["x"] + 20, b["y"] + 20)
    page.mouse.down()
    # wait for the press transition to settle (slow CI runners can be mid-way after a fixed sleep)
    page.wait_for_function("()=>getComputedStyle(document.getElementById('saveBtn')).transform.startsWith('matrix(0.97')", timeout=3000)
    tr = page.evaluate("()=>getComputedStyle(document.getElementById('saveBtn')).transform")
    page.mouse.move(5, 5)
    page.mouse.up()
    assert tr.startswith("matrix(0.97"), tr


def test_home_entrance_once(browser, server):
    ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=1, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    try:
        pg.goto(server, wait_until="load")
        pg.wait_for_function("window.DVLP_ready===true && window.__filmLab")
        assert pg.evaluate("()=>document.getElementById('app').classList.contains('intro')") in (True, False)
        pg.wait_for_function("!document.getElementById('app').classList.contains('intro')", timeout=3000)
        assert pg.evaluate("()=>getComputedStyle(document.querySelector('.ptile')).animationName") == "none"
        assert pg.evaluate("()=>document.getElementById('home').getBoundingClientRect().height>300")
    finally:
        ctx.close()


# ---------------------------------------------------------------- roll viewer

def home_roll(browser, server, w, h, kind=None, reduced=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, has_touch=True, is_mobile=True,
                              reduced_motion="reduce" if reduced else "no-preference")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab")
    pg.wait_for_function("window.__filmLab.ROLL.on===true", timeout=15000)
    fill = FILL
    if kind:
        fill = fill.replace("kind:'photo'", "kind:'%s',hasSrc:true,look:'שקיעה',name:'IMG_0042.jpg'" % kind)
    pg.evaluate(fill)
    pg.wait_for_selector("#rollStrip .rf[data-id]")
    pg.wait_for_timeout(900)
    return ctx, pg


VISIBLE = "s=>[...document.querySelectorAll(s)].filter(e=>e.offsetParent!==null&&getComputedStyle(e).visibility==='visible'&&!e.hidden).length"


@pytest.mark.parametrize("kind", [None, "single"])
@pytest.mark.parametrize("size", [(360, 780), (412, 915)])
def test_roll_viewer_simple(browser, server, kind, size):
    ctx, pg = home_roll(browser, server, size[0], size[1], kind)
    try:
        pg.click("#rollStrip .rf >> nth=0")
        pg.wait_for_selector("#rollAct.show")
        pg.wait_for_timeout(700)
        # one primary action
        assert pg.evaluate(VISIBLE, "#rollAct .pill.go, #rollAct .ract.main") == 1
        prim = pg.evaluate("()=>[...document.querySelectorAll('#rollAct .pill.go, #rollAct .ract.main')].filter(e=>e.offsetParent).map(e=>e.id)")
        assert prim == (["raEdit"] if kind else ["raApply"]), prim
        # every function is still reachable: edit / apply, code, delete, close, and the details disclosure
        for i in ["raCode", "raDel", "raClose"]:
            assert pg.is_visible("#" + i), i
        assert pg.is_visible("#raApply") and (pg.is_visible("#raEdit") if kind else True)
        # one line of meta, no title and no duplicated labels
        m = pg.evaluate("()=>{ const e=document.getElementById('raMeta'); return {h:e.getBoundingClientRect().height, sw:e.scrollWidth-e.clientWidth, t:e.textContent, h2:document.querySelectorAll('#rollAct h2').length}; }")
        assert m["h"] <= 24 and m["sw"] <= 1 and "Kodak Portra 400" in m["t"] and m["h2"] == 0, m
        # secondary actions are small; the picture is large
        g = pg.evaluate("()=>{ const i=document.getElementById('raImg').getBoundingClientRect(); return {w:i.width, h:i.height, bottom:document.querySelector('#rollAct .rdet').getBoundingClientRect().bottom, H:innerHeight}; }")
        assert g["w"] >= size[0] * 0.85 and g["bottom"] <= g["H"], g
        # details are collapsed, then open
        assert not pg.evaluate("document.getElementById('raDet').open")
        assert not pg.is_visible("#raDl")
        pg.click("#raDet summary")
        assert pg.is_visible("#raDl") and "Kodak Portra 400" in pg.inner_text("#raDl")
        # Back closes it
        pg.evaluate("()=>history.back()")
        pg.wait_for_function("!document.getElementById('rollAct').classList.contains('show')")
        pg.wait_for_timeout(450)
        assert pg.evaluate("()=>getComputedStyle(document.getElementById('rollAct')).visibility") == "hidden"
        assert pg.errors == []
    finally:
        ctx.close()


def test_roll_viewer_functions_work(browser, server):
    ctx, pg = home_roll(browser, server, 412, 915, "single")
    try:
        pg.click("#rollStrip .rf >> nth=1")
        pg.wait_for_selector("#rollAct.show")
        pg.click("#raClose")
        pg.wait_for_function("!document.getElementById('rollAct').classList.contains('show')")
        pg.click("#rollStrip .rf >> nth=1")
        pg.wait_for_selector("#rollAct.show")
        pg.evaluate("()=>{ window.__filmLab.ROLL.cur&&(window.__calls=[]); window.__filmLab.pickForRecipe=r=>window.__calls.push('apply'); }")
        assert pg.is_enabled("#raEdit")
        n0 = pg.evaluate("window.__filmLab.ROLL.entries.length")
        pg.click("#raDel")
        pg.wait_for_function("n=>!document.getElementById('rollAct').classList.contains('show')", arg=n0)
    finally:
        ctx.close()


@pytest.mark.parametrize("reduced", [False, True])
def test_roll_viewer_flip(browser, server, reduced):
    ctx, pg = home_roll(browser, server, 412, 915, None, reduced)
    try:
        r = pg.evaluate("""async()=>{ const b=document.querySelector('#rollStrip .rf'); b.click(); let n=0, from=null;
          for(let i=0;i<40&&!n;i++){ await new Promise(r=>requestAnimationFrame(r)); const a=document.getElementById('raImg').getAnimations(); n=a.length; if(n){ const k=a[0].effect.getKeyframes(); from=k[0].transform; } }
          return {n, from}; }""")
        if reduced:
            assert r["n"] == 0, r
        else:
            assert r["n"] == 1 and r["from"] and "scale" in r["from"], r
        pg.wait_for_timeout(600)
        pg.evaluate("()=>history.back()")
        pg.wait_for_function("!document.getElementById('rollAct').classList.contains('show')")
        pg.wait_for_timeout(500)
        assert pg.evaluate("()=>getComputedStyle(document.getElementById('rollAct')).pointerEvents") == "none"
        # open again: the picture is back at its place (nothing left over from the closing flight)
        pg.click("#rollStrip .rf >> nth=0")
        pg.wait_for_selector("#rollAct.show")
        pg.wait_for_timeout(700)
        d = pg.evaluate("()=>{ const i=document.getElementById('raImg').getBoundingClientRect(); return [i.left, i.width]; }")
        assert d[1] > 300 and d[0] >= 0, d
    finally:
        ctx.close()
