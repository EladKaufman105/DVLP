"""0.1.13: the date stamp is the photo's real capture time and cannot be edited; film strength starts at 85 (regular photo) / 100 (RAW).
Test images are generated here (PIL; the RAW is tests/data/synthetic_chart.dng, a synthetic chart from the MIT-licensed RAWmakase corpus, with a DateTimeOriginal added in the test)."""
import base64
import io
import os
import struct

import pytest
from PIL import Image

from conftest import synthetic_image
from test_v012 import SAVE_HOOK

L = "window.__filmLab"
HERE = os.path.dirname(os.path.abspath(__file__))
DNG_BASE = os.path.join(HERE, "data", "synthetic_chart.dng")
ORIGINAL = "2019:07:14 18:42:09"


# ---------------------------------------------------------------- generated inputs
def jpeg(orig=None, digitized=None, modify=None, size=(192, 128)):
    img = synthetic_image(*size)
    ex = Image.Exif()
    sub = ex.get_ifd(0x8769)
    if orig:
        sub[36867] = orig
    if digitized:
        sub[36868] = digitized
    if modify:
        ex[306] = modify
    buf = io.BytesIO()
    if orig or digitized or modify:
        img.save(buf, "JPEG", quality=90, exif=ex)
    else:
        img.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def dng(stamp=None, ifd0_datetime=None):
    """the synthetic DNG with an Exif IFD (DateTimeOriginal = stamp) and / or an IFD0 DateTime tag (the 'modified' one) added.
    IFD0 is re-written at the end of the file with the extra entries; the offsets of the old values stay valid."""
    base = open(DNG_BASE, "rb").read()
    e = "<" if base[:2] == b"II" else ">"
    ifd0 = struct.unpack(e + "I", base[4:8])[0]
    n = struct.unpack(e + "H", base[ifd0:ifd0 + 2])[0]
    ents = [base[ifd0 + 2 + i * 12: ifd0 + 14 + i * 12] for i in range(n)]
    nxt = base[ifd0 + 2 + n * 12: ifd0 + 6 + n * 12]
    drop = {0x8769, 0x0132}
    ents = [x for x in ents if struct.unpack(e + "H", x[:2])[0] not in drop]
    out = bytearray(base)

    def put(data):
        if len(out) % 2:
            out.append(0)
        off = len(out)
        out.extend(data)
        return off

    if stamp:
        t = stamp.encode() + b"\0"
        to = put(t)
        eo = put(struct.pack(e + "H", 1) + struct.pack(e + "HHII", 0x9003, 2, len(t), to) + struct.pack(e + "I", 0))
        ents.append(struct.pack(e + "HHII", 0x8769, 4, 1, eo))
    if ifd0_datetime:
        t = ifd0_datetime.encode() + b"\0"
        ents.append(struct.pack(e + "HHII", 0x0132, 2, len(t), put(t)))
    ents.sort(key=lambda x: struct.unpack(e + "H", x[:2])[0])
    new = put(struct.pack(e + "H", len(ents)) + b"".join(ents) + nxt)
    out[4:8] = struct.pack(e + "I", new)
    return bytes(out)


def heic_like(orig):
    """not a decodable picture: just the ISO-BMFF boxes a HEIC has around its Exif item (ftyp, meta > iinf + iloc, mdat), enough for the date reader"""
    ex = Image.Exif()
    ex.get_ifd(0x8769)[36867] = orig
    tiff = ex.tobytes()                               # b'Exif\0\0' + TIFF
    payload = struct.pack(">I", 6) + tiff             # exif_tiff_header_offset = 6 (skips 'Exif\0\0')

    def box(t, body):
        return struct.pack(">I", 8 + len(body)) + t + body

    def infe(i, tp):
        return box(b"infe", bytes([2, 0, 0, 0]) + struct.pack(">HH", i, 0) + tp + b"\0")

    iinf = box(b"iinf", bytes([0, 0, 0, 0]) + struct.pack(">H", 2) + infe(1, b"hvc1") + infe(2, b"Exif"))
    ftyp = box(b"ftyp", b"heic" + struct.pack(">I", 0) + b"mif1heic")
    fake = b"\x00" * 64

    def build(img_off, ex_off):
        iloc = box(b"iloc", bytes([0, 0, 0, 0, 0x44, 0x00]) + struct.pack(">H", 2)
                   + struct.pack(">HHHII", 1, 0, 1, img_off, len(fake)) + struct.pack(">HHHII", 2, 0, 1, ex_off, len(payload)))
        return box(b"meta", bytes([0, 0, 0, 0]) + iinf + iloc)

    meta_len = len(build(0, 0))
    mdat_start = len(ftyp) + meta_len + 8
    return ftyp + build(mdat_start, mdat_start + len(fake)) + box(b"mdat", fake + payload), mdat_start + len(fake)


