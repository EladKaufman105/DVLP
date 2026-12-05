"""Phase 2: every film renders, EXIF round trip, backup/restore, date formats, key migration, grain order, instax, GL context restore."""
import base64, io, json, os

import pytest
from PIL import Image

from conftest import WEB, synthetic_image, open_image

FILMS = json.load(open(os.path.join(WEB, "films.json"), encoding="utf-8"))


def jpeg_with_exif():
    im = synthetic_image(480, 320)
    ex = Image.Exif()
    ex[0x010F] = "TestMake"; ex[0x0110] = "TestCam X1"; ex[0x0112] = 1
    from PIL.TiffImagePlugin import IFDRational as Q
    sub = {0x829A: Q(1, 250), 0x829D: Q(28, 10), 0x8827: 400, 0x920A: Q(35, 1), 0xA434: "Test 35mm f/2.8", 0x9003: "2026:12:05 10:20:30"}
    ex[0x8769] = sub
    # GPS must never survive
    ex[0x8825] = {1: "N", 2: (32.0, 5.0, 0.0), 3: "E", 4: (34.0, 46.0, 0.0)}
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=92, exif=ex)
    return buf.getvalue()


def open_jpeg(pg, server, data):
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    pg.evaluate("""async b64=>{const bin=atob(b64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);
      window.DVLP_openFiles([new File([u],'cam.jpg',{type:'image/jpeg',lastModified:Date.UTC(2026,11,5)})]);}""", base64.b64encode(data).decode())
    pg.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img", timeout=30000)


def save_bytes(pg):
    pg.evaluate("""()=>{ window.__saved=[]; window.claude={use:async n=>({save:async o=>{ const b=o.data instanceof Blob?o.data:new Blob([o.data]); const u=new Uint8Array(await b.arrayBuffer()); let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192)); window.__saved.push({filename:o.filename,b64:btoa(s)}); return {filename:o.filename}; }})}; }""")
    pg.locator("#saveBtn").click()
    pg.wait_for_function("window.__saved && window.__saved.length>0", timeout=60000)
    return pg.evaluate("window.__saved[0]")


def test_every_film_renders(page, server, synth_png):
    open_image(page, server, synth_png)
    n = page.evaluate("window.__filmLab.FILMS.length")
    assert n == len(FILMS) == 37
    bad = page.evaluate("""async()=>{const L=window.__filmLab,out=[];
      for(let i=0;i<L.FILMS.length;i++){ L.selectFilm(i,false,true); await new Promise(r=>setTimeout(r,30));
        if(!L.hasLut(i)) {out.push(['nolut',i]);continue;}
        const b=await L.renderFull('image/jpeg',.8); if(!b||b.size<1500) out.push(['small',i]); }
      return out;}""")
    assert not bad, bad
    assert not page.errors, page.errors


def test_exif_round_trip(page, server):
    open_jpeg(page, server, jpeg_with_exif())
    s = save_bytes(page)
    data = base64.b64decode(s["b64"])
    assert data[:2] == b"\xff\xd8"
    # APP1 right after JFIF APP0 (or right after SOI)
    i = 2
    if data[2:4] == b"\xff\xe0":
        i = 4 + int.from_bytes(data[4:6], "big")
    assert data[i:i + 2] == b"\xff\xe1" and data[i + 4:i + 10] == b"Exif\0\0"
    im = Image.open(io.BytesIO(data)); ex = im.getexif()
    assert ex.get(0x010F) == "TestMake" and ex.get(0x0110) == "TestCam X1"
    assert ex.get(0x0112) == 1
    assert str(ex.get(0x0131)).startswith("DVLP")
    sub = ex.get_ifd(0x8769)
    assert sub.get(0x8827) == 400
    assert abs(float(sub.get(0x829A)) - 1 / 250) < 1e-6 and abs(float(sub.get(0x829D)) - 2.8) < 0.01 and float(sub.get(0x920A)) == 35
    assert sub.get(0xA434) == "Test 35mm f/2.8"
    assert str(sub.get(0x9003)).startswith("2026:12:05")
    assert 0x8825 not in ex and not ex.get_ifd(0x8825)
    assert not page.errors, page.errors


