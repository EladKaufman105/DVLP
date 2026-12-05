#!/usr/bin/env bash
# Copies the DVLP web app into app/src/main/assets/web/ and wraps the page fragment in a full HTML document.
# Usage: tools/sync-web.sh [path-to-web-source]   (default: ../film-lab)
# Fonts in assets/web/fonts are committed and left untouched.
set -euo pipefail
SRC="${1:-$(dirname "$0")/../../film-lab}"
DST="$(cd "$(dirname "$0")/.." && pwd)/app/src/main/assets/web"
[ -f "$SRC/index.html" ] || { echo "no index.html in $SRC" >&2; exit 1; }
mkdir -p "$DST"
rm -rf "$DST/js" "$DST/luts" "$DST/raw"
cp -r "$SRC/js" "$SRC/luts" "$SRC/raw" "$DST/"
python3 - "$SRC/index.html" "$DST/index.html" <<'PY'
import re, sys
src, dst = sys.argv[1], sys.argv[2]
frag = open(src, encoding="utf-8").read()
# drop Google Fonts links, they are replaced by local @font-face rules
# safe-area insets: also honour --dv-sa-* CSS variables that the Android wrapper sets (WebView env() support is not reliable)
frag = re.sub(r'env\(safe-area-inset-(top|right|bottom|left),\s*0px\)', lambda m: 'max(env(safe-area-inset-%s,0px),var(--dv-sa-%s,0px))' % (m.group(1), m.group(1)), frag)
frag = re.sub(r'<link[^>]*fonts\.(googleapis|gstatic)\.com[^>]*>\s*', '', frag)
def ff(fam, w, f):
    return "@font-face{font-family:'%s';font-weight:%d;font-style:normal;font-display:swap;src:url(fonts/%s) format('truetype')}" % (fam, w, f)
faces = "".join([
    ff("Barlow Condensed", 500, "BarlowCondensed-Medium.ttf"),
    ff("Barlow Condensed", 600, "BarlowCondensed-SemiBold.ttf"),
    ff("Cousine", 400, "Cousine-Regular.ttf"),
    ff("Cousine", 700, "Cousine-Bold.ttf"),
    ff("IBM Plex Sans Hebrew", 400, "IBMPlexSansHebrew-Regular.ttf"),
    ff("IBM Plex Sans Hebrew", 500, "IBMPlexSansHebrew-Medium.ttf"),
])
head = ('<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="theme-color" content="#0d0b0a">'
        '<style>' + faces + 'html,body{margin:0;padding:0;background:#0d0b0a}img{max-width:100%}[hidden]{display:none!important}</style>')
open(dst, "w", encoding="utf-8").write(head + frag + "\n</body></html>\n")
PY
echo "synced $SRC -> $DST"
