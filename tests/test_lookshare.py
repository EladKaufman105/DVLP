"""Look sharing: code format (v1 stays readable), tolerant parsing of pasted text, the share / import / rename sheets, the APK clipboard bridge (simulated)."""
import json

import pytest

from conftest import open_image

# a v1 code made by the encoder BEFORE the share rework: it must keep decoding to exactly this
V1_CODE = "AWUdUCM_KRQKAeJAKAoK7B4F-wwUHhbXlNec15XXpyDXqdecINeQ15zXoteTIA"
V1_LOOK = {"he": "הלוק של אלעד", "film": "kodak-ektar-100", "strength": 80, "grain": 35, "hal": 40, "leak": 20, "dust": 10,
           "seed": 123456, "frame": "polaroid", "date": True, "dfmt": "classic", "scan": "frontier", "push": 1,
           "lt": {"ev": 50, "ct": 10, "hi": -20, "sh": 30, "temp": 5, "tint": -5, "sat": 12}, "det": {"sharp": 20, "dn": 30}}

LOOK_JS = """(()=>{ const {FL,FILMS}=window.__filmLab; return {FL,slugs:FILMS.map(f=>f.slug)}; })()"""


def boot(pg, server):
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)


def grant(pg, server):
    pg.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=server.rstrip("/"))


def make_code(pg, name, **kw):
    look = dict(V1_LOOK, he=name, **kw)
    return pg.evaluate("L=>window.__filmLab.FL.look.encode(L)", look)


# ---------------------------------------------------------------- code format

def test_roundtrip_fields_and_all_films(page, server):
    boot(page, server)
    r = page.evaluate("""(L)=>{ const {FL,FILMS}=window.__filmLab, slugs=FILMS.map(f=>f.slug), bad=[];
      for(const s of slugs){ const d=FL.look.decode(FL.look.encode(Object.assign({},L,{film:s})),slugs); if(!d||d.film!==s) bad.push(s); }
      const d=FL.look.decode(FL.look.encode(L),slugs); return {bad,d,n:slugs.length}; }""", V1_LOOK)
    assert r["n"] >= 20 and r["bad"] == []
    for k, v in V1_LOOK.items():
        assert r["d"][k] == v, k


def test_name_hebrew_emoji_and_truncation(page, server):
    boot(page, server)
    r = page.evaluate("""()=>{ const {FL,FILMS}=window.__filmLab, slugs=FILMS.map(f=>f.slug);
      const t=n=>{ const d=FL.look.decode(FL.look.encode({he:n,film:slugs[0],strength:100,grain:10,seed:5}),slugs); return d&&d.he; };
      const lone=/[\\ud800-\\udbff](?![\\udc00-\\udfff])|(?<![\\ud800-\\udbff])[\\udc00-\\udfff]/;
      return {he:t('לוק קיץ חם'), long:t('א'.repeat(40)), emoji:t('🎞'.repeat(30)), mix:t('סרט 🎞️ קיץ'), blank:t('   '), bidi:t('\\u200fשלום\\u200e'), lone:lone.test(t('🎞'.repeat(30))||'')}; }""")
    assert r["he"] == "לוק קיץ חם"
    assert r["long"] == "א" * 24
    assert r["emoji"] == "🎞" * 12 and not r["lone"]          # 12 emoji = 48 bytes, the most the code keeps
    assert r["mix"] == "סרט 🎞️ קיץ"
    assert r["blank"] == "לוק משותף"
    assert r["bidi"] == "שלום"


def test_v1_code_still_decodes(page, server):
    boot(page, server)
    d = page.evaluate("c=>{ const {FL,FILMS}=window.__filmLab; return FL.look.decode(c,FILMS.map(f=>f.slug)); }", V1_CODE)
    assert d == V1_LOOK
    # and today's encoder still writes exactly that code
    assert page.evaluate("L=>window.__filmLab.FL.look.encode(L)", V1_LOOK) == V1_CODE


