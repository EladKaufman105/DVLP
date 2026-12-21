"""0.1.2: panorama + cinema crops, panoramic film frame, wide photo as a 4:5 carousel, add-to-home-screen popup."""
import base64, io, struct

from PIL import Image

from conftest import CHROMIUM_ARGS, open_image

SAVE_HOOK = """()=>{ window.__saved=[]; window.claude={use:async n=>({save:async o=>{ const b=o.data instanceof Blob?o.data:new Blob([o.data]); const u=new Uint8Array(await b.arrayBuffer()); let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192)); window.__saved.push({filename:o.filename,b64:btoa(s)}); return {filename:o.filename}; }})}; }"""


def edit(page, server, synth_png, size=None):
    if size:
        page.set_viewport_size({"width": size[0], "height": size[1]})
    open_image(page, server, synth_png)
    page.wait_for_function("!window.__filmLab.DEV.on", timeout=15000)


def group(page, g):
    if not page.evaluate("()=>document.getElementById('app')?document.getElementById('app').classList.contains('dock-open'):document.querySelector('.app').classList.contains('dock-open')"):
        page.locator("#adjBtn").click()
        page.wait_for_timeout(250)
    page.evaluate("g=>window.__filmLab.dockSel(g)", g)
    page.wait_for_timeout(150)


def settle(page, ms=400):
    page.wait_for_timeout(ms)


# ---------------------------------------------------------------- feature 1: crops

def test_crop_presets_maths(page, server, synth_png):
    edit(page, server, synth_png)
    r = page.evaluate("""()=>{ const F=window.__filmLab.FL; const g=F.cropGeom(6000,4000,{a:'65:24'}), c=F.cropGeom(6000,4000,{a:'2.39'}), v=F.cropGeom(6000,4000,{a:'65:24',sw:true});
      return {list:F.CROP_LIST, ar:[F.CROP_AR['65:24'],F.CROP_AR['2.39']], pan:g.w/g.h, cin:c.w/c.h, vert:v.w/v.h, rp:F.cropRatio({a:'65:24'}), rv:F.cropRatio({a:'2.39',sw:true}),
        clean:F.cropClean({a:'65:24',sw:true}).a, clean2:F.cropClean({a:'2.39'}).a, bad:F.cropClean({a:'2.4'}).a}; }""")
    assert r["list"][:7] == ["orig", "1:1", "4:5", "3:4", "9:16", "16:9", "3:2"] and r["list"][7:] == ["65:24", "2.39"]
    assert abs(r["ar"][0] - 65 / 24) < 1e-9 and abs(r["ar"][0] - 2.39) > .3 and r["ar"][1] == 2.39
    assert abs(r["pan"] - 65 / 24) < 2e-3 and abs(r["cin"] - 2.39) < 2e-3 and abs(r["vert"] - 24 / 65) < 2e-3
    assert abs(r["rp"] - 65 / 24) < 1e-9 and abs(r["rv"] - 1 / 2.39) < 1e-9
    assert (r["clean"], r["clean2"], r["bad"]) == ("65:24", "2.39", "orig")


OLD_CODE = "AWUdUCgARAAAAABNgw~MzoyLDEsMSwwLDIuNSwwLjMsMC42LDEuNA"


