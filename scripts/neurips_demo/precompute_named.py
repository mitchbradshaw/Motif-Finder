"""Shapes with names (10 Dec): the lab's named shapes, with Dwij's graphs and sound, each searched in advance over the
demo's sixteen electrodes.

    ..\\CNN\\webui\\.venv\\Scripts\\python.exe scripts/neurips_demo/precompute_named.py

Run from the demo worktree's root, after the rest of the store: the search is the live search's own code
(demo_live.search_exemplar: the cached-FFT z-normalised distance, the stored noise copies, the core's cut). Reads the
real checkout READ ONLY for the seeds, and writes DATA/neurips_demo/store/named.json.

Dwij's twelve listen pages (github.com/Dwij612/fungikit-website, listen/, commit 20762f9) each show one graph of the
lab's "Choose your favourite data" display and play it as sound; the graphs and clips are copied unchanged into
webui/client/src/demo/dwij/. Where each graph sits in the data was found on 10 Dec by digitising it and searching
M2_aug at 1 Hz: every one comes back at a z-normalised distance of 0.006-0.15 per root sample. Six are sequences
of the lab's hand-labelled catalogue (docs/library_analysis/20261123_plots/sequences.csv, 119-124), and sit within
4-18 s of its spans; graph 8 is a longer cut (18.1 min) around sequence 123's 12 minutes. Graphs 11 and 12 Dwij traced from the lab's
E02 plots; that recording is not here, so they are heard, not searched. docs/neurips_demo/DECISIONS.md "2026-12-10".
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webui" / "server"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import demo_config as C  # noqa: E402

STORE = ROOT / C.DEMO_DATA / "store"
M2_AUG = Path(C.REAL_ROOT) / "DATA" / "derived" / "channels" / "M2_aug_concat_fs1"     # 1 Hz, volts
SOURCE = "github.com/Dwij612/fungikit-website, listen/, commit 20762f9 (9 Dec 2026)"

#: Dwij's twelve pages: his title, length and speed as his page prints them, the clip's length, his playhead's place
#: over the graph (% of the image: left, width, top, bottom), and where the graph sits (M2_aug, 0-based channel, 1 Hz
#: samples [start, stop)), with the catalogue sequence it is, where the catalogue has it.
CLIPS = {
    1: dict(title="‘Sharkfin’", length="10 hours", sound_s=45, speed=800, frame=(11.26, 86.64, 1.85, 17.63),
            channel0=0, start=1209607, stop=1245607, catalogue=119),
    2: dict(title="Single ‘sharkfin’", length="16.8 minutes", sound_s=20, speed=50, frame=(11.26, 87.74, 1.85, 17.63),
            channel0=0, start=1216440, stop=1217448),
    3: dict(title="‘Crested wave sharkfin’", length="2.38 hours", sound_s=40, speed=214,
            frame=(11.33, 87.66, 1.85, 17.63), channel0=0, start=1132014, stop=1140582, catalogue=120),
    4: dict(title="‘Single crested wave’", length="8.1 minutes", sound_s=20, speed=24, frame=(11.33, 87.66, 1.85, 17.63),
            channel0=0, start=1132315, stop=1132801),
    5: dict(title="Mixed medley", length="9.16 hours", sound_s=45, speed=733, frame=(11.33, 87.66, 1.85, 17.63),
            channel0=0, start=1033776, stop=1066752, catalogue=121),
    6: dict(title="‘Furry caterpillar’, ‘rollinghill’", length="2.57 hours", sound_s=40, speed=231,
            frame=(11.19, 87.80, 1.85, 17.63), channel0=0, start=1749403, stop=1758655, catalogue=122),
    7: dict(title="‘Furry caterpillar’ single cycle", length="2.8 minutes", sound_s=20, speed=8,
            frame=(14.29, 84.70, 1.85, 17.63), channel0=0, start=1753643, stop=1753811),
    8: dict(title="‘Halfdome’ 4 cycles", length="18.1 minutes", sound_s=20, speed=54, frame=(11.34, 87.66, 1.85, 17.63),
            channel0=0, start=962619, stop=963705, catalogue=123),
    9: dict(title="‘Halfdome’ single cycle", length="5 minutes", sound_s=20, speed=15, frame=(11.34, 87.40, 1.85, 17.63),
            channel0=0, start=962706, stop=963006),
    10: dict(title="‘Halfdome’ mixed", length="2.5 hours", sound_s=40, speed=225, frame=(11.27, 86.25, 1.92, 17.63),
             channel0=3, start=1362596, stop=1371596, catalogue=124),
    11: dict(title="‘Spore drop’", length="18.75 hours", sound_s=45, speed=1500, frame=(11.33, 87.66, 1.85, 17.63),
             traced="white oyster"),
    12: dict(title="‘Stegosaurus’", length="7.28 hours", sound_s=45, speed=583, frame=(11.33, 87.66, 1.85, 17.63),
             traced="pink oyster"),
}

#: The shelf: one card a name, its clips, and the clip whose stretch is searched (the single shape, at most 17 min).
FAMILIES = [
    dict(key="sharkfin", name="Sharkfin", clips=[1, 2], seed=2,
         blurb="A quick rise, a slow climb, then a sudden fall. Here sixteen in a row grow taller and further apart."),
    dict(key="crestedwave", name="Crested wave", clips=[3, 4], seed=4,
         blurb="A rounded rise to a crest that tips over into a fall. Here a run of them turns into sharkfins."),
    dict(key="furrycaterpillar", name="Furry caterpillar", clips=[6, 7], seed=7,
         blurb="A slow, bristly climb with a small dip. A hundred in a row ride on rolling hills 30 mV tall."),
    dict(key="halfdome", name="Halfdome", clips=[8, 9, 10], seed=9,
         blurb="A sudden fall, then a rounded climb back up: half a dome. Four in a row, then sequences of them."),
    dict(key="medley", name="Mixed medley", clips=[5], seed=None,
         blurb="Fast and slow sharkfins mixed over nine hours.",
         why="Nine hours is longer than a search here can hold. Try Sharkfin, its single shape."),
    dict(key="sporedrop", name="Spore drop", clips=[11], seed=None,
         blurb="Sharp drops that come faster and faster, then a long slide down.",
         why="Dwij traced this one from a plot of a white oyster recording that is not in this demo, so it cannot be "
             "searched here."),
    dict(key="stegosaurus", name="Stegosaurus", clips=[12], seed=None,
         blurb="About forty small sawtooth drops riding a slow climb, like the plates along a stegosaurus's back.",
         why="Dwij traced this one from a plot of a pink oyster recording that is not in this demo, so it cannot be "
             "searched here."),
]


def where(c: dict) -> str:
    if "traced" in c:
        return f"{c['traced'].capitalize()}, traced by Dwij from the lab's E02 plot"
    return f"Oyster (M2_aug), electrode CH{c['channel0'] + 1}, from hour {c['start'] / 3600:.1f}"


def clip_entry(n: int) -> dict:
    c = CLIPS[n]
    left, width, top, bottom = c["frame"]
    out = {"n": n, "title": c["title"], "length": c["length"], "sound_s": c["sound_s"], "speed": c["speed"],
           "graph": f"graph_{n:02d}.png", "sound": f"sound_{n:02d}.mp3", "where": where(c),
           "frame": {"left": left, "width": width, "top": top, "bottom": bottom}}
    if "channel0" in c:
        out["source"] = {"file": "M2_aug_concat_fs1.mat", "channel0": c["channel0"], "start": c["start"],
                         "stop": c["stop"], "fs": 1.0}
    if c.get("catalogue"):
        out["catalogue"] = c["catalogue"]
    return out


def seed_of(fam: dict, store) -> dict:
    from demo_live import _snippet, search_exemplar

    c = CLIPS[fam["seed"]]
    x = np.load(M2_AUG / f"CH{c['channel0']}.npy", mmap_mode="r")
    ex = np.asarray(x[c["start"]:c["stop"]], dtype=np.float64) * 1000.0          # V -> mV, as the store
    if not np.isfinite(ex).all() or ex.std() <= 1e-9:
        raise SystemExit(f"{fam['key']}: the seed stretch has gaps or is flat")
    t0 = time.perf_counter()
    out = search_exemplar(store, ex, 1.0)
    print(f"  {fam['name']}: {len(ex)} s seed, {out['n_matches']} matches, cut {out['cut']}, "
          f"{out['n_kept']} closer than chance {out['kept_by_dataset']} ({time.perf_counter() - t0:.1f} s)")
    return {"id": f"named:{fam['key']}", "name": fam["name"], "dataset": "oyster", "slice": None,
            "a": 0, "b": len(ex), "fs": 1.0, "seconds": float(len(ex)), "clip": fam["seed"],
            "exemplar": _snippet(ex, 0, len(ex), 1.0), **out}


def main():
    from demo_station import Store

    store = Store(STORE)
    shapes = []
    for fam in FAMILIES:
        shapes.append({"key": fam["key"], "name": fam["name"], "blurb": fam["blurb"], "why_no_search": fam.get("why"),
                       "clips": [clip_entry(n) for n in fam["clips"]],
                       "seed": seed_of(fam, store) if fam["seed"] else None})
    out = {"built": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": SOURCE,
           "credit": "Graphs and sound: Dwij's MycoKit listen pages. Names: the lab's shape catalogue.",
           "shapes": shapes}
    (STORE / "named.json").write_text(json.dumps(out, separators=(",", ":")))
    print(f"wrote {STORE / 'named.json'} ({(STORE / 'named.json').stat().st_size / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