def test_decode_errors(page, server):
    boot(page, server)
    r = page.evaluate("""c=>{ const {FL,FILMS}=window.__filmLab, slugs=FILMS.map(f=>f.slug), F=FL.look;
      const u=F.unb64(c); const fut=u.slice(); fut[0]=2; fut[fut.length-1]=F.sum(fut,fut.length-1);
      const nf=u.slice(); nf[1]^=0x55; nf[nf.length-1]=F.sum(nf,nf.length-1);
      return {ver:F.parseEx('הנה '+F.b64(fut),slugs).err, film:F.parseEx(F.b64(nf),slugs).err, bad:F.parseEx('שלום עולם, זה לא קוד',slugs).err, bad2:F.parseEx('InternationalizationXYZ',slugs).err, empty:F.parseEx('',slugs).err}; }""", V1_CODE)
    assert r == {"ver": "ver", "film": "film", "bad": "bad", "bad2": "bad", "empty": "bad"}


# ---------------------------------------------------------------- parsing pasted text

def parse_all(pg, texts):
    return pg.evaluate("""ts=>{ const {FL,FILMS}=window.__filmLab, slugs=FILMS.map(f=>f.slug); return ts.map(t=>{ const r=FL.look.parseEx(t,slugs); return r.L?r.L.he:r.err; }); }""", texts)


def test_parse_robustness(page, server):
    boot(page, server)
    c = V1_CODE
    link = "https://eladkaufman105.github.io/DVLP/#look=" + c
    cut = [c[:20], c[20:40], c[40:]]
    texts = [
        c,
        "  " + c + "\n",
        link,
        link + "&utm_source=whatsapp",
        "https://example.com/?a=1&look=" + c + "&b=2",
        "look=" + c,
        "[12:03, 5.12.2026] אלעד: היי! הנה הלוק שדיברנו עליו 😍🎞️\n\nקוד:\n" + c + "\n\nאו קישור:\n" + link + "\nתנסו ותגידו מה דעתכם",
        "‏הלוק החדש שלי:‏ " + c + "‎ תודה!",                                  # RLM / LRM next to the code
        "‫קוד: ‬" + c + "‪.‬",
        c[:30] + "​" + c[30:],                                           # zero-width space inside
        c[:30] + "⁠﻿" + c[30:],
        "קוד " + c + " תודה",                                       # NBSP
        cut[0] + "\n" + cut[1] + "\n" + cut[2],                               # a code broken over lines
        "הקוד: " + cut[0] + " " + cut[1] + " " + cut[2] + " תודה",            # spaces put in by a chat app
        "look=" + cut[0] + "\n" + cut[1] + "\n" + cut[2] + "\nthanks a lot",
        "Here is my code thanks a lot " + c + " enjoy the film look",       # English words around it
    ]
    out = parse_all(page, texts)
    assert out == ["הלוק של אלעד"] * len(texts), [(i, o) for i, o in enumerate(out) if o != "הלוק של אלעד"]
    assert parse_all(page, ["", "   ", "שלום", "https://example.com/abc", "look=abc", c[:-3] + "AAA"]) == ["bad"] * 6


# ---------------------------------------------------------------- UI

def test_copy_then_import_flow(page, server, synth_png):
    grant(page, server)
    open_image(page, server, synth_png)
    page.evaluate("()=>{ const f=window.__filmLab; f.S.strength=61; }")
    page.evaluate("()=>window.__filmLab.openShare()")
    page.wait_for_selector("#shareOv.show")
    assert page.input_value("#shName") == "לוק משותף"
    page.fill("#shName", "הלוק של אלעד")
    code = page.inner_text("#shCode").strip()
    assert page.evaluate("c=>{const f=window.__filmLab; const d=f.FL.look.decode(c,f.FILMS.map(x=>x.slug)); return d&&d.he;}", code) == "הלוק של אלעד"
    page.click("#shCopyCode")
    page.wait_for_function("document.getElementById('shStat').textContent==='הקוד הועתק'")
    assert page.evaluate("navigator.clipboard.readText()") == code
    assert page.evaluate("getComputedStyle(document.getElementById('shCode')).userSelect") == "all"
    # the "received a code" side, pasted by hand
    page.click("#shTabI")
    page.fill("#shIn", "הנה הלוק:\n" + code + "\nבהצלחה")
    page.click("#shImport")
    page.wait_for_function("window.__filmLab.S.saved.length===1")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "הלוק של אלעד"
    assert page.evaluate("window.__filmLab.S.tab") == "looks"
    assert page.evaluate("window.__filmLab.S.look.id") == page.evaluate("window.__filmLab.S.saved[0].id")
    assert not page.evaluate("document.getElementById('shareOv').classList.contains('show')")
    assert page.errors == []


