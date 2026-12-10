# MycoWave at NeurIPS: the booth demo

## In plain words

This is a small, fast copy of MycoWave built for strangers at a booth. Think of it as a museum exhibit rather than
the workshop.

- It holds four recordings of three species: lion's mane, oyster, chocolate oyster (a strain of oyster) and split
  gill. Each is one day of four electrodes, 16 electrodes in all.
- Every answer a visitor can ask for was worked out in advance, overnight, so every click answers at once.
- Each visitor's device gets its own private copy (a "station"). What one person builds never appears on another's
  screen.
- Visitors join by scanning a QR code on the booth laptop's screen. Their laptop or tablet then talks to the booth
  laptop over the laptop's own Wi-Fi hotspot. Nothing needs the internet.

The choices behind it are in [DECISIONS.md](DECISIONS.md).

## Starting it at the booth

1. **Turn on the hotspot.**
   - Windows Settings › Network & internet › Mobile hotspot › On.
   - Note its network name and password: visitors need them before the QR code can work.
   - The laptop's address on its own hotspot is normally `192.168.137.1`.
2. **Start the demo** from a terminal in the demo checkout:

       cd C:\Users\mmebr\Documents\CNN-neurips
       ..\CNN\webui\.venv\Scripts\python.exe webui\server\demo_launch.py --stations 6 --port 8900 --public-url http://192.168.137.1:8900/

   It prints the addresses and the operator page's link. Leave the terminal open; Ctrl+C stops everything.
3. **Open `http://127.0.0.1:8900/`** in a browser on the laptop and put it full screen. That page is the front door:
   it carries the QR code and a big "Start the demo" button for whoever uses the laptop itself.
4. **First time on a new network only:** Windows Firewall asks whether Python may accept connections. Allow it on
   private networks; without that, the QR code works for nobody but the laptop. To do it by hand, as administrator:

       New-NetFirewallRule -DisplayName "MycoWave demo" -Direction Inbound -Protocol TCP -LocalPort 8900-8906 -Action Allow -Profile Private

   (Claude did not change the firewall. It is a security setting, so it is yours to change.)

## During the day

| What | How |
|---|---|
| See which stations are in use | `http://127.0.0.1:8900/admin?key=<key>`: the launcher prints the key, or pass `--admin-key` |
| Free a station by hand | the Reset button on the operator page |
| A visitor walks away | their station resets itself after 10 minutes with no clicks |
| A visitor wants a clean slate | "Start over", bottom left of every page |
| All six stations in use | the next visitor sees "busy"; that page retries by itself every 10 s |
| A station crashes | the launcher starts it again within seconds; its visitor keeps their copy |
| The guided tour | starts from the welcome page ("Take the 3-minute tour"), or "? Tour" in the rail |

The laptop has 14 GB of memory. Close Opera, Chrome, chat apps and other Claude sessions before the session: the six
stations plus the seed worker need about 1.5 GB. **Keep at least 3 GB free** (Task Manager › Performance › Memory).
When memory runs short, Windows moves part of the search helper to disk, and a live search takes 2-3.4 s instead of
0.7-1.2 s (test report of 7 Dec).

## What a visitor can do

The eight stops, in the rail on the left:

1. **Explore** one electrode's 24 hours. Auto-detect draws every drop it finds (the 24 Nov drop pool, v4). Drag to
   mark a stretch. **Listen** plays the view in Dwij's MycoKit sound: a higher voltage plays a higher note, so each
   drop is a dip in pitch (4 hours in 40 s; DECISIONS.md, 10 Dec). **Show accepted drops**
   puts the researcher's accepted drops (along the bottom) under Auto-detect's (along the top), with how well they
   agree on that electrode.
2. **Analyse** the stretch: the thesis drop detector, step by step (raw → cleaned → events → their shapes).
3. **Build** your own detector: three slots with notched knobs, 108 settings in all, each one pre-computed.
4. **Discovery:** your detector on all 16 electrodes, against chance (10 noise copies of each), pooled and per
   recording, beside three detectors you prepared.
5. **Judge five** of the detections. Each counts as yes, no or not sure, and is compared with your verdicts where you
   judged the same stretch.
