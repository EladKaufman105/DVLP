"""Phase 4: the roll (IndexedDB history of prints), re-edit, the recipe inside the JPEG (XMP), eviction, undo, backup, no-IndexedDB mode."""
import os, base64, io, json, re

import numpy as np
import pytest
from PIL import Image

from conftest import ROOT, synthetic_image, CHROMIUM_ARGS

SAVE_HOOK = """()=>{ window.__saved=[]; window.claude={use:async n=>({save:async o=>{ const b=o.data instanceof Blob?o.data:new Blob([o.data]); const u=new Uint8Array(await b.arrayBuffer()); let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192)); window.__saved.push({filename:o.filename,b64:btoa(s)}); return {uri:'content://x/'+o.filename,where:'downloads'}; }})}; }"""

READY = "window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading && window.__filmLab.hasLut(window.__filmLab.S.film)"


def jpeg_bytes(k=0, w=384, h=256):
    a = np.roll(np.asarray(synthetic_image(w, h)).astype(np.int32), k * 37, axis=1)
    out = io.BytesIO(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out, "JPEG", quality=92)
    return out.getvalue()


def boot(pg, server):
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.wait_for_function("window.__filmLab.ROLL.on===true", timeout=15000)
    pg.evaluate(SAVE_HOOK)


def feed(pg, blobs, names=None, mime="image/jpeg"):
    b64 = [base64.b64encode(b).decode() for b in blobs]
    pg.evaluate("""([arr,names,mime])=>{ const fs=arr.map((b,i)=>{const bin=atob(b),u=new Uint8Array(bin.length);for(let j=0;j<bin.length;j++)u[j]=bin.charCodeAt(j);return new File([u],names[i],{type:mime,lastModified:1700000000000+i*1000});}); window.DVLP_openFiles(fs); }""",
                [b64, names or ["p%d.jpg" % i for i in range(len(blobs))], mime])


def edit_ready(pg, server, k=0):
    boot(pg, server)
    feed(pg, [jpeg_bytes(k)], ["shot%d.jpg" % k])
    pg.wait_for_function(READY, timeout=60000)


def print_and_wait(pg, n):
    pg.evaluate("()=>window.__filmLab.doExport()")
    pg.wait_for_function("window.__filmLab.ROLL.entries.length>=%d && !window.__filmLab.S.exporting" % n, timeout=60000)


def saved_bytes(pg, i=-1):
    return base64.b64decode(pg.evaluate("i=>window.__saved.at(i).b64", i))


def xmp_of(data):
    i = 2
    while i + 4 < len(data) and data[i] == 0xFF:
        mk = data[i + 1]
        if mk == 0xDA:
            break
        ln = (data[i + 2] << 8) | data[i + 3]
        if mk == 0xE1 and data[i + 4:i + 33] == b"http://ns.adobe.com/xap/1.0/\x00":
            return data[i + 33:i + 2 + ln].decode("utf8")
        i += 2 + ln
    return None


def mean_diff(pg, a_expr, b_expr):
    return pg.evaluate("""async([a,b])=>{ const A=await eval(a), B=await eval(b); const dec=async x=>{ const bm=await createImageBitmap(x); const c=document.createElement('canvas'); c.width=bm.width; c.height=bm.height; const g=c.getContext('2d'); g.drawImage(bm,0,0); return g.getImageData(0,0,c.width,c.height); };
      const p=await dec(A), q=await dec(B); if(p.width!==q.width||p.height!==q.height) return [-1,p.width,p.height,q.width,q.height]; let s=0; for(let i=0;i<p.data.length;i++) if(i%4!==3) s+=Math.abs(p.data[i]-q.data[i]); return [s/(p.data.length*0.75),p.width,p.height]; }""", [a_expr, b_expr])