def test_codes_round_trip_and_old_code_decodes_the_same(page, server, synth_png):
    edit(page, server, synth_png)
    r = page.evaluate("""([old])=>{ const L=window.__filmLab, F=L.FL, slugs=L.FILMS.map(f=>f.slug);
      const out={};
      const d=F.rcode.decode(old,slugs); out.old={film:d.film,strength:d.strength,seed:d.seed,frame:d.frame,crop:d.crop};
      for(const a of ['65:24','2.39']){
        for(const fr of ['none','pan']){
          const rec={film:slugs[3],strength:80,grain:40,leak:0,dust:0,seed:77,frame:fr,date:false,lt:F.ltClean(null),det:F.detClean(null),crop:F.cropClean({a,sw:a==='65:24',q:0,ang:-3.5,px:.2,py:.7,z:2})};
          const code=F.rcode.encode(rec), b=F.rcode.decode(code,slugs);
          out[a+fr]={code,crop:b.crop,frame:b.frame,same:JSON.stringify(b.crop)===JSON.stringify(rec.crop)};
          // the plain look code (no crop) carries the frame, including the new one
          const plain=F.look.decode(F.rcode.encode(rec,false),slugs); out[a+fr].plainFrame=plain.frame;
        }
      }
      // every old frame index still decodes to the same name
      out.frames=F.look.FRAMES;
      return out; }""", [OLD_CODE])
    assert r["old"]["film"] == "kodak-ektar-100" and r["old"]["frame"] == "print" and r["old"]["strength"] == 80 and r["old"]["seed"] == 77
    assert r["old"]["crop"] == {"a": "3:2", "sw": True, "q": 1, "fl": False, "ang": 2.5, "px": 0.3, "py": 0.6, "z": 1.4, "safe": False}
    for k in ("65:24none", "65:24pan", "2.39none", "2.39pan"):
        assert r[k]["same"], r[k]
        assert r[k]["frame"] == r[k]["plainFrame"] == ("pan" if k.endswith("pan") else "none"), r[k]
    assert r["65:24pan"]["frame"] == "pan" and r["2.39none"]["frame"] == "none"
    assert r["frames"][:5] == ["none", "neg35", "polaroid", "instax", "print"] and r["frames"][5] == "pan"


def test_crop_segment_layout_on_phones(page, server, synth_png):
    for w in (360, 390, 412):
        edit(page, server, synth_png, (w, 800))
        group(page, "crop")
        r = page.evaluate("""()=>{ const bs=[...document.querySelectorAll('.dial[data-k=aspect] .seg button')];
          return {n:bs.length, inside:bs.every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth}), tall:bs.every(b=>b.getBoundingClientRect().height>=43.5),
            clip:bs.filter(b=>b.scrollWidth>b.clientWidth+.5||b.scrollHeight>b.clientHeight+.5).map(b=>b.dataset.a||'swap'), noscroll:document.documentElement.scrollWidth<=innerWidth+1,
            rows:new Set(bs.map(b=>Math.round(b.getBoundingClientRect().top))).size,
            lbl:[...document.querySelectorAll('.dial[data-k=aspect] .seg button.k2')].map(b=>b.innerText.replace(/\\s+/g,' ').trim())}; }""")
        assert r["n"] == 10 and r["inside"] and r["tall"] and r["clip"] == [] and r["noscroll"] and r["rows"] == 2, (w, r)
        assert r["lbl"] == ["פנורמה 65:24", "סינמה 2.39"], r
        # the photo area does not move when the preset changes (the dock keeps its height)
        hs = []
        for a in ("4:5", "65:24", "2.39", "16:9", "9:16", "orig"):
            page.click('.dial[data-k=aspect] [data-a="%s"]' % a); settle(page, 250)
            hs.append(page.evaluate("()=>Math.round(document.getElementById('stage').getBoundingClientRect().height)"))
        assert max(hs) - min(hs) <= 1, (w, hs)
        # swap: vertical panorama
        page.click('.dial[data-k=aspect] [data-a="65:24"]'); settle(page, 250)
        page.click("#cSwap"); settle(page, 250)
        d = page.evaluate("()=>{const D=window.__filmLab.photoDims(); return D.w/D.h;}")
        assert abs(d - 24 / 65) < .01, d
    assert not page.errors, page.errors


# ---------------------------------------------------------------- feature 2: panoramic frame

