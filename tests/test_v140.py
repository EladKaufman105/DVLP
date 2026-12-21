"""1.4.0: Google Play readiness: licences screen in all three builds, privacy page, manifest permissions, target API, store listing and graphics."""
import glob, json, os, re
import xml.etree.ElementTree as ET
import pytest
from PIL import Image
from conftest import ROOT, PWA, WEB

ANDROID = os.path.join(ROOT, "app/src/main/assets/web")
ARTIFACT = os.path.join(ROOT, "dist/artifact")
STORE = os.path.join(ROOT, "store")
NS = "{http://schemas.android.com/apk/res/android}"
BRANDS = ["Kodak", "Fuji", "Fujifilm", "Portra", "Ektar", "Kodachrome", "Ektachrome", "Velvia", "Provia", "Astia", "Superia", "Ilford",
          "Agfa", "Polaroid", "Instax", "CineStill", "T-Max", "Tri-X"]


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def test_version():
    assert read(os.path.join(ROOT, "VERSION")).strip() == "0.1.10"


# ---------------------------------------------------------------- licences

COMPONENT_NAMES = ["RawTherapee Film Simulation Collection", "DVLP original looks", "LibRaw", "libraw-wasm", "Little CMS", "libjpeg",
                   "Emscripten", "libc++", "qrcode-generator", "Barlow Condensed", "Cousine", "IBM Plex Sans Hebrew", "Allo Hebrew"]


def test_components_cover_everything_bundled():
    js = read(os.path.join(ROOT, "web/js/credits.js"))
    for n in COMPONENT_NAMES:
        assert n in js, n
    # what is physically bundled must be in the list: raw/ (NOTICE.txt), qrcode.js, every font file in tools/fonts
    notice = read(os.path.join(ROOT, "web/raw/NOTICE.txt"))
    assert "libraw-wasm" in notice and "LibRaw" in notice
    fonts = {re.sub(r"-(Regular|Bold|Medium|SemiBold)\.ttf$", "", os.path.basename(f)) for f in glob.glob(os.path.join(ROOT, "tools/fonts/*.ttf"))}
    assert fonts == {"BarlowCondensed", "Cousine", "IBMPlexSansHebrew"}
    assert "Kazuhiko Arase" in read(os.path.join(ROOT, "web/js/qrcode.js"))
    tp = read(os.path.join(ROOT, "THIRD_PARTY_NOTICES.md"))
    for n in COMPONENT_NAMES + ["CC BY-SA 4.0", "CDDL-1.0", "LGPL-2.1", "ISC", "MIT", "SIL OFL 1.1", "0.22.1", "1.6.0", "v1.0.1", "2026-12-08"]:
        assert n in tp, n
    # every referenced licence text exists, and is non-trivial
    refs = set(re.findall(r"\['([A-Za-z0-9_.\-]+\.txt)'", js))
    assert len(refs) >= 15
    for r in refs:
        assert os.path.getsize(os.path.join(ROOT, "web/licenses", r)) > 500, r
    assert "This software is based in part on the work of the Independent JPEG Group" in js


def test_film_origin_split():
    films = json.load(open(os.path.join(ROOT, "web/films.json"), encoding="utf-8"))
    assert len(films) == 37
    rt = [f for f in films if f["origin"] == "rt"]
    assert len(rt) == 27 and len(films) - len(rt) == 10
    assert {f["name"] for f in films if f.get("adjusted") and f["origin"] == "rt"} == {"Kodak Ektar 100", "Polaroid PX-70", "Fuji Superia 200 XPRO", "Kodak Elite 100 XPRO"}


def test_original_looks_all_rights_reserved_and_no_lightroom_pack():
    src = read(os.path.join(ROOT, "LICENSE-LUTS.txt"))
    assert "All rights reserved" in src and "v1.4.0" in src and "Lightroom pack" in src
    assert "All rights reserved" in read(os.path.join(ROOT, "THIRD_PARTY_NOTICES.md"))
    assert not os.path.exists(os.path.join(ROOT, "extras", "DVLP-Lightroom-Pack.zip"))
    assert "Lightroom" not in read(os.path.join(ROOT, ".github/workflows/build.yml"))
    films = json.load(open(os.path.join(ROOT, "web/films.json"), encoding="utf-8"))
    assert len([f for f in films if f["origin"] == "dvlp"]) == 10


def test_licence_text_files_identical_to_sources():
    assert read(os.path.join(ROOT, "LICENSE-LUTS.txt")) == read(os.path.join(ROOT, "web/licenses/DVLP-LUTs-SOURCES.txt"))
    assert "CC BY-SA 4.0" in read(os.path.join(ROOT, "web/licenses/RawTherapee-Film-Simulation-README.txt"))


