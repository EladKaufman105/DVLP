"""0.1.14: saving on Android 8 / 9 asks for the storage permission; an export that dies half way is tried again, smaller, instead of ending with no picture."""
import base64, functools, http.server, os, threading

import pytest

from conftest import ROOT, open_image

L = "window.__filmLab"
SHIM = open(os.path.join(ROOT, "app/src/main/assets/dvlp-shim.js"), encoding="utf-8").read()
DNG = os.path.join(ROOT, "tests/data/synthetic_chart.dng")

# the native side as Android 8 / 9 shows it to the page: no permission until the person answers the dialog
NATIVE = """window.__n={ok:%s,answer:%s,blocked:%s,asked:0,saved:[],settings:0};
window.DVLPNative={insets:()=>'{"t":0,"r":0,"b":0,"l":0}',takePending:()=>'',haptic(){},hapticLevel(){},
 storageReady:()=>__n.ok, storageAsk(){ __n.asked++; setTimeout(()=>{ __n.ok=__n.answer; window.__dvlpStorage(__n.answer,__n.blocked); },50); }, openAppSettings(){ __n.settings++; },
 saveBegin(n){ if(!__n.ok) return ''; __n.cur={n,len:0}; return 'id'; }, saveAppend(i,b){ __n.cur.len+=atob(b).length; return true; },
 saveCommit(){ __n.saved.push(__n.cur); return 'content://media/external/images/media/7'; }, saveAbort(){}, openSaved:()=>true, shareSaved:()=>true};"""


