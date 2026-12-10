# NeurIPS demo site: decisions (2026-11-25)

The researcher set the brief on 2026-11-25. Two grilling rounds followed. Round 1 was answered in full. For round 2,
the researcher wrote "I accept all recs for round 2, I am AFK, continue with the build", so every round-2 line below is
the recommendation, taken as accepted. **Read round 2 first when you are back.** Anything here can be changed in the
morning; the build is designed so that most of these are one config edit. **Since 26 Nov the demo has a fourth recording,
chocolate oyster** (the last section); where an earlier line says three recordings or 12 electrodes, read four and 16.

## The brief (researcher, 2026-11-25)

The demo is a stripped-down MycoWave for the NeurIPS booth (Sydney, 11-12 Dec 2026). It should be simplified, fast
and intuitive, and show the best results:

- It runs on 3-4 hand-picked datasets, or subsets of them.
- Every possible result is pre-cached.
- Only the most revealing blocks and templates are offered, and fewer discovery runs.
- The Library shows the events and sequences of those datasets.
- There are no Models or Jobs pages.
- There is less grey text, and only a few actions, highlighted.
- Auto-detect works in Explore.

A visitor can explore → analyse → build a detector → run it in Discovery → browse the Library → seed search → analyse
the spike events. It has next to no lag and a first-visit tutorial. Several devices can use it at once, each on its own
instance, and nothing can break.

## Round 1 (answered)

| # | Decision |
|---|---|
| Q1 | The three unmerged October feature branches (`claude/interesting-cohen-b11c93` ux-1018 uncut seed import, `mp/backend-alias`, `claude/hungry-jang-18e110` seed-parallel) stay on their branches until after NeurIPS. `claude/peaceful-sutherland-22bdf8` and `rq4/sweep-code` are superseded on main. |
| Q2 | This laptop serves everything offline. Visitors' laptops and tablets join the laptop's own hotspot by QR code. Phones get a "best on a bigger screen" page with a short preview. The design should allow a cloud host later. |
| Q3 | Six private copies ("stations") are started in advance. A copy resets on "Start over" or after 10 minutes without input. A seventh visitor sees a short wait screen. |
| Q4 | Three datasets, each a ~24 h slice × 4 channels, with the windows picked by event density: oyster (M2_aug), lion's mane (MJu26a 2 Hz, CH14 + CH15), split gill (Adamatzky's public *S. commune*). M4 stays out (held out). |
| Q5 | Eight stops: Explore (+ Auto-detect) → Analyse → Build → Discovery → **Judge five** → Library → Seed search → Spike statistics. Removed: Models, Jobs, Reports, Settings, Cross-channel, Map/Compare, Window sets, grouping editor, Import, History. |
| Q6 | A short menu: three slots (Clean → Find events → Describe), with 2-4 choices per slot and knobs as notched sliders. Every combination on every demo channel is computed in advance, and free typing is impossible. |
| Q7 | Seed search uses a shelf of curated seeds searched in advance, plus any span a visitor marks, searched live, provided the live search measures under ~3 s on the slices. |
| Q8 | A new Spike statistics page assembled from views the site already has: rate, intervals (CV, LV), depth × duration, every event overlaid at its own scale (the "icicles"), the steepest-slope rose, the trains. |
| Q9 | A welcome screen, then a guided tour that highlights the next button with a one-line hint. It can be skipped and restarted from "?". |
| Q10 | The MycoWave name. Titles only, an (i) on each chart, one bright primary button per page, and secondary actions recede. |

## Round 2 (recommendations, accepted while AFK)

1. **Windows.** Picked by researcher-accepted events per 24 h (the 9 Nov accepted catalogue, plus queue 37's
   "interesting" verdicts for split gill):
   - Oyster: M2_aug 402-426 h, CH2/CH4/CH6/CH7 (0-based 1, 3, 5, 6), with 68 accepted events (28/19/18/3).
   - Lion's mane: MJu26a 2 Hz 438-462 h, CH5/CH13/CH14/CH15 (0-based 4, 12, 13, 14). This is the densest day of the
     CH14 train, with 185 accepted drops.
   - Split gill: *S. commune* 0-24 h, the four channels with the most verdicts (0-based 0, 3, 5, 6), 309 accepted.