def strip_ready(pg, server, n, style="neg"):
    boot(pg, server)
    feed(pg, [jpeg_bytes(i) for i in range(n)])
    pg.wait_for_function("window.__filmLab.S.mode==='strip' && window.__filmLab.ST.photos.length===%d && !window.__filmLab.ST.busy" % n, timeout=60000)
    pg.evaluate("s=>{const L=window.__filmLab; L.ST.style=s; L.ST.car=0; L.syncStripUI();}", style)
    pg.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)


def test_xmp_and_recipe_code_units(page, server):
    boot(page, server)
    r = page.evaluate("""()=>{ const slugs=window.__filmLab.FILMS.map(f=>f.slug);
      const rec={v:1,film:slugs[7],strength:80,grain:35,grainT:true,hal:20,halT:true,scan:'frontier',push:1,leak:12,dust:5,seed:424242,frame:'polaroid',date:true,dfmt:FL.DATE_FMTS[1],
        lt:FL.ltClean({ev:-40,ct:15,hi:-20,sh:30,temp:10,tint:-5,sat:25}),det:FL.detClean({sharp:30,dn:20}),crop:FL.cropClean({a:'4:5',q:1,fl:true,ang:-3.5,px:.25,py:.75,z:1.5})};
      const code=FL.rcode.encode(rec,true), back=FL.rcode.decode(code,slugs), plain=FL.rcode.encode(rec,false);
      const seg=FL.xmp.segment({version:'1.3.0',recipe:code,src:'sdeadbeef'}); const jpg=new Uint8Array(seg.length+4); jpg.set([0xFF,0xD8]); jpg.set(seg,2); jpg.set([0xFF,0xD9],2+seg.length);
      return {rec,back,code,plain,x:FL.xmp.read(jpg),len:seg.length,plainOk:!!FL.look.decode(plain,slugs)}; }""")
    b = r["back"]
    assert b["film"] == r["rec"]["film"] and b["seed"] == 424242 and b["frame"] == "polaroid" and b["scan"] == "frontier" and b["push"] == 1 and b["halT"] and b["hal"] == 20
    assert b["lt"] == r["rec"]["lt"] and b["det"] == r["rec"]["det"] and b["crop"] == r["rec"]["crop"] and b["dfmt"] == r["rec"]["dfmt"]
    assert r["x"] == {"version": "1.3.0", "recipe": r["code"], "src": "sdeadbeef"} and r["plainOk"] and "~" not in r["plain"] and r["len"] < 600


def test_single_export_creates_entry_with_xmp_and_source(page, server):
    edit_ready(page, server)
    page.evaluate("""()=>{ const L=window.__filmLab,S=L.S; S.crop=FL.cropClean({a:'4:5',ang:3}); S.fx.leak=40; S.fx.seed=777; S.lt=FL.ltClean({ev:40,ct:10}); S.fx.date=true; S.fx.frame='polaroid'; }""")
    print_and_wait(page, 1)
    e = page.evaluate("()=>{const e=window.__filmLab.ROLL.entries[0]; return {kind:e.kind,hasSrc:e.hasSrc,film:e.film,name:e.name,tsz:e.tsz,tw:e.tw,th:e.th,hash:e.hash,leak:e.recipe.leak,seed:e.recipe.seed,crop:e.recipe.crop,seq:e.seq,type:e.thumb.type}}")
    assert e["kind"] == "single" and e["hasSrc"] and e["leak"] == 40 and e["seed"] == 777 and e["crop"]["a"] == "4:5" and e["hash"].startswith(("s", "c"))
    assert max(e["tw"], e["th"]) <= 360 and e["tsz"] > 100 and e["type"] in ("image/webp", "image/jpeg")
    data = saved_bytes(page)
    x = xmp_of(data)
    assert x and "https://eladkaufman105.github.io/DVLP/ns/1.0/" in x and 'dvlp:recipe="' in x and ('dvlp:version="%s"' % open(os.path.join(ROOT, 'VERSION')).read().strip()) in x and ('dvlp:src="%s"' % e["hash"]) in x
    im = Image.open(io.BytesIO(data)); im.load()
    assert "DVLP" in str(im.getexif().get(0x0131)), "EXIF Software is still there next to the XMP"
    assert not page.errors, page.errors


