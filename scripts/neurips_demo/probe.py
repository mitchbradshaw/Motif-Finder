"""Find where the NeurIPS demo breaks: edge cases, slow paths, crashes. The companion of walk.py (which walks the
happy path); this one pushes on every edge a visitor or the booth can reach.

    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/probe.py [--hub http://127.0.0.1:8900] [--key booth]
                                                                       [--only deep,history,...] [--out DIR]

Sections (all by default except the slow ones, idle and memory, which run when named):
    deep      every route opened cold, as a shared link or a reload would
    history   the browser's back and forward through the stops
    rapid     fast and repeated input: rail spam, Auto-detect spam, knob spam, double Run, double verdict
    drags     Explore's marking at the edges: click, reverse drag, past the end, tiny, whole day, boundaries
    tour      the tour with detours: off-route, reload, end and restart, started on another recording
    tabs      two tabs of one station; a station reset under a visitor (writes and the lost overlay)
    offline   a network blip mid-visit, then recovery
    sizes     resizing, a phone, a tablet held both ways, touch marking
    perf      time to content per step, cold, under laptop and tablet + hotspot profiles (CDP throttling)
    crash     a station, then the seed worker, killed mid-visit; a dead free station at claim time
    idle      does a visible but untouched tab let its station go after 10 minutes? (samples the idle clock)
    memory    one station after a visitor who tries every setting on every channel

Every section frees the stations it took (operator reset). Results: <out>/probe.json and screenshots in <out>.
Playwright via the conda interpreter (dev tooling, CLAUDE.md "Environment").

NEVER run it with visitors on: it resets every station, and `crash` kills a station and the seed worker on purpose.
Findings of 7 Dec 2026 and what was fixed: docs/neurips_demo/TEST_REPORT_20261207.md.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
A: argparse.Namespace
OUT: Path
REPORT: dict = {"checks": []}

STOPS = ["explore", "analyse", "build", "discovery", "judge", "library", "seed", "stats"]
TITLES = {"explore": "Explore a recording", "analyse": "Analyse a stretch", "build": "Build your own detector",
          "discovery": "Run it everywhere", "judge": "Judge five", "library": "The Library",
          "seed": "Find more like this", "stats": "Spike statistics"}
READY = {"welcome": '[data-testid="tour-start"]', "explore": '[data-testid="explore-trace"] svg',
         "analyse": '[data-testid="events-in-span"]', "build": '[data-testid="knob-segment_s"], [data-testid^="det-"]',
         "discovery": '[data-testid="disc-ratio"]', "judge": '[data-testid="judge-trace"] svg, [data-testid="judge-summary"]',
         "library": '[data-testid^="fam-"]', "seed": '[data-testid="shelf"], [data-tour="shelf"]',
         "stats": '[data-testid="stats-grid"]'}


# ── plumbing ─────────────────────────────────────────────────────────────────────────────────────────────────────

def http(method, url, body=None, headers=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    h = {"content-type": "application/json"} if data else {}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return -1, str(e).encode()


def free_all():
    for n in range(1, 7):
        http("POST", f"{A.hub}/admin/reset/{n}?key={A.key}")


def station_admin(port):
    code, body = http("GET", f"http://127.0.0.1:{port}/api/demo/admin/status", headers={"x-demo-admin": A.key})
    return json.loads(body) if code == 200 else None


def pid_on(port):
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"(Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | "
                        f"Select-Object -First 1).OwningProcess"], capture_output=True, text=True)
    t = r.stdout.strip()
    return int(t) if t.isdigit() else None


def working_set_mb(pid):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", f"[int]((Get-Process -Id {pid}).WorkingSet64/1MB)"],
                       capture_output=True, text=True)
    t = r.stdout.strip()
    return int(t) if t.lstrip("-").isdigit() else None


class Check:
    def __init__(self, name):
        self.name, self.ok, self.notes, self.errors, self.shots, self.times = name, True, [], [], [], {}

    def note(self, s):
        self.notes.append(s)

    def fail(self, s):
        self.ok = False
        self.notes.append("FAIL: " + s)

    def done(self):
        REPORT["checks"].append({"name": self.name, "ok": self.ok and not self.errors, "notes": self.notes,
                                 "errors": self.errors[:30], "shots": self.shots, "times": self.times})
        flag = "ok " if self.ok and not self.errors else "BAD"
        print(f"[{flag}] {self.name}")
        for n in self.notes:
            print("      ", n)
        for e in self.errors[:12]:
            print("       !", e[:240])


async def visitor(browser, ck: Check, *, size=(1440, 900), touch=False, mobile=False, ua=None, claim=True):
    kw = {"viewport": {"width": size[0], "height": size[1]}, "has_touch": touch, "is_mobile": mobile}
    if ua:
        kw["user_agent"] = ua
    ctx = await browser.new_context(**kw)
    page = await ctx.new_page()
    watch(page, ck)
    if claim:
        await page.goto(A.hub)
        await page.click("#go")
        await page.wait_for_selector(READY["welcome"], timeout=20000)
    return ctx, page


def watch(page, ck: Check, expect_status=()):
    page.on("console", lambda m: ck.errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: ck.errors.append(f"pageerror: {e}"))
    page.on("response", lambda r: ck.errors.append(f"http {r.status} {r.url}")
            if r.status >= 400 and r.status not in expect_status else None)


async def shot(page, ck: Check, name, full=False):
    p = OUT / f"{ck.name}_{name}.png"
    await page.screenshot(path=str(p), full_page=full)
    ck.shots.append(p.name)


async def red(page):
    return await page.locator('[data-testid="render-error"], [data-testid="boot-error"]').count()


async def go_stop(page, stop, timeout=20000):
    t0 = time.perf_counter()
    await page.click(f'[data-testid="stop-{stop}"]')
    await page.wait_for_selector(READY[stop], timeout=timeout)
    return time.perf_counter() - t0


async def header(page):
    h = page.locator(".head2 h1")
    return (await h.inner_text()) if await h.count() else ""


async def drag(page, sel, x0, x1, y=0.4):
    box = await page.locator(sel).bounding_box()
    await page.mouse.move(box["x"] + box["width"] * x0, box["y"] + box["height"] * y)
    await page.mouse.down()
    await page.mouse.move(box["x"] + box["width"] * x1, box["y"] + box["height"] * y, steps=8)
    await page.mouse.up()


async def touch_drag(page, sel, x0, x1, y=0.4):
    """A one-finger drag through CDP (Playwright's touchscreen only taps)."""
    box = await page.locator(sel).bounding_box()
    cdp = await page.context.new_cdp_session(page)
    X0, X1, Y = box["x"] + box["width"] * x0, box["x"] + box["width"] * x1, box["y"] + box["height"] * y
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": X0, "y": Y}]})
    for k in range(1, 11):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": X0 + (X1 - X0) * k / 10, "y": Y}]})
        await asyncio.sleep(0.02)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    await cdp.detach()


# ── sections ─────────────────────────────────────────────────────────────────────────────────────────────────────

async def sec_deep(browser):
    """Every route opened cold (a fresh tab with nothing in its thread), as a shared link or a reload would."""
    for route in ["welcome", *STOPS, "nonsense", "seed?x=1", "judge/extra/parts", ""]:
        ck = Check(f"deep_{route.split('?')[0].replace('/', '_') or 'root'}")
        ctx, page = await visitor(browser, ck)
        station = page.url.split("#")[0].split("?")[0]
        await page.evaluate("sessionStorage.removeItem('mw.thread')")
        await page.goto(f"{station}#/{route}")
        await page.reload()
        await page.wait_for_load_state("networkidle")
        await page.wait_for_timeout(400)
        if await red(page):
            ck.fail("red error card")
        h = await header(page)
        body = (await page.locator("main").inner_text())[:200].replace("\n", " · ")
        ck.note(f"header {h!r}; shows: {body[:150]}")
        if route.split("?")[0] in READY and not await page.locator(READY[route.split('?')[0]]).count():
            ck.note(f"no {READY[route.split('?')[0]]} on screen")
        await shot(page, ck, "page")
        await ctx.close()
        free_all()
        ck.done()


async def sec_history(browser):
    ck = Check("history_back_forward")
    ctx, page = await visitor(browser, ck)
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    for s in STOPS[1:]:
        await go_stop(page, s)
    seen = []
    for _ in range(len(STOPS) - 1):
        await page.go_back()
        await page.wait_for_timeout(500)
        seen.append(await header(page))
    want = [TITLES[s] for s in reversed(STOPS[:-1])]
    if seen != want:
        ck.fail(f"back showed {seen}, expected {want}")
    else:
        ck.note("back steps through every stop in order")
    for _ in range(len(STOPS) - 1):
        await page.go_forward()
        await page.wait_for_timeout(400)
    if await header(page) != TITLES["stats"]:
        ck.fail(f"forward ended on {await header(page)!r}")
    await page.go_back()
    await page.wait_for_timeout(300)
    await page.go_back()
    await page.reload()
    await page.wait_for_selector(READY["seed"].split(",")[0] + ", " + READY["library"], timeout=20000)
    ck.note(f"reload after back: {await header(page)!r}")
    if await red(page):
        ck.fail("red card")
    await ctx.close()
    free_all()
    ck.done()


async def sec_rapid(browser):
    ck = Check("rapid_input")
    ctx, page = await visitor(browser, ck)
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    for _ in range(3):
        for s in STOPS:
            await page.click(f'[data-testid="stop-{s}"]')
            await page.wait_for_timeout(30)
    await page.wait_for_load_state("networkidle")
    await page.wait_for_timeout(600)
    ck.note(f"after 24 rail clicks: {await header(page)!r}, red cards {await red(page)}")
    await go_stop(page, "explore")
    for _ in range(11):
        await page.click('[data-testid="auto-btn"]')
    await page.wait_for_timeout(800)
    on = await page.locator('[data-testid="auto-count"]').count()
    ck.note(f"Auto-detect pressed 11 times: drops shown = {bool(on)} (expected on)")
    if not on:
        ck.fail("Auto-detect ended off after an odd number of presses")
    await go_stop(page, "build")
    notches = page.locator('[data-testid^="knob-"] button')
    k = await notches.count()
    order = [i % k for i in range(0, 37, 5)]
    for i in order:
        await notches.nth(i).click()
    await page.wait_for_timeout(1200)
    label = await page.locator(".cta-bar b.text").inner_text()
    on_btns = [await notches.nth(i).inner_text() for i in range(k) if "on" in (await notches.nth(i).get_attribute("class") or "")]
    ck.note(f"knob spam ({len(order)} clicks): detector label {label!r}, notches on {on_btns}")
    await page.dblclick('[data-testid="run-btn"]')
    await page.wait_for_selector(READY["discovery"], timeout=20000)
    st = json.loads(http("GET", page.url.split('#')[0] + "api/demo/state")[1])
    ck.note(f"double Run: {len(st['runs'])} run(s) recorded")
    await page.click('[data-testid="judge-btn"]')
    await page.wait_for_selector('[data-testid="v-yes"]', timeout=20000)
    await page.dblclick('[data-testid="v-yes"]')
    await page.wait_for_timeout(1500)
    st = json.loads(http("GET", page.url.split('#')[0] + "api/demo/state")[1])
    nv = sum(len(v) for v in st["verdicts"].values())
    ck.note(f"double-click on 'Yes' recorded {nv} verdict(s) (1 = safe, 2 = it judged the next item too)")
    if nv > 1:
        ck.fail("a double-click on a verdict judged two items")
    await page.click('[data-testid="start-over"]')
    await page.click('[data-testid="start-over-yes"]')
    await page.click('[data-testid="start-over"]')
    await page.click('[data-testid="start-over-yes"]')
    await page.wait_for_selector(READY["welcome"])
    if await red(page):
        ck.fail("red card")
    await ctx.close()
    free_all()
    ck.done()


async def sec_drags(browser):
    ck = Check("explore_drags")
    ctx, page = await visitor(browser, ck)
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    await page.wait_for_load_state("networkidle")
    tr = '[data-testid="explore-trace"] svg'
    span = page.locator('[data-testid="span-label"]')
    box = await page.locator(tr).bounding_box()
    await page.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + 60)
    await page.wait_for_timeout(300)
    ck.note(f"a click on the trace (no drop there?): stretch marked = {bool(await span.count())}")
    await drag(page, tr, 0.6, 0.55)
    await page.wait_for_timeout(300)
    ck.note(f"right-to-left drag: {await span.inner_text() if await span.count() else 'nothing marked'}")
    sb = page.locator('[data-testid="seed-btn"]')
    ck.note(f"  'Find more like this' enabled: {await sb.is_enabled()} (a 5% drag of the 4 h view is ~12 min)")
    hint = page.locator(".side .hint")
    ck.note(f"  hints: {[await hint.nth(i).inner_text() for i in range(await hint.count())]}")
    await page.click(".zoombar button:text-is(\"5 min\")")
    await page.wait_for_timeout(500)
    await drag(page, tr, 0.50, 0.505)
    await page.wait_for_timeout(300)
    ck.note(f"0.5% drag at the 5 min view: {await span.inner_text() if await span.count() else 'nothing'}; "
            f"seed enabled {await sb.is_enabled() if await sb.count() else '-'}")
    await drag(page, tr, 0.50, 0.52)
    await page.wait_for_timeout(300)
    ck.note(f"2% drag at the 5 min view (6 s): {await span.inner_text() if await span.count() else 'nothing'}; "
            f"seed enabled {await sb.is_enabled() if await sb.count() else '-'}; hints "
            f"{[await hint.nth(i).inner_text() for i in range(await hint.count())]}")
    # the end of the day: move the view to the end, drag past the right edge
    for _ in range(400):
        nxt = page.locator('button[aria-label="later"]')
        before = await page.locator(".zoombar .muted").inner_text()
        await nxt.click()
        after = await page.locator(".zoombar .muted").inner_text()
        if after == before:
            break
    ck.note(f"▶ to the end: view {await page.locator('.zoombar .muted').inner_text()}")
    box = await page.locator(tr).bounding_box()
    await page.mouse.move(box["x"] + box["width"] * 0.8, box["y"] + 60)
    await page.mouse.down()
    await page.mouse.move(box["x"] + box["width"] + 120, box["y"] + 60, steps=8)
    await page.mouse.up()
    await page.wait_for_timeout(300)
    ck.note(f"drag past the right edge at the end of the day: {await span.inner_text() if await span.count() else 'nothing'}")
    if await sb.count() and await sb.is_enabled():
        await sb.click()
        try:
            await page.wait_for_selector('[data-testid="seed-summary"], .error-line', timeout=20000)
            err = page.locator(".error-line")
            ck.note(f"  its live search: {'error: ' + await err.first.inner_text() if await err.count() else 'answered'}")
            if await err.count():
                ck.fail("a stretch marked past the end of the recording cannot be searched")
        except Exception as e:
            ck.fail(f"live search past the end: {e}")
        await shot(page, ck, "past_end_seed")
        await go_stop(page, "explore")
    for _ in range(400):
        prv = page.locator('button[aria-label="earlier"]')
        before = await page.locator(".zoombar .muted").inner_text()
        await prv.click()
        if await page.locator(".zoombar .muted").inner_text() == before:
            break
    ck.note(f"◀ to the start: view {await page.locator('.zoombar .muted').inner_text()}")
    await page.click('.zoombar button:text-is("24 h")')
    await page.wait_for_timeout(500)
    await drag(page, tr, 0.0, 1.0)
    await page.wait_for_timeout(300)
    ck.note(f"whole-day drag: {await span.inner_text() if await span.count() else 'nothing'}")
    t0 = time.perf_counter()
    await page.click('[data-testid="analyse-btn"]')
    await page.wait_for_selector(READY["analyse"])
    await page.wait_for_load_state("networkidle")
    ck.times["analyse_whole_day"] = round(time.perf_counter() - t0, 2)
    ck.note(f"Analyse a whole day: {await page.locator(READY['analyse']).inner_text()} in {ck.times['analyse_whole_day']} s")
    await shot(page, ck, "analyse_whole_day", full=True)
    await go_stop(page, "explore")
    ov = '[data-tour="overview"] .ov-hit'
    await drag(page, ov, 0.5, 1.2, y=0.5)
    await page.wait_for_timeout(400)
    ck.note(f"overview window dragged past the end: view {await page.locator('.zoombar .muted').inner_text()}")
    # switch recording with a stretch marked
    await drag(page, tr, 0.3, 0.32)
    await page.click('[data-testid="ds-split_gill"]')
    await page.wait_for_timeout(500)
    ck.note(f"switch recording with a stretch marked: stretch kept = {bool(await span.count())} (expected cleared)")
    if await red(page):
        ck.fail("red card")
    await ctx.close()
    free_all()
    ck.done()