def test_pan_frame_geometry(page, server, synth_png):
    edit(page, server, synth_png)
    r = page.evaluate("""()=>{ const F=window.__filmLab.FL; return [F.frameGeom('pan',650,240),F.frameGeom('pan',240,650),F.frameGeom('neg35',650,240)]; }""")
    h, v, n = r
    assert (h["W"], h["H"], h["x"], h["y"], h["w"], h["h"], h["u"]) == (684, 350, 17, 55, 650, 240, 10)
    assert (v["W"], v["H"], v["x"], v["y"]) == (350, 684, 55, 17)
    assert {k: n[k] for k in ("W", "H", "x", "y")} == {k: h[k] for k in ("W", "H", "x", "y")}, "same unit and bands as 35 mm"


def test_pan_frame_forces_65_24_and_releases(page, server, synth_png):
    edit(page, server, synth_png)
    ar = lambda: page.evaluate("()=>{const D=window.__filmLab.photoDims(); return D.w/D.h;}")
    assert abs(ar() - 3 / 2) < .01
    group(page, "print")
    page.click('.dial[data-k=frame] [data-f="pan"]'); settle(page)
    r = page.evaluate("()=>{const L=window.__filmLab; return {crop:L.S.crop.a, frame:L.S.fx.frame, view:[document.getElementById('view').width,document.getElementById('view').height], sel:document.querySelector('.dial[data-k=frame] [aria-checked=true]').dataset.f};}")
    assert r["frame"] == "pan" and r["sel"] == "pan" and r["crop"] == "orig"      # the user's crop is untouched
    assert abs(ar() - 65 / 24) < .02
    assert abs(r["view"][0] / r["view"][1] - 68.4 / 35) < .02, r                 # the canvas is the 35 mm strip: (65u + 3.4u) x 35u
    # turning the frame off gives the user's own crop back
    page.click('.dial[data-k=frame] [data-f="none"]'); settle(page)
    assert abs(ar() - 3 / 2) < .01
    # with a crop on top: the frame still wins while it is on, and the crop is back after
    page.evaluate("()=>{window.__filmLab.S.crop.a='1:1'}")
    page.click('.dial[data-k=frame] [data-f="pan"]'); settle(page)
    assert abs(ar() - 65 / 24) < .02
    page.click('.dial[data-k=frame] [data-f="none"]'); settle(page)
    assert abs(ar() - 1) < .01 and page.evaluate("()=>window.__filmLab.S.crop.a") == "1:1"
    # a portrait window (3:4) gives the vertical film, 24:65
    page.evaluate("()=>{window.__filmLab.S.crop.a='3:4'}")
    page.click('.dial[data-k=frame] [data-f="pan"]'); settle(page)
    assert abs(ar() - 24 / 65) < .01
    assert not page.errors, page.errors


def test_pan_frame_portrait_and_export_matches_preview(page, server, synth_png):
    edit(page, server, synth_png)
    page.evaluate("()=>{const L=window.__filmLab; L.S.fx.frame='pan'; L.S.crop.q=1;}")
    ar = page.evaluate("()=>{const D=window.__filmLab.photoDims(); return D.w/D.h;}")
    assert abs(ar - 24 / 65) < 5e-3, ar
    page.evaluate("()=>{window.__filmLab.S.crop.q=0}")
    page.evaluate(SAVE_HOOK)
    page.locator("#saveBtn").click()
    page.wait_for_function("window.__saved && window.__saved.length>0", timeout=60000)
    im = Image.open(io.BytesIO(base64.b64decode(page.evaluate("window.__saved[0].b64"))))
    assert abs(im.width / im.height - 68.4 / 35) < .02, im.size
    # the film border is really there: the top band is dark with sprocket holes (light pixels), not photo content
    px = im.convert("RGB").crop((0, 0, im.width, int(im.height * .15)))
    assert max(px.getdata(), key=lambda c: sum(c))[0] > 180


# ---------------------------------------------------------------- feature 3: carousel