def test_xmp_setting_off_strips_recipe(page, server):
    edit_ready(page, server)
    page.evaluate("()=>FL.roll.setCfg('xmp',false)")
    print_and_wait(page, 1)
    assert xmp_of(saved_bytes(page)) is None


def test_reedit_identical_render(page, server):
    edit_ready(page, server)
    page.evaluate("""()=>{ const L=window.__filmLab,S=L.S; S.crop=FL.cropClean({a:'4:5',ang:3,px:.3}); S.fx.leak=40; S.fx.dust=20; S.fx.seed=777; S.lt=FL.ltClean({ev:40,ct:10,sat:-20}); S.det=FL.detClean({sharp:20}); S.fx.date=true; S.fx.frame='neg35'; S.grain=60; S.grainT=true; }""")
    page.evaluate("()=>{ window.__rec=JSON.parse(JSON.stringify(window.__filmLab.recipeNow())); }")
    print_and_wait(page, 1)
    page.evaluate("()=>{ window.__first=window.__filmLab.S.lastBlob; window.__filmLab.goHome(); }")
    page.wait_for_function("window.__filmLab.S.mode==='home'")
    page.evaluate("async()=>{ const L=window.__filmLab; window.__ok=await L.rollReedit(L.ROLL.entries[0]); }")
    page.wait_for_function(READY, timeout=60000)
    assert page.evaluate("window.__ok") is True
    same = page.evaluate("()=>JSON.stringify(window.__filmLab.recipeNow())===JSON.stringify(window.__rec)")
    assert same, page.evaluate("()=>[JSON.stringify(window.__filmLab.recipeNow()),JSON.stringify(window.__rec)]")
    d = mean_diff(page, "window.__first", "window.__filmLab.renderFull('image/jpeg',0.93)")
    assert d[0] >= 0 and d[0] <= 1.0, d
    # printing again adds a second entry, the first one stays
    print_and_wait(page, 2)
    ids = page.evaluate("window.__filmLab.ROLL.entries.map(e=>e.id)")
    assert len(set(ids)) == 2
    assert not page.errors, page.errors


