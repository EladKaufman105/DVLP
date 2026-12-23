"""Deep process: a switch that swaps in a spectral film+print LUT strip (luts/deep/<slug>.png) for the films that have one."""
import base64, io, json, os

import numpy as np
import pytest
from PIL import Image

from conftest import WEB, open_image

DEEP = ["kodak-portra-160", "kodak-portra-400", "kodak-portra-800", "kodak-ektar-100", "fuji-400h", "fuji-provia-100f", "kodak-kodachrome-64", "kodak-ektachrome-e100-style"]
PLAIN = "ilford-hp5-plus-400"
FILMS = json.load(open(os.path.join(WEB, "films.json"), encoding="utf-8"))


def png(url):
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB")).astype(np.float64)


def raw(pg, slug, deep):
    return png(pg.evaluate("""([s,d])=>{ const L=window.__filmLab,i=L.FILMS.findIndex(f=>f.slug===s); return L.rawPNG(i,{strength:1,deep:d}); }""", [slug, deep]))


def load_strip(slug):
    a = np.asarray(Image.open(os.path.join(WEB, "luts/deep", slug + ".png")).convert("RGB")).astype(np.float64)
    return a.reshape(32, 32, 32, 3).transpose(1, 0, 2, 3)


def ref(img, cube):
    c = img / 255.0 * 31.0
    r0, g0, b0 = [np.minimum(np.floor(c[..., k]).astype(int), 30) for k in range(3)]
    fr, fg, fb = [c[..., k] - v for k, v in zip(range(3), (r0, g0, b0))]
    out = 0
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (fb if db else 1 - fb) * (fg if dg else 1 - fg) * (fr if dr else 1 - fr)
                out = out + w[..., None] * cube[b0 + db, g0 + dg, r0 + dr]
    return out


def ready(pg, server, png_bytes):
    open_image(pg, server, png_bytes)
    assert pg.evaluate("window.__filmLab.engineKind()") == "webgl"
    pg.wait_for_function("[%s].every(s=>{const L=window.__filmLab;return L.hasDeep(L.FILMS.findIndex(f=>f.slug===s));})" % ",".join("'%s'" % d for d in DEEP), timeout=30000)


def test_films_json_and_files():
    flagged = sorted(f["slug"] for f in FILMS if f.get("deep"))
    assert flagged == sorted(DEEP)
    for s in DEEP:
        im = Image.open(os.path.join(WEB, "luts/deep", s + ".png"))
        assert im.size == (1024, 32) and im.mode in ("RGB", "RGBA")
    for f in ("LICENSE", "CHANGELOG.txt", "SPEKTRAFILM_LICENSE.txt"):
        assert os.path.getsize(os.path.join(WEB, "luts/deep", f)) > 300
    lic = open(os.path.join(WEB, "luts/deep/LICENSE"), encoding="utf-8").read()
    assert "Andrea Volpato" in lic and "github.com/andreavolpato/spektrafilm" in lic and "CC BY-SA 4.0" in lic and "Modified by DVLP" in lic
    chg = open(os.path.join(WEB, "luts/deep/CHANGELOG.txt"), encoding="utf-8").read()
    assert "calibration" in chg and "normalisation" in chg


def test_toggle_only_for_supported_films(page, server, synth_png):
    ready(page, server, synth_png)
    page.evaluate("window.__filmLab.selectFilm(window.__filmLab.FILMS.findIndex(f=>f.slug==='kodak-portra-400'))")
    page.evaluate("window.__filmLab.openDock()"); page.evaluate("window.__filmLab.dockSel('film')")
    sw = page.locator("#deepSw")
    assert sw.is_visible() and sw.get_attribute("aria-checked") == "true"             # default is on (0.1.12)
    assert page.locator("#deepLbl").inner_text() == "עיבוד עמוק"
    assert "סימולציה פיזיקלית" in page.locator("#deepSub").inner_text()
    page.evaluate("window.__filmLab.selectFilm(window.__filmLab.FILMS.findIndex(f=>f.slug===%r))" % PLAIN)
    page.evaluate("window.__filmLab.dockSel('film')")
    assert page.locator("#deepSw").is_hidden()
    assert not page.evaluate("window.__filmLab.deepOn(window.__filmLab.S.film)")
    assert not page.errors, page.errors