# ---------------------------------------------------------------- page helpers
def boot(pg, server):
    pg.goto(server, wait_until="load")
    pg.wait_for_function("window.DVLP_ready===true && window.__filmLab", timeout=30000)


def open_bytes(pg, server, data, name="p.jpg", mime="image/jpeg", fresh=True, modified=None, timeout=60000):
    if fresh:
        boot(pg, server)
    pg.evaluate("""([b64,name,mime,lm])=>{ const bin=atob(b64), u=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
        window.DVLP_openFiles([new File([u],name,{type:mime,lastModified:lm||Date.now()})]); }""", [base64.b64encode(data).decode(), name, mime, modified])
    pg.wait_for_function("window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading && window.__filmLab.S.src && window.__filmLab.S.src.file.name===%r" % name, timeout=timeout)
    pg.wait_for_function("!window.__filmLab.DEV.on", timeout=30000)
    pg.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)


def group(pg, g):
    pg.evaluate("%s.openDock()" % L)
    pg.evaluate("g=>%s.dockSel(g)" % L, g)
    pg.wait_for_function("document.querySelector('.dgrp[data-g=%s]').classList.contains('act')" % g)


RECORD = """()=>{ window.__stamps=[]; window.__composed=[];
  const dd=FL.drawDate; FL.drawDate=function(c,r,iso,fmt){ window.__stamps.push(FL.dateText(iso,fmt)); return dd.apply(this,arguments); };
  for(const k of ['compose','composeOnto']){ const f=FL[k]; FL[k]=function(){ const o=arguments[k==='compose'?2:4]; window.__composed.push(k+':'+(o&&o.date||'')); return f.apply(this,arguments); }; } }"""


def export_stamps(pg):
    """what an export stamps: the texts drawn while renderFull runs (the live preview draws the same stamp, so duplicates are collapsed) and the date the renderer used"""
    pg.evaluate(RECORD)
    pg.evaluate("async()=>{ window.__stamps=[]; await %s.renderFull('image/jpeg',.9); }" % L)
    used = pg.evaluate("%s.renderFull.last.date" % L)
    texts = sorted(set(pg.evaluate("window.__stamps")))
    if used is None:
        assert texts == [] , texts
    return texts


def stamp_on(pg, fmt=None):
    group(pg, "print")
    if pg.evaluate("document.getElementById('dateSw').getAttribute('aria-checked')") != "true":
        pg.click("#dateSw")
    if fmt:
        pg.click("#dFmtRow button[data-d=%s]" % fmt)


def frame_tiles(pg, fr="polaroid"):
    pg.evaluate("f=>{ const L=window.__filmLab; L.S.fx.frame=f; L.S.fx.autoFrame=null; L.syncDock(); }", fr)


def mk_ctx(browser, **k):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, has_touch=True, is_mobile=True, **k)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append("pageerror: %s" % e))
    return ctx, pg


# ================================================================ 1. the stamp shows the capture time
def test_jpeg_stamp_is_the_exif_capture_date(page, server):
    # file modified time = today on purpose: it must not matter
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    assert page.evaluate("%s.S.fx.dateStr" % L) == "2019-07-14"
    assert page.evaluate("%s.S.img.dt" % L) == ORIGINAL                       # the camera's local time as written, no shifting
    stamp_on(page, "il")
    assert page.is_enabled("#dateSw")
    assert export_stamps(page) == ["14.07.19"] and page.evaluate("%s.renderFull.last.date" % L) == "2019-07-14"
    for fmt, text in (("classic", "'19 07 14"), ("us", "07 14 '19")):         # formats still choose the look
        page.click("#dFmtRow button[data-d=%s]" % fmt)
        assert export_stamps(page) == [text]
    assert not page.errors, page.errors


