#!/usr/bin/env python3
"""Real-device check for Android 8 / 9 (run by .github/workflows/android-old.yml on an emulator, debug APK installed):
save a photo through the app's own bridge, answer the system's storage dialog, and look for the file in Pictures/DVLP.
Then, when the WebView is new enough to run the page, open a RAW and press the export button."""
import base64, json, re, subprocess, sys, time, urllib.request
import websocket   # pip install websocket-client

PKG = "com.eladkaufman.dvlp"


def adb(*a, check=True):
    r = subprocess.run(["adb", *a], capture_output=True, text=True, timeout=90)
    if check and r.returncode:
        sys.exit("adb %s: %s" % (" ".join(a), r.stderr))
    return r.stdout


class Page:
    def __init__(self):
        for _ in range(60):
            pid = adb("shell", "pidof", PKG, check=False).strip()
            if pid:
                adb("forward", "tcp:9333", "localabstract:webview_devtools_remote_" + pid.split()[0], check=False)
                try:
                    t = [x for x in json.load(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5)) if "appassets" in x.get("url", "")]
                    if t:
                        self.ws = websocket.create_connection("ws://127.0.0.1:9333/devtools/page/" + t[0]["id"], timeout=240, suppress_origin=True); self.n = 0; return
                except Exception as e:
                    print("waiting for the page:", e)
            time.sleep(2)
        sys.exit("the page never came up")

    def send(self, js):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": "Runtime.evaluate", "params": {"expression": js, "awaitPromise": False, "returnByValue": True}}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.n:
                if "exceptionDetails" in m.get("result", {}):
                    raise RuntimeError(json.dumps(m["result"]["exceptionDetails"])[:600])
                return m["result"]["result"].get("value")

    def wait(self, js, sec):
        for _ in range(sec):
            v = self.send(js)
            if v: return v
            time.sleep(1)
        return None


def tap(pattern, sec=25):
    for _ in range(sec):
        adb("shell", "uiautomator", "dump", "/sdcard/w.xml", check=False)
        x = adb("shell", "cat", "/sdcard/w.xml", check=False)
        for node in re.findall(r"<node [^>]*>", x):
            t = re.search(r' text="([^"]*)"', node)
            if t and re.fullmatch(pattern, t.group(1), re.I) and 'clickable="true"' in node:
                a = list(map(int, re.findall(r"\d+", re.search(r'bounds="([^"]*)"', node).group(1))))
                adb("shell", "input", "tap", str((a[0] + a[2]) // 2), str((a[1] + a[3]) // 2)); return True
        time.sleep(1)
    print('on screen:', re.findall(r' text="([^"]+)"', x)[:30], adb('shell','dumpsys','window','windows',check=False).split('mCurrentFocus')[-1][:120]); print(adb('shell','uiautomator','dump',check=False)[:200])
    return False


def files(): return [l for l in adb("shell", "ls", "-l", "/sdcard/Pictures/DVLP", check=False).splitlines() if ".jpg" in l]


def main():
    print("Android", adb("shell", "getprop", "ro.build.version.release").strip(), "API", adb("shell", "getprop", "ro.build.version.sdk").strip())
    adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    p = Page(); time.sleep(4)
    print("WebView:", p.send("navigator.userAgent"))
    if not p.wait("typeof claude!=='undefined'&&typeof claude.use==='function'", 30): sys.exit("the save bridge is not in the page")
    if p.send("DVLPNative.storageReady()") is not False: sys.exit("a fresh install must not have the permission yet")
    save = """(function(){ window.__r=null; claude.use('downloads').then(function(d){ return d.save({filename:'check.jpg',data:new Blob([new Uint8Array(4000000)],{type:'image/jpeg'})}); })
      .then(function(r){ window.__r='ok '+r.uri; },function(e){ window.__r='err '+(e.code||'')+' '+e.message; }); })()"""
    p.send(save)
    if not tap("deny"): sys.exit("no permission dialog")
    r = p.wait("window.__r", 20); print("refused ->", r)
    assert r.startswith("err storage") and not files(), (r, files())
    p.send(save)
    if not tap("allow"): sys.exit("no permission dialog the second time")
    r = p.wait("window.__r", 40); print("allowed ->", r); print("\n".join(files()))
    assert r.startswith("ok content://") and len(files()) == 1 and " 4000000 " in files()[0], (r, files())
    print("SAVE OK")

    if not p.wait("!!(window.DVLP_ready===true&&window.__filmLab)", 60):
        print("NOTE: this emulator's WebView is too old to run the page itself; only the save path was checked"); return
    print("engine:", p.send("__filmLab.engineKind()"), "deviceMemory:", p.send("navigator.deviceMemory"))
    b = base64.b64encode(open(sys.argv[1], "rb").read()).decode(); p.send("window.__b=''")
    for i in range(0, len(b), 500000): p.send("window.__b+=%s;0" % json.dumps(b[i:i + 500000]))
    p.send("""(function(){var s=atob(__b),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);window.__b='';DVLP_openFiles([new File([u],'raw.dng',{type:'image/x-adobe-dng'})]);})();0""")
    if not p.wait("!!(__filmLab.S.mode==='edit'&&__filmLab.S.img&&__filmLab.S.raw&&!__filmLab.S.loading&&__filmLab.hasLut(__filmLab.S.film)&&__filmLab.hasDeep(__filmLab.S.film))", 240): sys.exit("the RAW did not open")
    print("RAW open:", p.send("__filmLab.S.img.w+'x'+__filmLab.S.img.h"))
    time.sleep(3); p.send("document.getElementById('saveBtn').click();0"); time.sleep(2)
    if not p.wait("!__filmLab.S.exporting", 300): sys.exit("the export never finished")
    print("toast:", p.send("document.getElementById('toast').textContent"), "| done:", p.send("document.getElementById('doneBar')?document.getElementById('doneBar').textContent:''"))
    print("\n".join(files()))
    assert len(files()) == 2, "the RAW export left no picture"
    print("RAW EXPORT OK")


main()