def test_switch_state_survives_film_change(page, server, synth_png):
    ready(page, server, synth_png)
    L = "window.__filmLab"
    page.evaluate("%s.selectFilm(%s.FILMS.findIndex(f=>f.slug==='kodak-portra-400'))" % (L, L))
    page.evaluate("%s.openDock()" % L); page.evaluate("%s.dockSel('film')" % L)
    assert page.evaluate("%s.S.deep" % L) is True and page.locator("#deepSw").get_attribute("aria-checked") == "true"   # on by default
    page.click("#deepSw")
    assert page.evaluate("%s.S.deep" % L) is False and page.locator("#deepSw").get_attribute("aria-checked") == "false"
    page.evaluate("%s.selectFilm(%s.FILMS.findIndex(f=>f.slug===%r))" % (L, L, PLAIN))
    assert page.evaluate("%s.S.deep" % L) is False                                     # remembered, but not applied to a film without data
    assert not page.evaluate("%s.deepOn(%s.S.film)" % (L, L))
    page.evaluate("%s.selectFilm(%s.FILMS.findIndex(f=>f.slug==='kodak-ektar-100'))" % (L, L))
    page.evaluate("%s.dockSel('film')" % L)
    assert page.locator("#deepSw").get_attribute("aria-checked") == "false"
    page.click("#deepSw")
    assert page.evaluate("%s.S.deep" % L) is True
    page.evaluate("%s.selectFilm(%s.FILMS.findIndex(f=>f.slug===%r))" % (L, L, PLAIN))
    assert page.evaluate("%s.S.deep" % L) is True and not page.evaluate("%s.deepOn(%s.S.film)" % (L, L))
    assert not page.errors, page.errors


@pytest.mark.parametrize("slug", DEEP)
def test_output_differs_and_matches_strip(page, server, synth_png, synth_array, slug):
    ready(page, server, synth_png)
    a, b = raw(page, slug, False), raw(page, slug, True)
    assert np.abs(a - b).mean() > 6, np.abs(a - b).mean()                              # a clearly different look
    d = np.abs(b - ref(synth_array.astype(np.float64), load_strip(slug)))
    assert d.mean() <= 0.5 and d.max() <= 2.0, (d.mean(), d.max())                    # the GPU applies exactly the deep strip
    assert not page.errors, page.errors


def test_film_without_data_ignores_flag(page, server, synth_png):
    ready(page, server, synth_png)
    a, b = raw(page, PLAIN, False), raw(page, PLAIN, True)
    assert np.abs(a - b).max() == 0


def test_ui_switch_changes_export(page, server, synth_png):
    ready(page, server, synth_png)
    L = "window.__filmLab"
    page.evaluate("%s.selectFilm(%s.FILMS.findIndex(f=>f.slug==='kodak-portra-400'))" % (L, L))
    js = """async()=>{ const b=await window.__filmLab.renderFull('image/png',1); const u=new Uint8Array(await b.arrayBuffer()); let s=''; for(let i=0;i<u.length;i++) s+=String.fromCharCode(u[i]); return 'data:image/png;base64,'+btoa(s); }"""
    page.evaluate("%s.S.deep=false" % L)
    a = png(page.evaluate(js))
    page.evaluate("%s.S.deep=true" % L)
    b = png(page.evaluate(js))
    assert a.shape == b.shape and np.abs(a - b).mean() > 4
    assert not page.errors, page.errors