def test_menu_items_open_the_sheets(page, server, synth_png):
    open_image(page, server, synth_png)
    labels = page.evaluate("()=>[...document.querySelectorAll('.mact.m2 button')].map(b=>b.textContent)")
    assert labels == ["העתקת הגדרות לתמונה אחרת", "הדבקת הגדרות מתמונה אחרת", "שיתוף לוק (קוד)", "הדבקת קוד לוק"]
    page.evaluate("()=>document.getElementById('mImport').click()")
    page.wait_for_selector("#shareOv.show")
    assert page.is_visible("#shPaste") and not page.is_visible("#shPaneS")
    page.click("#shTabS")
    assert page.is_visible("#shCode")
    page.evaluate("()=>history.back()")
    page.wait_for_function("!document.getElementById('shareOv').classList.contains('show')")


def test_native_bridge(page, server, synth_png):
    page.add_init_script("window.DVLPNative={copyText:t=>{window.__c=t;return true},readClipboard:()=>window.__c||''}")
    open_image(page, server, synth_png)
    page.evaluate("()=>{ window.__filmLab.S.strength=47; window.__filmLab.openShare(); }")
    page.wait_for_selector("#shareOv.show")
    page.click("#shCopyCode")
    page.wait_for_function("document.getElementById('shStat').textContent==='הקוד הועתק'")
    code = page.inner_text("#shCode").strip()
    assert page.evaluate("window.__c") == code
    # a received message in the "native clipboard"
    other = make_code(page, "לוק מהחבר")
    page.evaluate("t=>{ window.__c=t; }", "הי, הנה הלוק 🎞️\n" + other + "\nנשמע טוב?")
    page.click("#shTabI")
    page.click("#shPaste")
    page.wait_for_function("window.__filmLab.S.saved.length===1")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "לוק מהחבר"
    # empty clipboard / not a code
    page.evaluate("()=>window.__filmLab.openShare({tab:'import'})")
    page.wait_for_selector("#shareOv.show")
    page.evaluate("()=>{ window.__c=''; }")
    page.click("#shPaste")
    assert "ריק" in page.inner_text("#shStat")
    page.evaluate("()=>{ window.__c='סתם טקסט'; }")
    page.click("#shPaste")
    assert page.inner_text("#shStat") == "זה לא קוד לוק של DVLP"


def test_clipboard_unavailable_falls_back_to_field(page, server, synth_png):
    open_image(page, server, synth_png)
    page.evaluate("()=>{ Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true}); window.__filmLab.openShare({tab:'import'}); }")
    page.wait_for_selector("#shareOv.show")
    page.click("#shPaste")
    assert "בשדה" in page.inner_text("#shStat")
    assert page.evaluate("document.activeElement.id") == "shIn"


def test_import_errors(page, server, synth_png):
    open_image(page, server, synth_png)
    page.evaluate("()=>window.__filmLab.openShare({tab:'import'})")
    page.wait_for_selector("#shareOv.show")
    fut = page.evaluate("""c=>{ const F=window.__filmLab.FL.look, u=F.unb64(c); u[0]=3; u[u.length-1]=F.sum(u,u.length-1); return F.b64(u); }""", V1_CODE)
    page.fill("#shIn", fut); page.click("#shImport")
    assert page.inner_text("#shStat") == "הקוד נוצר בגרסה חדשה יותר של DVLP"
    page.fill("#shIn", "hello"); page.click("#shImport")
    assert page.inner_text("#shStat") == "זה לא קוד לוק של DVLP"
    # list full
    page.evaluate("""()=>{ const f=window.__filmLab; for(let i=0;i<f.FL.LOOKS_MAX;i++) f.S.saved.push({id:'x'+i,he:'ל'+i,film:f.FILMS[0].slug,strength:50+i,grain:10,leak:0,dust:0,seed:3,frame:'none',date:false}); }""")
    page.fill("#shIn", V1_CODE); page.click("#shImport")
    assert "עד 20 לוקים" in page.inner_text("#shStat")
    assert page.evaluate("window.__filmLab.S.saved.length") == 20


