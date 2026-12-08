#!/usr/bin/env python3
"""Renders the Google Play phone screenshots (1080x2160) and the feature graphic (1024x500) into store/graphics/.
Uses the built PWA (dist/pwa; run tools/build.sh pwa first) and only the procedural demo scene (web/js/demo.js): no third-party photos.
Usage: python3 tools/make_store_screenshots.py   (needs playwright + chromium)"""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PWA = os.path.join(ROOT, "dist", "pwa")
OUT = os.path.join(ROOT, "store", "graphics")
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]

FEATURE_HTML = """<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><style>
@font-face{font-family:'Barlow Condensed';font-weight:600;src:url(fonts/BarlowCondensed-SemiBold.ttf)}
@font-face{font-family:'Plex';font-weight:400;src:url(fonts/IBMPlexSansHebrew-Regular.ttf)}
@font-face{font-family:'Plex';font-weight:500;src:url(fonts/IBMPlexSansHebrew-Medium.ttf)}
#r{position:absolute;inset:0;overflow:hidden}
*{box-sizing:border-box}html,body{margin:0;width:1024px;height:500px;overflow:hidden;background:#0d0b0a}
.bg{position:absolute;inset:0;background:radial-gradient(ellipse 60% 90% at 18% 105%,rgba(255,70,28,.55),rgba(255,70,28,0) 70%),radial-gradient(ellipse 50% 70% at 85% -10%,rgba(150,40,20,.45),rgba(0,0,0,0) 70%),#0d0b0a}
.strip{position:absolute;left:-40px;right:-40px;height:150px;background:#1a120d;transform:rotate(-7deg);top:330px;display:flex;gap:14px;padding:18px 0 18px 10px;box-shadow:0 10px 40px rgba(0,0,0,.6)}
.strip i{flex:0 0 150px;border-radius:3px}
.strip:before,.strip:after{content:"";position:absolute;left:0;right:0;height:8px;background:repeating-linear-gradient(90deg,#0d0b0a 0 10px,transparent 10px 20px)}
.strip:before{top:5px}.strip:after{bottom:5px}
.g0{background:linear-gradient(#17284f,#d9687a 55%,#f59a52)}.g1{background:linear-gradient(#2d5c6b,#6f8f6a 60%,#c9b27a)}.g2{background:linear-gradient(135deg,#7a3a22,#c8722f 60%,#f0c78a)}.g3{background:linear-gradient(45deg,#1b1f33,#4a5a82 60%,#b9a7c9)}
.t{position:absolute;left:72px;top:56px;direction:ltr}
.w{font:600 150px/0.9 'Barlow Condensed';color:#efe8de;letter-spacing:.02em;direction:ltr;display:flex;align-items:flex-end;gap:14px;}
.w i{width:26px;height:26px;border-radius:50%;background:#ff5a2e;margin-bottom:18px;box-shadow:0 0 30px 6px rgba(255,90,46,.7)}
.s{font:500 38px/1.3 Plex;direction:rtl;display:inline-block;color:#efe8de;margin-top:14px}
.u{font:400 22px/1.4 Plex;color:#c8bdae;margin-top:6px;direction:ltr}
</style><div id="r"><div class="bg"></div>
<div class="strip"><i class="g0"></i><i class="g1"></i><i class="g2"></i><i class="g3"></i><i class="g0"></i><i class="g1"></i><i class="g2"></i></div>
<div class="t"><div class="w">DVLP<i></i></div><div class="s">חדר חושך בכיס</div><div class="u">Film looks · RAW · 100% on your device</div></div></div></html>"""

SCENES = ["home", "look_summer", "look_bw", "look_daily", "adjust", "collage"]


def main():
    os.makedirs(OUT, exist_ok=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=PWA)
    handler.log_message = lambda *a, **k: None
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % httpd.server_address[1]
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        # feature graphic
        ctx = b.new_context(viewport={"width": 1024, "height": 500}, device_scale_factor=1)
        pg = ctx.new_page(); pg.goto(base + "privacy.html")  # same origin: fonts/ resolves
        pg.set_content(FEATURE_HTML.replace("url(fonts/", "url(%sfonts/" % base)); pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(OUT, "feature-graphic-1024x500.png")); ctx.close()
        # phone screenshots: 360x720 CSS px at 3x = 1080x2160
        ctx = b.new_context(viewport={"width": 360, "height": 720}, device_scale_factor=3, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        def shot(n, name): pg.wait_for_timeout(900); pg.screenshot(path=os.path.join(OUT, "phone-%d-%s.png" % (n, name)))
        pg.goto(base); pg.wait_for_function("window.DVLP_ready===true && window.__filmLab"); pg.wait_for_timeout(1800)
        shot(1, "home")
        pg.click("#hDemo")
        pg.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=60000)
        pg.click("#tabL"); pg.wait_for_timeout(500)
        def look(he):
            pg.evaluate("he=>{const L=window.__filmLab; const i=FL.LOOKS.findIndex(l=>l.he===he); L.applyLook(FL.LOOKS[i],true)}", he) if False else None
            pg.locator("#lookStrip .ep.he", has_text=he).first.click(); pg.wait_for_timeout(1200)
        look("קיץ 98"); shot(2, "summer-look")
        look("שחור-לבן רך"); shot(3, "black-and-white")
        look("יום יום"); shot(4, "everyday")
        pg.locator("#adjBtn").click(); pg.wait_for_timeout(500)
        pg.evaluate("window.__filmLab.dockSel('light')"); shot(5, "adjust")
        pg.locator("#sheetDone").click(); pg.wait_for_timeout(300)
        # collage of four demo crops
        pg.evaluate("""async()=>{ const c=FL.makeDemo(), fs=[]; for(let i=0;i<4;i++){ const k=document.createElement('canvas'); k.width=900; k.height=900; const x=k.getContext('2d');
            const sw=c.height*(i%2?1:1.1), sh=c.height; x.drawImage(c,(c.width-sw)*[.1,.5,.9,.3][i],0,sw,sh,0,0,900,900);
            fs.push(await new Promise(r=>k.toBlob(b=>r(new File([b],'demo'+i+'.png',{type:'image/png'})),'image/png'))); }
            window.__shots=fs; }""")
        pg.click("#homeBtn"); pg.wait_for_function("window.__filmLab.S.mode==='home'")
        pg.evaluate("window.DVLP_openFiles(window.__shots)")
        pg.wait_for_function("window.__filmLab.S.mode==='strip' && window.__filmLab.ST.photos.length===4 && !window.__filmLab.ST.busy", timeout=60000)
        pg.evaluate("()=>{const L=window.__filmLab; L.ST.style='collage'; L.syncStripUI();}")
        pg.wait_for_timeout(2500); shot(6, "collage")
        b.close()
    httpd.shutdown()


if __name__ == "__main__":
    main()