async def sec_tour(browser):
    ck = Check("tour_detours")
    ctx, page = await visitor(browser, ck)
    await page.click('[data-testid="tour-start"]')
    pop = page.locator('[data-testid="tour-pop"]')
    await pop.wait_for()
    await page.click('[data-testid="tour-next"]')
    await page.click('[data-testid="tour-next"]')
    await page.wait_for_timeout(300)
    ck.note(f"step 3 shows: {(await pop.inner_text()).splitlines()[1]!r}")
    await page.click('[data-testid="stop-library"]')
    await page.wait_for_timeout(800)
    ck.note(f"wandered to the Library mid-tour: pop says {(await pop.inner_text()).replace(chr(10), ' | ')[:140]!r}")
    await shot(page, ck, "off_route")
    tm = page.locator("text=Take me there")
    if await tm.count():
        await tm.click()
        await page.wait_for_timeout(600)
        ck.note(f"'Take me there' -> {await header(page)!r}")
    else:
        ck.fail("no way back to the tour's page")
    await page.reload()
    await page.wait_for_timeout(1200)
    ck.note(f"after a reload mid-tour: {(await pop.inner_text()).splitlines()[0] if await pop.count() else 'tour gone'}")
    await page.click('[data-testid="tour-end"]')
    await page.click('[data-testid="tour-help"]')
    await page.wait_for_timeout(400)
    ck.note(f"'? Tour' after ending: {(await pop.inner_text()).splitlines()[0] if await pop.count() else 'nothing'}")
    await page.click('[data-testid="tour-end"]')
    # the tour started from the rail while on another recording
    await go_stop(page, "explore")
    await page.click('[data-testid="ds-split_gill"]')
    await page.wait_for_timeout(600)
    await page.click('[data-testid="tour-help"]')
    await page.wait_for_timeout(800)
    txt = (await pop.inner_text()).replace("\n", " | ")
    ds = await page.locator('.seg button.on').first.inner_text()
    ck.note(f"'? Tour' while on {ds!r}: step 1 says {txt[:160]!r}")
    if "lion" in txt.lower() and "lion" not in ds.lower():
        ck.fail("the tour's first step talks about lion's mane CH14 while the screen shows another recording")
    await shot(page, ck, "tour_on_other_recording")
    # Start over in the middle of the tour
    await page.click('[data-testid="start-over"]')
    await page.click('[data-testid="start-over-yes"]')
    await page.wait_for_timeout(600)
    ck.note(f"Start over mid-tour: tour pop still shown = {bool(await pop.count())}")
    if await red(page):
        ck.fail("red card")
    await ctx.close()
    free_all()
    ck.done()