def test_wide_plan_counts(page, server, synth_png):
    edit(page, server, synth_png)
    r = page.evaluate("""()=>{ const S=window.__filmLab.FL.social, o={}; for(const [k,a] of [['pan',65/24],['cin',2.39],['169',16/9],['32',3/2],['54',5/4],['sq',1],['port',24/65],['huge',30]]) o[k]=S.widePlan(a); return o; }""")
    assert (r["pan"]["N"], r["cin"]["N"], r["169"]["N"], r["32"]["N"]) == (3, 3, 2, 2)
    assert [r[k]["ok"] for k in ("pan", "cin", "169", "32", "54", "sq", "port")] == [True, True, True, True, False, False, False]   # >= 1.5 is wide, 3:2 included
    assert r["huge"]["N"] == 10
    p = r["pan"]
    assert (p["W"], p["H"], p["sw"], p["sh"]) == (3240, 1350, 1080, 1350)
    f = p["fit"]
    assert f["w"] == 3240 and f["x"] == 0 and 1190 < f["h"] < 1202 and abs(f["y"] * 2 + f["h"] - 1350) <= 1    # width-limited, centred
    f = r["32"]["fit"]
    assert f["h"] == 1350 and f["w"] == 2025 and f["x"] in (67, 68)    # height-limited, centred


def wide_crop(page, a):
    group(page, "crop")
    page.click('.dial[data-k=aspect] [data-a="%s"]' % a); settle(page, 350)


def test_carousel_chip_visibility(page, server, synth_png):
    edit(page, server, synth_png)
    group(page, "crop")
    vis = lambda: page.evaluate("()=>{const b=document.getElementById('cCar'); return {hidden:b.hidden, shown:b.getBoundingClientRect().width>0, pressed:b.getAttribute('aria-pressed')};}")
    for a, want in (("4:5", False), ("1:1", False), ("9:16", False), ("3:2", True), ("16:9", True), ("65:24", True), ("2.39", True), ("3:4", False)):
        page.click('.dial[data-k=aspect] [data-a="%s"]' % a); settle(page, 250)
        v = vis()
        assert (not v["hidden"] and v["shown"]) == want, (a, v)
    # the chip is 44 px tall and its label fits
    page.click('.dial[data-k=aspect] [data-a="65:24"]'); settle(page, 250)
    g = page.evaluate("()=>{const b=document.getElementById('cCar'),r=b.getBoundingClientRect(); return {h:r.height, clip:b.scrollWidth>b.clientWidth+.5, txt:b.textContent, role:b.tagName};}")
    assert g["h"] >= 43.5 and not g["clip"] and g["txt"] == "פיצול לקרוסלה"
    # the pan frame makes a 4:5 crop wide again (35 mm strip, 1.95), so the chip shows; switching it off hides the chip again
    page.click('.dial[data-k=aspect] [data-a="4:5"]'); settle(page, 250)
    assert vis()["hidden"]
    page.click('.dial[data-k=aspect] [data-a="orig"]'); settle(page, 250)      # 3:2 is wide: the chip shows
    assert not vis()["hidden"]
    page.click('.dial[data-k=aspect] [data-a="3:4"]'); settle(page, 250)
    group(page, "print")
    page.click('.dial[data-k=frame] [data-f="pan"]'); settle(page)             # a portrait window gets the vertical film: narrow, no chip
    group(page, "crop")
    assert vis()["hidden"]
    page.click('.dial[data-k=aspect] [data-a="orig"]'); settle(page, 250)      # landscape: the 35 mm strip is 1.95 wide
    assert not vis()["hidden"]
    ar = page.evaluate("()=>{const L=window.__filmLab,D=L.photoDims(),g=L.FL.frameGeom(L.S.fx.frame,D.w,D.h); return [g.W/g.H, L.FL.social.widePlan(g.W/g.H).N];}")
    assert abs(ar[0] - 68.4 / 35) < .03 and ar[1] == 2, ar