def test_dvlp_jpeg_banner_restore_and_original(page, server):
    edit_ready(page, server)
    page.evaluate("""()=>{ const L=window.__filmLab,S=L.S; S.crop=FL.cropClean({a:'1:1'}); S.fx.leak=30; S.fx.seed=99; S.lt=FL.ltClean({ev:-30}); }""")
    page.evaluate("()=>{ window.__rec=JSON.parse(JSON.stringify(window.__filmLab.recipeNow())); }")
    print_and_wait(page, 1)
    first_b64 = page.evaluate("window.__saved[0].b64")
    page.evaluate("()=>{ window.__first=window.__filmLab.S.lastBlob; window.__filmLab.goHome(); }")
    # open the DVLP print itself (as a stranger would, through the same hook as the share target / APK)
    page.evaluate("""b64=>{ const bin=atob(b64),u=new Uint8Array(bin.length);for(let j=0;j<bin.length;j++)u[j]=bin.charCodeAt(j); window.DVLP_openFiles([new File([u],'print.jpg',{type:'image/jpeg'})]); }""", first_b64)
    page.wait_for_function(READY, timeout=60000)
    page.wait_for_selector("#dvb:not([hidden])", timeout=10000)
    assert "נערכה ב-DVLP" in page.inner_text("#dvTxt")
    assert page.is_visible("#dvOrig"), "the original is in the roll, so it is offered"
    # restore here: recipe applied to the print as it is
    page.click("#dvRest")
    got = page.evaluate("()=>window.__filmLab.recipeNow()")
    rec = page.evaluate("()=>window.__rec")
    for k in ("film", "strength", "leak", "seed", "frame", "dust"):
        assert got[k] == rec[k], k
    assert got["crop"] == rec["crop"] and got["lt"] == rec["lt"]
    assert page.is_hidden("#dvb")
    # reopen it and take the original
    page.evaluate("""b64=>{ window.__filmLab.goHome(); const bin=atob(b64),u=new Uint8Array(bin.length);for(let j=0;j<bin.length;j++)u[j]=bin.charCodeAt(j); window.DVLP_openFiles([new File([u],'print.jpg',{type:'image/jpeg'})]); }""", first_b64)
    page.wait_for_selector("#dvb:not([hidden])", timeout=10000)
    page.click("#dvOrig")
    page.wait_for_function("window.__filmLab.S.src && window.__filmLab.S.src.file.name==='shot0.jpg' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=30000)
    page.wait_for_function(READY, timeout=60000)
    d = mean_diff(page, "window.__first", "window.__filmLab.renderFull('image/jpeg',0.93)")
    assert 0 <= d[0] <= 1.0, d
    assert not page.errors, page.errors


def test_plain_jpeg_has_no_banner(page, server):
    edit_ready(page, server)
    page.wait_for_timeout(300)
    assert page.is_hidden("#dvb")


def test_apply_recipe_to_other_photo(page, server):
    edit_ready(page, server)
    page.evaluate("""()=>{ const S=window.__filmLab.S; S.fx.leak=55; S.fx.seed=31337; S.crop=FL.cropClean({a:'1:1'}); }""")
    print_and_wait(page, 1)
    page.evaluate("()=>window.__filmLab.goHome()")
    with page.expect_file_chooser() as fc:
        page.evaluate("()=>window.__filmLab.pickForRecipe(window.__filmLab.ROLL.entries[0].recipe)")
    fc.value.set_files([{"name": "other.jpg", "mimeType": "image/jpeg", "buffer": jpeg_bytes(3)}])
    page.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && window.__filmLab.S.img.name==='other' && window.__filmLab.S.fx.seed===31337", timeout=30000)
    assert page.evaluate("window.__filmLab.S.crop.a") == "1:1" and page.evaluate("window.__filmLab.S.fx.leak") == 55


def test_roll_entry_per_export_kind(page, server):
    # batch: 3 items -> 3 entries, every file carries the recipe
    boot(page, server)
    page.evaluate("""([arr,names])=>{ const fs=arr.map((b,i)=>{const bin=atob(b),u=new Uint8Array(bin.length);for(let j=0;j<bin.length;j++)u[j]=bin.charCodeAt(j);return new File([u],names[i],{type:'image/jpeg'});}); window.__filmLab.beginBatch(fs); }""",
                  [[base64.b64encode(jpeg_bytes(i)).decode() for i in range(3)], ["x1.jpg", "x2.jpg", "x3.jpg"]])
    page.wait_for_function("window.__filmLab.S.batch && window.__filmLab.S.mode==='edit' && window.__filmLab.S.img", timeout=40000)
    page.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)
    page.evaluate("()=>window.__filmLab.batchRun()")
    page.wait_for_function("window.__saved.length===3 && window.__filmLab.ROLL.entries.length===3", timeout=90000)
    assert page.evaluate("window.__filmLab.ROLL.entries.map(e=>e.kind).join()") == "batch,batch,batch"
    assert all(xmp_of(base64.b64decode(s["b64"])) for s in page.evaluate("window.__saved"))
    assert page.evaluate("window.__filmLab.ROLL.entries.every(e=>!e.hasSrc && e.thumb.size>0)")
    assert not page.errors, page.errors


