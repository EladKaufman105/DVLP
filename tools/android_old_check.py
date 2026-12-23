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
        self.ws.send(json.dumps({"id": self.n, "method": "Runtime.evaluate", "params": {"expression": js, "awaitPromise": False, "returnByValue": True, "userGesture": True}}))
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
            if t and t.group(1) == "Close app" and pattern != "Close app": pattern_ = "Close app"   # the emulator's own System UI sometimes crashes on Android 8: get its dialog out of the way
            else: pattern_ = pattern
            if t and re.fullmatch(pattern_, t.group(1), re.I) and 'clickable="true"' in node:
                a = list(map(int, re.findall(r"\d+", re.search(r'bounds="([^"]*)"', node).group(1))))
                adb("shell", "input", "tap", str((a[0] + a[2]) // 2), str((a[1] + a[3]) // 2))
                if pattern_ == pattern: return True
        time.sleep(1)
    print('on screen:', re.findall(r' text="([^"]+)"', x)[:30], adb('shell','dumpsys','window','windows',check=False).split('mCurrentFocus')[-1][:120]); print(adb('shell','uiautomator','dump',check=False)[:200])
    return False


def focus():
    return " ".join(re.findall(r"mCurrentFocus=Window\{[^}]* (\S+)\}", adb("shell", "dumpsys", "window", check=False)))


def pickers(p):
    """what each "open" button brings up"""
    for what, want_files in (("hOpen", False), ("hBatch", False), ("hFiles", True)):
        if not p.wait("!!(window.DVLP_ready===true&&document.getElementById('%s'))" % what, 60):
            print("NOTE: the page does not run here, pickers not checked"); return
        p.send("document.querySelector('.tour.show')&&history.back();document.getElementById('%s').click();0" % what)
        f = ""
        for _ in range(20):
            time.sleep(1); f = focus()
            if f and PKG not in f and "ANR" not in f: break
        print("%-7s -> %s" % (what, f))
        docs = "documentsui" in f
        assert f and PKG not in f and docs == want_files, (what, f)
        adb("shell", "input", "keyevent", "BACK"); time.sleep(3)
        if PKG not in focus(): adb("shell", "input", "keyevent", "BACK"); time.sleep(3)
    print("PICKERS OK")


def files(): return [l for l in adb("shell", "ls", "-l", "/sdcard/Pictures/DVLP", check=False).splitlines() if ".jpg" in l]


def save_old(p):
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


def main():
    print("Android", adb("shell", "getprop", "ro.build.version.release").strip(), "API", adb("shell", "getprop", "ro.build.version.sdk").strip())
    adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    p = Page(); time.sleep(4)
    print("WebView:", p.send("navigator.userAgent"))
    if not p.wait("typeof claude!=='undefined'&&typeof claude.use==='function'", 30): sys.exit("the save bridge is not in the page")
    old = int(adb("shell", "getprop", "ro.build.version.sdk").strip()) < 29
    if p.send("DVLPNative.storageReady()") is not (not old): sys.exit("storage permission state is wrong for this Android")
    if old: save_old(p)
    pickers(p)
    had = len(files())
    if not p.wait("!!(window.DVLP_ready===true&&window.__filmLab)", 60):
        print("NOTE: this emulator's WebView is too old to run the page itself; only the save path was checked"); return
    print("engine:", p.send("__filmLab.engineKind()"), "deviceMemory:", p.send("navigator.deviceMemory"))
    ready = "!!(__filmLab.S.mode==='edit'&&__filmLab.S.img&&!__filmLab.S.loading&&__filmLab.hasLut(__filmLab.S.film)&&__filmLab.hasDeep(__filmLab.S.film))"
    b = base64.b64encode(open(sys.argv[1], "rb").read()).decode(); p.send("window.__b=''")
    for i in range(0, len(b), 500000): p.send("window.__b+=%s;0" % json.dumps(b[i:i + 500000]))
    p.send("""(function(){var s=atob(__b),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);window.__b='';DVLP_openFiles([new File([u],'raw.dng',{type:'image/x-adobe-dng'})]);})();0""")
    kind = "RAW"
    if not p.wait(ready, 90):
        # the RAW decoder needs a newer WebAssembly than this emulator's 2018 WebView has: export an ordinary photo instead
        kind = "PHOTO"; print("NOTE: the RAW decoder does not run in this WebView, using an ordinary photo")
        p.send("""(function(){var c=document.createElement('canvas');c.width=1200;c.height=800;var x=c.getContext('2d'),g=x.createLinearGradient(0,0,1200,800);g.addColorStop(0,'#fc8');g.addColorStop(1,'#148');x.fillStyle=g;x.fillRect(0,0,1200,800);
          c.toBlob(function(b){DVLP_openFiles([new File([b],'photo.jpg',{type:'image/jpeg'})]);},'image/jpeg');})();0""")
        if not p.wait(ready, 90): sys.exit("the photo did not open")
    print(kind, "open:", p.send("__filmLab.S.img.w+'x'+__filmLab.S.img.h"))
    time.sleep(3); p.send("document.getElementById('saveBtn').click();0"); time.sleep(2)
    if not p.wait("!__filmLab.S.exporting", 300): sys.exit("the export never finished")
    print("\n".join(files()))
    print("share / open buttons:", p.send("JSON.stringify([!!(__filmLab.S.done&&__filmLab.S.done.canShare),!!(__filmLab.S.done&&__filmLab.S.done.canOpen)])"))
    assert len(files()) == had + 1, "the export left no picture"
    # share the print from the roll
    p.wait("__filmLab.ROLL.entries.length>0", 20)
    print("address kept:", p.send("JSON.stringify(__filmLab.ROLL.entries[0].uris)"), "| found by name:", p.send("DVLPNative.findSaved('',__filmLab.ROLL.entries[0].name)"), "| a deleted one:", repr(p.send("DVLPNative.findSaved('content://media/external/images/media/999999','')")))
    assert p.send("DVLPNative.findSaved('',__filmLab.ROLL.entries[0].name)").startswith("content://")
    assert p.send("DVLPNative.shareSaved(DVLPNative.findSaved(__filmLab.ROLL.entries[0].uris[0],''),'image/jpeg')") is True
    f = ""
    for _ in range(15):
        time.sleep(1); f = focus()
        if f and PKG not in f: break
    print("share ->", f); assert re.search("chooser|resolver|share", f, re.I), f
    print(kind, "EXPORT OK")


main()
