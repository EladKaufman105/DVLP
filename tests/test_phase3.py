"""Phase 3: crop/straighten, light controls, copy/paste, batch, carousel/story/collage exports, look codes + QR, details/histogram."""
import base64, io, json

import cv2
import numpy as np
import pytest
from PIL import Image

from conftest import synthetic_image, open_image

SAVE_HOOK = """()=>{ window.__saved=[]; window.claude={use:async n=>({save:async o=>{ const b=o.data instanceof Blob?o.data:new Blob([o.data]); const u=new Uint8Array(await b.arrayBuffer()); let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192)); window.__saved.push({filename:o.filename,b64:btoa(s)}); return {filename:o.filename}; }})}; }"""


def png_variant(k, w=384, h=256):
    im = synthetic_image(w, h)
    a = np.asarray(im).astype(np.int32)
    a = np.roll(a, k * 37, axis=1)
    out = io.BytesIO(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out, "PNG")
    return out.getvalue()


def boot(pg, server):
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.evaluate(SAVE_HOOK)


def feed(pg, pngs, names=None):
    b64 = [base64.b64encode(b).decode() for b in pngs]
    pg.evaluate("""([arr,names])=>{ const fs=arr.map((b,i)=>{const bin=atob(b),u=new Uint8Array(bin.length);for(let j=0;j<bin.length;j++)u[j]=bin.charCodeAt(j);return new File([u],names[i],{type:'image/png'});}); window.DVLP_openFiles(fs); }""",
                [b64, names or ["p%d.png" % i for i in range(len(pngs))]])


def to_pil(s):
    return Image.open(io.BytesIO(base64.b64decode(s["b64"])))


def strip_ready(pg, server, n, style="neg"):
    boot(pg, server)
    feed(pg, [png_variant(i) for i in range(n)])
    pg.wait_for_function("window.__filmLab.S.mode==='strip' && window.__filmLab.ST.photos.length===%d && !window.__filmLab.ST.busy" % n, timeout=60000)
    pg.evaluate("s=>{const L=window.__filmLab; L.ST.style=s; L.ST.car=0; L.syncStripUI();}", style)


def test_crop_geometry_no_empty_corners(page, server):
    boot(page, server)
    res = page.evaluate("""()=>{ const bad=[]; for(const a of FL.CROP_LIST) for(const ang of [-15,-7.5,0,6,15]) for(const q of [0,1]) for(const z of [1,1.7]) for(const [px,py] of [[0,0],[1,1],[.5,.5],[0,1]]){
        const c=FL.cropClean({a,ang,q,z,px,py}); const g=FL.cropGeom(384,256,c); const cs=FL.cropCorners(g);
        for(const [x,y] of cs) if(x<-1e-4||x>1+1e-4||y<-1e-4||y>1+1e-4) bad.push([a,ang,q,z,px,py,x,y]); }
        return bad.slice(0,5); }""")
    assert not res, res


def test_crop_export_size(page, server, synth_png):
    open_image(page, server, synth_png)
    page.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img", timeout=30000)
    page.evaluate(SAVE_HOOK)
    r = page.evaluate("""async()=>{const L=window.__filmLab; const out={};
      L.S.crop=FL.cropClean({a:'1:1'}); let b=await L.renderFull('image/jpeg',.9); out.sq=await new Promise(r=>{const i=new Image();i.onload=()=>r([i.naturalWidth,i.naturalHeight]);i.src=URL.createObjectURL(b);});
      L.S.crop=FL.cropClean({a:'9:16',ang:8}); b=await L.renderFull('image/jpeg',.9); out.tall=await new Promise(r=>{const i=new Image();i.onload=()=>r([i.naturalWidth,i.naturalHeight]);i.src=URL.createObjectURL(b);});
      out.geomSq=FL.cropGeom(384,256,FL.cropClean({a:'1:1'})); out.geomTall=FL.cropGeom(384,256,FL.cropClean({a:'9:16',ang:8})); return out;}""")
    assert r["sq"] == [r["geomSq"]["w"], r["geomSq"]["h"]] and r["sq"][0] == r["sq"][1] == 256
    w, h = r["tall"]
    assert [w, h] == [r["geomTall"]["w"], r["geomTall"]["h"]] and abs(w / h - 9 / 16) < 0.02
    assert not page.errors, page.errors


def test_light_neutral_and_effect(page, server, synth_png):
    open_image(page, server, synth_png)
    page.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)
    r = page.evaluate("""async()=>{const L=window.__filmLab; const h=async()=>{const b=await L.renderFull('image/jpeg',.9),u=new Uint8Array(await b.arrayBuffer());let x=2166136261;for(let i=0;i<u.length;i++){x^=u[i];x=Math.imul(x,16777619)>>>0;}return x+':'+u.length;}; const a=await h(); L.S.lt=Object.assign({},FL.LT_DEF); const b=await h();
      L.S.lt=Object.assign({},FL.LT_DEF,{ev:100}); const c=await h(); L.S.lt=Object.assign({},FL.LT_DEF); return [a===b,a===c];}""")
    assert r[0] is True and r[1] is False