def test_carousel_guides_on_preview(page, server, synth_png):
    edit(page, server, synth_png)
    wide_crop(page, "65:24")
    box = lambda: page.evaluate("()=>{const g=document.getElementById('carG'); return {hidden:g.hidden, n:g.children.length, lefts:[...g.children].map(i=>i.style.left), w:g.getBoundingClientRect().width, vw:document.getElementById('view').getBoundingClientRect().width};}")
    assert box()["hidden"]
    page.click("#cCar"); settle(page, 300)
    b = box()
    assert not b["hidden"] and b["n"] == 3 and b["lefts"][1].startswith("33.3") and b["lefts"][2].startswith("66.6"), b
    assert abs(b["w"] - b["vw"]) < 1.5
    assert page.evaluate("()=>document.getElementById('cCar').getAttribute('aria-pressed')") == "true"
    # nothing was drawn into the canvas: the preview is the same size and the guides are DOM
    # no layout jump: stage height is the same with and without the guides
    h1 = page.evaluate("()=>document.getElementById('stage').getBoundingClientRect().height")
    page.click("#cCar"); settle(page, 300)
    assert box()["hidden"] and page.evaluate("()=>document.getElementById('stage').getBoundingClientRect().height") == h1
    page.click("#cCar"); settle(page, 200)
    # a narrow output hides the guides even though the toggle is still on
    page.click('.dial[data-k=aspect] [data-a="4:5"]'); settle(page, 300)
    assert box()["hidden"]
    page.click('.dial[data-k=aspect] [data-a="2.39"]'); settle(page, 300)
    assert not box()["hidden"]


def jpegs(page, n):
    page.wait_for_function("window.__saved && window.__saved.length>=%d" % n, timeout=90000)
    return page.evaluate("window.__saved")


def test_carousel_export_slices(page, server, synth_png):
    edit(page, server, synth_png)
    wide_crop(page, "65:24")
    page.click("#cCar"); settle(page, 200)
    page.evaluate(SAVE_HOOK)
    page.locator("#saveBtn").click()
    files = jpegs(page, 3)
    page.wait_for_timeout(800)
    files = page.evaluate("window.__saved")
    assert len(files) == 3, [f["filename"] for f in files]
    assert [f["filename"] for f in files] == ["dvlp-carousel-synthetic-%s-%02d.jpg" % (page.evaluate("()=>window.__filmLab.FILMS[window.__filmLab.S.film].slug"), i) for i in (1, 2, 3)]
    ims = []
    for f in files:
        raw = base64.b64decode(f["b64"])
        assert raw[:2] == b"\xff\xd8"
        assert b"Exif" in raw[:200]   # same EXIF handling as a single export
        im = Image.open(io.BytesIO(raw)); assert im.size == (1080, 1350), im.size
        ims.append(im.convert("RGB"))
    # seamless: the pixels at the joins are continuous (the photo runs across the slides edge to edge)
    for a, b in ((0, 1), (1, 2)):
        for y in (700, 750, 800):
            pa, pb = ims[a].getpixel((1079, y)), ims[b].getpixel((0, y))
            assert max(abs(pa[i] - pb[i]) for i in range(3)) < 60, (a, y, pa, pb)
    # text: done row shows the count
    assert "3 שקופיות נשמרו" in page.evaluate("()=>document.getElementById('doneTxt').textContent")
    # roll record: still a single, reopenable, with n = 3
    rec = page.evaluate("""async()=>{ for(let i=0;i<40;i++){ const r=await window.__filmLab.FL.roll.list(); if(r.length) return r.map(e=>({kind:e.kind,n:e.n})); await new Promise(r=>setTimeout(r,100)); } return []; }""")
    assert rec and rec[0] == {"kind": "single", "n": 3}, rec
    assert not page.errors, page.errors