@pytest.fixture(scope="module")
def apk_server():
    """The files as the APK carries them (the PWA build brings its own download helper, which would hide the native one)."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(ROOT, "app/src/main/assets/web")))
    threading.Thread(target=h.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % h.server_address[1]
    h.shutdown()


def native_page(browser, ok, answer, blocked=False):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    j = lambda b: "true" if b else "false"
    ctx.add_init_script(NATIVE % (j(ok), j(answer), j(blocked)))
    ctx.add_init_script(SHIM)
    return ctx, ctx.new_page()


def export(pg):
    pg.wait_for_function("%s.hasLut(%s.S.film) && %s.hasDeep(%s.S.film)" % (L, L, L, L), timeout=30000)   # until both strips are in, the button only says "film is loading"
    pg.wait_for_timeout(300)
    n = pg.evaluate("%s.S.printN" % L)
    pg.locator("#saveBtn").click()
    pg.wait_for_function("n=>%s.S.printN>n && !%s.S.exporting" % (L, L), arg=n, timeout=90000)


def test_first_save_asks_for_storage_and_then_saves(browser, apk_server, synth_png):
    ctx, pg = native_page(browser, ok=False, answer=True)
    try:
        open_image(pg, apk_server, synth_png)
        export(pg)
        n = pg.evaluate("__n")
        assert n["asked"] == 1 and len(n["saved"]) == 1 and n["saved"][0]["len"] > 1000, n
        export(pg)                                                   # allowed once: never asked again
        n = pg.evaluate("__n")
        assert n["asked"] == 1 and len(n["saved"]) == 2, n
    finally:
        ctx.close()


@pytest.mark.parametrize("blocked", [False, True])
def test_refused_storage_says_why(browser, apk_server, synth_png, blocked):
    ctx, pg = native_page(browser, ok=False, answer=False, blocked=blocked)
    try:
        open_image(pg, apk_server, synth_png)
        export(pg)
        assert pg.evaluate("__n.saved.length") == 0
        t = pg.locator("#toast")
        t.wait_for(state="visible", timeout=5000)
        assert "גישה לאחסון" in t.inner_text(), t.inner_text()
        pg.locator("#toast button").first.click()
        if blocked:
            assert pg.evaluate("__n.settings") == 1                  # the system will not ask again: go to the settings page
        else:
            pg.wait_for_selector("#ov.show", timeout=5000)           # the picture itself is still there
        assert pg.evaluate("__n.asked") == 1
    finally:
        ctx.close()


def test_newer_android_never_asks(browser, apk_server, synth_png):
    ctx, pg = native_page(browser, ok=True, answer=False)
    try:
        open_image(pg, apk_server, synth_png)
        export(pg)
        n = pg.evaluate("__n")
        assert n["asked"] == 0 and len(n["saved"]) == 1, n
    finally:
        ctx.close()


def test_encoder_giving_nothing_is_retried_smaller(page, server, synth_png):
    """toBlob() answers null when the phone cannot allocate the picture: that used to end the export at once."""
    open_image(page, server, synth_png)
    page.wait_for_function("%s.hasLut(%s.S.film)" % (L, L), timeout=30000)
    r = page.evaluate("""async()=>{ const P=HTMLCanvasElement.prototype,o=P.toBlob; let n=0; const W=[];
      P.toBlob=function(cb,...a){ W.push(this.width); if(n++<2) cb(null); else o.call(this,cb,...a); };
      try{ const b=await window.__filmLab.renderFull('image/jpeg',.9); return {size:b.size,W}; }finally{ P.toBlob=o; } }""")
    assert r["size"] > 500 and len(r["W"]) == 3 and r["W"][0] > r["W"][1] > r["W"][2], r


def test_raw_export_survives_losing_the_graphics_context(page, server):
    """A weak phone can drop the WebGL context in the middle of a big RAW export: the file is developed again and the export still ends with a real picture."""
    page.goto(server, wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    page.evaluate("""async b64=>{const s=atob(b64),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);
      window.DVLP_openFiles([new File([u],'p9.dng',{type:'image/x-adobe-dng'})]);}""", base64.b64encode(open(DNG, "rb").read()).decode())
    page.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && window.__filmLab.S.raw && !window.__filmLab.S.loading", timeout=60000)
    page.wait_for_function("%s.hasLut(%s.S.film)" % (L, L), timeout=30000)
    if page.evaluate("%s.engineKind()" % L) != "webgl":
        pytest.skip("no WebGL2 here")
    r = page.evaluate("""async()=>{ const L=window.__filmLab,W=L.S.img.w; let lost=0;
      window.__dvlpExportFail=t=>{ if(t===0){ lost++; L.glTest('lose'); setTimeout(()=>L.glTest('restore'),300); } };
      const b=await L.renderFull('image/jpeg',.9); window.__dvlpExportFail=null;
      const im=await createImageBitmap(b),c=document.createElement('canvas'); c.width=c.height=32; const x=c.getContext('2d'); x.drawImage(im,0,0,32,32);
      const d=x.getImageData(0,0,32,32).data; let mx=0,s=0; for(let i=0;i<d.length;i+=4){ mx=Math.max(mx,d[i+1]); s+=d[i+1]; }
      return {lost,w:im.width,W,mx,mean:s/1024,raw:!!L.S.raw}; }""")
    assert r["lost"] == 1 and r["raw"] and r["mx"] > 60 and r["mean"] > 5, r
    assert 0 < r["w"] < r["W"], r


def test_manifest_and_native_side_agree():
    man = open(os.path.join(ROOT, "app/src/main/AndroidManifest.xml"), encoding="utf-8").read()
    kt = open(os.path.join(ROOT, "app/src/main/java/com/eladkaufman/dvlp/MainActivity.kt"), encoding="utf-8").read()
    assert "WRITE_EXTERNAL_STORAGE" in man and 'maxSdkVersion="28"' in man
    assert "ActivityResultContracts.RequestPermission()" in kt and "fun storageAsk()" in kt and "fun storageReady()" in kt


# ---------------------------------------------------------------- 0.1.15: the gallery first, and Share in the roll
AND = "Mozilla/5.0 (Linux; Android 14; V2408A) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36"


def test_android_opens_the_gallery_and_keeps_a_way_to_files(browser, server, synth_png):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, user_agent=AND)
    pg = ctx.new_page()
    try:
        pg.goto(server, wait_until="load")
        pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
        assert pg.evaluate("['file','fileMulti','fileBatch','fileRoll'].map(i=>document.getElementById(i).accept)") == ["image/*"] * 4
        b = pg.locator("#hFiles")
        assert b.is_visible() and b.bounding_box()["height"] >= 44
        assert ".cr3" in pg.evaluate("document.getElementById('fileAny').accept")
        with pg.expect_file_chooser() as fc:
            b.click()
        fc.value.set_files([{"name": "a.png", "mimeType": "image/png", "buffer": synth_png}])
        pg.wait_for_function("%s.S.mode==='edit' && %s.S.img && !%s.S.batch" % (L, L, L), timeout=30000)
    finally:
        ctx.close()


def test_computers_keep_the_raw_list(page, server):
    page.goto(server, wait_until="load")
    page.wait_for_function("window.DVLP_ready===true", timeout=30000)
    acc = page.evaluate("['file','fileMulti','fileBatch','fileRoll'].map(i=>document.getElementById(i).accept)")
    assert all(".dng" in a and ".cr3" in a for a in acc), acc
    assert not page.locator("#hFiles").is_visible()


def test_share_from_the_roll(browser, apk_server, synth_png):
    ctx, pg = native_page(browser, ok=True, answer=True)
    ctx.add_init_script("window.__sh=[];window.__gone=false;DVLPNative.findSaved=(u,n)=>{ __sh.push(['find',u,n]); return __gone?'':(u||'content://byname/1'); };DVLPNative.shareSaved=(u,m)=>{ __sh.push(['share',u,m]); return true; };DVLPNative.shareSavedAll=j=>{ __sh.push(['all',j]); return true; };")
    try:
        open_image(pg, apk_server, synth_png)
        export(pg)
        pg.wait_for_function("%s.ROLL.entries.length===1" % L, timeout=20000)
        assert pg.evaluate("%s.ROLL.entries[0].uris" % L) == ["content://media/external/images/media/7"]
        pg.evaluate("history.back()"); pg.wait_for_function("%s.S.mode==='home'" % L, timeout=10000)
        pg.locator("#rollStrip .rf").first.click()
        s = pg.locator("#raShare"); s.wait_for(state="visible", timeout=5000)
        s.click()
        assert pg.evaluate("__sh.at(-1)") == ["share", "content://media/external/images/media/7", "image/jpeg"]
        # a print from before the address was kept: found by its name; a deleted one says so
        pg.evaluate("%s.ROLL.entries[0].uris=undefined; __sh.length=0" % L); s.click()
        assert pg.evaluate("__sh[0][2]").endswith(".jpg") and pg.evaluate("__sh[1][1]") == "content://byname/1"
        pg.evaluate("__gone=true;__sh.length=0"); s.click()
        assert pg.evaluate("__sh.length") == 1
        pg.wait_for_function("document.body.innerText.includes('כבר לא בגלריה')", timeout=5000)
        pg.wait_for_timeout(600)                                                          # the entrance and press animations are over
        e, h = pg.locator("#raEdit").bounding_box(), s.bounding_box()
        assert abs(e["y"] - h["y"]) < 2 and e["width"] > h["width"] > 90, (e, h)          # side by side
        assert pg.evaluate("""()=>{ const r=document.getElementById('toast').getBoundingClientRect(), t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2); return !!t&&!!t.closest('#toast'); }""")   # on top of the print, not behind it
        w = [pg.locator(i).bounding_box() for i in ("#raApply", "#raCode", "#raDel")]
        assert max(x["y"] for x in w) - min(x["y"] for x in w) < 2 and min(x["width"] for x in w) > 90, w
        if os.environ.get("DVLP_SHOT"):
            pg.screenshot(path=os.environ["DVLP_SHOT"])
    finally:
        ctx.close()


# ---------------------------------------------------------------- RAW highlights: one smooth bend up to the file's own white
def test_raw_highlight_bend_in_shader_and_js_twin():
    """Mid-tones untouched, never folding back, white exactly at the file's white, and more room below white than the old exponential shoulder left."""
    import numpy as np
    html = open(os.path.join(ROOT, "web/index.html"), encoding="utf-8").read()
    assert "float a=mix(.45,.1,u_hi),W=clamp(u_gain,1.,2.5);" in html and "a=0.45+(0.1-0.45)*(P.hi/100),WP=clampN(gain,1,2.5)" in html   # the GPU pass and its JS twin use the same numbers

    def bend(x, gain, a=.45):
        w = min(max(gain, 1), 2.5); s = (w - a) / (1 - a); u = np.clip((x - a) / (w - a), 0, 1)
        return np.where(x < a, x, a + (1 - a) * u * s / (1 + (s - 1) * u))
    for gain in (.5, 1., 1.11, 1.37, 2.5, 8.):
        x = np.linspace(0, gain, 4001); y = bend(x, gain)
        assert (np.diff(y) >= -1e-12).all() and np.allclose(y[x < .45], x[x < .45]) and np.abs(np.diff(y)).max() < 1.01 * gain / 4000, gain
        if gain >= 1:
            assert abs(y[-1] - 1) < 1e-9
    old = lambda x: np.where(x < .78, x, .78 + .22 * (1 - np.exp(-(x - .78) / .22)))
    assert 1 - bend(np.array([.96]), 1.37)[0] > 1.8 * (1 - old(.96) / old(1.5))