def test_copy_paste_round_trip(page, server, synth_png):
    open_image(page, server, synth_png)
    page.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img", timeout=30000)
    r = page.evaluate("""()=>{const L=window.__filmLab,S=L.S; S.lt=FL.ltClean({ev:60,ct:20,sat:-30}); S.det=FL.detClean({sharp:40,dn:10}); S.crop=FL.cropClean({a:'4:5',ang:3}); S.fx.leak=33;
      const rec=JSON.parse(JSON.stringify(L.recipeNow()));
      S.lt=Object.assign({},FL.LT_DEF); S.det=Object.assign({},FL.DET_DEF); S.crop=FL.cropDef(); S.fx.leak=0;
      L.applyRecipe(rec,['light','crop']); const mid=[S.lt.ev,S.lt.ct,S.lt.sat,S.det.sharp,S.crop.a,S.crop.ang,S.fx.leak];
      L.applyRecipe(rec,L.CATS_ALL); return {mid,after:L.recipeNow(),rec};}""")
    assert r["mid"] == [60, 20, -30, 40, "4:5", 3, 0]
    assert r["after"]["lt"] == r["rec"]["lt"] and r["after"]["crop"] == r["rec"]["crop"] and r["after"]["leak"] == 33


def test_batch_saves_three(page, server):
    boot(page, server)
    feed(page, [png_variant(i) for i in range(2)], ["a.png", "b.png"])   # 2 files -> strip; batch is started explicitly below
    page.evaluate("()=>window.__filmLab.goHome()")
    page.evaluate("""([arr,names])=>{ const fs=arr.map((b,i)=>{const bin=atob(b),u=new Uint8Array(bin.length);for(let j=0;j<bin.length;j++)u[j]=bin.charCodeAt(j);return new File([u],names[i],{type:'image/png'});}); window.__filmLab.beginBatch(fs); }""",
                  [[base64.b64encode(png_variant(i)).decode() for i in range(3)], ["x1.png", "x2.png", "x3.png"]])
    page.wait_for_function("window.__filmLab.S.batch && window.__filmLab.S.mode==='edit' && window.__filmLab.S.img", timeout=40000)
    page.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)
    page.evaluate("()=>window.__filmLab.batchRun()")
    page.wait_for_function("window.__saved.length===3", timeout=90000)
    names = page.evaluate("window.__saved.map(s=>s.filename)")
    slug = page.evaluate("window.__filmLab.FILMS[window.__filmLab.S.film].slug")
    assert names == ["x1-%s.jpg" % slug, "x2-%s.jpg" % slug, "x3-%s.jpg" % slug]
    for s in page.evaluate("window.__saved"):
        assert to_pil(s).size == (384, 256)
    assert not page.errors, page.errors