def test_carousel_off_or_narrow_exports_normally(page, server, synth_png):
    edit(page, server, synth_png)
    wide_crop(page, "65:24")
    page.click("#cCar"); settle(page, 150)
    wide_crop(page, "4:5")      # now narrow: the toggle is still remembered but must not apply
    page.evaluate(SAVE_HOOK)
    page.locator("#saveBtn").click()
    page.wait_for_function("window.__saved && window.__saved.length>0", timeout=60000)
    page.wait_for_timeout(800)
    fs = page.evaluate("window.__saved")
    assert len(fs) == 1 and not fs[0]["filename"].startswith("dvlp-carousel"), [f["filename"] for f in fs]
    # and a wide photo with the toggle off is one file as before
    wide_crop(page, "2.39")
    page.click("#cCar"); settle(page, 150)       # toggle off (it was on)
    assert page.evaluate("()=>document.getElementById('cCar').getAttribute('aria-pressed')") == "false"
    page.evaluate(SAVE_HOOK)
    page.locator("#saveBtn").click()
    page.wait_for_function("window.__saved && window.__saved.length>0", timeout=60000)
    page.wait_for_timeout(800)
    assert len(page.evaluate("window.__saved")) == 1


def test_strip_carousel_still_there(page, server, synth_png):
    page.goto(server, wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    r = page.evaluate("()=>{const F=window.__filmLab.FL.social; const p=F.carouselPlan(4,'45'); return [p.N,p.sw,p.sh,F.SLIDE['45'],F.SLIDE['11']];}")
    assert r[1:3] == [1080, 1350] and r[0] >= 2 and r[3] == [1080, 1350] and r[4] == [1080, 1080]
    assert page.evaluate("()=>!!document.getElementById('carBtn')")


# ---------------------------------------------------------------- feature 4: add to home screen

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1"


def a2hs_ctx(browser, ua=IPHONE, touch=True, init=None, w=390, h=844):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if touch else 1, has_touch=touch, is_mobile=touch, user_agent=ua)
    if init:
        ctx.add_init_script(init)
    return ctx


def a2hs_open(ctx, server):
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true", timeout=30000)
    return pg


def test_a2hs_shows_in_ios_mode(browser, server):
    ctx = a2hs_ctx(browser)
    try:
        pg = a2hs_open(ctx, server)
        pg.wait_for_function("document.getElementById('a2hsOv').classList.contains('show')", timeout=8000)
        pg.wait_for_function("document.getElementById('a2hsImg').naturalWidth>0", timeout=8000)   # the picture decodes a moment after the dialog opens
        r = pg.evaluate("""()=>({title:document.getElementById('a2hsTitle').textContent, steps:[...document.querySelectorAll('#a2hsSteps li')].map(l=>l.textContent), go:document.getElementById('a2hsGo').textContent,
          later:document.getElementById('a2hsLater').hidden, focus:document.activeElement.id, img:document.getElementById('a2hsImg').naturalWidth, modal:document.getElementById('a2hsOv').getAttribute('aria-modal')})""")
        assert r["title"] == "הוסיפו את DVLP למסך הבית" and r["go"] == "הבנתי" and r["later"] is True and r["modal"] == "true"
        assert r["steps"] == ["לחצו על כפתור השיתוף", "בחרו ״הוספה למסך הבית״"] and r["focus"] == "a2hsGo" and r["img"] == 192
        # focus stays inside the dialog
        pg.keyboard.press("Tab")
        assert pg.evaluate("()=>document.activeElement.id") == "a2hsGo"
        pg.wait_for_timeout(800)
        pg.screenshot(path="/tmp/claude-0/s/030291346726/scratchpad/dvlp-shots/a2hs-ios-390x844.png")
        pg.click("#a2hsGo")
        pg.wait_for_function("!document.getElementById('a2hsOv').classList.contains('show')", timeout=5000)
        snooze = pg.evaluate("()=>+localStorage.getItem('dvlp.a2hs.snooze')")
        assert snooze > pg.evaluate("()=>Date.now()") + 13 * 864e5
        assert not pg.errors, pg.errors
        # after a reload it stays away
        pg.reload(); pg.wait_for_function("window.DVLP_ready===true", timeout=30000); pg.wait_for_timeout(2500)
        assert not pg.evaluate("()=>document.getElementById('a2hsOv').classList.contains('show')")
    finally:
        ctx.close()