async def sec_tabs(browser):
    ck = Check("two_tabs_and_reassignment")
    ctx, a = await visitor(browser, ck)
    station = a.url.split("#")[0].split("?")[0]
    await a.click('[data-testid="explore-free"]')
    await a.wait_for_selector(READY["explore"])
    b = await ctx.new_page()
    watch(b, ck)
    await b.goto(station + "#/library")
    await b.wait_for_selector(READY["library"])
    ck.note("a second tab on the same station opens (shares the claim)")
    await b.click('[data-testid="start-over"]')
    await b.click('[data-testid="start-over-yes"]')
    await b.wait_for_selector(READY["welcome"])
    await a.wait_for_timeout(16000)          # the client pings at most every 15 s on input
    await a.click('[data-testid="stop-library"]')
    await a.wait_for_timeout(1500)
    ck.note(f"tab A after tab B's Start over: {await header(a)!r} (welcome expected: the copy was wiped)")
    await b.close()
    await a.bring_to_front()               # a background tab gets no animation frames, so no click completes
    # the operator resets A's station while A is using it
    port = int(station.rsplit(":", 1)[1].strip("/"))
    try:
        await a.click('[data-testid="stop-explore"]', timeout=8000)   # a click now: the next one is inside the 15 s throttle
    except Exception as e:
        await shot(a, ck, "stuck_click")
        ck.fail(f"tab A could not be clicked (visibility {await a.evaluate('document.visibilityState')}, "
                f"url {a.url}): {str(e)[-600:]}")
        await ctx.close()
        free_all()
        ck.done()
        return
    http("POST", f"{A.hub}/admin/reset/{port - int(A.hub.rsplit(':', 1)[1])}?key={A.key}")
    lost = await a.locator('[data-testid="station-lost"]').count()
    if not lost:                                            # the minute check may already have shown the card
        await a.click('[data-testid="stop-explore"]', timeout=5000)
        await a.wait_for_timeout(1200)
        lost = await a.locator('[data-testid="station-lost"]').count()
    ck.note(f"reset under the visitor, then a click within 15 s of the last ping: lost overlay = {bool(lost)}")
    if not lost:
        await go_stop(a, "judge", timeout=30000)
        if await a.locator('[data-testid="v-yes"]').count():
            await a.click('[data-testid="v-yes"]')
            await a.wait_for_timeout(1500)
            errs = a.locator(".error-line")
            lost = await a.locator('[data-testid="station-lost"]').count()
            ck.note(f"  a verdict on the reset station: {await errs.first.inner_text() if await errs.count() else 'accepted?!'}; "
                    f"the 'moved on' card at once = {bool(lost)}")
            await shot(a, ck, "verdict_after_reset")
    if not lost:
        await a.wait_for_timeout(16000)
        await a.click('[data-testid="stop-explore"]')
        await a.wait_for_timeout(1500)
        lost = await a.locator('[data-testid="station-lost"]').count()
        ck.note(f"  after 16 s more and a click: lost overlay = {bool(lost)}")
    if lost:
        await shot(a, ck, "lost_overlay")
        await a.click("text=Get a new copy")
        await a.wait_for_selector(READY["welcome"], timeout=20000)
        ck.note(f"'Get a new copy' -> {a.url.split('#')[0]}")
    else:
        ck.fail("the visitor never learned the station was reset")
    # the refused verdict is the point of the test: its 409 is expected
    ck.errors = [x for x in ck.errors if "409" not in x]
    await ctx.close()
    free_all()
    ck.done()