def test_preview_tiles_and_export_use_the_same_date(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    stamp_on(page)
    page.evaluate(RECORD)
    group(page, "print")
    page.evaluate("()=>{ const L=window.__filmLab; L.S.fx.frame='none'; L.syncDock(); }")
    page.wait_for_function("window.__composed.some(x=>x.startsWith('composeOnto:'))", timeout=20000)   # the frame preview tiles
    tiles = page.evaluate("window.__composed.filter(x=>x.startsWith('composeOnto:'))")
    assert tiles and set(tiles) == {"composeOnto:2019-07-14"}
    page.evaluate("async()=>{ window.__composed=[]; await %s.renderFull('image/jpeg',.9); }" % L)
    assert page.evaluate("window.__composed.filter(x=>x.startsWith('compose:'))") == ["compose:2019-07-14"]
    assert page.evaluate("%s.frameOpts().date" % L) == "2019-07-14"
    assert not page.errors, page.errors


def test_fallback_to_datetimedigitized_but_never_the_modify_date(page, server):
    open_bytes(page, server, jpeg(digitized="2018:03:02 09:08:07", modify="2025:01:01 00:00:00"))
    assert page.evaluate("%s.S.fx.dateStr" % L) == "2018-03-02"
    assert page.evaluate("%s.S.img.dt" % L) == "2018:03:02 09:08:07"
    open_bytes(page, server, jpeg(orig="2017:05:06 01:02:03", digitized="2018:03:02 09:08:07"), name="q.jpg", fresh=False)
    assert page.evaluate("%s.S.fx.dateStr" % L) == "2017-05-06"                # DateTimeOriginal wins
    open_bytes(page, server, jpeg(modify="2025:01:01 00:00:00"), name="r.jpg", fresh=False)
    assert page.evaluate("%s.S.fx.dateStr" % L) is None                         # IFD0 DateTime is when it was edited, not taken
    open_bytes(page, server, jpeg(orig="0000:00:00 00:00:00"), name="s.jpg", fresh=False)
    assert page.evaluate("%s.S.fx.dateStr" % L) is None
    assert not page.errors, page.errors


def test_heic_exif_item_is_read(page, server):
    data, ex_off = heic_like("2020:12:31 23:59:58")
    boot(page, server)
    r = page.evaluate("""async b64=>{ const bin=atob(b64),u=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
        const f=new File([u],'x.heic',{type:'image/heic',lastModified:Date.now()}), m=await window.__filmLab.metaOf(f), loc=FL.heicExifLoc(u.buffer); return {m:{d:m.date,dt:m.dt},loc}; }""", base64.b64encode(data).decode())
    assert r["loc"]["off"] == ex_off
    assert r["m"] == {"d": "2020-12-31", "dt": "2020:12:31 23:59:58"}
    # a HEIC without the item, and a plain file: no date, whatever the file's modified time says
    r = page.evaluate("""async()=>{ const f=new File([new Uint8Array(5000)],'y.heic',{type:'image/heic',lastModified:Date.now()}); const m=await window.__filmLab.metaOf(f); return m.date; }""")
    assert r is None


# ================================================================ 2. no capture date = no stamp
def test_no_exif_date_disables_the_switch_and_exports_no_stamp(page, server):
    open_bytes(page, server, jpeg())                      # no EXIF; the File's lastModified is "now"
    assert page.evaluate("%s.S.fx.dateStr" % L) is None
    assert page.evaluate("%s.S.img.dt" % L) is None
    page.evaluate("()=>{ window.__filmLab.S.fx.date=true; }")   # even with the stamp switched on in the saved settings ...
    group(page, "print")
    assert page.is_disabled("#dateSw")
    assert page.get_attribute("#dateSw", "aria-checked") == "false"
    assert page.is_visible("#dateNote") and page.inner_text("#dateNote") == "לא נמצא תאריך צילום בתמונה"
    assert page.evaluate("%s.dateEff()" % L) is False
    assert export_stamps(page) == []                      # ... an export never prints a date
    assert not [x for x in page.evaluate("window.__composed") if x.split(":", 1)[1]]
    page.evaluate("()=>{ const L=window.__filmLab; L.S.fx.frame='polaroid'; }")
    assert export_stamps(page) == []
    # an attempted click changes nothing
    page.evaluate("document.getElementById('dateSw').click()")
    assert page.evaluate("%s.S.fx.date" % L) is True and export_stamps(page) == []
    assert not page.errors, page.errors


def test_no_date_note_in_english_and_demo_photo(browser, server):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, has_touch=True, is_mobile=True, lang="en")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append("pageerror: %s" % e))
    open_bytes(pg, server, jpeg())
    group(pg, "print")
    assert pg.is_disabled("#dateSw") and pg.inner_text("#dateNote") == "No capture date in this photo"
    open_bytes(pg, server, jpeg(orig=ORIGINAL), name="d.jpg", fresh=False)       # the next photo has one: the switch comes back
    group(pg, "print")
    assert pg.is_enabled("#dateSw") and not pg.is_visible("#dateNote")
    assert not pg.errors, pg.errors
    ctx.close()