def test_a2hs_escape_and_backdrop_snooze(browser, server):
    for how in ("esc", "backdrop"):
        ctx = a2hs_ctx(browser)
        try:
            pg = a2hs_open(ctx, server)
            pg.wait_for_function("document.getElementById('a2hsOv').classList.contains('show')", timeout=8000)
            if how == "esc":
                pg.keyboard.press("Escape")
            else:
                pg.mouse.click(195, 20)
            pg.wait_for_function("!document.getElementById('a2hsOv').classList.contains('show')", timeout=5000)
            assert pg.evaluate("()=>+localStorage.getItem('dvlp.a2hs.snooze')>Date.now()"), how
        finally:
            ctx.close()


def test_a2hs_menu_mode_and_native_mode(browser, server):
    ctx = a2hs_ctx(browser, ua="Mozilla/5.0 (Android 14; Mobile; rv:125.0) Gecko/125.0 Firefox/125.0")
    try:
        pg = a2hs_open(ctx, server)
        pg.wait_for_function("document.getElementById('a2hsOv').classList.contains('show')", timeout=8000)
        assert pg.evaluate("()=>[...document.querySelectorAll('#a2hsSteps li')].map(l=>l.textContent)") == ["פתחו את תפריט הדפדפן", "בחרו ״הוספה למסך הבית״"]
    finally:
        ctx.close()
    ctx = a2hs_ctx(browser, ua="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
                   init="window.addEventListener('DOMContentLoaded',()=>setTimeout(()=>{const e=new Event('beforeinstallprompt',{cancelable:true}); e.prompt=()=>{window.__prompted=1;return Promise.resolve()}; e.userChoice=Promise.resolve({outcome:'dismissed'}); window.dispatchEvent(e);},300))")
    try:
        pg = a2hs_open(ctx, server)
        pg.wait_for_function("document.getElementById('a2hsOv').classList.contains('show')", timeout=8000)
        assert pg.evaluate("()=>[document.getElementById('a2hsGo').textContent, document.getElementById('a2hsLater').hidden, document.getElementById('a2hsSteps').hidden]") == ["הוספה", False, True]
        pg.click("#a2hsGo")
        pg.wait_for_function("window.__prompted===1", timeout=5000)
    finally:
        ctx.close()


def test_a2hs_hidden_on_desktop_standalone_inapp_and_apk(browser, server):
    cases = [
        ("desktop", dict(touch=False, w=1280, h=800), None),
        ("standalone", dict(init="Object.defineProperty(navigator,'standalone',{value:true})"), None),
        ("instagram", dict(ua=IPHONE + " Instagram 320.0.0.12.108"), None),
        ("webview", dict(ua="Mozilla/5.0 (Linux; Android 14; Pixel 8; wv) AppleWebKit/537.36 Version/4.0 Chrome/124.0 Mobile Safari/537.36"), None),
        ("apk", dict(init="window.DVLPNative={haptic(){},hapticLevel(){}}"), None),
        ("done", dict(init="try{localStorage.setItem('dvlp.a2hs.done','1')}catch(e){}"), None),
    ]
    for name, kw, _ in cases:
        ctx = a2hs_ctx(browser, **kw)
        try:
            pg = a2hs_open(ctx, server)
            pg.wait_for_timeout(2600)
            assert not pg.evaluate("()=>document.getElementById('a2hsOv').classList.contains('show')"), name
        finally:
            ctx.close()


def test_a2hs_waits_for_idle(browser, server, synth_png):
    ctx = a2hs_ctx(browser)
    try:
        pg = a2hs_open(ctx, server)
        pg.evaluate("()=>document.getElementById('a2hsOv').classList.remove('show')")
        # a photo is open: the popup never appears over the editor
        pg2 = ctx.new_page(); pg2.errors = []
        open_image(pg2, server, synth_png)
        pg2.wait_for_timeout(3000)
        assert not pg2.evaluate("()=>document.getElementById('a2hsOv').classList.contains('show')")
    finally:
        ctx.close()