2. **The builder menu.** Clean offers drift removal (rolling-mean window: 5, 20 or 82 min) × look for (drops as
   recorded, or rises by flipping the signal). Find events offers one of the thesis drop detector (segment length
   5/20/98 s × steepness gate 4/8/12 σ), a noise threshold (3/4/6 σ × minimum duration 10/30 s) or wavelet ridges
   (smallest scale 2/10/30 s). Describe always runs event shape + intervals. That gives 6 × 18 = 108 settings per
   channel. No trained-network detector is offered: the models were trained on these recordings, so it would show
   leakage, not skill. Auto-detect, which includes the R4 classifier, appears in Explore and Discovery as a reference.
3. **Discovery** shows the visitor's run on all 12 demo channels next to three runs prepared by the researcher: the
   thesis drop detector at its defaults, the noise threshold at its defaults, and Auto-detect (v4, drops). Each run
   gets a "chance level" from 10 noise copies (surrogates) of every channel, so it reads as "beats chance ×N".
4. **Judge five.** After a Discovery run, the visitor is shown five of their detections, one at a time, each with
   three buttons: "Yes, an event", "No" and "Not sure" (stored as interesting / not_interesting / unsure). A summary
   follows: how many they said yes to, and, where the researcher judged the same event, how often they agreed. The
   verdicts stay in the visitor's private copy.
5. **Library scope.** The researcher-accepted events inside the three slices, grouped into shape families, plus the
   sequences there (the CH14 train). Every Library event opens in Explore. The headline numbers of the whole
   catalogue (2,959 accepted spans, six species) are printed once on the Library's front.
6. **The seed shelf** holds about 9 curated seeds from the slices: the medoids of the biggest shape families of each
   dataset, a CH14 thin drop and a wide drop, and an oyster drop. Each is searched in advance over all 12 channels,
   across species.
7. **The tour story** is led by lion's mane CH14 (the "heartbeat" train):
   - Explore it and Auto-detect its drops.
   - Analyse a span with the thesis drop detector, then change a knob.
   - Run it in Discovery over all three species and judge five.
   - Find the train in the Library.
   - Seed-search a CH14 drop, finding similar drops in oyster and split gill.
   - End on Spike statistics comparing the three species.
8. **Spike statistics** puts the three species side by side, one column each, for every measure. A source switch
   chooses between "your detector", "the researcher's accepted events" and "Auto-detect".
9. **If time runs short, cut in this order:** the phone preview becomes a plain message; then the live seed search
   (keep the shelf); then null draws 10 → 5; then knob notches 3 → 2; then copies 6 → 4. The must-have by morning is
   the eight stops working end to end on three datasets with the tour, private copies and no errors.
10. **Code location.** Branch `demo/neurips`, worktree `C:\Users\mmebr\Documents\CNN-neurips`. The changes are
    additive, so the branch can merge into main after review; it is not merged tonight. The demo's data and caches
    live in the worktree's own `DATA/neurips_demo/`: real files built from the real DATA read-only, never a junction.
    The hub is on port 8900 and the six copies on 8901-8906. The 8765 site and the shared `webui/client/dist` are
    never touched.

## Architecture (how the build meets "instant" and "nothing breaks")

- **Pre-cooked store.** `scripts/neurips_demo/` runs the real core once, overnight, on the slices:
  - every builder setting × channel, with its 10 surrogate draws;
  - the reference runs and Auto-detect (from the 24 Nov drop pool);
  - the seed shelf, the Library, and the statistics.

  It writes compact JSON/NPZ files to `DATA/neurips_demo/store/`. The station server only reads those files, plus the
  slice arrays for the signal view, so almost every request is a file read.
- **Stations.** Each copy is a small FastAPI app (`webui/server/demo_station.py`) on its own port. Its only mutable
  state is one JSON file: the visitor's runs, verdicts and tour progress. A reset deletes that file. Nothing a
  visitor does touches the store or any database.
