"""Smoke test of the PWA build: static references, open image, switch films, dock, mocked save; no page errors."""
import os, re

from conftest import PWA, WEB, open_image


def test_referenced_files_exist():
    html = open(os.path.join(PWA, "index.html"), encoding="utf-8").read()
    refs = set(re.findall(r'(?:src|href)="([^"#]+)"', html)) | set(re.findall(r"url\(([^)'\"]+)\)", html))
    refs = {r for r in refs if not re.match(r"(https?:|data:|mailto:|//|#)", r)}
    assert "js/fx.js" in refs and "manifest.webmanifest" in refs
    missing = [r for r in sorted(refs) if not os.path.isfile(os.path.join(PWA, r))]
    assert not missing, missing
    assert "fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html, "offline build still loads Google Fonts"
    # film LUTs + service worker precache list
    import json
    for f in json.load(open(os.path.join(WEB, "films.json"), encoding="utf-8")):
        assert os.path.isfile(os.path.join(PWA, "luts", f["slug"] + ".png")), f["slug"]
    assert "/*FILMS_JSON*/" not in html and '"kodak-portra-400"' in html, "films.json was not inlined"
    sw = open(os.path.join(PWA, "sw.js"), encoding="utf-8").read()
    for f in re.findall(r'"([^"]+)"', sw.split("const FILES")[1].split("];")[0]) if "const FILES" in sw else []:
        if f != "./":
            assert os.path.isfile(os.path.join(PWA, f)), f


def test_artifact_build_is_bare():
    art = os.path.join(os.path.dirname(PWA), "artifact")
    html = open(os.path.join(art, "index.html"), encoding="utf-8").read()
    assert not html.lstrip().lower().startswith("<!doctype") and "<html" not in html[:200].lower()
    assert "fonts.googleapis.com" in html
    assert "serviceWorker" not in html and not os.path.exists(os.path.join(art, "sw.js"))
    import json
    m = json.load(open(os.path.join(art, "files.json"), encoding="utf-8"))
    assert all(k == v and os.path.isfile(os.path.join(art, k)) for k, v in m.items())
    assert "js/fx.js" in m and "raw/wasm.js" in m and "index.html" not in m


def test_smoke_flow(page, server, synth_png, tmp_path):
    open_image(page, server, synth_png)
    assert page.evaluate("typeof window.DVLP_VERSION")=="string"
    page.screenshot(path=str(tmp_path / "edit.png"))
    # switch through several films
    n = page.evaluate("window.__filmLab.FILMS.length")
    for i in (0, 5, 12, n - 1):
        page.evaluate("i=>window.__filmLab.selectFilm(i,false,true)", i)
        page.wait_for_timeout(150)
        assert page.evaluate("window.__filmLab.S.film") == i
    # open the dock: tap a dock chip
    page.locator("#adjBtn").click()
    page.locator("#dchips button:visible").first.click()
    page.wait_for_timeout(200)
    assert page.locator("#dpanel").is_visible()
    # mocked save
    page.evaluate("""()=>{ window.__saved=[]; window.claude={use:async n=>({save:async o=>{ const b=o.data instanceof Blob?o.data:new Blob([o.data]); const u=new Uint8Array(await b.arrayBuffer()); window.__saved.push({filename:o.filename,size:u.length,head:Array.from(u.slice(0,2))}); return {filename:o.filename}; }})}; }""")
    page.locator("#saveBtn").click()
    page.wait_for_function("window.__saved && window.__saved.length>0", timeout=60000)
    saved = page.evaluate("window.__saved[0]")
    assert saved["head"] == [0xFF, 0xD8], saved
    assert saved["filename"].endswith(".jpg") and saved["size"] > 2000, saved
    # test strip path and home
    page.wait_for_function("!window.__filmLab.S.exporting", timeout=30000)
    page.evaluate("window.__filmLab.goHome()")
    page.wait_for_function("window.__filmLab.S.mode==='home'", timeout=10000)
    page.click("#rollSetBtn"); page.wait_for_selector("#rollSetOv.show")
    ver = page.locator("#hVer")
    assert ver.is_visible() and ver.inner_text().startswith("DVLP ")
    assert not page.errors, page.errors