@pytest.mark.parametrize("style,car,test,kind", [("neg", 0, False, "strip"), ("booth", 0, False, "booth"), ("story", 0, False, "story"), ("collage", 0, False, "collage"), ("neg", "45", False, "carousel")])
def test_roll_entry_strip_kinds(page, server, style, car, test, kind):
    strip_ready(page, server, 4, style)
    if car:
        page.evaluate("c=>{const L=window.__filmLab; L.ST.car=c; L.syncStripUI();}", car)
    print_and_wait(page, 1)
    e = page.evaluate("()=>{const e=window.__filmLab.ROLL.entries[0]; return {kind:e.kind,n:e.n,hasSrc:e.hasSrc,tsz:e.tsz,strip:e.strip}}")
    assert e["kind"] == kind and not e["hasSrc"] and e["tsz"] > 100 and e["strip"]["n"] == 4
    assert page.evaluate("window.__filmLab.ROLL.entries.length") == 1, "a carousel set is ONE entry"
    if kind == "carousel":
        assert e["n"] >= 2 and page.evaluate("window.__saved.length") == e["n"]
    assert not page.errors, page.errors


def test_roll_entry_test_strip(page, server):
    edit_ready(page, server)
    page.evaluate("()=>window.__filmLab.startTestStrip()")
    page.wait_for_function("window.__filmLab.S.mode==='strip' && window.__filmLab.ST.test", timeout=30000)
    page.wait_for_function("window.__filmLab.ST.photos.every(p=>window.__filmLab.hasLut(p.film))", timeout=30000)
    print_and_wait(page, 1)
    e = page.evaluate("()=>{const e=window.__filmLab.ROLL.entries[0]; return {kind:e.kind,films:e.strip.films}}")
    assert e["kind"] == "test" and len(e["films"]) == 4


def test_home_and_full_roll_ui_delete_undo_select(page, server):
    edit_ready(page, server)
    assert page.evaluate("document.getElementById('roll').dataset.empty") == "1"
    print_and_wait(page, 1)
    page.evaluate("()=>window.__filmLab.goHome()")
    page.wait_for_selector("#rollStrip .rf[data-id]")
    assert page.inner_text("#rollStrip .rf .ep") != ""
    for i in range(2):
        page.evaluate("()=>window.__filmLab.goHome()")
        feed(page, [jpeg_bytes(i + 1)], ["more%d.jpg" % i])
        page.wait_for_function(READY, timeout=60000)
        print_and_wait(page, 2 + i)
    page.evaluate("()=>window.__filmLab.goHome()")
    page.wait_for_function("document.querySelectorAll('#rollStrip .rf[data-id]').length===3")
    page.click("#rollAll")
    page.wait_for_selector("#rollOv.show .rcs .rf")
    assert page.inner_text("#rollOv .rgrp h3") == "היום"
    # entry sheet
    page.click("#rollOv .rcs .rf >> nth=0")
    page.wait_for_selector("#rollAct.show")
    assert page.is_enabled("#raEdit")
    page.click("#raClose")
    page.wait_for_function("!document.getElementById('rollAct').classList.contains('show')")
    # delete one with undo
    n0 = page.evaluate("window.__filmLab.ROLL.entries.length")
    page.click("#rollOv .rcs .rf >> nth=0"); page.wait_for_selector("#rollAct.show")
    page.click("#raDel")
    page.wait_for_function("n=>window.__filmLab.ROLL.entries.length===n-1", arg=n0)
    page.click("#toastBtn")
    page.wait_for_function("n=>window.__filmLab.ROLL.entries.length===n", arg=n0)
    assert page.evaluate("window.__filmLab.ROLL.entries.every(e=>e.hasSrc)")
    assert page.evaluate("FL.roll.stats().then(s=>s.srcCount)") == 3, "the undone entry brought its source back"
    # select many -> delete
    page.click("#rollSel")
    page.click("#rollOv .rcs .rf >> nth=0"); page.click("#rollOv .rcs .rf >> nth=1")
    assert "נבחרו 2" in page.inner_text("#rselTxt")
    page.click("#rselDel")
    page.wait_for_function("window.__filmLab.ROLL.entries.length===1")
    assert page.evaluate("FL.roll.stats().then(s=>s.srcCount)") == 1
    assert not page.errors, page.errors