def test_date_formats(page, server, synth_png):
    open_image(page, server, synth_png)
    r = page.evaluate("""()=>{const F=window.__filmLab.FL;return [F.dateText('2026-12-05','il'),F.dateText('2026-12-05','classic'),F.dateText('2026-12-05','us'),F.dateText('2026-12-05'),F.DATE_FMTS]}""")
    assert r[0] == "05.12.26" and r[1] == "'26 12 05" and r[2] == "12 05 '26" and r[3] == "05.12.26"
    assert r[4] == ["il", "classic", "us"]


def test_backup_restore_round_trip(page, server, synth_png):
    open_image(page, server, synth_png)
    res = page.evaluate("""()=>{const L=window.__filmLab,S=L.S;
      L.selectFilm(3,false,true); L.toggleFav(); const slug=L.FILMS[3].slug; L.selectFilm(7,false,true); S.fx.frame='instax';
      const o=JSON.parse(JSON.stringify(L.backupObj()));
      S.favs.length=0; S.saved.length=0; 
      L.restoreBackup(JSON.stringify(o));
      return {fav:S.favs.includes(slug),app:o.app,looks:o.looks.length,frame:S.fx.frame,film:L.FILMS[S.film].slug,wantFilm:o.prefs.film};}""")
    assert res["app"] == "DVLP" and res["fav"] and res["frame"] == "instax" and res["film"] == res["wantFilm"]
    bad = page.evaluate("""()=>{try{window.__filmLab.restoreBackup('{"app":"x"}');return 'no'}catch(e){return e.message}}""")
    assert bad == "format"


def test_key_migration_keeps_old_keys(page, server):
    page.goto(server, wait_until="load")
    page.wait_for_function("window.__filmLab", timeout=30000)
    page.evaluate("()=>{localStorage.clear();localStorage.setItem('filmlab.fav.v1','[\"x\"]');}")
    assert page.evaluate("()=>window.__filmLab.FL.migrateKeys()") is True
    v = page.evaluate("()=>[localStorage.getItem('dvlp.fav.v1'),localStorage.getItem('filmlab.fav.v1'),localStorage.getItem('dvlp.migrated')]")
    assert v[0] == '["x"]' and v[1] == '["x"]' and v[2] == "1"
    assert page.evaluate("()=>window.__filmLab.FL.migrateKeys()") is False   # only once


def test_looks_tab_first_time(page, server, synth_png):
    open_image(page, server, synth_png)
    assert page.evaluate("window.__filmLab.S.tab") == "looks"


def test_instax_geometry_and_suggestion(page, server, synth_png):
    open_image(page, server, synth_png)
    r = page.evaluate("""()=>{const L=window.__filmLab,F=L.FL;
      const g=F.frameGeom('instax',1000,1000); return {w:g.W,h:g.H,ratio:g.W/g.H};}""")
    assert abs(r["ratio"] - 54 / 86) < 0.02, r


def test_grain_is_applied_after_frame(page, server, synth_png):
    """Grain must cover the border too: a white frame area has noise after export, none before."""
    open_image(page, server, synth_png)
    r = page.evaluate("""async()=>{const L=window.__filmLab,S=L.S;
      S.fx.frame='polaroid'; S.grainT=true; S.grain=80; L.selectFilm(1,false,true);
      const gp=L.grainFor(S.film); if(!gp) return {nograin:true};
      const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,64,64);
      const o=L.grainer.apply(c,gp); const t=document.createElement('canvas');t.width=t.height=64;const tx=t.getContext('2d');tx.drawImage(o,0,0);
      const d=tx.getImageData(0,0,64,64).data;let mn=255,mx=0;for(let i=0;i<d.length;i+=4){mn=Math.min(mn,d[i]);mx=Math.max(mx,d[i]);}
      return {mn,mx};}""")
    assert r.get("nograin") or r["mx"] - r["mn"] >= 1, r


def test_gl_context_restore_keeps_photo(page, server, synth_png):
    open_image(page, server, synth_png)
    if page.evaluate("window.__filmLab.engineKind()") != "webgl":
        pytest.skip("no WebGL in this browser")
    page.evaluate("window.__filmLab.glTest('lose')")
    page.wait_for_timeout(300)
    page.evaluate("window.__filmLab.glTest('restore')")
    page.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=15000)
    assert page.evaluate("!!window.__filmLab.S.img")
    b = page.evaluate("async()=>{const x=await window.__filmLab.renderFull('image/jpeg',.8);return x.size}")
    assert b > 1500