@pytest.mark.parametrize("root", [ANDROID, PWA, ARTIFACT], ids=["android", "pwa", "artifact"])
def test_build_has_licences(root):
    idx = read(os.path.join(root, "index.html"))
    assert 'id="licOv"' in idx and 'data-i18n="set.lic"' in idx and 'id="hLic"' in idx
    assert "רישיונות וקרדיטים" in read(os.path.join(WEB, "js/i18n.js")) and "Licences and credits" in read(os.path.join(WEB, "js/i18n.js"))
    assert "js/credits.js" in idx
    assert os.path.isfile(os.path.join(root, "js/credits.js"))
    for f in os.listdir(os.path.join(ROOT, "web/licenses")):
        assert os.path.isfile(os.path.join(root, "licenses", f)), f
    if root == ARTIFACT:
        files = json.load(open(os.path.join(root, "files.json")))
        assert "licenses/CC-BY-SA-4.0.txt" in files and "js/credits.js" in files


def test_licences_screen(page, server):
    page.goto(server, wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)
    page.click("#rollSetBtn"); page.click("#hLic")
    page.wait_for_selector("#licOv.show")
    assert page.locator(".lic-c").count() == len(page.evaluate("FL.credits.COMPONENTS"))
    body = page.inner_text("#licBody")
    for n in ["Pat David", "Pavlov Dmitry", "Michael Ezra", "CC BY-SA 4.0", "מכויל", "© Elad Kaufman. All rights reserved.", "LibRaw", "libraw-wasm", "Little CMS", "qrcode-generator",
              "Barlow Condensed", "Cousine", "IBM Plex Sans Hebrew", "Allo Hebrew", "not affiliated with or endorsed by", "אינה קשורה", "privacy"]:
        assert n.lower() in body.lower(), n
    assert page.locator("#licRt").inner_text().count("·") == 26 and page.locator("#licOwn").inner_text().count("·") == 9
    assert "All rights reserved" in page.locator("#licOwnLic").inner_text() and "CC BY-SA 4.0" not in page.locator("#licOwnLic").inner_text()
    assert "CC BY-SA 4.0" in page.locator("#licRtLic").inner_text()
    own = page.locator("#licOwn").inner_text()
    assert all(n in own for n in ["Gold 200 Style", "CineStill 800T Style", "Pro Neg Std Style", "Classic Chrome Style", "Instax Mini Style"])
    assert "All rights reserved" in page.locator(".lic-c", has_text="DVLP original looks").locator("summary").first.inner_text()
    assert "CC BY-SA 4.0" in page.locator(".lic-c", has_text="RawTherapee Film Simulation Collection").locator("summary").first.inner_text()
    hrefs = page.eval_on_selector_all("#licBody a", "a=>a.map(x=>x.href)")
    assert "https://eladkaufman105.github.io/DVLP/privacy.html" in hrefs
    assert "https://creativecommons.org/licenses/by-sa/4.0/legalcode" in hrefs
    assert "https://github.com/LibRaw/LibRaw/tree/0.22.1" in hrefs and "https://github.com/ybouane/LibRaw-Wasm/tree/v1.6.0" in hrefs
    # a licence text loads on demand
    page.locator(".lic-c").nth(2).locator("summary").first.click()
    t = page.locator(".lic-c").nth(2).locator(".lic-t").nth(1)
    t.locator("summary").click()
    page.wait_for_function("document.querySelectorAll('.lic-c')[2].querySelectorAll('.lic-t pre')[1].textContent.includes('COMMON DEVELOPMENT AND DISTRIBUTION LICENSE')")
    # Back closes the screen
    page.go_back()
    page.wait_for_function("!document.getElementById('licOv').classList.contains('show')")


def test_privacy_page_in_pwa():
    p = os.path.join(PWA, "privacy.html")
    s = read(p)
    for n in ["2026-12-08", "https://github.com/EladKaufman105/DVLP/issues", "eladkaufman105@gmail.com", "Privacy policy", "מדיניות פרטיות", "VIBRATE",
              "WRITE_EXTERNAL_STORAGE", "no ads", "13"]:
        assert n in s, n
    assert not os.path.exists(os.path.join(ROOT, "app/src/main/assets/web/privacy.html"))
    assert "privacy.html" in read(os.path.join(PWA, "sw.js"))
    assert 'lang="he"' in s and 'lang="en"' in s


# ---------------------------------------------------------------- android project

def manifest():
    return ET.parse(os.path.join(ROOT, "app/src/main/AndroidManifest.xml")).getroot()


def test_manifest_permissions_minimal():
    perms = {p.get(NS + "name"): p.get(NS + "maxSdkVersion") for p in manifest().findall("uses-permission")}
    assert "android.permission.INTERNET" not in perms          # everything is bundled; WebViewAssetLoader serves it locally
    assert not any("READ_MEDIA" in p or "READ_EXTERNAL" in p for p in perms)
    assert set(perms) == {"android.permission.VIBRATE", "android.permission.WRITE_EXTERNAL_STORAGE"}
    assert perms["android.permission.WRITE_EXTERNAL_STORAGE"] == "28"


