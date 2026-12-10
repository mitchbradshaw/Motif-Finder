"""Listen (10 Dec): the NeurIPS demo plays a stretch with Dwij's MycoKit listen-page sound
(docs/neurips_demo/DECISIONS.md "2026-12-10"). One organ-like tone; the stretch's lowest sample plays A4 and its
highest F#6, ten notes of the A major pentatonic between; 20 notes a second of sound; under an hour in 20 s, up to
four hours in 40 s, longer in 45 s. The last test plays his own single-sharkfin stretch and listens for his notes.

Runs webui/client/src/demo/sound.ts under Node (v22.6+ strips types natively); skips without node."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOUND_TS = ROOT / "webui" / "client" / "src" / "demo" / "sound.ts"
FIXTURE = ROOT / "tests" / "fixtures" / "neurips_demo" / "dwij_graph02.json"


def _node(body: str):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not on PATH")
    assert SOUND_TS.is_file(), "webui/client/src/demo/sound.ts is missing"
    url = SOUND_TS.as_uri()
    script = (f"import * as M from {json.dumps(url)};\n(async () => {{ {body} }})()"
              ".then(v => console.log(JSON.stringify(v)), e => { console.error(e); process.exit(1) })")
    r = subprocess.run([node, "--no-warnings", "--input-type=module", "-e", script], capture_output=True, text=True,
                       timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_ten_notes_are_the_a_major_pentatonic_up_from_a4():
    out = _node("return [Array.from({ length: 10 }, (_, s) => M.midiOf(s)), M.stepFor(-5, -5, 5), M.stepFor(5, -5, 5),"
                " M.stepFor(0, -5, 5), M.stepFor(-9, -5, 5), M.stepFor(9, -5, 5)]")
    assert out[0] == [69, 71, 73, 76, 78, 81, 83, 85, 88, 90]     # A4 B4 C#5 E5 F#5 A5 B5 C#6 E6 F#6
    assert out[1:] == [0, 9, 5, 0, 9], "lowest sample A4, highest F#6, halfway rounds up, outside clamps"


def test_a_stretch_plays_as_long_as_dwijs_clip_of_the_same_length():
    # his twelve clips: 16.8, 8.1, 2.8, 18.1 and 5 min in 20 s; 2.38, 2.57 and 2.5 h in 40 s; 9.16, 10, 7.28 and
    # 18.75 h in 45 s. The demo's own views: 4 h (the tour's) in 40 s, 24 h in 45 s
    hours = [16.8 / 60, 8.1 / 60, 2.8 / 60, 18.1 / 60, 5 / 60, 2.38, 2.57, 2.5, 9.16, 10, 7.28, 18.75, 4, 24]
    assert _node(f"return {json.dumps(hours)}.map(M.playSeconds)") == [20] * 5 + [40] * 3 + [45] * 4 + [40, 45]


def test_twenty_notes_a_second_and_never_fewer_than_240():
    assert _node("return [M.controlPoints(20), M.controlPoints(45), M.controlPoints(6)]") == [400, 900, 240]


def test_the_scale_runs_from_the_lowest_sample_to_the_highest_and_a_flat_stretch_holds_one_note():
    lo, hi, flat = _node("return [M.noteFreqs([1, 2, 3], 1, 3)[0], M.noteFreqs([1, 2, 3], 1, 3)[2],"
                         " M.noteFreqs([2, 2, 2, 2], 2, 2)]")
    assert abs(lo - 440.0) < 1e-9 and abs(hi - 440.0 * 2 ** (21 / 12)) < 1e-6
    assert len(set(flat)) == 1, "a flat stretch is one steady note, not an error"


def test_the_tone_is_dwijs_soft_organ_at_his_level():
    partials, gain, level = _node("return [M.PARTIALS, M.toneGain(), M.LEVEL]")
    assert partials == [1, 0.35, 0.15, 0.06]
    # the four partials in sine phase peak at 1.16692; his clips peak at 0.571 of full scale
    assert abs(level - 0.571) < 1e-9 and abs(gain * 1.16692206 - 0.571) < 1e-4


def test_it_plays_dwijs_single_sharkfin_with_his_notes():
    """His listen page 2 (the single sharkfin, 16.8 min in 20 s), heard note by note from sound_02.mp3: the notes this
    module plays from the same stretch (our 1 Hz copy; his was 10 Hz) agree on at least 95% of his settled notes."""
    fx = json.loads(FIXTURE.read_text())
    notes = _node(f"const fx = {json.dumps({k: fx[k] for k in ('values', 'lo', 'hi')})};"
                  " return M.noteFreqs(fx.values, fx.lo, fx.hi).map(f => Math.round(69 + 12 * Math.log2(f / 440)))")
    pairs = [(mine, his) for mine, his in zip(notes, fx["dwij_notes"]) if his is not None]
    assert len(notes) == 400 and len(pairs) > 300
    agree = sum(a == b for a, b in pairs) / len(pairs)
    assert agree >= 0.95, f"only {agree:.1%} of his notes"