- **Hub.** `webui/server/demo_hub.py` serves the welcome page and the QR code. It hands a free station to each new
  device (a redirect to that station's port) and polls the stations for idle time, resetting a station after 10 min.
  A station knows its current visitor by a claim token. An old tab on a reassigned station says so and links back to
  the hub.
- **Client.** It is a separate entry in the same Vite project (`webui/client/demo.html`, `src/demo/`), built with
  `--mode neurips` into `dist-neurips/`. It reuses `theme.css` and the kit, so it looks like MycoWave. The normal
  build does not import it.

## What the build did differently from the recommendations, and why (2026-11-25 night)

Each of these is a judgement made during the build. Change it in the morning if you disagree.

- **Split gill has no accepted catalogue.** Your 366 "interesting" verdicts on it (queue 37) are on windows of about
  10 minutes, not on single drops. Its Library is therefore every drop the approved whole-drop rule finds inside
  those windows, with overlapping windows read once. That gives 31 drops. Lion's mane and oyster use the 23 Nov
  per-drop table (catalogue main drops + accepted queue drops): 155 and 91 drops.
- **Auto-detect in Explore** applies the 24 Nov pool's own quality rules on top of confidence >= 0.5: no
  unclear/swing-back/too-long/context flag, and clarity >= 15. Without them, lion's mane CH5 showed 751 "drops",
  mostly oscillation swings. With them: CH14 341, CH5 121, split gill CH6 259.
- **The Discovery null (10 noise copies)** counts what the chain finds up to the detector. Event shape and intervals
  never remove an event, so the count is the same. Measuring several hundred noise events ten times over was 95 % of
  a sensitive setting's time.
- **Auto-detect has no null.** Its reference row says "no null drawn": running the auto-detect on noise copies was
  not part of the 24 Nov pool.
- **The seed shelf** holds the medoids of the three biggest shape families per dataset, plus a CH14 thin drop and a
  wide drop. The page shows only seeds with at least 3 matches closer than chance. The CH14 wide drop and lion's
  mane family B find oyster drops too: the cross-species story.
- **Live seed search** uses the core's distance (z-normalised, stumpy.match's greedy exclusion zone) with every
  channel's FFT computed once. It takes about 0.8 s on a loaded machine; the core's own call took 2.5-4.3 s. A test
  checks it returns the core's matches. A stretch for live search is at most 5 minutes.
- **The builder's sensitive corner.** 5 s letters at a 4σ gate finds up to 1,900 "events" a day on split gill, and
  its noise copies find nearly as many. It stays on the menu and reads, honestly, as "no better than chance".
- **Statistics' CV** is each electrode's CV averaged, weighted by gaps, as LV is. Pooling gaps across electrodes
  with very different rates read 3.6 for lion's mane, while its CH14 train alone is 0.62.
- **The hub** also accepts `--wifi "name · password"`, printed above the QR code.
- **A fresh launch frees every station.** A station the supervisor restarts after a crash keeps its visitor.

## 2026-11-26: chocolate oyster added as a fourth recording (researcher)

The morning report proposed swapping split gill for chocolate oyster, citing 143 judged drops. The researcher said
yes. Before computing, two facts turned out to weaken that case, and the question was put again:

- **The 143 drops span the whole 20-day recording.** Its busiest single day, which is what the demo shows, holds 31.
  That is the same count as split gill's Library, although these 31 were judged one drop at a time.