def test_share_code_round_trip(page, server):
    page.goto(server, wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    r = page.evaluate("""()=>{
        const slugs=window.__filmLab.FILMS.map(f=>f.slug), F=FL.look;
        const base={he:'x',film:'kodak-portra-400',strength:80,grain:30,leak:0,dust:0,seed:5,frame:'none',date:false};
        const withDeep=F.decodeEx(F.encode(Object.assign({deep:true},base)),slugs).L, without=F.decodeEx(F.encode(base),slugs).L;
        const rec={v:1,film:'kodak-ektar-100',strength:100,grain:20,grainT:true,hal:0,halT:false,scan:'none',push:0,deep:true,leak:0,dust:0,seed:3,frame:'none',date:false,dfmt:FL.DATE_FMTS[0],lt:FL.ltClean(null),det:FL.detClean(null),crop:FL.cropDef()};
        const rc=FL.rcode.decode(FL.rcode.encode(rec,true),slugs), rn=FL.rcode.decode(FL.rcode.encode(Object.assign({},rec,{deep:false}),true),slugs);
        // a code made by 0.1.10 (flag byte without bit 128) must still decode, and the date-format bits must not be disturbed
        const old=F.decodeEx(F.encode(Object.assign({},base,{date:true,dfmt:FL.DATE_FMTS[FL.DATE_FMTS.length-1]})),slugs).L;
        return {a:withDeep.deep,b:without.deep,film:withDeep.film,strength:withDeep.strength,c:rc.deep,d:rn.deep,oldDeep:old.deep,oldFmt:old.dfmt===FL.DATE_FMTS[FL.DATE_FMTS.length-1]};
    }""")
    assert r["a"] is True and not r["b"] and r["film"] == "kodak-portra-400" and r["strength"] == 80
    assert r["c"] is True and r["d"] is False and not r["oldDeep"] and r["oldFmt"]


def test_ui_look_code_carries_switch(page, server, synth_png):
    ready(page, server, synth_png)
    L = "window.__filmLab"
    page.evaluate("%s.selectFilm(%s.FILMS.findIndex(f=>f.slug==='fuji-400h'))" % (L, L))
    page.evaluate("%s.S.deep=true" % L)
    code = page.evaluate("%s.lookCodeNow()" % L)
    page.evaluate("%s.S.deep=false" % L)
    got = page.evaluate("c=>FL.look.decode(c,window.__filmLab.FILMS.map(f=>f.slug))", code)
    assert got["deep"] is True
    page.evaluate("l=>window.__filmLab.applyLook(Object.assign({id:'t1'},l))", got)
    assert page.evaluate("%s.S.deep" % L) is True


def test_gpu_and_cpu_agree(page, server, synth_png):
    ready(page, server, synth_png)
    gpu = raw(page, "kodak-portra-400", True)
    page.evaluate("window.__filmLab.toCPU()")
    page.wait_for_function("window.__filmLab.engineKind()==='cpu' && window.__filmLab.hasLut(window.__filmLab.S.film) && window.__filmLab.hasDeep(window.__filmLab.FILMS.findIndex(f=>f.slug==='kodak-portra-400'))", timeout=30000)
    cpu = raw(page, "kodak-portra-400", True)
    plain = raw(page, "kodak-portra-400", False)
    d = np.abs(gpu - cpu)
    assert d.mean() < 1.0 and d.max() <= 3.0, (d.mean(), d.max())
    assert np.abs(cpu - plain).mean() > 6                                              # the CPU path really uses the deep strip too


def test_credits_and_build_copies(page, server):
    page.goto(server, wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    comps = page.evaluate("FL.credits.COMPONENTS.find(c=>c.id==='deep-process')")
    assert comps and "Andrea Volpato" in comps["by"] and comps["lic"] == "CC BY-SA 4.0"
    for root in ("dist/pwa", "app/src/main/assets/web"):
        for f in DEEP:
            assert os.path.isfile(os.path.join(os.path.dirname(WEB), root, "luts/deep", f + ".png")), (root, f)
        assert os.path.isfile(os.path.join(os.path.dirname(WEB), root, "luts/deep/LICENSE"))


def test_every_deep_film_renders_differently_from_every_other(page, server, synth_png):
    """0.1.13 report "Portra 400 and 800 look the same with Deep on": the strips ARE distinct files (mean |diff| 4.7 / 255 for 400 vs 800, smaller than the 13.5 of the
    plain LUTs because the spectral model + the grey calibration remove much of the exposure/contrast difference) and the engine picks strip NF+i for film i."""
    ready(page, server, synth_png)
    strips = {s: np.asarray(Image.open(os.path.join(WEB, "luts/deep", s + ".png")).convert("RGB"), np.float64) for s in DEEP}
    for a in DEEP:
        for b in DEEP:
            if a < b:
                assert np.abs(strips[a] - strips[b]).mean() > 2.0, (a, b)
    for engine in ("gpu", "cpu"):
        if engine == "cpu":
            page.evaluate("window.__filmLab.toCPU()")
            page.wait_for_function("window.__filmLab.engineKind()==='cpu' && window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)
            page.wait_for_function("[%s].every(s=>{const L=window.__filmLab;return L.hasDeep(L.FILMS.findIndex(f=>f.slug===s));})" % ",".join("'%s'" % d for d in DEEP), timeout=30000)
        out = {s: raw(page, s, True) for s in DEEP}
        print(engine, "portra 400 vs 800 rendered mean abs diff", round(float(np.abs(out["kodak-portra-400"] - out["kodak-portra-800"]).mean()), 2), "plain", round(float(np.abs(raw(page, "kodak-portra-400", False) - raw(page, "kodak-portra-800", False)).mean()), 2))
        for a in DEEP:
            for b in DEEP:
                if a < b:
                    assert np.abs(out[a] - out[b]).mean() > 2.0, (engine, a, b, np.abs(out[a] - out[b]).mean())
            assert np.abs(out[a] - raw(page, a, False)).mean() > 5.0, (engine, a)


def test_builtin_looks_follow_the_deep_switch(page, server, synth_png):
    """A built-in look has no Deep process flag: applying it must not turn the switch off (nor on). Its shared code says what is on screen."""
    ready(page, server, synth_png)
    L = "window.__filmLab"
    for lid in ("b-portrait", "b-cinema"):
        for on in (True, False):
            r = page.evaluate("""([id,on])=>{ const L=window.__filmLab, b=L.FL.LOOKS.find(l=>l.id===id); L.S.deep=on; L.applyLook(b,false,null,true);
              const i=L.FILMS.findIndex(f=>f.slug===b.film); return {deep:L.S.deep, film:L.S.film===i, shown:L.deepOn(i),
                code:!!L.FL.look.decode(L.lookCodeNow(),L.FILMS.map(f=>f.slug)).deep}; }""", [lid, on])
            assert r == {"deep": on, "film": True, "shown": on, "code": on}, (lid, on, r)
    # a look the person saved or received still says on / off for itself
    page.evaluate("%s.S.deep=true" % L)
    page.evaluate("%s.applyLook({id:'t9',he:'x',film:'kodak-portra-400',strength:85,grain:20},false,null,true)" % L)
    assert page.evaluate("%s.S.deep" % L) is False