async def sec_offline(browser):
    ck = Check("offline_blip")
    ctx, page = await visitor(browser, ck)
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    await ctx.set_offline(True)
    shown = {}
    for s in ["library", "stats", "seed"]:
        await page.click(f'[data-testid="stop-{s}"]')
        await page.wait_for_timeout(1500)
        e = page.locator(".error-line, .chart-error")
        shown[s] = (await e.first.inner_text())[:80] if await e.count() else ("red card" if await red(page) else "?")
    ck.note(f"offline: {shown}")
    await shot(page, ck, "offline_stats")
    await ctx.set_offline(False)
    back = {}
    for s in ["library", "stats", "seed"]:
        try:
            back[s] = round(await go_stop(page, s, timeout=10000), 2)
        except Exception:
            back[s] = "did not recover"
            ck.fail(f"{s} did not recover after the network came back")
    ck.note(f"online again, each stop reopened: {back}")
    ck.errors = [e for e in ck.errors if "ERR_INTERNET_DISCONNECTED" not in e and "Failed to fetch" not in e
                 and "Failed to load resource" not in e]
    await ctx.close()
    free_all()
    ck.done()


async def sec_sizes(browser):
    # resize mid-page
    ck = Check("resize")
    ctx, page = await visitor(browser, ck)
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    await go_stop(page, "stats")
    for w in (1440, 1000, 820, 600, 1440):
        await page.set_viewport_size({"width": w, "height": 900})
        await page.wait_for_timeout(400)
    if await red(page):
        ck.fail("red card after resizing")
    await ctx.close()
    free_all()
    ck.done()
    # a phone
    ck = Check("phone")
    iphone = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
              "Version/17.0 Mobile/15E148 Safari/604.1")
    ctx, page = await visitor(browser, ck, size=(390, 844), touch=True, mobile=True, ua=iphone, claim=False)
    await page.goto(A.hub)
    await page.wait_for_timeout(500)
    ck.note(f"hub on a phone: start button visible = {await page.locator('#go').is_visible()}, "
            f"phone note visible = {await page.locator('#phone').is_visible()}")
    await shot(page, ck, "hub", full=True)
    await page.click("text=Continue anyway")
    await page.wait_for_selector(READY["welcome"], timeout=20000)
    await shot(page, ck, "welcome", full=True)
    await page.click('[data-testid="tour-start"]')
    await page.wait_for_timeout(1500)
    await shot(page, ck, "tour_step1")
    pop = await page.locator('[data-testid="tour-pop"]').bounding_box()
    ck.note(f"tour pop on a phone: {pop and {k: round(v) for k, v in pop.items()}} (viewport 390 wide)")
    if pop and (pop["x"] < 0 or pop["x"] + pop["width"] > 390):
        ck.fail("the tour's card runs off a phone screen")
    await page.click('[data-testid="tour-end"]')
    for s in ["explore", "stats"]:
        await page.goto(page.url.split("#")[0] + f"#/{s}")
        await page.wait_for_timeout(1500)
        await shot(page, ck, s, full=True)
    sw = await page.evaluate("document.documentElement.scrollWidth")
    ck.note(f"page width on a phone: {sw}px (viewport 390)")
    await ctx.close()
    free_all()
    ck.done()
    # a tablet, both ways, with touch
    ipad = ("Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
            "Mobile/15E148 Safari/604.1")
    for name, size in (("tablet_landscape", (1180, 820)), ("tablet_portrait", (820, 1180))):
        ck = Check(name)
        ctx, page = await visitor(browser, ck, size=size, touch=True, mobile=True, ua=ipad, claim=False)
        await page.goto(A.hub)
        await page.wait_for_timeout(400)
        ck.note(f"hub: start visible = {await page.locator('#go').is_visible()}")
        await page.tap("#go")
        await page.wait_for_selector(READY["welcome"], timeout=20000)
        await shot(page, ck, "welcome")
        await page.tap('[data-testid="explore-free"]')
        await page.wait_for_selector(READY["explore"])
        await page.wait_for_load_state("networkidle")
        await touch_drag(page, '[data-testid="explore-trace"] svg', 0.30, 0.33)
        await page.wait_for_timeout(500)
        span = page.locator('[data-testid="span-label"]')
        ck.note(f"finger drag on the trace: {await span.inner_text() if await span.count() else 'NOTHING MARKED'}")
        if not await span.count():
            ck.fail("a finger cannot mark a stretch")
        await page.tap('[data-testid="auto-btn"]')
        await page.wait_for_timeout(600)
        await shot(page, ck, "explore")
        sc0 = await page.evaluate("document.querySelector('.main2').scrollTop")
        await touch_drag(page, '[data-testid="explore-trace"] svg', 0.6, 0.6)   # a tap: does a drop get picked?
        await page.wait_for_timeout(300)
        ck.note(f"tap on the trace: page scrolled {await page.evaluate('document.querySelector(\".main2\").scrollTop') - sc0}px")
        for s in ["build", "discovery", "library", "seed", "stats"]:
            await page.tap(f'[data-testid="stop-{s}"]')
            try:
                await page.wait_for_selector(READY[s], timeout=20000)
            except Exception:
                ck.fail(f"{s} did not show its content")
            await page.wait_for_timeout(500)
            await shot(page, ck, s)
        sw = await page.evaluate("document.documentElement.scrollWidth")
        ck.note(f"page width {sw}px (viewport {size[0]})")
        if sw > size[0] + 2:
            ck.fail("the page scrolls sideways")
        await ctx.close()
        free_all()
        ck.done()