def test_carousel_split_seamless(page, server):
    strip_ready(page, server, 4)
    page.evaluate("()=>{const L=window.__filmLab; L.ST.car='45'; L.syncStripUI();}")
    n = page.evaluate("window.__filmLab.carPlan(1).N")
    page.evaluate("async()=>{ window.__files=await window.__filmLab.renderStripBlobs(); }")
    cnt = page.evaluate("window.__files.length")
    assert cnt == n >= 2
    imgs = []
    for i in range(cnt):
        b64 = page.evaluate("""async i=>{const b=window.__files[i].blob,u=new Uint8Array(await b.arrayBuffer());let s='';for(let k=0;k<u.length;k+=8192)s+=String.fromCharCode.apply(null,u.subarray(k,k+8192));return btoa(s);}""", i)
        imgs.append(np.asarray(Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")).astype(float))
    names = page.evaluate("window.__files.map(f=>f.name)")
    assert names[0].endswith("-01.jpg") and names[1].endswith("-02.jpg")
    assert all(im.shape == (1350, 1080, 3) for im in imgs)
    for a, b in zip(imgs, imgs[1:]):
        seam = np.abs(a[:, -1] - b[:, 0]).mean()
        inner = np.abs(a[:, -2] - a[:, -1]).mean()
        assert seam < inner * 2 + 6, (seam, inner)
    assert not page.errors, page.errors


def test_story_strip_size(page, server):
    strip_ready(page, server, 4, "story")
    page.evaluate("async()=>{ window.__files=await window.__filmLab.renderStripBlobs(); }")
    b64 = page.evaluate("""async()=>{const b=window.__files[0].blob,u=new Uint8Array(await b.arrayBuffer());let s='';for(let k=0;k<u.length;k+=8192)s+=String.fromCharCode.apply(null,u.subarray(k,k+8192));return btoa(s);}""")
    assert Image.open(io.BytesIO(base64.b64decode(b64))).size == (1080, 1920)
    assert not page.errors, page.errors


@pytest.mark.parametrize("tpl,n", [("contact", 4), ("polaroid", 4), ("prints", 4), ("postcard", 3)])
@pytest.mark.parametrize("size,dims", [("45", (2160, 2700)), ("11", (2160, 2160)), ("916", (1620, 2880))])
def test_collage_sizes(page, server, tpl, n, size, dims):
    if size != "45" and tpl != "contact":
        pytest.skip("sizes are checked on one template")
    strip_ready(page, server, n, "collage")
    page.evaluate("([t,z])=>{const L=window.__filmLab; L.ST.ctpl=t; L.ST.size=z; L.syncStripUI();}", [tpl, size])
    page.evaluate("async()=>{ window.__files=await window.__filmLab.renderStripBlobs(); }")
    b64 = page.evaluate("""async()=>{const b=window.__files[0].blob,u=new Uint8Array(await b.arrayBuffer());let s='';for(let k=0;k<u.length;k+=8192)s+=String.fromCharCode.apply(null,u.subarray(k,k+8192));return btoa(s);}""")
    im = Image.open(io.BytesIO(base64.b64decode(b64)))
    assert im.size == dims
    assert not page.errors, page.errors


def test_look_code_round_trip_and_url(page, server):
    boot(page, server)
    r = page.evaluate("""()=>{const slugs=window.__filmLab.FILMS.map(f=>f.slug); const L={he:'לוק בדיקה',film:slugs[5],strength:80,grain:35,hal:20,leak:10,dust:5,seed:123456,frame:'polaroid',date:true,dfmt:FL.DATE_FMTS[1],scan:'frontier',push:1,
        lt:{ev:-40,ct:15,hi:-20,sh:30,temp:10,tint:-5,sat:25},det:{sharp:30,dn:20}};
      const code=FL.look.encode(L); const d=FL.look.decode(code,slugs); const link=FL.look.link(code); const p=FL.look.parse(link,slugs); const bad=FL.look.decode(code.slice(0,-2)+'AA',slugs);
      return {L,d,p:p&&p.film,code,link,bad,len:code.length};}""")
    d = r["d"]
    assert d["film"] == r["L"]["film"] and d["he"] == "לוק בדיקה" and d["seed"] == 123456 and d["frame"] == "polaroid" and d["scan"] == "frontier" and d["push"] == 1
    assert d["lt"]["ev"] == -40 and d["lt"]["sat"] == 25 and d["det"] == {"sharp": 30, "dn": 20}
    assert r["p"] == r["L"]["film"] and r["bad"] is None
    assert r["link"].startswith("https://eladkaufman105.github.io/DVLP/#look=") and r["len"] < 120
    # import through the URL hash
    page.goto("about:blank")
    page.goto(server + "#look=" + r["code"], wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    n = page.evaluate("window.__filmLab.S.saved.filter(l=>l.he==='לוק בדיקה').length")
    assert n == 1
    assert page.evaluate("location.hash") == ""


def test_qr_decodes(page, server):
    boot(page, server)
    code = page.evaluate("window.__filmLab.lookCodeNow()")
    url = "https://eladkaufman105.github.io/DVLP/#look=" + code
    b64 = page.evaluate("""u=>{const c=document.createElement('canvas'); FL.look.qr(u,c,8); return c.toDataURL('image/png').split(',')[1];}""", url)
    arr = cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_GRAYSCALE)
    text, pts, _ = cv2.QRCodeDetector().detectAndDecode(arr)
    assert text == url


def test_details_and_histogram(page, server, synth_png):
    open_image(page, server, synth_png)
    page.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)
    r = page.evaluate("""async()=>{const L=window.__filmLab; const h=async()=>{const b=await L.renderFull('image/jpeg',.9),u=new Uint8Array(await b.arrayBuffer());let x=2166136261;for(let i=0;i<u.length;i++){x^=u[i];x=Math.imul(x,16777619)>>>0;}return x+':'+u.length;}; const a=await h(); L.S.det=FL.detClean({sharp:80}); const b=await h(); L.S.det=FL.detClean({dn:80}); const c=await h(); L.S.det=Object.assign({},FL.DET_DEF); return [a!==b,a!==c];}""")
    assert r == [True, True]
    page.click("#histBtn")
    page.wait_for_function("window.__filmLab.S.histData!==null", timeout=10000)
    assert page.evaluate("document.getElementById('hist').classList.contains('on')")
    assert not page.errors, page.errors
