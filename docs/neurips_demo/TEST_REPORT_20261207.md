# NeurIPS demo: test report (7 Dec 2026)

## In plain words

I tried to break the booth demo the way visitors, the venue and the laptop could, and timed every step on slow
devices. Think of it as a dress rehearsal with a stopwatch and a heckler.

- **14 things broke or misled.** 13 are fixed and checked again. The 14th is the laptop's memory: on a laptop short of
  RAM the live search slows down. The cure is to close other programs at the booth.
- **The 3-second rule now holds everywhere.** Every step of a full visit stays under 3 s on every profile measured. The
  slowest profile is an old tablet on crowded Wi-Fi; its worst step is the first page, at 2.3 s. Before the fixes, the
  Library took 4.4 s there and the first page 3.8 s.
- **Five choices about the demo's story** (end of this report). The most important: the tour's "better than chance"
  moment showed an amber **1.7-1.8×**, right after it promised "a wide margin". **You chose D1-D4 the same day, and
  they are done:** the tour now reaches a green 6.4×. D5 (the researcher's drops in Explore) is still open.

Every check can be run again before the booth:

```powershell
cd C:\Users\mmebr\Documents\CNN-neurips
& "C:\ProgramData\anaconda3\python.exe" scripts\neurips_demo\probe.py
```

The probe needs the demo running (`neurips-demo` in the launch list, or the README's command). With no arguments it
runs everything except the slow `idle` and `memory` sections; `--only idle,memory` adds them. It frees the stations it
uses, and writes its screens and `probe.json` under `DATA/neurips_demo/probe/`. `walk.py --visitors 6 --stress` and
`walk.py --tour` still walk the happy path.

## What was tested

| Area | What was done |
|---|---|
| Every route | All 8 stops, the welcome page and nonsense routes, each opened cold as a shared link or a reload would |
| History | Back and forward through all 8 stops; a reload after going back |
| Rapid input | 24 rail clicks in under a second, Auto-detect ×11, knob spam, a double-click on Run and on a verdict, Start over twice |
| Marking | A click, a reverse drag, a drag past the end of the day, a tiny drag, the whole day; the overview dragged off the end; switching recording with a stretch marked |
| The tour | Wandering off mid-tour, reloading mid-tour, ending and restarting, starting it from another recording, Start over mid-tour |
| Two tabs, one copy | One tab's Start over seen by the other; the operator resetting a copy while it is in use |
| Network | The Wi-Fi dropping mid-visit, then coming back |
| Screens | Resizing; a phone (390 px); a tablet held sideways (1180 px) and upright (820 px), with finger drags and taps |
| Load times | A full visit, cold, under four profiles (CPU slowed and network shaped in Chromium) |
| Crashes | A station killed mid-visit; the search helper killed mid-search; a free station dying just as someone taps Start |
| Long sessions | One visitor reading all 1,728 stored results and every cleaned trace; a tab left open for minutes |
| The API | 90 crafted requests: bad ids, ranges, bodies, tokens and path tricks |
| Stories | Four visitor stories at tablet size, screen by screen (below) |

## What broke, and what was done

| # | What a visitor or the booth would see | Cause | Now |
|---|---|---|---|
| 1 | A tablet left on the demo **never freed its copy**: the next person would inherit the last one's session, and copies would run out. | The page's once-a-minute check counted as "input", so the 10-minute idle clock went back to 0 every minute. | The check no longer counts as input; the clock now runs to the 10-minute reset. Test added. |
| 2 | On an **upright iPad and on phones the page scrolled sideways**, and the tour's card fell off a phone screen. | The demo inherited the main site's 1024 px minimum page width. | Removed for the demo: an upright iPad gets a clean single column ([screen](test_20261207/ipad_upright_explore.png)). |
| 3 | The **13 strictest settings said "no null drawn"** in grey: the best possible result looked like an error. | Noise copies that find nothing gave no ratio, shown as if no noise copies existed. | Now reads "none on noise copies", in green. |
| 4 | **Dragging past the end of the day** marked time that does not exist; "Find more like this" then failed. | The mark was not held to the visible window. | Marks stop at the edge of what is on screen. |
| 5 | **Back from an opened match searched the match** instead of showing your results. | Opening a match made it your marked stretch, and the Seed page searched the marked stretch. | The searched stretch is kept apart; Back shows the same page, instantly ([screen](test_20261207/tablet_seed_results.png)). |
| 6 | The tour started from "?" on another recording **talked about lion's mane CH14 over split gill**. | The tour assumed the lion's mane start. | "?" starts the tour on its own recording. |
| 7 | **Start over during the tour** left the tour's card on screen. | The card was not told. | It closes. |
| 8 | A visitor whose copy was reset saw **"this station has been handed to someone else" errors for up to 15 s** before being told. | The "moved on" check runs at most every 15 s. | A refused save now brings up "This copy has moved on" at once. |
| 9 | A Wi-Fi drop showed **"Failed to fetch"**. | The browser's own message. | "Can't reach the demo right now. Check the Wi-Fi, then try again." Every page recovers when the Wi-Fi does ([screen](test_20261207/offline_message.png)). |
| 10 | The **first live search after starting the demo took 7.8 s**. | The search helper loaded the core's search code only when first asked. | Loaded at start: the first search takes 0.8-1.2 s. |
| 11 | A station dying just as someone tapped **Start gave them "Internal Server Error"**. | The hub handed out the station without checking. | The hub skips a dead station and hands out the next. Test added. |
| 12 | The **search helper restarting gave a bare error**. | Not caught. | "The search is restarting: try again in a few seconds"; it is back in about 10 s. |
| 13 | **Old tablet on crowded Wi-Fi: first page 3.8 s, Library 4.4 s.** | 0.5-1.3 MB of uncompressed JSON; the Library also downloaded every seed's matches just to know which family has a seed. | Compression (3-6x smaller), a 1 KB seed list for the Library, and the next stops' small answers fetched in the background. Now 2.3 s and 1.1 s. Tests added. |
| 14 | On a **phone the front page was 670 px wide** on a 390 px screen. | The wave drawing had no width. | Fits ([before](test_20261207/phone_hub_before.png), [after](test_20261207/phone_hub_after.png)). |

Small fixes made on the way:

- **Fingers:** a tap now picks the nearest drop within a fingertip (14 px, was 4 px), and the hints say "tap".
- **Short stretches** read "8:00:00 - 8:00:06" instead of "8:00 - 8:00".
- **Start-up:** the front page says "Starting up…" instead of "0 of 6 copies free" while the stations start.
- **A malformed request** (a span that is not a pair) gets a 400 instead of a 500. The pages never send one.

## Load times: the 3-second rule

A full visit, from a cold browser, with the CPU slowed and the network shaped in Chromium. The tablet profiles stand
in for a mid-range tablet (4× slower than this laptop) and an old one (6×). A visit is the hub, the welcome page,
Explore, Auto-detect, Analyse, Build, a knob, Discovery, Judge, the Library, a family, the seed shelf, a seed,
Statistics, another recording, and a live search.

| Profile | Before: worst steps | After: worst steps |
|---|---|---|
| This laptop | live search 1.4 s | live search 1.4 s; everything else under 0.9 s |
| Tablet, good hotspot (20 Mbit/s, 20 ms) | live search 1.6 s, Library 0.9 s | live search 2.1 s, first page 1.2 s, seed shelf 1.0 s |
| Tablet, busy Wi-Fi (4 Mbit/s, 80 ms) | **Library 2.5 s**, first page 2.1 s | live search 1.9 s, first page 1.6 s, seed shelf 1.5 s, Library 0.9 s |
| Old tablet, busy Wi-Fi (2 Mbit/s, 150 ms) | **Library 4.4 s, first page 3.8 s** | first page 2.3 s, live search 2.3 s, seed shelf 2.1 s, Library 1.1 s |

What can still pass 3 seconds, and what to do:

- **The live search on a laptop short of memory.** With 0.5 GB free (today, with other programs open), Windows had
  moved part of the search helper's 434 MB to disk. A live search took 3.4 s after a quiet spell and 2 s straight
  after. With 1.5 GB free it took 0.65-1.2 s. **At the booth: close the browsers, chat apps and other sessions, and
  keep at least 3 GB free.** Check Task Manager › Performance › Memory before opening the doors.
- **Six visitors pressing "Find more like this" in the same second.** Each search waits for the others: about 1.4 s
  each on the server. In the six-visitor walk, with six browsers also drawing on this same laptop, they took up to
  4.5 s. At a booth the visitors' own devices do the drawing, and six presses in one second are rare.
- **A crash.** A station is back in 7-10 s. Its visitor sees a loading placeholder, then their copy, runs and verdicts
  intact. The search helper is back in about 10 s.

## Robustness (all checked twice: before and after the fixes)

- **Crashes:** a station killed mid-visit restarts in 7-10 s and its visitor keeps their copy. The search helper
  restarts in about 10 s, and the retry answers in 1-2 s.
- **Memory:** a visitor who reads all 1,728 stored results and every cleaned trace takes one station from 20 to 53 MB.
  Nothing grows without bound.
- **Double clicks:** a double-click on a verdict records one verdict, not two. A double Run, 24 rail clicks in a second
  and Auto-detect pressed 11 times leave no error and the right state.
- **Two tabs of one copy:** one tab's Start over sends the other back to the welcome page.
- **Every route** opens cold, and nonsense routes fall back to the welcome page.
- **The API** refuses 89 of 90 crafted requests as it should. The 90th, an empty range, is refused correctly too; the
  probe expected otherwise. Path tricks reach nothing outside the demo.

## Visitor stories: how intuitive, how visual

Each story was walked on a tablet held sideways (1180 x 820, touch), screen by screen.

**1. The 30-second visitor (QR, welcome, the first tour steps).** Strong. The welcome screen says what MycoWave does in
one sentence and shows the four recordings' days as small traces. The first tour step lands on the CH14 "heartbeat"
with the trace spotlighted ([screen](test_20261207/tablet_tour_step1.png)). Auto-detect then paints 341 drops. That is
the most striking image in the demo, and it comes in the first 20 seconds.

**2. The free explorer (Explore, a drop, "Find more like this", a match).** Works and is visual. Tapping a drawn drop
marks it and offers both next steps ([screen](test_20261207/tablet_tap_a_drop.png)). Its search found 35 matches
closer than chance, 10 of them in split gill, another lab's mushroom. Two frictions:

- **Dragging rarely gives a searchable stretch.** At the default 4-hour view a casual drag is 7-12 minutes, and "Find
  more like this" needs 5 minutes or less. The button greys out, with a hint to mark less.
- **The pictures sit under the statistics.** The matching waveforms, the most visual answer, are below the fold, under
  the distance histogram ([screen](test_20261207/tablet_seed_results.png)).

**3. The machine-learning visitor (Build, Discovery, Judge).** The builder is clear: three numbered steps, each with its
picture, and every knob answers at once. The story falters on the first result. The thesis drop detector at its own
defaults scores a red **1.3× chance**: 147 events, against 114 on the noise copies
([screen](test_20261207/tablet_discovery_thesis_default.png)). The noise threshold beside it scores "over 100×"
([screen](test_20261207/tablet_discovery_noise_threshold.png)). Two things blur it:

- **Unlabelled numbers.** The rows read "19 / 9", and nothing says the 9 is what the noise copies found.
- **One pooled figure.** The single ratio mixes recordings where the detector works (lion's mane about 5×, chocolate
  oyster about 60×) with ones where it does not (oyster about 1.1×, split gill 0.7×).

Judge five's summary (your yes-count and your agreement with the researcher, row by row) reads well.

**4. The biologist (Library, a family, its seed, Statistics).** The Library is the most "museum-like" stop: families of
drops drawn at their own size, and trains as strips. "More like these" from a family whose own seed beats chance in
fewer than 3 places now says "0 matches closer than chance" (it used to open an empty page). Opening the CH14 train
shows a striking 20-hour heartbeat, but nothing marks which drops are the train's: Auto-detect is off and the Library's
drops are not drawn ([screen](test_20261207/tablet_train_opened.png)). Statistics reads well with four columns on a
tablet held sideways, and becomes one column held upright.

## Your decisions (the story the demo tells)

**Done the same day (7 Dec), after your yes to D1-D4.** Checked with the probe (27 of 27 checks, every load-time
profile under 3 s), six visitors at once, the tour, and a tablet walk:

- **D1:** the tour's knob step spotlights the steepness gate and suggests 12σ. Its Discovery step then shows **6.4×
  chance**, in green.
- **D2:** each recording in Discovery carries its own "× chance" badge. The rows read "found / on noise" and "when,
  over the 24 h". For the thesis defaults: lion's mane 5.1×, oyster 1.1×, chocolate oyster 60×, split gill "no better
  than chance".
- **D3:** the Seed page shows the matching waveforms first, then the distance histogram, with a line on what the
  colours mean.
- **D4:** "Find more like this" works from any stretch, with a hint saying what is searched:
  - A stretch over 5 minutes searches its deepest Auto-detect drop, or its middle 5 minutes if it has none. A
    24-minute drag found 25 matches closer than chance.
  - A stretch under 30 s is widened to 30 s. A 6-second drag found 26; before, it found none.
- **Also fixed while checking D1:** every stop now opens at its top. "Run it on all 16 channels" at the foot of Build
  used to open Discovery scrolled past its headline result. The tour's card no longer flashes above the screen while
  the page scrolls.

D5 is still open.

**D1. The tour's "better than chance" moment.**

*Plain version:* the tour's Discovery stop says "Real events should beat chance by a wide margin". Then it shows the
visitor's detector at **1.7-1.8× chance**, in amber. It is like a magician announcing a grand finale and pulling out a
small rabbit. It happens because the tour tells the visitor to change the letter length ("try 5 s letters"), and at
the 8σ steepness gate every letter length stays near chance on split gill and oyster. At 12σ the same detector scores
6-40×.

- **(a)** The tour's knob step suggests the 12σ steepness gate instead: one click, about 6× chance (green).
- **(b)** Also start the builder at 98 s letters and 12σ, so a visitor who skips the tour sees green first. The
  "Thesis drop detector" reference row keeps the thesis defaults.
- **(c)** Leave it: the amber number is honest.

**Recommendation: (a).** It keeps the honest reference row, and the tour's promise matches what it shows.

**D2. One pooled ratio hides where a detector works.** Show "×chance" per recording in each Discovery block, and label
the rows "found / on noise copies". **Recommendation: yes** (small).

**D3. On the Seed page, put the matching waveforms above the distance histogram.** The gallery is the answer people
understand; the histogram explains it. **Recommendation: yes** (small).

**D4. Make "Find more like this" reachable from a drag.**

- When the marked stretch is over 5 minutes, offer "search its first 5 minutes" instead of greying out.
- Pad a tapped drop to at least 30 s: seeds under about 12 s almost never beat chance.

**Recommendation: yes** (small).

**D5. Show the researcher's accepted drops in Explore.** Add an "Accepted drops" switch beside Auto-detect, on
automatically when a train or drop is opened from the Library, drawn in green. A visitor could then compare the
machine's purple with the human's green. **Recommendation: yes if there is time** (a day's work, the biggest of the
five).

## Not tested

- **Real devices:** iPad Safari and Android Chrome. Only Chromium with touch emulation was used; WebKit is not
  installed, and installing it would change the shared environment.
- **The booth's radio:** a real hotspot with six real devices and the venue's interference.
- **A full day of running:** heat, battery, and Windows updates.
- **Screen readers and keyboard-only use.**