PROFILES = {
    "laptop": None,
    "tablet_hotspot": {"cpu": 4, "down_mbps": 20, "up_mbps": 10, "rtt_ms": 20},
    "tablet_busy_wifi": {"cpu": 4, "down_mbps": 4, "up_mbps": 2, "rtt_ms": 80},
    "old_tablet_busy_wifi": {"cpu": 6, "down_mbps": 2, "up_mbps": 1, "rtt_ms": 150},
}


async def sec_perf(browser):
    for name, prof in PROFILES.items():
        ck = Check(f"perf_{name}")
        ctx = await browser.new_context(viewport={"width": 1180, "height": 820})
        page = await ctx.new_page()
        watch(page, ck)
        if prof:
            cdp = await ctx.new_cdp_session(page)
            await cdp.send("Network.enable")
            await cdp.send("Network.emulateNetworkConditions", {
                "offline": False, "latency": prof["rtt_ms"], "downloadThroughput": prof["down_mbps"] * 125000,
                "uploadThroughput": prof["up_mbps"] * 125000})
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": prof["cpu"]})
        sizes = []
        page.on("requestfinished", lambda r: sizes.append(r))
        steps = {}

        async def step(label, coro, sel, timeout=60000):
            n0 = len(sizes)
            t0 = time.perf_counter()
            await coro
            await page.wait_for_selector(sel, timeout=timeout)
            dt = time.perf_counter() - t0
            await page.wait_for_load_state("networkidle")
            dt_idle = time.perf_counter() - t0
            kb = 0
            for r in sizes[n0:]:
                try:
                    kb += (await r.sizes())["responseBodySize"] / 1024
                except Exception:
                    pass
            steps[label] = {"shown_s": round(dt, 2), "settled_s": round(dt_idle, 2), "kb": round(kb)}

        await step("hub page", page.goto(A.hub), "#go")
        await step("claim + welcome", page.click("#go"), READY["welcome"])
        await step("explore", page.click('[data-testid="explore-free"]'), READY["explore"])
        await step("auto-detect", page.click('[data-testid="auto-btn"]'), '[data-testid="auto-count"]')
        await drag(page, '[data-testid="explore-trace"] svg', 0.42, 0.47)
        await page.wait_for_selector('[data-testid="span-label"]')
        await step("analyse", page.click('[data-testid="analyse-btn"]'), READY["analyse"])
        await step("build", page.click('[data-testid="to-build"]'), READY["build"])
        await step("knob 5 s", page.click('[data-testid="knob-segment_s"] button >> nth=0'), READY["analyse"])
        await step("discovery", page.click('[data-testid="run-btn"]'), READY["discovery"])
        await step("judge", page.click('[data-testid="judge-btn"]'), READY["judge"])
        await step("library", page.click('[data-testid="stop-library"]'), READY["library"])
        await step("family", page.click('[data-testid^="fam-"] >> nth=0'), '[data-testid="family-detail"]')
        await step("seed shelf", page.click('[data-testid="stop-seed"]'), READY["seed"])
        await step("shelf seed", page.click('[data-testid^="seed-S"] >> nth=0'), '[data-testid="seed-gallery"]')
        await step("stats", page.click('[data-testid="stop-stats"]'), READY["stats"])
        await step("stats auto", page.click('[data-testid="src-auto"]'), READY["stats"])
        await step("explore again", page.click('[data-testid="stop-explore"]'), READY["explore"])
        await step("other recording", page.click('[data-testid="ds-chocolate_oyster"]'), '[data-testid="ds-chocolate_oyster"].on')
        await page.click(".zoombar button:text-is(\"5 min\")")
        await page.wait_for_load_state("networkidle")
        await drag(page, '[data-testid="explore-trace"] svg', 0.30, 0.70)
        await step("live seed", page.click('[data-testid="seed-btn"]'), '[data-testid="seed-summary"]', timeout=90000)
        slow = {k: v for k, v in steps.items() if v["shown_s"] > 3 or v["settled_s"] > 3}
        for k, v in steps.items():
            ck.times[k] = v
        ck.note("steps: " + ", ".join(f"{k} {v['shown_s']}s/{v['settled_s']}s {v['kb']}KB" for k, v in steps.items()))
        if slow:
            ck.fail(f"over 3 s: {sorted(slow)}")
        await ctx.close()
        free_all()
        ck.done()


