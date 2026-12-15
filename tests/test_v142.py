"""1.4.2: home fits one screen without scrolling (big action tiles, no footer text); links live in the settings sheet behind the roll header's button."""
import os
import pytest

from conftest import ROOT
from test_v141 import home

SIZES = [(360, 780), (390, 844), (412, 915), (360, 640)]
INSIDE = """s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return [r.top,r.bottom,r.left,r.right];}"""


@pytest.mark.parametrize("w,h", SIZES)
@pytest.mark.parametrize("fill", [False, True])
def test_home_fits_one_screen(browser, server, w, h, fill):
    ctx, pg = home(browser, server, w, h, fill)
    try:
        m = pg.evaluate("()=>({sh:document.documentElement.scrollHeight,bh:document.body.scrollHeight,ih:innerHeight,sw:document.documentElement.scrollWidth,iw:innerWidth,hh:document.getElementById('hOpen').getBoundingClientRect().height,hs:document.getElementById('home').scrollHeight,hc:document.getElementById('home').clientHeight})")
        assert m["sh"] <= m["ih"] and m["bh"] <= m["ih"], m
        assert m["hs"] <= m["hc"] + 1, m
        assert m["sw"] <= m["iw"] + 1, m
        assert m["hh"] >= 140, m
        sels = ["#hOpen", "#hDemo", ".hsec", "#roll .rtop", "#rollSetBtn"] + (["#rollStrip .rf[data-id]"] if fill else ["#rollEmpty"])
        for s in sels:
            b = pg.evaluate(INSIDE, s)
            assert b and b[0] >= 0 and b[1] <= h and b[2] >= 0 and b[3] <= w, (s, b)
        if not fill:
            e = pg.evaluate("()=>document.getElementById('rollEmpty').getBoundingClientRect().height")
            assert e <= 120, e
    finally:
        ctx.close()


def test_roll_strip_keeps_its_own_scroll(browser, server):
    ctx, pg = home(browser, server, 360, 780, True)
    try:
        assert pg.evaluate("()=>{const s=document.getElementById('rollStrip');return getComputedStyle(s).overflowX}") == "auto"
        assert pg.evaluate("()=>getComputedStyle(document.querySelector('.app')).overflowY") == "hidden"
    finally:
        ctx.close()


@pytest.mark.parametrize("fill", [False, True])
def test_no_footer_text_on_home(browser, server, fill):
    ctx, pg = home(browser, server, 412, 915, fill)
    try:
        t = pg.inner_text("#home")
        for n in ["פילמים · פיתוח RAW", "נתמכים", "DVLP 1.", "רישיונות", "גיבוי", "הדבקת קוד"]:
            assert n not in t, n
        assert pg.evaluate("()=>!document.getElementById('home').contains(document.getElementById('hVer'))")
    finally:
        ctx.close()


def test_short_screen_falls_back_to_scroll(browser, server):
    ctx, pg = home(browser, server, 640, 400)  # landscape phone
    try:
        assert pg.evaluate("()=>document.getElementById('hOpen').getBoundingClientRect().top>=0")
        pg.evaluate("()=>window.scrollTo(0,99999)")
        assert pg.evaluate("()=>document.getElementById('roll').getBoundingClientRect().bottom<=innerHeight+1")
    finally:
        ctx.close()


def test_desktop_home_does_not_scroll(browser, server):
    ctx, pg = home(browser, server, 1280, 800, True)
    try:
        assert pg.evaluate("()=>document.documentElement.scrollHeight<=innerHeight")
    finally:
        ctx.close()


def test_settings_sheet_links(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        pg.click("#rollSetBtn"); pg.wait_for_selector("#rollSetOv.show")
        for i in ["#hImport", "#hBackup", "#hLic"]:
            assert pg.is_visible("#rollSetOv " + i), i
        assert pg.is_hidden("#hInstall")  # PWA install prompt not available here
        assert pg.inner_text("#rollSetOv #hVer").startswith("DVLP "+open(os.path.join(ROOT,"VERSION")).read().strip())
        # licences -> credits screen with the version; Back closes it
        pg.click("#hLic"); pg.wait_for_selector("#licOv.show")
        assert not pg.evaluate("()=>document.getElementById('rollSetOv').classList.contains('show')")
        assert pg.inner_text("#licVer").startswith("DVLP "+open(os.path.join(ROOT,"VERSION")).read().strip())
        pg.go_back(); pg.wait_for_function("!document.getElementById('licOv').classList.contains('show')")
        # paste code -> import tab
        pg.click("#rollSetBtn"); pg.wait_for_selector("#rollSetOv.show")
        pg.click("#hImport"); pg.wait_for_selector("#shareOv.show")
        assert pg.is_visible("#shIn")
        pg.go_back(); pg.wait_for_function("!document.getElementById('shareOv').classList.contains('show')")
        # backup
        pg.click("#rollSetBtn"); pg.wait_for_selector("#rollSetOv.show")
        pg.click("#hBackup"); pg.wait_for_selector("#bkOv.show")
        pg.go_back(); pg.wait_for_function("!document.getElementById('bkOv').classList.contains('show')")
        # Back closes the sheet itself
        pg.click("#rollSetBtn"); pg.wait_for_selector("#rollSetOv.show")
        pg.go_back(); pg.wait_for_function("!document.getElementById('rollSetOv').classList.contains('show')")
    finally:
        ctx.close()


def test_install_link_in_sheet_when_available(browser, server):
    ctx, pg = home(browser, server, 412, 915)
    try:
        pg.evaluate("()=>{window.__dvlpInstallEvt={prompt(){},userChoice:Promise.resolve({})};window.dispatchEvent(new Event('dvlp-install-ready'));}")
        pg.click("#rollSetBtn"); pg.wait_for_selector("#rollSetOv.show")
        assert pg.is_visible("#hInstall")
    finally:
        ctx.close()