6. **Library:** your accepted drops in these recordings, in shape families, and the trains they form. A train of ten
   or more opens ("look inside") to its rhythm. CH14's thin and wide drops take turns, and its Listen button plays
   the train in the same sound as Explore.
7. **Seed search:** a shelf of seeds searched in advance, plus any stretch a visitor marks, searched live. A stretch
   over 5 minutes is searched by its deepest drop (or its middle 5 minutes), and one under 30 s is widened to 30 s.
   **Draw a shape** (the first card) searches any curve a visitor draws, live, and says which mushrooms make it.
   **Shapes with names** (under the shelf, 10 Dec): the lab catalogue's named shapes (sharkfin, crested wave, furry
   caterpillar, halfdome, and three to listen to), each with Dwij's graph and sound from his MycoKit listen pages.
   "Find more like this" shows the single shape searched over all 16 electrodes.
8. **Spike statistics:** the four recordings side by side. It opens with how regular each one's beat is, from
   clockwork to bursts. Then rate, gaps (CV, LV), depth against width, every event at its own size, the
   steepest-slope rose.

The welcome screen has three shortcuts for a visitor in a hurry: hear a mushroom's heartbeat, draw a shape, and the
heartbeat's two kinds of beat. Why these five were added, and what they found, is in
[DECISIONS.md](DECISIONS.md) (7 Dec).

## Rebuilding the data (only if the choices change)

Run everything from the demo checkout, in order. The scripts read the real `DATA/` read only and write only under
`DATA/neurips_demo/`:

    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/build_slices.py
    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/precompute_chains.py --workers 3
    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/precompute_extras.py
    ../CNN/webui/.venv/Scripts/python.exe scripts/neurips_demo/precompute_summaries.py
    ../CNN/webui/.venv/Scripts/python.exe scripts/neurips_demo/precompute_named.py
    cd webui/client && npm run build:neurips

What to change, and where:

- The datasets, windows and builder menu are in `scripts/neurips_demo/demo_config.py`.
- The chain grid takes about 1.5 hours on three workers; the other stages take minutes.
- **Adding a dataset** (as chocolate oyster was on 26 Nov): add it to `DATASETS` where the pages should show it, and
  at the END of `SLICE_ID_ORDER`. The slices already computed keep their numbers, so only the new ones need the grid:
  run `build_slices.py`, then `precompute_chains.py --slices <the new ids>`, then the remaining steps above.
  `build_slices.py` prints the ids. Four 2 Hz slices took about 20 minutes on three workers plus three helpers
  (`--group <look>_w<window> --reverse --worker-base <n>`).
- Check the result by walking it:

      "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/walk.py --visitors 6

  Use `--tour` to follow the guided tour instead. It fails on any console error, red card or failed request.

## Moving it to another laptop

Copy the whole `CNN-neurips` folder. It has no junctions, so a plain copy works. The other laptop then needs Python
with the packages of `webui/.venv` (fastapi, uvicorn, httpx, numpy, stumpy) and the built `webui/client/dist-neurips`.
It does not need the real `DATA/`: everything the demo reads is in `DATA/neurips_demo/`.

| Folder | Size |
|---|---|
| `DATA/neurips_demo/store` | 161 MB |
| `DATA/neurips_demo/slices` | 16 MB |

## Dwij's sound and shapes with names: how they were checked (2026-12-10)

- **Unit tests:** `tests/test_neurips_demo_sound.py` (6) runs the sound module under Node. Its last test plays Dwij's
  single-sharkfin stretch and lands on 97.6% of the 336 notes his clip settles on. The demo's server tests (26, with
  the sound points and the shapes file), the rhythm tests, the take-home tests and `tests/test_import_boundaries.py`
  pass. The client type-checks and builds.
- **The walk** now also starts and stops a train's Listen, plays Dwij's single-sharkfin clip until its playhead
  moves, opens that shape's search, and opens Stegosaurus, which says why it cannot be searched. 43 steps, no console
  error, failed request or red card. The tour walk passes, and its Hear-it step plays 4 h in 40 s.
- **His MP3s stream:** a station answers a byte-range request with 206 and never gzips audio, which Safari needs.
- The video (`record_tour.py`) was not re-recorded: the one sent on 8 Dec still shows the old Listen caption.