def test_storage_settings_panel(page, server):
    edit_ready(page, server)
    print_and_wait(page, 1)
    page.evaluate("()=>window.__filmLab.goHome()")
    page.click("#rollSetBtn")
    page.wait_for_selector("#rollSetOv.show")
    page.wait_for_function("document.getElementById('rsCount').textContent==='1'")
    assert "מ״ב" in page.inner_text("#rsUsed") or "ק״ב" in page.inner_text("#rsUsed")
    page.click("#rollSetOv .srow[data-k=src]")
    assert page.evaluate("FL.roll.cfg().src") is False
    page.click("#rsClearSrc")   # one tap only opens the inline confirmation
    page.wait_for_selector("#cfSrc.open")
    assert page.evaluate("window.__filmLab.ROLL.entries[0].hasSrc") is True
    page.click("#rsSrcYes")
    page.wait_for_function("window.__filmLab.ROLL.entries.length===1 && !window.__filmLab.ROLL.entries[0].hasSrc")
    assert page.evaluate("FL.roll.stats().then(s=>s.srcCount)") == 0
    assert not page.errors, page.errors


def test_source_not_stored_when_setting_off(page, server):
    edit_ready(page, server)
    page.evaluate("()=>FL.roll.setCfg('src',false)")
    print_and_wait(page, 1)
    assert page.evaluate("window.__filmLab.ROLL.entries[0].hasSrc") is False
    assert page.evaluate("FL.roll.stats().then(s=>s.srcCount)") == 0


def test_lru_eviction_keeps_recipes(page, server):
    boot(page, server)
    r = page.evaluate("""async()=>{
      const R=FL.roll, mk=(i,sz)=>({e:{id:'e'+i,t:1000+i,seq:i,kind:'single',n:1,name:'n'+i,film:'kodak-portra-400',filmName:'X',recipe:{film:'kodak-portra-400',seed:i},code:'',thumb:new Blob([new Uint8Array(1000)],{type:'image/webp'}),tw:10,th:10,tsz:1000,hash:'h'+i,hasSrc:true,srcRaw:false,demo:false},
        s:{hash:'h'+i,blob:new Blob([new Uint8Array(sz)]),name:'n'+i,type:'image/jpeg',lastModified:0,size:sz}});
      await R.clear(false); R.capOverride=1e9;
      for(let i=0;i<5;i++){ const m=mk(i,100000); await R.add(m.e,m.s); await new Promise(r=>setTimeout(r,5)); }
      await R.getSrc('h0');                       // h0 is used: it becomes the most recent
      R.capOverride=5*1000+250000;                // room for the 5 thumbnails and 2.5 sources
      const ev=await R.enforce(); const es=await R.list(); const st=await R.stats(); const srcHashes=(await Promise.all(es.map(async e=>[e.id,!!(await R.getSrc(e.hash))]))).filter(x=>x[1]).map(x=>x[0]).sort();
      const out1={ev,count:es.length,flags:es.map(e=>[e.id,e.hasSrc]).sort(),srcHashes,total:st.total,recipes:es.map(e=>e.recipe.seed).sort()};
      R.capOverride=3000;                          // not even the thumbnails fit: only now are entries dropped, oldest first
      const ev2=await R.enforce(); const es2=await R.list();
      return {out1,ev2,left:es2.map(e=>e.id).sort(),srcLeft:(await R.stats()).srcCount};
    }""")
    o = r["out1"]
    assert o["count"] == 5 and o["recipes"] == [0, 1, 2, 3, 4], "thumbnails and recipes survive source eviction"
    assert o["ev"]["evicted"] == 3 and o["ev"]["dropped"] == 0
    assert o["srcHashes"] == ["e0", "e4"], "least recently used sources go first (h0 was touched, h4 is newest)"
    assert dict(map(tuple, o["flags"])) == {"e0": True, "e1": False, "e2": False, "e3": False, "e4": True}
    assert o["total"] <= 5 * 1000 + 250000
    assert r["ev2"]["dropped"] == 2 and len(r["left"]) == 3 and r["srcLeft"] == 0
    assert "e4" in r["left"] and "e1" not in r["left"]


