#!/usr/bin/env bash
# Builds the installable web app into pwa/ (gitignored, generated in CI) from the same wrapped web output the Android app ships.
# Usage: tools/build-pwa.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/app/src/main/assets/web"
OUT="$ROOT/pwa"
rm -rf "$OUT"; mkdir -p "$OUT"
cp -r "$SRC"/. "$OUT"/
cp -r "$ROOT/tools/pwa/icons" "$OUT/icons"
cp "$ROOT/tools/pwa/pwa-boot.js" "$OUT/pwa-boot.js"
python3 - "$ROOT" "$OUT" <<'PY'
import sys, os, json, hashlib
root, out = sys.argv[1], sys.argv[2]
# manifest
manifest = {
  "name": "DVLP", "short_name": "DVLP",
  "description": "DVLP – חדר חושך בכיס: פילמים, פיתוח RAW וסטריפים, הכול במכשיר ובלי אינטרנט.",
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
json.dump(manifest, open(os.path.join(out, "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
# wrapped document: PWA head tags + boot script (first script, so it can catch beforeinstallprompt)
p = os.path.join(out, "index.html"); h = open(p, encoding="utf-8").read()
tags = ('<link rel="manifest" href="manifest.webmanifest"><link rel="icon" type="image/png" href="icons/favicon-48.png">'
        '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png"><meta name="mobile-web-app-capable" content="yes">'
        '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="DVLP">'
        '<title>DVLP</title><script src="pwa-boot.js"></script>')
assert h.count('<meta name="theme-color" content="#0d0b0a">') == 1
h = h.replace('<meta name="theme-color" content="#0d0b0a">', '<meta name="theme-color" content="#0d0b0a">' + tags, 1)
open(p, "w", encoding="utf-8").write(h)
# file list + version hash
files = []
for d, _, fs in os.walk(out):
    for f in fs:
        r = os.path.relpath(os.path.join(d, f), out).replace(os.sep, "/")
        if r != "sw.js": files.append(r)
files = sorted(files)
hh = hashlib.sha256()
for f in files:
    hh.update(f.encode()); hh.update(open(os.path.join(out, f), "rb").read())
ver = hh.hexdigest()[:12]
urls = ["./"] + files
sw = open(os.path.join(root, "tools/pwa/sw.template.js"), encoding="utf-8").read()
sw = sw.replace("__VERSION__", ver).replace("__FILES__", json.dumps(urls, indent=1))
open(os.path.join(out, "sw.js"), "w", encoding="utf-8").write(sw)
print("pwa build", ver, len(urls), "files,", sum(os.path.getsize(os.path.join(out, f)) for f in files) // 1024, "KB")
PY