## A copy for one person: the take-home zip and the tour video (2026-12-08)

**In plain words.** The booth is a small lending library: one laptop hands out private copies to six visitors at
once. The take-home zip is one of those copies, boxed up to post. Someone unzips it and double-clicks a file, and the
demo opens in their own browser, served by their own computer. There is no QR code and no hotspot, and nothing is sent
anywhere. The video is the same walk filmed: five silent minutes of the guided tour, for someone who will not run it.

**Build the zip** from the demo checkout. Build the client into a folder of its own, so the booth's `dist-neurips` is
left alone, then pack:

    cd webui/client && npx vite build --mode neurips --outDir <scratch>/dist-neurips-pack && cd ../..
    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/make_take_home.py --out "<folder>/MycoWave demo.zip" --dist <scratch>/dist-neurips-pack

The zip holds one folder, `MycoWave demo/`:

- **The starters:** `Read me first.txt` and two double-click starters, one for Windows and one for a Mac.
- **`app/`:** the station unedited, the built client, the whole store, and the 16 slices the store names.
- **One function from the core:** the cut the live search uses, copied alone. The build checks it against the core on
  500 random cases.

The 8 Dec build is 2,220 files, 180 MB unpacked, 94 MB zipped. `app/BUILD.txt` names the commit it came from.

**What the person needs:** Python 3.10 or newer. A starter finds one (`py`, `python`, `python3`, or a python.org,
Homebrew or Anaconda install). If that Python lacks numpy, scipy, fastapi or uvicorn, the first start makes a private
environment in `app/.venv` and installs all four there. That takes a few minutes and needs the internet, and the
person's own Python is not changed. Deleting the folder removes everything.

**Record the video:** start an unpacked copy on a port of its own, then run the recorder (Playwright and ffmpeg):

    "<unpacked>/MycoWave demo/app/start_demo.py" --no-browser --port 8963      # with webui/.venv's python
    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/record_tour.py --url http://127.0.0.1:8963 --out "<folder>/MycoWave demo - tour.mp4"

`--shots <folder>` instead of `--out` is a dry run that saves screenshots and no video. The recorder's video has:

- a title card;
- the guided tour's 18 steps, each pop-up held for its reading time;
- four extras with captions: draw a shape, the machine's drops beside the researcher's, inside the CH14 train, and
  how regular each beat is;
- an end card.

The recorder fails on any console error, failed request or red card; the 8 Dec take (5:06 at 1920x1200, H.264) had
none.

**The video as sent has no title card.** The researcher had it cut, so the video opens on the welcome page. The cut
drops the take's first 144 frames: 4.8 s, the first frame with the card fully faded. It then re-encodes, and the
result matches the take frame for frame (PSNR 59.5 dB on average, 49 dB at the worst). The sent video is 5:02 and
13.5 MB:

    ffmpeg -i "<take>.mp4" -vf "trim=start_frame=144,setpts=PTS-STARTPTS" -an -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -colorspace bt709 -color_range tv -movflags +faststart "MycoWave demo - tour.mp4"

**How the zip was checked (8 Dec):**

- **Unit tests:** `tests/test_webui_neurips_take_home.py` passes (5 tests, with webui/.venv), as does
  `tests/test_import_boundaries.py`. The tests build a pack from a fake demo folder, start the unpacked copy and
  search a drawn shape.
- **On Windows:**
  - Unpacked with PowerShell's `Expand-Archive` into a path with spaces, and started by the `.bat`.
  - A first start with no internet made the private environment. It then said the install had failed and paused,
    rather than vanishing.
  - With the packages in place, every page answered from the real store, including a drawn-shape search (0.8 s) and
    a live search (0.9 s).
- **Python 3.11:** the starter runs up to the package check, and every `.py` in the pack compiles.
- **Linux (WSL):** the Mac starter unpacks as executable, finds `python3` and runs end to end.

**Not checked:**

