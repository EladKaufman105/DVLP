"""0.1.18: two fingers on the photo only look closer. The crop changes in the crop panel alone, and the export is always the whole picture."""
import base64
import io

import numpy as np
import pytest
from PIL import Image

from conftest import open_image

EXPORT = """async()=>{ const b=await __filmLab.renderFull('image/jpeg',.95); const u=new Uint8Array(await b.arrayBuffer()); let s=''; for(let i=0;i<u.length;i+=8192) s+=String.fromCharCode.apply(null,u.subarray(i,i+8192)); return btoa(s); }"""
STATE = """()=>{ const F=__filmLab,v=document.getElementById('view'),r=v.getBoundingClientRect(); return {z:F.VZ.z,x:F.VZ.x,y:F.VZ.y,hi:F.VZ.hi,cz:F.S.crop.z,px:F.S.crop.px,py:F.S.crop.py,w:v.width,rw:r.width,chip:!document.getElementById('vzChip').hidden,txt:document.getElementById('vzTxt').textContent,held:F.S.held}; }"""


def photo(w=1600, h=2000):
    rng = np.random.default_rng(4)
    a = np.kron(rng.integers(40, 215, (h // 20, w // 20, 3), dtype=np.uint8), np.ones((20, 20, 1), np.uint8))
    b = io.BytesIO(); Image.fromarray(a).save(b, "PNG"); return b.getvalue()


def export(pg):
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(pg.evaluate(EXPORT)))).convert("RGB")).astype(int)


def touch(pg):
    c = pg.context.new_cdp_session(pg)

    def send(kind, *pts):
        c.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
    return send


def centre(pg):
    b = pg.locator("#stage").bounding_box(); return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def pinch(pg, d0, d1, end=True, at=None):
    send = touch(pg); x, y = at or centre(pg)
    send("touchStart", (x - d0, y)); send("touchStart", (x - d0, y), (x + d0, y))
    for i in range(1, 7):
        d = d0 + (d1 - d0) * i / 6; send("touchMove", (x - d, y), (x + d, y))
    if end:
        send("touchEnd")
    return send


@pytest.fixture()
def pg3(browser, server):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.errors = []; pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    open_image(pg, server, photo()); pg.evaluate("()=>{__filmLab.S.grain=0}"); pg.wait_for_timeout(1500)
    yield pg
    assert not pg.errors
    ctx.close()


def test_pinch_only_looks_closer(pg3):
    before, s0 = export(pg3), pg3.evaluate(STATE)
    pinch(pg3, 30, 90)
    s = pg3.evaluate(STATE)
    assert 2.5 < s["z"] < 3.5 and s["chip"] and s["txt"].endswith("×") and abs(s["rw"] / s0["rw"] - s["z"]) < .05
    assert (s["cz"], s["px"], s["py"]) == (s0["cz"], s0["px"], s0["py"]) == (1, .5, .5)
    pg3.wait_for_function("__filmLab.VZ.hi", timeout=8000); pg3.wait_for_timeout(500)
    assert pg3.evaluate(STATE)["w"] > s0["w"] * 1.5                      # at rest it is drawn with more of the photo's own pixels
    after = export(pg3)
    assert after.shape == before.shape == (2000, 1600, 3) and np.abs(after - before).mean() < .5   # the whole picture, the same picture
    assert pg3.evaluate("()=>__filmLab.VZ.z") > 2.5                      # and exporting does not disturb the view
    pg3.locator("#vzChip").tap(); pg3.wait_for_timeout(500)
    s = pg3.evaluate(STATE); assert s["z"] == 1 and not s["chip"] and s["w"] == s0["w"] and abs(s["rw"] - s0["rw"]) < 1


def test_zoomed_view_pans_and_stays_inside(pg3):
    pinch(pg3, 30, 90); send = touch(pg3); x, y = centre(pg3); s0 = pg3.evaluate(STATE)
    send("touchStart", (x, y))
    for i in range(1, 6):
        send("touchMove", (x + 12 * i, y + 8 * i))
    s = pg3.evaluate(STATE); assert not s["held"] and 20 < s["x"] - s0["x"] < 62 and s["cz"] == 1 and s["px"] == .5
    for i in range(1, 12):
        send("touchMove", (x + 60 + 90 * i, y))
    send("touchEnd")
    st, v = pg3.locator("#stage").bounding_box(), pg3.locator("#view").bounding_box()
    assert v["x"] <= st["x"] + 1 and v["x"] + v["width"] >= st["x"] + st["width"] - 1        # no empty strip at the side
    send("touchStart", (x, y)); pg3.wait_for_timeout(400); assert pg3.evaluate(STATE)["held"]; send("touchEnd"); assert not pg3.evaluate(STATE)["held"]   # hold still shows the original


def test_point_under_the_fingers_stays(pg3):
    x, y = centre(pg3); at = (x + 60, y - 80); q = "([x,y])=>{const r=document.getElementById('view').getBoundingClientRect();return [(x-r.left)/r.width,(y-r.top)/r.height]}"
    a = pg3.evaluate(q, list(at)); pinch(pg3, 30, 75, at=at); b = pg3.evaluate(q, list(at))
    assert abs(a[0] - b[0]) < .02 and abs(a[1] - b[1]) < .02


def test_pinch_back_and_new_photo_reset(pg3, server):
    send = pinch(pg3, 30, 80, end=False); x, y = centre(pg3); send("touchMove", (x - 20, y), (x + 20, y)); send("touchEnd")
    assert pg3.evaluate(STATE)["z"] == 1
    pinch(pg3, 30, 80); assert pg3.evaluate(STATE)["z"] > 2
    pg3.evaluate("""async b=>{const r=await fetch('data:image/png;base64,'+b); const f=new File([await r.blob()],'b.png',{type:'image/png'}); __filmLab.__old=__filmLab.S.img; window.DVLP_openFiles([f]);}""", base64.b64encode(photo(800, 600)).decode())
    pg3.wait_for_function("__filmLab.S.img&&__filmLab.S.img.w===800&&!__filmLab.S.loading"); pg3.wait_for_timeout(1500)
    s = pg3.evaluate(STATE); assert s["z"] == 1 and not s["chip"]


def test_crop_panel_still_crops_with_two_fingers(pg3):
    pinch(pg3, 30, 80); assert pg3.evaluate(STATE)["z"] > 2
    pg3.evaluate("()=>{__filmLab.openDock('light')}"); pg3.wait_for_timeout(500)
    pg3.evaluate("()=>{__filmLab.dockSel('crop')}"); pg3.wait_for_timeout(500)
    s = pg3.evaluate(STATE); assert s["z"] == 1 and not s["chip"]        # the crop panel always shows the real crop
    pinch(pg3, 25, 60); s = pg3.evaluate(STATE); assert s["cz"] > 1.8 and s["z"] == 1
    out = export(pg3); assert out.shape[1] < 900
