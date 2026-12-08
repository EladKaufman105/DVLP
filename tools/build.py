#!/usr/bin/env python3
"""DVLP build: web/ is the single source; this produces every target from it.

  android   -> app/src/main/assets/web/   (committed; wrapped document, local fonts, safe-area rewrite)
  pwa       -> dist/pwa/                  (installable web app, service worker, share target)
  artifact  -> dist/artifact/             (bare fragment + js/luts/raw, Google Fonts links, files.json)

Usage: tools/build.py [android|pwa|artifact|all ...]   (default: all)
Env:   DVLP_SHA  short commit id to show next to the version (android shows it only if set)
"""
import hashlib, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEB = os.path.join(ROOT, "web")
ANDROID = os.path.join(ROOT, "app/src/main/assets/web")
DIST = os.path.join(ROOT, "dist")
SUBDIRS = ("js", "luts", "raw", "licenses")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def version():
    return read(os.path.join(ROOT, "VERSION")).strip()


def short_sha():
    if os.environ.get("DVLP_SHA"):
        return os.environ["DVLP_SHA"]
    try:
        return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return ""


def index_source():
    """web/index.html with web/films.json inlined (the film table is data, not code). `sources` are left out of the shipped copy."""
    frag = read(os.path.join(WEB, "index.html"))
    films = json.loads(read(os.path.join(WEB, "films.json")))
    for f in films:
        f.pop("sources", None)
    marker = "/*FILMS_JSON*/[]"
    assert frag.count(marker) == 1, "FILMS_JSON marker missing in web/index.html"
    frag = frag.replace(marker, json.dumps(films, ensure_ascii=False, separators=(",", ":")), 1)
    hero = "/*HERO_LIST*/[]"
    assert frag.count(hero) == 1, "HERO_LIST marker missing in web/index.html"
    return frag.replace(hero, json.dumps(hero_images()), 1)


def hero_images():
    """web/demo/*.webp: optional home-screen photos (picked at random per launch). None are shipped yet: the procedural scene is the fallback."""
    d = os.path.join(WEB, "demo")
    return sorted(f for f in os.listdir(d) if f.lower().endswith(".webp")) if os.path.isdir(d) else []


def copy_web(dst):
    for d in SUBDIRS:
        shutil.copytree(os.path.join(WEB, d), os.path.join(dst, d))
    imgs = hero_images()
    if imgs:
        os.makedirs(os.path.join(dst, "demo"))
        for f in imgs:
            shutil.copy(os.path.join(WEB, "demo", f), os.path.join(dst, "demo", f))


FONT_FACES = [
    ("Barlow Condensed", 500, "BarlowCondensed-Medium.ttf"),
    ("Barlow Condensed", 600, "BarlowCondensed-SemiBold.ttf"),
    ("Cousine", 400, "Cousine-Regular.ttf"),
    ("Cousine", 700, "Cousine-Bold.ttf"),
    ("IBM Plex Sans Hebrew", 400, "IBMPlexSansHebrew-Regular.ttf"),
    ("IBM Plex Sans Hebrew", 500, "IBMPlexSansHebrew-Medium.ttf"),
]


def wrapped_document(with_sha):
    """Fragment -> full HTML document: local fonts instead of Google Fonts, safe-area vars, version."""
    frag = index_source()
    # WebView env() support is not reliable: also honour the --dv-sa-* variables set by the Android shim
    frag = re.sub(r"env\(safe-area-inset-(top|right|bottom|left),\s*0px\)",
                  lambda m: "max(env(safe-area-inset-%s,0px),var(--dv-sa-%s,0px))" % (m.group(1), m.group(1)), frag)
    frag = re.sub(r'<link[^>]*fonts\.(googleapis|gstatic)\.com[^>]*>\s*', "", frag)
    faces = "".join(
        "@font-face{font-family:'%s';font-weight:%d;font-style:normal;font-display:swap;src:url(fonts/%s) format('truetype')}" % f
        for f in FONT_FACES)
    ver = version()
    sha = short_sha() if with_sha else ""
    label = ver + (" · " + sha if sha else "")
    head = ('<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<meta name="theme-color" content="#0d0b0a">'
            '<script>window.DVLP_VERSION=%s;</script>'
            '<style>%shtml,body{margin:0;padding:0;background:#0d0b0a}img{max-width:100%%}[hidden]{display:none!important}</style>'
            % (json.dumps(label), faces))
    return head + frag + "\n</body></html>\n"