async def sec_crash(browser):
    # a station dies under a visitor
    ck = Check("crash_station")
    ctx, page = await visitor(browser, ck)
    station = page.url.split("#")[0].split("?")[0]
    port = int(station.rsplit(":", 1)[1].strip("/"))
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    await go_stop(page, "build")
    await page.click('[data-testid="run-btn"]')
    await page.wait_for_selector(READY["discovery"])
    pid = pid_on(port)
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    t_kill = time.perf_counter()
    await page.click('[data-testid="stop-library"]')
    await page.wait_for_timeout(1500)
    e = page.locator(".error-line, .chart-error")
    ck.note(f"station {port} killed; the Library meanwhile: {(await e.first.inner_text())[:90] if await e.count() else 'shown (cached?)'}")
    await shot(page, ck, "while_down")
    back = None
    for _ in range(60):
        if pid_on(port):
            back = time.perf_counter() - t_kill
            break
        await asyncio.sleep(0.5)
    ck.times["station_back_s"] = round(back, 1) if back else None
    ck.note(f"the supervisor had it listening again after {ck.times['station_back_s']} s")
    await page.wait_for_timeout(1500)
    try:
        await go_stop(page, "stats", timeout=15000)
        await go_stop(page, "library", timeout=15000)
        ck.note("the visitor's next clicks work")
    except Exception:
        ck.fail("the page did not recover after the station came back")
    st = json.loads(http("GET", station + "api/demo/state")[1])
    adm = station_admin(port)
    ck.note(f"after the restart: runs kept {len(st['runs'])}, claim kept {bool(adm and adm['claim'])}")
    ck.errors = [x for x in ck.errors if "Failed to fetch" not in x and "ERR_CONNECTION" not in x
                 and "Failed to load resource" not in x]
    await ctx.close()
    free_all()
    ck.done()
    # the seed worker dies
    ck = Check("crash_seed_worker")
    ctx, page = await visitor(browser, ck)
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    await page.click(".zoombar button:text-is(\"5 min\")")
    await page.wait_for_load_state("networkidle")
    await drag(page, '[data-testid="explore-trace"] svg', 0.30, 0.60)
    spid = pid_on(A.seed_port)
    subprocess.run(["taskkill", "/F", "/PID", str(spid)], capture_output=True)
    t_kill = time.perf_counter()
    await page.click('[data-testid="seed-btn"]')
    try:
        await page.wait_for_selector('[data-testid="seed-summary"], .error-line', timeout=60000)
    except Exception:
        pass
    dt = time.perf_counter() - t_kill
    e = page.locator(".error-line")
    ck.note(f"live search with the worker dead: {(await e.first.inner_text())[:140] if await e.count() else 'answered'} after {dt:.1f} s")
    await shot(page, ck, "worker_dead")
    ready_at = None
    for _ in range(120):
        c, b = http("GET", f"http://127.0.0.1:{A.seed_port}/health", timeout=2)
        if c == 200 and json.loads(b).get("ready"):
            ready_at = time.perf_counter() - t_kill
            break
        await asyncio.sleep(0.5)
    ck.times["worker_ready_s"] = round(ready_at, 1) if ready_at else None
    ck.note(f"seed worker ready again after {ck.times['worker_ready_s']} s")
    await go_stop(page, "explore")
    await drag(page, '[data-testid="explore-trace"] svg', 0.30, 0.60)
    t0 = time.perf_counter()
    await page.click('[data-testid="seed-btn"]')
    try:
        await page.wait_for_selector('[data-testid="seed-summary"]', timeout=60000)
        ck.note(f"the retry answered in {time.perf_counter() - t0:.1f} s")
    except Exception:
        ck.fail("the retry did not answer")
    ck.errors = [x for x in ck.errors if "/api/demo/seed/live" not in x and "Failed to load resource" not in x]
    await ctx.close()
    free_all()
    ck.done()
    # a free station dies just before someone claims it
    ck = Check("crash_free_station_at_claim")
    free_all()
    await asyncio.sleep(6)                       # the hub's poller has seen every station free
    pid = pid_on(A.first_port)
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    code, body = http("GET", f"{A.hub}/claim")
    ck.note(f"claim right after station {A.first_port} died: HTTP {code} {body[:80]!r}")
    if code >= 500 or code < 0:
        ck.fail("the visitor gets a server error instead of a station")
    for _ in range(40):
        if pid_on(A.first_port):
            break
        await asyncio.sleep(0.5)
    free_all()
    ck.done()