- **Chocolate oyster is a strain of oyster** (*Pleurotus ostreatus*; the researcher's ruling of 5 Nov). A swap
  would have left two species.

**The researcher chose to add it as a fourth recording and keep split gill.** The demo keeps three species and the
other lab's public data, and gains the clearest drops in the collection: sharp falls with slow recoveries.

- **Window.** `CO_fs2.mat` 2-26 h, the day with the most judged drops (31). Electrodes CH3, CH2, CH1, CH4
  (0-based 2, 1, 0, 3). CH3 and CH2 carry the drops (13 and 15 judged; Auto-detect finds 184 and 549). CH1 and CH4
  are quiet (1 and 2 judged).
- **Pages.** Chocolate oyster sits beside oyster. Every count on the pages is read off the data: 16 electrodes,
  four recordings, three species (distinct Latin names). Spike statistics and the welcome screen get one column per
  recording.
- **Library.** 31 drops in 2 shape families, and 1 train.
- **Nothing already computed was redone.** Slice ids follow `SLICE_ID_ORDER`, not the display order, so the first
  twelve slices kept their ids and are byte-identical. Only the four new slices went through the grid (432 chains).
  The seed shelf, the statistics and the summaries were rebuilt over all 16.
- **The seed shelf** now holds 8 seeds with at least 3 matches closer than chance. Chocolate oyster's typical drop
  (family B) finds 24, 20 of them in oyster. Its family A seed is a 10 s sliver of a sharp fall and beats chance
  nowhere. The tour's line still holds: the CH14 wide drop finds 25 lion's mane drops and 10 oyster ones.
- **The catalogue line on the Library** now reads "2,959 accepted spans from 8 recordings", counted from the
  catalogue file. It used to say "six species", a typed-in number that counted chocolate oyster as a species (round 2
  item 5).
- **Fixes found while checking it:**
  - "More like these" on a family whose own seed is not on the shelf showed an empty Seed page. It now shows that
    seed's answer, "0 matches closer than chance" when that is the answer.
  - The histogram labels no longer clip at a column's edge or print the same number twice.

## 2026-12-07: five new things a visitor can do (researcher AFK)

The brief: "add some additional functionality and features determined and prioritised by the level of insight a user
would gain from the functionality and the level of notoriety it gives the site - i.e. the amount of something
interesting that mycowave offers that any similar sites or functionalities do not. i am afk, make the best judgements".

**In plain words.** A visitor could already look at the recordings and at what the researcher found. The features
below let them ask their own questions, and hear and see the answers in seconds. The ranking is a judgement, not a
survey of other sites. Fungal recordings usually reach the public as a figure in a paper or a sound file, which you
can look at but not question. So each feature was scored on two things: how much a stranger learns about fungal
electrical activity in under a minute, and how far it goes past a figure or a sound file. The best ones do both.

Built, in priority order:

1. **Draw a shape, find it in a mushroom** (Seed search, and a welcome-screen shortcut). Draw any curve with a finger
   or a mouse and pick how long it lasts (30 s to 5 min). MycoWave searches all 16 electrodes for it, live, in about
   0.6 s. The answer says where the shape lives:
   - A wave of 30 s: "Only split gill makes this shape" (65 matches, all split gill).
   - A sharp drop of 2 min: in three species (35).
   - A slow, even dip: 1 match. That teaches the main fact about these spikes: a fungal drop is a fast fall and a slow
     recovery, not an even dip.

   Five preset shapes start a visitor off; each length was set from a measured answer, so every preset says
   something. *How:* the drawing is resampled to each recording's rate and searched exactly like a marked stretch: the
   same z-normalised distance (shape, not size), the same noise null and the same cut. A drawing is judged by the
   same rule as real recording. A flat line, a stroke across less than a quarter of the pad, or a length outside
   15-300 s is refused in a plain sentence.
2. **Hear it** (Explore). Listen replays the view as sound: the 4 hours on screen take 16 s (any view takes 6-24 s).
   A soft tone follows the voltage, every Auto-detect drop is a beat, and a red playhead runs along the trace. Lion's
   mane CH14 sounds like a heartbeat. Inside a train, "Listen: thin ticks, wide tocks" plays its two kinds of drop at
   two pitches. *How:* Web Audio in the browser, no sound files. The audio starts inside the tap, which iPad Safari
   requires for sound; the welcome shortcut primes it on the tap that leaves the page.
3. **The heartbeat's two kinds of beat** (Library › Trains › look inside, and a welcome shortcut).
   - **What it shows.** A train of ten or more drops opens to its drops in order. When they clearly come in two
     kinds, it shows which kind follows which, against a shuffled order.
   - **Lion's mane CH14.** On this day the 82 thin drops (about 7 s, 9.6 mV) and the 65 wide ones (about 21 s, 14 mV)
     take turns. The kind changes 94 times where a shuffled order changes about 73 (p < 0.001). A wide drop follows a
     wide one 0.64 times as often as chance, and thin→wide happens 1.30 times as often. That is the 23 Nov finding on
     the whole 90-hour train (0.68 and 1.26 times; `docs/library_analysis/20261123_plots/README.md`), seen again in
     this one day.
   - **The other trains.** Oyster's has two kinds and no pattern (p = 0.042, short of the 0.01 bar). The rest have
     one kind or too few drops, and say so.
   - *How:* `scripts/neurips_demo/rhythm.py`. It finds two kinds by 2-means on log width, and only when they are
     clearly apart: at least 2× in width and Ashman's D ≥ 2. Pairs are compared with the shuffled-order expectation.
     Kind changes are tested against 4,000 shuffles with a fixed seed, so a rebuild gives the same numbers.
4. **Machine and researcher side by side** (Explore). "Show accepted drops" puts the drops the researcher accepted
   (green, along the bottom of the trace) under Auto-detect's (purple, along the top). A pair, one above the other,
   is a drop both found, and a sentence gives the agreement:
   - **Lion's mane CH14:** Auto-detect found 141 of the 151 drops the researcher accepted (93%). Of its drops the
     researcher also judged, 98% were accepted.
   - **Oyster CH6:** it found only 11 of the 31 (35%). The 20 it missed fall slowly: a median of 13 minutes, against
     5½ for the ones it found. Its own drops are good, though: all 12 the researcher judged were accepted. The page
     shows the miss rather than hiding it.
   - **Split gill CH4:** one 17-minute Auto-detect drop spans 7 of the 13 accepted drops. The page says it found 1 of
     them, and adds: "Where the researcher saw seven drops, Auto-detect saw one."
   - *How:* drops are paired one to one: an Auto-detect drop that overlaps an accepted drop is credited with at most
     one, however many it spans (the largest such pairing). The drops it runs together are counted apart, for the
     sentence above. The second figure uses the Judge page's rule: the overlap covers half the shorter span.
5. **How regular is each mushroom's beat** (Spike statistics, first card). Every recording on one line by LV:
   0 is like a clock, 1 is random like rain, 2 and over comes in bursts.
   - On the researcher's drops: oyster 0.26, near clockwork; lion's mane 0.78; split gill 0.98; chocolate oyster
     1.21.
   - **Caveat:** on Auto-detect's drops the order changes (split gill 0.63, chocolate oyster 0.70, lion's mane 0.88,
     oyster 0.97). The two are largely different drops: on oyster, 68 of Auto-detect's 162 are on CH7, where the
     researcher accepted 2. The scale follows the source switch above it, so the difference is shown, not hidden.