def build_android():
    sha_known = bool(os.environ.get("DVLP_SHA"))
    shutil.rmtree(ANDROID, ignore_errors=True)
    os.makedirs(ANDROID)
    copy_web(ANDROID)
    shutil.copytree(os.path.join(ROOT, "tools/fonts"), os.path.join(ANDROID, "fonts"))
    write(os.path.join(ANDROID, "index.html"), wrapped_document(sha_known))
    print("android ->", os.path.relpath(ANDROID, ROOT))


def build_pwa():
    out = os.path.join(DIST, "pwa")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    copy_web(out)
    shutil.copytree(os.path.join(ROOT, "tools/fonts"), os.path.join(out, "fonts"))
    shutil.copytree(os.path.join(ROOT, "tools/pwa/icons"), os.path.join(out, "icons"))
    shutil.copy(os.path.join(ROOT, "tools/pwa/pwa-boot.js"), os.path.join(out, "pwa-boot.js"))
    # privacy policy: published on Pages (https://eladkaufman105.github.io/DVLP/privacy.html), linked from the licences screen and the store listing
    shutil.copy(os.path.join(WEB, "privacy.html"), os.path.join(out, "privacy.html"))
    manifest = {
        "name": "DVLP", "short_name": "DVLP",
        "description": "DVLP – חדר חושך בכיס: פילמים, פיתוח RAW וסטריפים, הכל במכשיר ובלי אינטרנט.",
        "id": "./", "start_url": "./", "scope": "./", "display": "standalone",
        "background_color": "#0d0b0a", "theme_color": "#0d0b0a", "lang": "he", "dir": "rtl",
        "categories": ["photo", "photography"],
        "icons": [
            {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "icons/maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable"},
            {"src": "icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
            {"src": "icons/monochrome-512.png", "sizes": "512x512", "type": "image/png", "purpose": "monochrome"},
        ],
        "share_target": {
            "action": "./share-target", "method": "POST", "enctype": "multipart/form-data",
            "params": {"files": [{"name": "photos", "accept": ["image/*", ".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2"]}]},
        },
    }
    with open(os.path.join(out, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    h = wrapped_document(True)
    tags = ('<link rel="manifest" href="manifest.webmanifest"><link rel="icon" type="image/png" href="icons/favicon-48.png">'
            '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png"><meta name="mobile-web-app-capable" content="yes">'
            '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="DVLP">'
            '<title>DVLP</title><script src="pwa-boot.js"></script>')
    marker = '<meta name="theme-color" content="#0d0b0a">'
    assert h.count(marker) == 1
    write(os.path.join(out, "index.html"), h.replace(marker, marker + tags, 1))
    files = []
    for d, _, fs in os.walk(out):
        for f in fs:
            r = os.path.relpath(os.path.join(d, f), out).replace(os.sep, "/")
            if r != "sw.js":
                files.append(r)
    files.sort()
    hh = hashlib.sha256()
    for f in files:
        hh.update(f.encode())
        with open(os.path.join(out, f), "rb") as fh:
            hh.update(fh.read())
    ver = hh.hexdigest()[:12]
    sw = read(os.path.join(ROOT, "tools/pwa/sw.template.js"))
    sw = sw.replace("__VERSION__", ver).replace("__FILES__", json.dumps(["./"] + files, indent=1))
    write(os.path.join(out, "sw.js"), sw)
    kb = sum(os.path.getsize(os.path.join(out, f)) for f in files) // 1024
    print("pwa -> dist/pwa", ver, len(files) + 1, "files,", kb, "KB")


def build_artifact():
    out = os.path.join(DIST, "artifact")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    copy_web(out)
    write(os.path.join(out, "index.html"), index_source())
    paths = []
    for d, _, fs in os.walk(out):
        for f in fs:
            paths.append(os.path.relpath(os.path.join(d, f), out).replace(os.sep, "/"))
    paths.sort()
    write(os.path.join(out, "files.json"), json.dumps({p: p for p in paths if p != "index.html"}, indent=1, ensure_ascii=False) + "\n")
    print("artifact -> dist/artifact", len(paths), "files (+ files.json)")


def main():
    targets = sys.argv[1:] or ["all"]
    if "all" in targets:
        targets = ["android", "pwa", "artifact"]
    for t in targets:
        {"android": build_android, "pwa": build_pwa, "artifact": build_artifact}[t]()


if __name__ == "__main__":
    main()