async def sec_idle(browser):
    ck = Check("idle_clock")
    ctx, page = await visitor(browser, ck)
    station = page.url.split("#")[0].split("?")[0]
    port = int(station.rsplit(":", 1)[1].strip("/"))
    await page.click('[data-testid="explore-free"]')
    await page.wait_for_selector(READY["explore"])
    samples = []
    for _ in range(int(A.idle_s / 10)):
        await asyncio.sleep(10)
        d = station_admin(port)
        samples.append(round(d["idle_s"]) if d else None)
    ck.note(f"idle clock of a visible, untouched tab every 10 s: {samples}")
    if samples and max(s for s in samples if s is not None) < 70:
        ck.fail("the idle clock never passes ~60 s while the tab is open: the 10-minute reset can never happen")
    await ctx.close()
    free_all()
    ck.done()


async def sec_memory(browser):
    ck = Check("memory_heavy_visitor")
    code, body = http("GET", f"{A.hub}/claim")
    port = A.first_port + 1
    pid = pid_on(port)
    base = f"http://127.0.0.1:{port}"
    m = json.loads(http("GET", base + "/api/demo/manifest")[1])
    mb0 = working_set_mb(pid)
    t0 = time.perf_counter()
    worst = (0, None)
    for c in m["combos"]:
        for s in m["slices"]:
            t = time.perf_counter()
            http("GET", f"{base}/api/demo/chain/{c['id']}/{s['id']}")
            dt = time.perf_counter() - t
            if dt > worst[0]:
                worst = (dt, f"{c['id']} on {s['id']}")
        http("GET", f"{base}/api/demo/signal/{m['slices'][-1]['id']}?a=0&b=20000&px=1200&combo={c['id']}")
    mb1 = working_set_mb(pid)
    ck.times = {"before_mb": mb0, "after_mb": mb1, "all_chains_s": round(time.perf_counter() - t0, 1),
                "slowest_chain_s": round(worst[0], 2)}
    ck.note(f"station {port}: {mb0} MB before, {mb1} MB after reading all 1,728 results and 108 cleaned traces; "
            f"slowest read {worst[0]:.2f} s ({worst[1]})")
    free_all()
    ck.done()