def test_manifest_application_flags():
    app = manifest().find("application")
    assert app.get(NS + "usesCleartextTraffic") == "false"
    assert app.get(NS + "allowBackup") == "true"
    assert app.get(NS + "enableOnBackInvokedCallback") == "true"
    assert app.get(NS + "dataExtractionRules") == "@xml/data_extraction_rules" and app.get(NS + "fullBackupContent") == "@xml/backup_rules"
    for f in ("data_extraction_rules.xml", "backup_rules.xml"):
        ET.parse(os.path.join(ROOT, "app/src/main/res/xml", f))
    assert not [a for a in app.iter("activity") if a.get(NS + "screenOrientation")]


def test_gradle_targets_api_36():
    g = read(os.path.join(ROOT, "app/build.gradle.kts"))
    assert "compileSdk = 36" in g and "targetSdk = 36" in g and "minSdk = 26" in g
    assert "kotlinOptions" not in g                              # removed in Kotlin 2.2
    top = read(os.path.join(ROOT, "build.gradle.kts"))
    assert 'version "8.13.0"' in top                             # AGP >= 8.9.1 supports API 36
    wf = read(os.path.join(ROOT, ".github/workflows/build.yml"))
    assert "bundleRelease" in wf and "DVLP.aab" in wf and "gradle-version: 8.14.3" in wf and "INTERNET" in wf and ".so" in wf


def test_kotlin_back_and_webview_rules():
    k = read(os.path.join(ROOT, "app/src/main/java/com/eladkaufman105".replace("eladkaufman105", "eladkaufman"), "dvlp/MainActivity.kt"))
    assert "override fun onBackPressed" not in k and "KEYCODE_BACK" not in k and "OnBackPressedCallback" in k
    assert "setWebContentsDebuggingEnabled(true)" in k and "FLAG_DEBUGGABLE" in k
    loads = re.findall(r'loadUrl\("([^"]+)"', k)
    assert loads and all(u.startswith("https://$HOST/") for u in loads)      # only the bundled app is loaded at startup


# ---------------------------------------------------------------- store listing

LIM = {"title.txt": 30, "short_description.txt": 80, "full_description.txt": 4000}


@pytest.mark.parametrize("loc", ["he-IL", "en-US"])
def test_store_text(loc):
    d = os.path.join(STORE, "metadata/android", loc)
    for f, n in LIM.items():
        t = read(os.path.join(d, f)).strip()
        assert 0 < len(t) <= n, (loc, f, len(t))
    ch = read(os.path.join(d, "changelogs/default.txt"))
    assert 0 < len(ch) <= 500 and re.search(r"\d+\.\d+\.\d+", ch)
    for f in list(LIM) + ["changelogs/default.txt"]:
        t = read(os.path.join(d, f))
        for b in BRANDS:
            assert not re.search(re.escape(b), t, re.I), (loc, f, b)
    full = read(os.path.join(d, "full_description.txt"))
    assert "37" in full and "affiliated" in full.lower() + read(os.path.join(STORE, "metadata/android/he-IL/full_description.txt")).replace("אינה קשורה", "affiliated")
    assert "privacy.html" in full


def test_store_not_affiliated_sentences():
    assert "not affiliated with or endorsed by" in read(os.path.join(STORE, "metadata/android/en-US/full_description.txt"))
    assert "אינה קשורה ליצרני פילם" in read(os.path.join(STORE, "metadata/android/he-IL/full_description.txt"))


def test_store_graphics():
    g = os.path.join(STORE, "graphics")
    icon = Image.open(os.path.join(g, "icon-512.png"))
    assert icon.size == (512, 512) and icon.mode == "RGBA" and os.path.getsize(os.path.join(g, "icon-512.png")) < 1024 * 1024
    assert Image.open(os.path.join(g, "feature-graphic-1024x500.png")).size == (1024, 500)
    for lang in ("he", "en"):
        names = ["darkroom", "looks", "raw", "effects", "strips", "share", "roll", "private"]
        shots = sorted(glob.glob(os.path.join(g, lang, "*.jpg")))
        assert [os.path.basename(x) for x in shots] == ["%02d-%s.jpg" % (i + 1, n) for i, n in enumerate(names)], lang
        for s in shots:
            im = Image.open(s)
            w, h = im.size
            assert (w, h) == (1080, 1920) and max(w, h) / min(w, h) <= 2 and 320 <= min(w, h) and max(w, h) <= 3840, s
            assert im.mode == "RGB" and os.path.getsize(s) < 8 * 1024 * 1024, s
    assert not glob.glob(os.path.join(g, "phone-*.png"))
    assert os.path.getsize(os.path.join(g, "feature-graphic-1024x500.png")) < 15 * 1024 * 1024


def test_play_console_guide():
    s = read(os.path.join(STORE, "PLAY_CONSOLE.md"))
    for n in ["Data safety", "IARC", "13", "12", "14", "DVLP.aab", "Photography", "eladkaufman105@gmail.com", "privacy.html", "upload key"]:
        assert n.lower() in s.lower(), n