def test_duplicate_import_applies_existing(page, server, synth_png):
    open_image(page, server, synth_png)
    page.evaluate("()=>{ const f=window.__filmLab; f.S.strength=33; f.S.fx.leak=17; f.saveLook('הראשון'); }")
    page.wait_for_function("window.__filmLab.S.saved.length===1")
    code = page.evaluate("()=>window.__filmLab.lookCodeNow()")
    first = page.evaluate("window.__filmLab.S.saved[0].id")
    page.evaluate("()=>{ const f=window.__filmLab; f.S.strength=90; f.S.look=null; }")
    page.evaluate("()=>window.__filmLab.openShare({tab:'import'})")
    page.wait_for_selector("#shareOv.show")
    page.fill("#shIn", code); page.click("#shImport")
    page.wait_for_function("!document.getElementById('shareOv').classList.contains('show')")
    assert page.evaluate("window.__filmLab.S.saved.length") == 1
    assert page.evaluate("window.__filmLab.S.look.id") == first
    assert page.evaluate("window.__filmLab.S.strength") == 33
    assert "כבר שמור" in page.inner_text("#toastTxt")


def test_rename_persists_and_code_follows(page, server, synth_png):
    open_image(page, server, synth_png)
    page.evaluate("()=>{ window.__filmLab.S.strength=44; window.__filmLab.saveLook('שם ישן'); }")
    lid = page.evaluate("window.__filmLab.S.saved[0].id")
    page.click("#tabL")
    page.wait_for_selector(".frame[data-id='%s'] #lkMore" % lid)      # the one more-mark sits on the selected look
    page.click("#lkMore")
    page.wait_for_selector("#lkOv.show")
    assert page.input_value("#lkIn") == "שם ישן"
    assert page.is_visible("#lkShare") and page.is_visible("#lkDel")
    page.fill("#lkIn", "  שם חדש 🎞️  ")
    page.click("#lkSave")
    page.wait_for_function("!document.getElementById('lkOv').classList.contains('show')")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "שם חדש 🎞️"
    assert page.inner_text(".frame[data-id='%s'] .ep.he" % lid) == "שם חדש 🎞️"
    # survives a reload
    page.reload(wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "שם חדש 🎞️"
    # share it (from home, no photo): the code carries the new name
    page.evaluate("()=>window.__filmLab.openShare({look:window.__filmLab.S.saved[0]})")
    page.wait_for_selector("#shareOv.show")
    code = page.inner_text("#shCode").strip()
    assert page.evaluate("c=>{const f=window.__filmLab; return f.FL.look.decode(c,f.FILMS.map(x=>x.slug)).he;}", code) == "שם חדש 🎞️"
    # sharing does not rename; editing the name field only changes the code
    page.fill("#shName", "אחר")
    assert page.inner_text("#shCode").strip() != code
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "שם חדש 🎞️"


def test_builtin_look_sheet_is_share_only(page, server, synth_png):
    open_image(page, server, synth_png)
    bid = page.evaluate("window.__filmLab.FL.LOOKS[0].id")
    page.evaluate("id=>window.__filmLab.openLookSheet(id)", bid)
    page.wait_for_selector("#lkOv.show")
    assert page.is_visible("#lkShare")
    assert not page.is_visible("#lkIn") and not page.is_visible("#lkDel") and not page.is_visible("#lkSave")


def test_delete_from_sheet_has_undo(page, server, synth_png):
    open_image(page, server, synth_png)
    page.evaluate("()=>window.__filmLab.saveLook('למחיקה')")
    lid = page.evaluate("window.__filmLab.S.saved[0].id")
    page.evaluate("id=>window.__filmLab.openLookSheet(id)", lid)
    page.wait_for_selector("#lkOv.show")
    page.click("#lkDel")
    page.wait_for_function("window.__filmLab.S.saved.length===0")
    assert page.is_visible("#toastBtn") and page.inner_text("#toastBtn") == "ביטול"


def test_save_current_from_looks_tab(page, server, synth_png):
    open_image(page, server, synth_png)
    page.click("#tabL")
    page.wait_for_timeout(500)
    assert page.is_visible("#lkNew")                          # the "+" card, first in the looks reel
    page.click("#lkNew")
    page.wait_for_selector("#addOv.show")
    page.click("#addSave")
    page.wait_for_selector("#lkOv.show")
    page.click("#lkSave")                                   # no name yet
    assert "שם" in page.inner_text("#lkStat")
    page.fill("#lkIn", "הלוק שלי")
    page.click("#lkSave")
    page.wait_for_function("window.__filmLab.S.saved.length===1")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "הלוק שלי"
    page.click("#tabF")
    assert not page.is_visible("#lkNew")


def test_import_without_open_photo(page, server):
    boot(page, server)
    other = make_code(page, "בלי תמונה")
    page.click("#rollSetBtn"); page.click("#hImport")
    page.wait_for_selector("#shareOv.show")
    assert not page.is_visible("#shTabs")                   # nothing to share yet: only the import side
    page.fill("#shIn", "קיבלתי: " + other)
    page.click("#shImport")
    page.wait_for_function("window.__filmLab.S.saved.length===1")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "בלי תמונה"
    assert page.evaluate("window.__filmLab.S.mode") == "home"
    assert page.evaluate("window.__filmLab.S.tab") == "looks"
    assert page.errors == []


def test_hash_link_import(page, server):
    code = None
    boot(page, server)
    code = make_code(page, "מקישור")
    page.goto("about:blank")
    page.goto(server + "#look=" + code, wait_until="load")
    page.wait_for_function("window.DVLP_ready===true && window.__filmLab")
    page.wait_for_function("window.__filmLab.S.saved.length===1")
    assert page.evaluate("window.__filmLab.S.saved[0].he") == "מקישור"


@pytest.mark.parametrize("size", [(360, 780), (412, 915)])
def test_no_overflow(page, server, synth_png, size):
    page.set_viewport_size({"width": size[0], "height": size[1]})
    open_image(page, server, synth_png)
    page.evaluate("()=>window.__filmLab.saveLook('לוק עם שם ארוך מאוד של עשרים')")
    lid = page.evaluate("window.__filmLab.S.saved[0].id")

    def check(sel):
        r = page.evaluate("""s=>{ const ov=document.querySelector(s), W=innerWidth, bad=[];
          for(const e of ov.querySelectorAll('*')){ const b=e.getBoundingClientRect(); if(b.width&&e.offsetParent!==null&&(b.left<-0.5||b.right>W+0.5)) bad.push(e.id||e.className||e.tagName); }
          return {sw:document.documentElement.scrollWidth,W,bad,ox:ov.scrollWidth-ov.clientWidth}; }""", sel)
        assert r["sw"] <= r["W"] and r["bad"] == [] and r["ox"] <= 3, (sel, r)   # every overlay in the app measures 2px here (padding rounding), also the old ones

    page.evaluate("()=>window.__filmLab.openShare()")
    page.wait_for_selector("#shareOv.show")
    check("#shareOv")
    page.click("#shTabI")
    check("#shareOv")
    page.evaluate("()=>history.back()")
    page.wait_for_function("!document.getElementById('shareOv').classList.contains('show')")
    page.evaluate("id=>window.__filmLab.openLookSheet(id)", lid)
    page.wait_for_selector("#lkOv.show")
    check("#lkOv")


def test_share_is_plain_text_code_without_link(page, server, synth_png):
    """0.1.0: copy, send and the QR all carry the bare text code; the app never makes a website link."""
    page.add_init_script("window.DVLPNative={copyText:t=>{window.__c=t;return true},readClipboard:()=>window.__c||'',shareText:t=>{window.__s=t;return true}}")
    open_image(page, server, synth_png)
    page.evaluate("()=>window.__filmLab.openShare()")
    page.wait_for_selector("#shareOv.show")
    code = page.inner_text("#shCode").strip()
    page.click("#shCopyCode")
    page.wait_for_function("window.__c!=null")
    assert page.evaluate("window.__c") == code
    page.click("#shSend")
    sent = page.evaluate("window.__s")
    assert code in sent and "http" not in sent and "#look=" not in sent
    # the text the share sheet copies/sends imports back
    page.evaluate("()=>window.__filmLab.openShare({tab:'import'})")
    page.wait_for_selector("#shareOv.show")
    page.evaluate("t=>{ window.__c=t; }", sent)
    page.click("#shPaste")
    page.wait_for_function("window.__filmLab.S.saved.length>=1 || /כבר|שמור/.test(document.getElementById('shStat').textContent)")
    src = open(__file__.replace("tests/test_lookshare.py", "web/index.html"), encoding="utf8").read()
    assert "FL.look.link(" not in src