async def main():
    global A, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--hub", default="http://127.0.0.1:8900")
    ap.add_argument("--key", default="booth")
    ap.add_argument("--only", default="deep,history,rapid,drags,tour,tabs,offline,sizes,perf,crash")
    ap.add_argument("--out", default=str(ROOT / "DATA/neurips_demo/probe" / time.strftime("%Y%m%d_%H%M")))
    ap.add_argument("--idle-s", type=int, default=150, help="how long the idle section watches the clock")
    A = ap.parse_args()
    hub_port = int(A.hub.rsplit(":", 1)[1].strip("/"))
    A.first_port, A.seed_port = hub_port + 1, hub_port + 9
    OUT = Path(A.out)
    OUT.mkdir(parents=True, exist_ok=True)
    free_all()
    sections = {"deep": sec_deep, "history": sec_history, "rapid": sec_rapid, "drags": sec_drags, "tour": sec_tour,
                "tabs": sec_tabs, "offline": sec_offline, "sizes": sec_sizes, "perf": sec_perf, "crash": sec_crash,
                "idle": sec_idle, "memory": sec_memory}
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for name in A.only.split(","):
            t0 = time.perf_counter()
            try:
                await sections[name.strip()](browser)
            except Exception as e:
                ck = Check(f"{name}_crashed")
                ck.fail(f"the probe itself stopped: {type(e).__name__}: {str(e)[:300]}")
                ck.done()
                free_all()
            print(f"--- {name}: {time.perf_counter() - t0:.0f} s")
        await browser.close()
    (OUT / "probe.json").write_text(json.dumps(REPORT, indent=1))
    bad = [c for c in REPORT["checks"] if not c["ok"]]
    print(f"\n{len(REPORT['checks']) - len(bad)} checks passed, {len(bad)} found something. Report: {OUT / 'probe.json'}")


if __name__ == "__main__":
    asyncio.run(main())
