"""Record the demo's guided tour as a silent video (8 Dec), for someone who will not run the take-home copy.

    python scripts/neurips_demo/record_tour.py --url http://127.0.0.1:8963 --out "<folder>/MycoWave demo - tour.mp4"
    python scripts/neurips_demo/record_tour.py --url ... --shots <folder>       a dry run: screenshots, no video

Point it at one standalone station (the take-home copy's start_demo.py, or demo_station.py without --hub): it plays
the in-app guided tour as a visitor would - the tour's own pop-ups are the narration, each held for its reading time -
then the extras the tour only points at: drawing a shape, the machine's drops beside the researcher's, the rhythm
inside a train, and how regular each mushroom's beat is. A recording shows neither the mouse nor a narrator, so the
page gets a drawn cursor (with a ring on each click) and a caption bar for the title, the extras and the end.

Frames come from the DevTools screencast of a headless Chromium (1280x800 at 1.5x: 1920x1200, sharper than
Playwright's own video), each kept for as long as it was on screen, and ffmpeg encodes them to H.264 (BT.709, TV
range, so QuickTime shows the colours right). The 1.5x is the browser's own (--force-device-scale-factor, no
emulated viewport): with Playwright's device_scale_factor the page renders at 1.5x but the screencast still sends
1280x800 frames (checked 8 Dec). Silent: Listen is pressed, but sound is not recorded. Run with the conda python
(playwright); ffmpeg on PATH or --ffmpeg.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.async_api import async_playwright

W, H, SCALE = 1280, 800, 1.5

OVERLAY_JS = r"""
(() => {
  if (window.__rec) return; window.__rec = true;
  const css = `
    #__cursor { position: fixed; left: -60px; top: -60px; width: 26px; height: 26px; z-index: 2147483647;
      pointer-events: none; transform: translate(-3px, -2px); filter: drop-shadow(0 1px 2px rgba(0,0,0,.45)); }
    #__ring { position: fixed; width: 40px; height: 40px; margin: -20px 0 0 -20px; border-radius: 50%;
      border: 3px solid rgba(255, 140, 0, .95); z-index: 2147483646; pointer-events: none; opacity: 0; }
    #__cap { position: fixed; left: 50%; bottom: 22px; transform: translateX(-50%); max-width: 880px;
      padding: 11px 20px; border-radius: 12px; background: rgba(18, 20, 30, .86); color: #fff; z-index: 2147483645;
      font: 500 19px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; text-align: center; pointer-events: none;
      opacity: 0; transition: opacity .45s ease; box-shadow: 0 6px 24px rgba(0,0,0,.25); }
    #__card { position: fixed; inset: 0; z-index: 2147483644; display: flex; flex-direction: column;
      align-items: center; justify-content: center; gap: 18px; pointer-events: none; opacity: 0;
      transition: opacity .8s ease; background: radial-gradient(circle at 50% 40%, #233a2e 0%, #0e1712 75%);
      color: #f3f6f1; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; text-align: center; }
    #__card h1 { margin: 0; font-size: 64px; font-weight: 700; letter-spacing: .5px; }
    #__card p { margin: 0; max-width: 900px; font-size: 24px; line-height: 1.45; color: #cfe0d2; }
    #__card .small { font-size: 18px; color: #9fb8a6; }`;
  const add = () => {
    const st = document.createElement('style'); st.textContent = css;
    const cur = document.createElement('div'); cur.id = '__cursor';
    cur.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M3 1.5 L3 21 L8.4 16.2 L11.9 24 '
      + 'L15.4 22.5 L11.9 14.8 L18.8 14.8 Z" fill="#111" stroke="#fff" stroke-width="1.7" '
      + 'stroke-linejoin="round"/></svg>';
    const ring = document.createElement('div'); ring.id = '__ring';
    const cap = document.createElement('div'); cap.id = '__cap';
    const card = document.createElement('div'); card.id = '__card';
    document.documentElement.append(st, card, cap, ring, cur);
    addEventListener('mousemove', e => { cur.style.left = e.clientX + 'px'; cur.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', e => {
      ring.getAnimations().forEach(a => a.cancel());
      ring.style.left = e.clientX + 'px'; ring.style.top = e.clientY + 'px';
      ring.animate([{ opacity: 1, transform: 'scale(.35)' }, { opacity: 0, transform: 'scale(1.5)' }],
                   { duration: 500, easing: 'ease-out' });
    }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
  window.__caption = (html) => {
    const cap = document.getElementById('__cap');
    if (!html) { cap.style.opacity = 0; return; }
    cap.innerHTML = html; cap.style.opacity = 1;
  };
  window.__card = (html) => {
    const card = document.getElementById('__card');
    if (html) card.innerHTML = html;
    card.style.opacity = html ? 1 : 0;
    document.getElementById('__cursor').style.visibility = html ? 'hidden' : 'visible';   // no cursor on a card
  };
})();
"""


class Screencast:
    """Every frame Chromium paints, written to disk with the time it arrived."""

    def __init__(self, page, folder: Path):
        self.page, self.folder, self.frames = page, folder, []

    async def start(self):
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", self._frame)
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": int(W * SCALE),
                                                     "maxHeight": int(H * SCALE), "everyNthFrame": 1})

    def _frame(self, p):
        ts = float((p.get("metadata") or {}).get("timestamp") or time.time())
        path = self.folder / f"{len(self.frames):06d}.jpg"
        path.write_bytes(base64.b64decode(p["data"]))
        self.frames.append((ts, path))
        asyncio.ensure_future(self.cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]}))

    async def stop(self) -> float:
        end = time.time()
        await self.cdp.send("Page.stopScreencast")
        return end


def encode(frames: list[tuple[float, Path]], end: float, out: Path, ffmpeg: str, fps: int = 30, crf: int = 18):
    """Each frame held until the next one arrived (the concat demuxer's durations), resampled to a steady fps."""
    lst = frames[0][1].parent / "frames.ffconcat"
    lines = ["ffconcat version 1.0"]
    for (ts, p), nxt in zip(frames, [f[0] for f in frames[1:]] + [end]):
        lines += [f"file '{p.name}'", f"duration {max(nxt - ts, 0.001):.4f}"]
    lines.append(f"file '{frames[-1][1].name}'")       # the demuxer reads the last duration only with a file after it
    lst.write_text("\n".join(lines) + "\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", f"fps={fps},scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,"
                           "format=yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                    "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-movflags", "+faststart", str(out)],
                   check=True)


class Visitor:
    """A mouse that travels like a hand, and the waits a person would make."""

    def __init__(self, page, shots: Path | None):
        self.page, self.shots, self.x, self.y, self.n = page, shots, W * 0.5, H * 0.92, 0

    async def pause(self, s: float):
        await asyncio.sleep(s)

    async def shot(self, name: str):
        if self.shots:
            self.n += 1
            safe = "".join(ch if ch.isalnum() or ch in " -_" else "" for ch in name)
            await self.page.screenshot(path=str(self.shots / f"{self.n:02d}_{safe}.png"))

    async def caption(self, html: str | None):
        await self.page.evaluate("h => window.__caption(h)", html)

    async def card(self, html: str | None):
        await self.page.evaluate("h => window.__card(h)", html)

    async def move(self, x: float, y: float, dur: float | None = None):
        dist = ((x - self.x) ** 2 + (y - self.y) ** 2) ** 0.5
        dur = dur if dur is not None else min(1.0, 0.35 + dist / 1400)
        n = max(6, int(dur * 50))
        x0, y0 = self.x, self.y
        for i in range(1, n + 1):
            t = i / n
            e = t * t * (3 - 2 * t)
            await self.page.mouse.move(x0 + (x - x0) * e, y0 + (y - y0) * e)
            await asyncio.sleep(dur / n)
        self.x, self.y = x, y

    async def box(self, sel: str):
        loc = self.page.locator(sel).first
        await loc.wait_for(state="visible", timeout=30000)
        b = await loc.bounding_box()
        if b["y"] < 60 or b["y"] + b["height"] > H - 40:
            await loc.evaluate("e => e.scrollIntoView({behavior: 'smooth', block: 'center'})")
            await asyncio.sleep(0.9)
            b = await loc.bounding_box()
        return b

    async def click(self, sel: str, after: float = 0.4):
        b = await self.box(sel)
        await self.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
        await asyncio.sleep(0.18)
        await self.page.mouse.down()
        await asyncio.sleep(0.07)
        await self.page.mouse.up()
        await asyncio.sleep(after)

    async def drag(self, sel: str, pts: list[tuple[float, float]], seg: float = 0.35):
        """Press at the first point (fractions of the element's box), travel through the rest, release."""
        b = await self.box(sel)
        at = [(b["x"] + b["width"] * fx, b["y"] + b["height"] * fy) for fx, fy in pts]
        await self.move(*at[0])
        await asyncio.sleep(0.2)
        await self.page.mouse.down()
        for x, y in at[1:]:
            await self.move(x, y, seg)
        await asyncio.sleep(0.1)
        await self.page.mouse.up()


def read_time(text: str) -> float:
    """A pop-up held long enough to read: about 15 characters a second, 3.5 to 9 seconds."""
    return max(3.5, min(9.0, 1.2 + len(text) / 15))


async def tour(v: Visitor, errs: list):
    page = v.page
    await v.click('[data-testid="tour-start"]', after=0.8)
    last = None
    for _ in range(40):
        pop = page.locator('[data-testid="tour-pop"]')
        if not await pop.count():
            return
        lines = (await pop.inner_text()).split("\n")
        title = lines[1] if len(lines) > 1 else "?"
        if title == last:
            errs.append(f"tour step {title!r} did not move on")
            return
        last = title
        await v.pause(read_time(" ".join(lines[1:])))
        await v.shot(f"tour_{title}")
        nxt = page.locator('[data-testid="tour-next"]')
        label = (await nxt.inner_text()) if await nxt.count() else ""
        if label in ("Next", "Finish"):
            await v.click('[data-testid="tour-next"]', after=0.9)
        elif title == "Find them all":
            await v.click('[data-testid="auto-btn"]', after=1.2)
        elif title == "Hear it":
            await v.click('[data-testid="listen-btn"]', after=0.6)
            await v.caption("Listen plays these four hours as sound: a higher voltage plays a higher note, so each drop "
                            "is a dip in pitch. <i>(This video is silent.)</i>")
            await v.pause(4.5)
            await v.click('[data-testid="listen-btn"]', after=0.3)       # stop the sound
            await v.caption(None)
        elif title == "Mark a stretch":
            await v.drag('[data-testid="explore-trace"] svg', [(0.30, 0.45), (0.33, 0.47), (0.37, 0.48)])
            await v.pause(0.8)
        elif title == "Take it apart":
            await v.click('[data-testid="analyse-btn"]', after=1.0)
        elif title == "Build your own":
            await v.click('[data-testid="knob-slope_sigma"] button >> nth=2', after=1.4)
        elif title == "Run it everywhere":
            await v.click('[data-testid="run-btn"]', after=1.2)
        elif title == "People decide":
            await v.click('[data-testid="judge-btn"]', after=1.2)
        elif title == "Your verdict":
            for vote in ("v-yes", "v-no", "v-yes", "v-yes", "v-unsure"):
                await v.pause(1.6)
                await v.click(f'[data-testid="{vote}"]', after=0.4)
            await v.pause(1.0)
        elif title == "The Library":
            await v.click('[data-testid^="fam-"] >> nth=0', after=1.2)
        elif title == "More like these":
            await v.click('[data-testid="family-seed"]', after=0.5)
            await page.wait_for_selector('[data-testid="seed-summary"]', timeout=60000)
            await v.pause(0.8)
        else:
            errs.append(f"tour step {title!r} waits for something this recorder does not know: skipped")
            await v.click('[data-testid="tour-next"]', after=0.9)
        # the next pop-up (often on the next page) before reading it
        for _ in range(60):
            p2 = page.locator('[data-testid="tour-pop"]')
            if not await p2.count() or (await p2.inner_text()).split("\n")[1:2] != [title]:
                break
            await asyncio.sleep(0.25)
        await v.pause(0.6)
    errs.append("the tour did not end in 40 steps")


async def extras(v: Visitor):
    page = v.page
    # the tour's last step points at Draw: draw a fall and a slow climb, and search for it
    await v.click('[data-testid="seed-draw"]', after=0.8)
    await v.caption("Draw any shape: here a sharp fall and a slow climb back.")
    await v.drag('[data-testid="sketch-pad"] svg', [(0.05, 0.25), (0.30, 0.25), (0.40, 0.84), (0.55, 0.70),
                                                    (0.75, 0.48), (0.95, 0.34)], seg=0.45)
    await v.pause(1.0)
    await v.click('[data-testid="sketch-search"]', after=0.3)
    await page.wait_for_selector('[data-testid="seed-verdict"]', timeout=60000)
    await v.caption("Every recording searched for the drawing, and checked against chance.")
    await v.pause(1.2)
    await v.shot("drawn")
    b = await v.box('[data-testid="seed-verdict"]')
    await v.move(b["x"] + b["width"] * 0.6, b["y"] + b["height"] / 2)
    await v.pause(5.0)
    # the machine beside the researcher
    await v.caption(None)
    await v.click('[data-testid="stop-explore"]', after=0.5)
    await page.wait_for_selector('[data-testid="explore-trace"] svg', timeout=30000)
    await v.pause(1.0)
    if not await page.locator('[data-testid="auto-count"]').count():
        await v.click('[data-testid="auto-btn"]', after=1.0)
    await v.click('[data-testid="lib-btn"]', after=0.5)
    await page.wait_for_selector('[data-testid="lib-legend"]', timeout=30000)
    await v.caption("Machine and researcher side by side: Auto-detect's drops along the top, "
                    "the drops the researcher accepted along the bottom.")
    await v.pause(1.0)
    await v.shot("machine_vs_researcher")
    await v.pause(6.0)
    # inside a long train of drops
    await v.caption(None)
    await v.click('[data-testid="stop-library"]', after=0.5)
    await page.wait_for_selector('[data-testid^="fam-"]', timeout=30000)
    await v.pause(1.2)
    await v.click('[data-testid^="train-inside-"] >> nth=0', after=0.3)
    await page.wait_for_selector('[data-testid^="train-detail-"]', timeout=30000)
    await v.pause(1.2)
    await v.caption("Inside the lion's mane heartbeat: thin and wide drops take turns, "
                    "more often than a shuffled order would.")
    await v.shot("train")
    await v.pause(6.0)
    # how regular each beat is
    await v.caption(None)
    await v.click('[data-testid="stop-stats"]', after=0.5)
    await page.wait_for_selector('[data-testid="stats-grid"]', timeout=30000)
    await v.pause(1.2)
    await v.box('[data-testid="regularity"]')
    await v.caption("How regular is each mushroom's beat? 0 ticks like a clock, 1 is random like rain, "
                    "2 and above comes in bursts.")
    await v.shot("regularity")
    await v.pause(7.0)
    await v.caption(None)


async def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--url", required=True, help="one standalone station, e.g. http://127.0.0.1:8963")
    ap.add_argument("--out", help="the MP4 to write")
    ap.add_argument("--shots", help="a dry run: screenshots into this folder, no video")
    ap.add_argument("--frames", help="keep the frames here (default: a temp folder, removed)")
    ap.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or "ffmpeg")
    a = ap.parse_args()
    if not (a.out or a.shots):
        ap.error("--out or --shots")
    shots = Path(a.shots) if a.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    frames_dir = Path(a.frames) if a.frames else Path(tempfile.mkdtemp(prefix="mw_frames_"))
    frames_dir.mkdir(parents=True, exist_ok=True)
    errs: list[str] = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=[f"--force-device-scale-factor={SCALE}", f"--window-size={W},{H}"])
        ctx = await browser.new_context(no_viewport=True)
        await ctx.add_init_script(OVERLAY_JS)
        page = await ctx.new_page()
        page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
        page.on("response", lambda r: errs.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        # a clean visitor every take: the station keeps runs and verdicts between visits
        r = await ctx.request.post(a.url.rstrip("/") + "/api/demo/start-over", data={"token": None})
        if not r.ok:
            errs.append(f"start-over: {r.status}")
        await page.goto(a.url)
        await page.wait_for_selector('[data-testid="tour-start"]')
        await page.wait_for_timeout(1500)                    # fonts and the welcome page settle before frame one
        v = Visitor(page, shots)
        cast = Screencast(page, frames_dir)
        await v.card("<h1>MycoWave</h1><p>Finding the electrical events in living fungi:<br>"
                     "a walk through the NeurIPS booth demo</p>"
                     "<p class='small'>a silent walk-through · pause it anywhere</p>")
        await v.pause(1.0)                                   # the video opens on the title, already faded in
        if not shots:
            await cast.start()
        await v.pause(4.0)
        await v.card(None)
        await v.pause(1.0)
        await v.caption("Four recordings, three species, sixteen electrodes, a day each. "
                        "The demo's own guided tour explains each step.")
        await v.shot("welcome")
        await v.pause(4.5)
        await v.caption(None)
        await tour(v, errs)
        await extras(v)
        if await page.locator('[data-testid="render-error"]').count():
            errs.append("a red error card on the page")
        await v.card("<h1>MycoWave</h1><p>Try it yourself: unzip <b>MycoWave demo.zip</b> and follow "
                     "<b>Read me first.txt</b>.</p><p class='small'>One computer, nothing sent anywhere.</p>")
        await v.pause(5.0)
        end = await cast.stop() if not shots else time.time()
        await browser.close()
    if errs:
        print("problems while recording:", *errs, sep="\n  ")
    if not shots:
        print(f"{len(cast.frames)} frames over {end - cast.frames[0][0]:.1f} s; encoding ...")
        encode(cast.frames, end, Path(a.out), a.ffmpeg)
        print(f"{a.out}: {Path(a.out).stat().st_size / 1e6:.1f} MB")
        if not a.frames:
            shutil.rmtree(frames_dir, ignore_errors=True)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    asyncio.run(main())