The welcome screen gains three one-tap shortcuts ("Hear a mushroom's heartbeat", "Draw a shape, find it in a
mushroom", "The heartbeat's two kinds of beat"). The tour gains two steps and now has 18:
- **"Hear it"** comes after "Find them all".
- **"Your turn"** comes last, on the drawing pad.

**Not built: a shape atlas**, every drop in the four recordings laid out by shape on one map. It would be the most
striking picture, but it needs a new precomputed embedding and a new page. The time went into checking the five
above instead.

**Fixes found while checking them:**
- **The researcher's drops were invisible on CH14** at the 4-hour view, because each is narrower than a pixel there.
  They now have their own row of markers along the bottom.
- **A quick stroke on the pad was lost** (the pointer handlers read stale state). Two-point swipes were refused, and
  now count.
- **The pad moved while the seed shelf loaded**, mid-stroke, so a drawn drop was read as a rise. The shelf is now laid
  out before it loads, and the pad sits above it.
- **In the train's gap plot**, the median label was clipped, and drops of no kind are now grey.
- **"Found" counted one long Auto-detect drop once per accepted drop it spanned.** On split gill CH4 the page said
  "found 7 of 13" while Auto-detect has 2 drops there. It now pairs drops one to one (above).
- **The agreement read "Of the 1 Auto-detect drops… 100%"** and "1 accepted… found 0 of them". Counts of one now
  read as a sentence: "The one Auto-detect drop the researcher also judged was accepted".

## 2026-12-08: a copy for one person, and a video (researcher)

The brief came in two parts. First the question, "how can I share this site with my professor? can they go to a
repo/open a zip file?". Then, after the options: "Build the zip, and record the video, ill send both".

**In plain words.** The repo is the whole workshop: the research code, the real database and the cluster scripts. The
demo is one exhibit. So the professor gets the exhibit in a box: a zip with one double-click file to start it. A
second, smaller box holds a film of someone walking through it. How to build both, and how they were checked, is in
[README.md](README.md).

Decided, and why:

1. **One station, no hub.** The hub exists to hand stations to strangers by QR code. One person on their own computer
   needs none of that, so the zip runs `demo_station.py` alone on 127.0.0.1. The station is unedited: with no hub its
   claim guard lets every write through, and with no seed worker the live search runs in the same process.
2. **The core's one function travels alone.** The live search imports a single function from the research code: the
   cut that decides which matches beat chance. The zip carries a copy of that function, not the code base. The build
   checks the copy against the core on 500 random cases and refuses to pack if they ever differ. A test checks that
   the copy imports nothing but numpy.
3. **Python is required; nothing is bundled.** A frozen app (PyInstaller and the like) would need a new dependency, one
   build per system, and signing to open on a Mac. The cost of not bundling: the professor needs Python 3.10 or newer,
   and the first start needs the internet if their Python lacks the four packages.
4. **The private environment is clean.** It does not see the person's own packages. In the first build it did, and an
   offline test showed why that is wrong. The test used a python.org Python whose packages came from Anaconda, and
   its numpy failed to load. pip counted that broken numpy as already installed, so it would never have fixed it. A
   clean environment installs its own four.
5. **The video narrates itself.** The guided tour's pop-ups already explain each step, so the video holds each one
   for its reading time instead of adding a voice. A drawn cursor shows where each click lands, and captions cover the
   title, the four extras and the end. It is silent, so the Listen step says so on screen. Later on 8 Dec the
   researcher had the green title card cut, so the video sent opens straight on the welcome page. The end card stays.

**Not checked** on this laptop, so the first real run is the professor's:

- a real Mac (Gatekeeper's warning, and Archive Utility);
- a real first-start download from PyPI;
- Python 3.10 itself.

Until then, `Read me first.txt` says what to do at each of those points.

## 2026-12-10: Dwij's sound, and shapes with names (researcher)

The brief came in two parts. First: "can you inspect this repository, and suggest ways it can maybe be integrated into
the demo website?" (Dwij's MycoKit site, github.com/Dwij612/fungikit-website). Then, of the five suggestions: "Add 1,
and refactor the audio-listening part of the demo to match the sonification algorithm and output of dwijs website."

**In plain words.** Dwij's website plays twelve of the lab's favourite stretches as sound. One organ-like note follows
the line on the graph, the way a singer would trace it: up when the voltage goes up, down when it falls. Each stretch
takes 20 to 45 seconds. The demo's Listen had its own sound, a tone plus a knock on every drop. It now plays exactly
as his clips do, so a visitor who has heard his clips hears the demo's recordings in the same voice. His twelve clips
and graphs are in the demo too, under their shape names, with a button that asks MycoWave where else each shape
turns up.

Decided, and why:

1. **The output is his listen pages' MP3s, not his study pages' player.** His site plays sound two ways. The study
   pages have a live player: four triangle-wave voices, one per probe, each scaled from the 2nd to the 98th
   percentile. The listen pages play pre-made MP3s, and those are what a visitor hears and what the demo now shows.
   Decoding the MP3s and tracking their pitch gave the rule they follow:
   - **Notes:** ten steps of the A major pentatonic from A4 (A4 B4 C♯5 E5 F♯5 A5 B5 C♯6 E6 F♯6). A value plays step
     round((v − lo) / (hi − lo) × 9), where lo and hi are the stretch's lowest and highest sample. With that range
     the notes agree with his pitch tracks 95–99% of the time on graphs 1, 2, 3, 4, 6, 8 and 9; the percentile range
     of his live player gives 57–97%.
   - **Pace:** 20 notes a second of sound, each the mean of its share of the samples (his site's `bucket()`). A faster
     pace changes nothing he plays: the agreement stops rising at 20 a second.
   - **Tone:** harmonics 1–4 at 1, 0.35, 0.15 and 0.06 (his "soft organ"), a 30 ms glide into each note, 0.3 s fades,
     peaking at 0.571 of full scale. A render of the port against his `sound_02.mp3` differs by a median of 0.000
     semitones, and is as loud (RMS 0.367 against his 0.366).
   - **Length:** under an hour plays in 20 s, up to four hours in 40 s, longer in 45 s. His clips fix 20 s up to
     18.1 min, 40 s at 2.4–2.6 h and 45 s from 7.3 h. Where the steps fall between those is a choice: 20 to 40 s
     somewhere from 18 min to 2.4 h (one hour here), 40 to 45 s somewhere from 2.6 to 7.3 h (four hours here, which
     keeps the tour's view at 40 s).
   - **iPhone and iPad:** the ring switch mutes web sound unless the page declares itself a media player. The fix is
     his (`navigator.audioSession`, and a silent clip played from the tap on older iOS).
2. **No knock on each drop any more.** His sound has none: a drop is heard as a dip in pitch, which is also what it
   looks like. The cost is inside a train. "Listen: thin ticks, wide tocks" played CH14's two kinds of drop at two
   pitches; the button is now "Listen to it". The two kinds are still drawn; in the sound they differ only in how
   long each dip lasts.
3. **The station sends the notes, not the trace** (`GET /api/demo/sound/{slice}?a&b&n`): the n bucket means and the
   stretch's true lowest and highest sample. The trace route sends min/max envelopes for drawing, which would not
   give his scale's ends.
4. **The names come with their own graphs, so no one has to match names to shapes by eye.** The first suggestion
   said someone would have to decide which demo shape is which name. Dwij's graphs settle it: digitised from his
   PNGs and searched in M2_aug at 1 Hz, graphs 1–10 each come back at a z-normalised distance of 0.006–0.15 per root
   sample. Six are sequences of the hand-labelled catalogue (119–124) and sit within 4–18 s of its spans. The names
   are the catalogue's; his titles quote them.
5. **Each shape is searched by its single shape, in advance, with the live search's own code** (`precompute_named.py`
   calls `demo_live.search_exemplar`: all 16 electrodes, their noise copies, the core's cut). The booth does no live
   work for it and gives the answer a live search would:
   - **Sharkfin** (the 16.8 min clip): 1 match closer than chance, in oyster.
   - **Crested wave** (8.1 min): 5, all oyster.
   - **Furry caterpillar** (2.8 min): 17, of which 15 are oyster and 2 chocolate oyster.
   - **Halfdome** (5 min): none. Its closest matches are mostly oyster, but the noise copies come as close.

   Three shapes cannot be searched, and each says why on screen. The mixed medley is 9.2 h, and a seed may be at most
   a quarter of the 24 h day. Spore drop and stegosaurus Dwij traced from plots of E02 (white and pink oyster), a
   recording not in this demo.
6. **His files are copied unchanged and credited on screen.** The 12 PNG and 12 MP3 files (7 MB, commit `20762f9`)
   are in `webui/client/src/demo/dwij/` with a README, bundled into the NeurIPS build only. The page says "Graphs and
   sound: Dwij's MycoKit listen pages. Names: the lab's shape catalogue."

**Open: which species are graphs 1–10?** Dwij's pages call them lion's mane (E01). They are M2_aug, which the
researcher's 3 Nov ruling and this demo call oyster. The demo labels them "Oyster (M2_aug)" to agree with its own
pages. If the ruling is right, his pages need the correction; if not, `demo_config.py` does.