def test_backup_with_roll_round_trip(page, server):
    edit_ready(page, server)
    print_and_wait(page, 1)
    page.evaluate("()=>window.__filmLab.goHome()")
    feed(page, [jpeg_bytes(2)], ["second.jpg"])
    page.wait_for_function(READY, timeout=60000)
    page.evaluate("()=>{ window.__filmLab.S.fx.leak=66; }")
    print_and_wait(page, 2)
    before = page.evaluate("window.__filmLab.ROLL.entries.map(e=>({id:e.id,t:e.t,kind:e.kind,leak:e.recipe.leak,sz:e.thumb.size,type:e.thumb.type})).sort((a,b)=>a.t-b.t)")
    text = page.evaluate("async()=>{ const o=window.__filmLab.backupObj(); o.roll=await window.__filmLab.rollExport(); return JSON.stringify(o); }")
    j = json.loads(text)
    assert len(j["roll"]["entries"]) == 2 and all(e["thumbData"].startswith("data:image/") and "thumb" not in e and not e["hasSrc"] for e in j["roll"]["entries"])
    page.evaluate("async()=>{ await FL.roll.clear(false); await window.__filmLab.rollRefresh(); }")
    assert page.evaluate("window.__filmLab.ROLL.entries.length") == 0
    n = page.evaluate("t=>window.__filmLab.restoreRoll(JSON.parse(t))", text)
    assert n == 2
    after = page.evaluate("window.__filmLab.ROLL.entries.map(e=>({id:e.id,t:e.t,kind:e.kind,leak:e.recipe.leak,sz:e.thumb.size,type:e.thumb.type,hasSrc:e.hasSrc})).sort((a,b)=>a.t-b.t)")
    assert [{k: v for k, v in a.items() if k != "hasSrc"} for a in after] == before and not any(a["hasSrc"] for a in after)
    assert page.evaluate("t=>window.__filmLab.restoreRoll(JSON.parse(t))", text) == 0, "restore merges, it does not duplicate"
    assert page.evaluate("window.__filmLab.ROLL.entries.length") == 2
    # the UI path: restore through the backup overlay shows the roll count
    assert not page.errors, page.errors


def test_no_indexeddb_degrades(browser, server):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, has_touch=True, is_mobile=True)
    ctx.add_init_script("Object.defineProperty(window,'indexedDB',{value:undefined,configurable:true});")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.wait_for_function("!document.getElementById('rollNote').hidden", timeout=10000)
    assert pg.is_visible("#rollSetBtn") and pg.is_hidden("#rollStrip") and "אחסון מקומי" in pg.inner_text("#rollNote")
    assert pg.evaluate("window.__filmLab.ROLL.on") is False
    # the editor and printing still work, the recipe still goes into the file
    pg.evaluate(SAVE_HOOK)
    feed(pg, [jpeg_bytes(0)])
    pg.wait_for_function(READY, timeout=60000)
    pg.evaluate("()=>window.__filmLab.doExport()")
    pg.wait_for_function("window.__saved.length===1 && !window.__filmLab.S.exporting", timeout=60000)
    assert xmp_of(base64.b64decode(pg.evaluate("window.__saved[0].b64")))
    assert not errs, errs
    ctx.close()


def test_idb_open_throws_degrades(browser, server):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("window.indexedDB.open=function(){ throw new DOMException('denied','SecurityError'); };")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.wait_for_function("!document.getElementById('rollNote').hidden", timeout=10000)
    assert not errs, errs
    ctx.close()


def test_build_lists_new_files_for_offline(server):
    import os
    sw = open(os.path.join(os.path.dirname(__file__), "..", "dist", "pwa", "sw.js"), encoding="utf8").read()
    assert '"js/roll.js"' in sw and '"js/xmp.js"' in sw