- a real Mac (Gatekeeper's "unidentified developer" warning, and Archive Utility);
- a real first-start download from PyPI;
- Python 3.10 itself (this laptop has 3.11 and newer).

## How it was checked again (2026-11-26, with chocolate oyster)

- **Unit tests** (the 14 above) and `tests/test_import_boundaries.py` pass. The client type-checks and builds.
- **Six visitors at once** (`walk.py --visitors 6 --stress`): 33 steps each, a median of 0.06-0.09 s per step, with no
  console error, failed request or red card. The walk now visits every recording in Explore. It also opens a
  family whose seed is not on the shelf; that used to show an empty Seed page. Busy page and operator reset as
  before.
- **The guided tour** ran through all 16 steps. One visitor walking every stop at desktop size (1440x900), and again
  at tablet size (`--size 1180x820`), took a median of 0.04-0.06 s per step, with nothing over 1 s.
- **Live seed search** searches 16 electrodes now. It takes 0.5-0.6 s alone, about 0.9 s with three at once and about
  1.4 s with six at once (server side). The six-visitor walk sends all six live searches in the same second, with six
  browsers drawing on this laptop as well; there a live search took up to 5.5 s.

## How the new features were checked (2026-12-07)

- **Unit tests:** the demo's 23 (drawing search, agreement, among the rest), the 5 rhythm tests
  (`tests/test_neurips_demo_rhythm.py`) and `tests/test_import_boundaries.py` pass. The client type-checks and builds.
- **The probe** (`probe.py` without the crash section): 27 checks pass, none found anything. The slowest load is the
  first screen on an old tablet over busy Wi-Fi, at 2.3 s; everything else is under 1.5 s.
- **Six visitors at once** (`walk.py --visitors 6 --stress`). The walk now also shows the researcher's drops, presses
  Listen, opens a train's rhythm and searches a shape drawn by hand. Each visitor ran 38 steps with a median of
  0.07-0.09 s and no console error, failed request or red card. A drawn shape searched while all six search answers
  in under 1.9 s.
- **The tour** ran all 18 steps at desktop and tablet size.
- **Each new screen was looked at** in screenshots at tablet size, and its sentences read back:
  - **Hear it** plays 4 h in 16 s, with the playhead moving.
  - **The agreement** on CH14 (93%), oyster CH6 (35%) and split gill CH4 (one long drop, seven accepted).
  - **A preset wave** gives "Only split gill makes this shape".
  - **The CH14 train** reads as two kinds that take turns.
  - **The regularity scale** follows both sources.

## Before the booth: the edge-case probe (since 2026-12-07)

`scripts/neurips_demo/probe.py` pushes on every edge the happy-path walk does not. It covers cold links, history,
fast input, marking at the edges, tour detours, two tabs, operator resets, a Wi-Fi drop, phones and tablets with touch,
load times under four tablet and hotspot profiles, crashes, and an idle tab. Run it with the demo up and **never with
visitors on**: it resets every station, and its crash section kills a station and the search helper on purpose (the
launcher restarts them):

    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/probe.py             # everything but idle and memory
    "/c/ProgramData/anaconda3/python.exe" scripts/neurips_demo/probe.py --only idle,memory

What it found on 7 Dec, what was fixed, the load times before and after, and five open choices about the demo's
story are in [TEST_REPORT_20261207.md](TEST_REPORT_20261207.md).

## How it was checked (2026-11-25 night)

- **Unit tests:** `tests/test_webui_neurips_demo.py`, 14 tests, with webui/.venv. They cover the station's reads and
  its claim guard, the stable quiz, a restart that keeps its visitor, the live-seed limits and the batched snippets.
  They also check the hub's hand-out, return, busy page and idle hand-on, the QR code (decoded by OpenCV), and that
  the live search returns the core's matches. `tests/test_import_boundaries.py` passes.
- **Six visitors at once** on the six-station launch (`walk.py --visitors 6 --stress`): each got their own station.
  Each did 26 steps with a median of 0.07-0.12 s per step, with no console error, failed request or red card. A
  seventh visitor got the busy page, and an operator reset made the old tab say its copy had moved on.
- **The guided tour** ran through all 16 steps. One visitor walking every stop took a median of 0.05 s per step,
  with nothing over 1 s.
- **Live seed search** takes 0.32-0.38 s alone and 0.44 s with three at once (server side).
- **The normal site build** (`npm run build`) is unchanged and carries no demo code.

Screens from the walks are in [screens/](screens/).