def test_a_dated_photo_after_an_undated_one_does_not_inherit_the_date(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    open_bytes(page, server, jpeg(), name="n.jpg", fresh=False)
    assert page.evaluate("%s.S.fx.dateStr" % L) is None
    page.evaluate("()=>{ window.__filmLab.S.fx.date=true; }")
    assert export_stamps(page) == []


# ================================================================ 3. nothing to edit
def test_there_are_no_editable_date_controls(page, server):
    for name, data in (("with.jpg", jpeg(orig=ORIGINAL)), ("without.jpg", jpeg())):
        open_bytes(page, server, data, name=name, fresh=name == "with.jpg")
        page.evaluate("()=>{ const L=window.__filmLab; if(L.dateEff()===false&&L.S.fx.dateStr) L.S.fx.date=true; }")
        group(page, "print")
        assert page.query_selector_all("input[type=date], input[type=datetime-local], input[type=time]") == []
        assert page.query_selector("#dateIn") is None and page.query_selector("#dField") is None and page.query_selector("#dTxt") is None
        assert page.query_selector("#dateSw") is not None                                       # the on/off switch stays
        assert len(page.query_selector_all("#dFmtRow button")) == 3                              # and so do the three formats
    html = open(os.path.join(HERE, "..", "web", "index.html"), encoding="utf-8").read()
    assert 'type="date"' not in html and "dateIn" not in html


def test_looks_recipes_and_codes_do_not_set_the_date(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    r = page.evaluate("""()=>{ const L=window.__filmLab,{FL,FILMS,S}=L;
        const look={he:'x',film:FILMS[3].slug,strength:70,grain:20,leak:0,dust:0,seed:4,frame:'none',date:true,dfmt:'us',dateStr:'1999-01-01',dstr:'1999-01-01'};
        const code=FL.look.encode(look), back=FL.look.decode(code,FILMS.map(f=>f.slug));
        const rec=L.recipeNow(); rec.dateStr='1999-01-01'; rec.date=true; L.applyRecipe(rec,L.CATS_ALL);
        L.applyLook(Object.assign({},back,{dateStr:'1999-01-01'}),false,null,true);
        const R=L.recipeNow();
        return {keys:Object.keys(back).filter(k=>/date/i.test(k)),recKeys:Object.keys(R).filter(k=>/datestr|dstr/i.test(k)),back:{date:back.date,dfmt:back.dfmt},stored:S.fx.dateStr}; }""")
    assert r["keys"] == ["date"] and r["recKeys"] == []                    # on/off + format only
    assert r["back"] == {"date": True, "dfmt": "us"}
    assert r["stored"] == "2019-07-14"                                     # still the photo's own date
    assert export_stamps(page) == ["07 14 '19"]
    # old codes (made before 0.1.13) still decode
    old = page.evaluate("""()=>{ const {FL,FILMS}=window.__filmLab; const c=FL.look.encode({he:'old',film:FILMS[1].slug,strength:100,grain:25,leak:0,dust:0,seed:1,frame:'none',date:true,dfmt:'classic'}); const d=FL.look.decode(c,FILMS.map(f=>f.slug)); return [d.date,d.dfmt,d.strength]; }""")
    assert old == [True, "classic", 100]


# ================================================================ 4. RAW
@pytest.mark.parametrize("tz", ["Asia/Jerusalem", "America/New_York"])
def test_raw_dng_stamp_is_the_camera_clock_whatever_the_timezone(browser, server, tz):
    ctx, pg = mk_ctx(browser, timezone_id=tz, lang="he")
    try:
        # DateTimeOriginal in the Exif IFD
        open_bytes(pg, server, dng("2021:03:09 23:41:07"), name="a.dng", mime="image/x-adobe-dng", timeout=120000)
        assert pg.evaluate("%s.S.raw!==null" % L)
        assert pg.evaluate("%s.S.fx.dateStr" % L) == "2021-03-09" and pg.evaluate("%s.S.img.dt" % L) == "2021:03:09 23:41:07"
        # only an IFD0 DateTime (no EXIF capture tag): the TIFF reader has nothing, LibRaw's timestamp supplies the date
        open_bytes(pg, server, dng(ifd0_datetime="2022:11:05 00:30:15"), name="b.dng", mime="image/x-adobe-dng", fresh=False, timeout=120000)
        assert pg.evaluate("%s.S.fx.dateStr" % L) == "2022-11-05" and pg.evaluate("%s.S.img.dt" % L) == "2022:11:05 00:30:15"
        stamp_on(pg, "il")
        assert export_stamps(pg) == ["05.11.22"]
        # nothing at all: no date, no stamp
        open_bytes(pg, server, dng(), name="c.dng", mime="image/x-adobe-dng", fresh=False, timeout=120000)
        assert pg.evaluate("%s.S.fx.dateStr" % L) is None
        pg.evaluate("()=>{ window.__filmLab.S.fx.date=true; }")
        assert export_stamps(pg) == []
        assert not pg.errors, pg.errors
    finally:
        ctx.close()


@pytest.mark.parametrize("tz", ["Asia/Jerusalem", "America/New_York", "Pacific/Auckland"])
def test_rawstamp_reads_libraw_timestamp_without_shifting(browser, server, tz):
    """LibRaw hands over a time_t made with the machine's mktime (local); FL.rawStamp reads it back with local getters."""
    ctx, pg = mk_ctx(browser, timezone_id=tz)
    try:
        boot(pg, server)
        r = pg.evaluate("""()=>{ const out=[]; for(const [y,mo,d,h,mi,s] of [[2021,3,9,23,41,7],[2024,12,31,23,59,59],[2019,7,14,0,0,1],[2023,10,29,12,0,0]]){
                const ts=Math.floor(new Date(y,mo-1,d,h,mi,s).getTime()/1000), r=FL.rawStamp(ts); out.push([r&&r.d,r&&r.t]); }
            return {out,zero:FL.rawStamp(0),neg:FL.rawStamp(-5),nan:FL.rawStamp(undefined),old:FL.rawStamp(86400*365)}; }""")
        assert r["out"] == [["2021-03-09", "23:41:07"], ["2024-12-31", "23:59:59"], ["2019-07-14", "00:00:01"], ["2023-10-29", "12:00:00"]]
        assert r["zero"] is None and r["neg"] is None and r["nan"] is None and r["old"] is None
    finally:
        ctx.close()


# ================================================================ 5. batch: every photo its own date
def test_batch_each_photo_stamps_its_own_date(page, server):
    boot(page, server)
    page.evaluate(SAVE_HOOK)
    files = [("a.jpg", jpeg(orig="2015:01:02 03:04:05")), ("b.jpg", jpeg(orig="2016:11:12 13:14:15")), ("c.jpg", jpeg())]
    page.evaluate("""fs=>{ window.__filmLab.beginBatch(fs.map(([n,b64])=>{ const bin=atob(b64),u=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i); return new File([u],n,{type:'image/jpeg',lastModified:Date.now()}); })); }""",
                  [[n, base64.b64encode(b).decode()] for n, b in files])
    page.wait_for_function("window.__filmLab.S.batch && window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=40000)
    page.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)
    page.wait_for_function("!window.__filmLab.DEV.on", timeout=30000)
    page.evaluate("()=>{ window.__filmLab.S.fx.date=true; window.__filmLab.S.fx.dfmt='il'; }")
    page.evaluate("""()=>{ window.__used=[]; const rf=window.__filmLab.renderFull; setInterval(()=>{ const l=rf.last; if(l&&window.__used[window.__used.length-1]!==l) window.__used.push(l); },1); }""")
    page.evaluate("()=>window.__filmLab.batchRun()")
    page.wait_for_function("window.__saved.length===3", timeout=90000)
    assert page.evaluate("window.__used.map(u=>u.date)") == ["2015-01-02", "2016-11-12", None]     # the third photo has no capture date: no stamp (and not the first photo's)
    assert not page.errors, page.errors


# ================================================================ 6. film strength defaults
def strength(pg):
    return pg.evaluate("%s.S.strength" % L)


def slide(pg, v):
    group(pg, "film")
    pg.evaluate("""v=>{ const r=document.getElementById('r-strength'); r.value=v; r.dispatchEvent(new Event('input',{bubbles:true})); }""", v)


def group_reset(pg, g):
    pg.evaluate("g=>document.querySelector('.dgrp[data-g='+g+'] .grst').click()", g)


def test_strength_default_85_for_a_regular_photo_and_100_for_raw(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    assert strength(page) == 85 and page.evaluate("%s.defStrength()" % L) == 85
    group(page, "film")
    assert page.input_value("#r-strength") == "85"
    # PNG too
    buf = io.BytesIO(); synthetic_image(96, 64).save(buf, "PNG")
    open_bytes(page, server, buf.getvalue(), name="p.png", mime="image/png", fresh=False)
    assert strength(page) == 85
    open_bytes(page, server, dng("2021:03:09 23:41:07"), name="r.dng", mime="image/x-adobe-dng", fresh=False, timeout=120000)
    assert strength(page) == 100 and page.evaluate("%s.defStrength()" % L) == 100
    assert page.input_value("#r-strength") == "100"
    open_bytes(page, server, jpeg(), name="again.jpg", fresh=False)           # a regular photo after a RAW starts at 85 again
    assert strength(page) == 85
    assert not page.errors, page.errors


def test_user_strength_persists_and_reset_returns_to_the_source_default(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    slide(page, 40)
    assert strength(page) == 40
    page.evaluate("()=>{ const L=window.__filmLab; L.selectFilm((L.S.film+1)%L.FILMS.length); L.syncDock(); }")   # other edits do not touch it
    stamp_on(page)
    assert strength(page) == 40
    group_reset(page, "film")                                                  # Reset in the Film group -> 85
    assert strength(page) == 85 and page.input_value("#r-strength") == "85"
    slide(page, 100)                                                            # 100 on a JPEG is an explicit choice and stays
    assert strength(page) == 100
    open_bytes(page, server, dng("2021:03:09 23:41:07"), name="r.dng", mime="image/x-adobe-dng", fresh=False, timeout=120000)
    slide(page, 70)
    assert strength(page) == 70
    group_reset(page, "film")                                                  # ... and for a RAW -> 100
    assert strength(page) == 100
    slide(page, 30)
    page.evaluate("()=>window.__filmLab.resetAll()")                           # "reset all" too
    assert strength(page) == 100
    assert not page.errors, page.errors


def test_looks_codes_and_recipes_with_a_strength_keep_it(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    slug = page.evaluate("%s.FILMS[2].slug" % L)
    # a look that stores a strength applies it, on a JPEG and on a RAW
    page.evaluate("s=>window.__filmLab.applyLook({id:'t1',he:'x',film:s,strength:60,grain:20},false,null,true)", slug)
    assert strength(page) == 60
    # a look without one (a built-in look) gives the photo's own default
    page.evaluate("s=>window.__filmLab.applyLook({id:'t2',he:'x',film:s,grain:20},false,null,true)", slug)
    assert strength(page) == 85
    # share codes always carry a strength byte: what the code says is what you get (even 100 on a JPEG)
    code = page.evaluate("s=>window.__filmLab.FL.look.encode({he:'c',film:s,strength:100,grain:20,leak:0,dust:0,seed:3,frame:'none',date:false})", slug)
    L_ = page.evaluate("([c,s])=>window.__filmLab.FL.look.decode(c,window.__filmLab.FILMS.map(f=>f.slug))", [code, slug])
    assert L_["strength"] == 100
    page.evaluate("l=>window.__filmLab.applyLook(Object.assign({id:'t3'},l),false,null,true)", L_)
    assert strength(page) == 100
    # a recipe (copy / paste, roll) keeps its strength; touching nothing afterwards keeps it too
    page.evaluate("s=>{ const L=window.__filmLab; const r=L.recipeNow(); r.strength=55; L.applyRecipe(r,L.CATS_ALL); }", slug)
    assert strength(page) == 55
    open_bytes(page, server, dng("2021:03:09 23:41:07"), name="r.dng", mime="image/x-adobe-dng", fresh=False, timeout=120000)
    assert strength(page) == 100                                                # a new photo is a fresh start
    page.evaluate("s=>window.__filmLab.applyLook({id:'t4',he:'x',film:s,strength:60,grain:20},false,null,true)", slug)
    assert strength(page) == 60
    assert not page.errors, page.errors


def test_batch_uses_each_files_default_unless_strength_was_set(page, server):
    boot(page, server)
    page.evaluate(SAVE_HOOK)
    page.evaluate("""fs=>{ window.__filmLab.beginBatch(fs.map(([n,b64,m])=>{ const bin=atob(b64),u=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i); return new File([u],n,{type:m,lastModified:Date.now()}); })); }""",
                  [["a.jpg", base64.b64encode(jpeg(orig=ORIGINAL)).decode(), "image/jpeg"], ["b.dng", base64.b64encode(dng("2021:03:09 23:41:07")).decode(), "image/x-adobe-dng"]])
    page.wait_for_function("window.__filmLab.S.batch && window.__filmLab.S.mode==='edit' && window.__filmLab.S.img && !window.__filmLab.S.loading", timeout=60000)
    page.wait_for_function("window.__filmLab.hasLut(window.__filmLab.S.film)", timeout=30000)
    # batchOne calls the real renderFull, which leaves what it used in renderFull.last: collect each new value
    page.evaluate("""()=>{ window.__used=[]; const rf=window.__filmLab.renderFull; setInterval(()=>{ const l=rf.last; if(l&&window.__used[window.__used.length-1]!==l) window.__used.push(l); },1); }""")
    page.evaluate("()=>window.__filmLab.batchRun()")
    page.wait_for_function("window.__saved.length===2", timeout=120000)
    used = page.evaluate("window.__used.map(u=>u.strength)")
    assert used == [85, 100], used                                             # the JPEG at 85, the RAW at 100: no strength was set
    # now the user sets one: every file gets it
    page.evaluate("()=>{ window.__saved=[]; const L=window.__filmLab; window.__used=[L.renderFull.last]; L.S.strength=45; L.S.strengthT=true; }")
    page.wait_for_function("!window.__filmLab.S.exporting", timeout=30000)
    page.evaluate("()=>window.__filmLab.batchRun()")
    page.wait_for_function("window.__saved.length===2", timeout=120000)
    assert page.evaluate("window.__used.slice(1).map(u=>u.strength)") == [45, 45]
    assert not page.errors, page.errors


# ================================================================ 7. follow-ups: B&W default 100, format row in view
def test_bw_film_defaults_to_100_and_follows_film_changes_until_touched(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    sel = "s=>{ const L=window.__filmLab; L.selectFilm(L.FILMS.findIndex(f=>f.slug===s)); }"
    page.evaluate(sel, "kodak-portra-400")
    assert strength(page) == 85
    page.evaluate(sel, "ilford-hp5-plus-400")                       # untouched -> follows the film
    assert strength(page) == 100 and page.evaluate("%s.defStrength()" % L) == 100
    page.evaluate(sel, "kodak-portra-400")
    assert strength(page) == 85
    page.evaluate(sel, "kodak-tri-x-400")
    group(page, "film")
    assert page.input_value("#r-strength") == "100"
    slide(page, 70)                                                  # a user value stays across films
    page.evaluate(sel, "kodak-portra-400")
    assert strength(page) == 70
    page.evaluate(sel, "ilford-hp5-plus-400")
    assert strength(page) == 70
    group_reset(page, "film")
    assert strength(page) == 100                                     # Reset on a B&W film -> 100
    page.evaluate(sel, "kodak-portra-400")
    assert strength(page) == 85
    # opening a photo while a B&W film is selected starts at 100
    page.evaluate(sel, "ilford-hp5-plus-400")
    open_bytes(page, server, jpeg(), name="bw.jpg", fresh=False)
    assert strength(page) == 100
    assert not page.errors, page.errors


def test_format_row_fully_visible_after_turning_the_stamp_on(page, server):
    open_bytes(page, server, jpeg(orig=ORIGINAL))
    stamp_on(page)
    page.wait_for_function("""()=>{ const r=document.getElementById('dFmtRow').getBoundingClientRect(), p=document.getElementById('dpanel').getBoundingClientRect();
        return r.height>30 && r.top>=p.top-1 && r.bottom<=p.bottom+1; }""", timeout=5000)
    assert not page.errors, page.errors
