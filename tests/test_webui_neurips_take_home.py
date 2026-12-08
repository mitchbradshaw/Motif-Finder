"""The take-home copy of the NeurIPS demo (8 Dec): the booth's station for one person on one computer, no hub.

scripts/neurips_demo/make_take_home.py packs one station's two server files, the pre-cooked store, the slices its
manifest names and the built client into one zip someone can unzip and double-click, with the one function the live
search takes from the core copied in (so the pack runs without the research code). These tests build a pack from a
small fake demo folder: what is in it and what stays out, that its copy of the cut is the core's, that the two
starters carry the line endings and modes their systems need, that a manifest naming a slice the pack cannot carry is
refused, and that the unpacked copy - in a folder with spaces in its name, away from this repo, with no PYTHONPATH -
names its own copy of the cut and answers a drawn-shape search on its own.

Run with webui/.venv (it has fastapi and uvicorn): the last test starts the unpacked server in a subprocess.
"""
from __future__ import annotations

import ast
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("uvicorn")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "neurips_demo"))

import make_take_home as TH  # noqa: E402

TOP = "MycoWave demo"
APP = f"{TOP}/app/"


def _demo(tmp: Path) -> tuple[Path, Path]:
    """A demo folder shaped like DATA/neurips_demo: a two-slice store whose manifest names its slices the way the real
    one does (relative to the repo root), the slices, and the clutter a pack must leave behind; and a built client."""
    repo = tmp / "repo"
    demo = repo / "DATA" / "neurips_demo"
    st = demo / "store"
    for d in (st / "chains" / "c1", st / "auto", st / "stats", st / "surrogates", st / "clean" / "drops_w300",
              demo / "slices" / "a"):
        d.mkdir(parents=True)
    rng = np.random.default_rng(0)
    slices = []
    for sid in (1, 2):
        x = np.sin(np.arange(3600) / 40.0) * 0.001 + rng.standard_normal(3600) * 1e-5
        np.save(demo / "slices" / "a" / f"CH{sid}.npy", x)
        np.save(st / "clean" / "drops_w300" / f"{sid}.npy", x.astype(np.float32))
        np.save(st / "surrogates" / f"{sid}.npy", rng.standard_normal((3, 3600)).astype(np.float32))
        slices.append({"id": sid, "dataset": "a", "channel": sid - 1, "label": f"CH{sid}", "fs": 1.0, "n": 3600,
                       "units": "V", "npy": f"DATA/neurips_demo/slices/a/CH{sid}.npy", "t0_s": 0.0})
        (st / "chains" / "c1" / f"{sid}.json").write_text(json.dumps(
            {"combo": "c1", "slice": sid, "n": 0, "events": [], "null": [0, 0, 0], "letters": None}))
        (st / "auto" / f"{sid}.json").write_text(json.dumps({"slice": sid, "n": 0, "events": []}))
    np.save(demo / "slices" / "a" / "CH9.npy", np.zeros(10))          # a slice the manifest does not name
    (st / "manifest.json").write_text(json.dumps({
        "datasets": [{"key": "a", "name": "A", "latin": "a a", "channels": [0, 1], "hours": [0, 1], "blurb": ""}],
        "slices": slices,
        "combos": [{"id": "c1", "look_for": "drops", "window_s": 300.0, "detector": "noise_threshold", "knobs": {}}],
        "default_combo": "c1", "references": [], "menu": {"look_for": [], "clean_windows_s": [300.0], "detectors": []},
        "null": {"method": "x", "draws": 3}, "built": "test"}))
    (st / "library.json").write_text(json.dumps({"events": [], "families": [], "trains": [], "totals": {}}))
    (st / "seeds.json").write_text(json.dumps({"seeds": [], "k": 25}))
    (st / "researcher_events.json").write_text("[]")
    (st / "stats" / "library.json").write_text("{}")
    for clutter in ("state/station-8901.json", "logs/station-1.log", "probe/p.json", "work/w.npy", "shots/s.png"):
        (demo / clutter).parent.mkdir(parents=True, exist_ok=True)
        (demo / clutter).write_text("not for the pack")
    dist = repo / "webui" / "client" / "dist-neurips"
    (dist / "assets").mkdir(parents=True)
    (dist / "demo.html").write_text("<!doctype html><title>MycoWave</title>")
    (dist / "assets" / "demo-abc.js").write_text("console.log('demo')")
    return demo, dist


@pytest.fixture
def pack(tmp_path):
    demo, dist = _demo(tmp_path)
    out = tmp_path / "out" / "MycoWave demo.zip"
    TH.build(out, demo_dir=demo, dist=dist)
    return out


def _files(out: Path) -> set[str]:
    with zipfile.ZipFile(out) as z:
        return {n for n in z.namelist() if not n.endswith("/")}


def test_the_pack_holds_one_station_and_what_it_reads_and_nothing_else(pack):
    names = _files(pack)
    must = {f"{TOP}/Read me first.txt", f"{TOP}/Start MycoWave demo (Windows).bat",
            f"{TOP}/Start MycoWave demo (Mac).command",
            APP + "start_demo.py", APP + "requirements.txt",
            APP + "webui/server/demo_station.py", APP + "webui/server/demo_live.py",
            APP + "Working/__init__.py", APP + "Working/discovery/__init__.py",
            APP + "Working/discovery/seeded_search.py",
            APP + "webui/client/dist-neurips/demo.html", APP + "webui/client/dist-neurips/assets/demo-abc.js",
            APP + "DATA/neurips_demo/store/manifest.json", APP + "DATA/neurips_demo/store/surrogates/1.npy",
            APP + "DATA/neurips_demo/store/chains/c1/2.json",
            APP + "DATA/neurips_demo/slices/a/CH1.npy", APP + "DATA/neurips_demo/slices/a/CH2.npy"}
    assert must <= names, sorted(must - names)
    assert all(n.startswith(TOP + "/") for n in names), "one folder, so unzipping never spills files"
    for left in ("/state/", "/logs/", "/probe/", "/work/", "/shots/", "__pycache__", ".pyc", "demo_hub", "demo_qr",
                 "CH9.npy"):
        assert not [n for n in names if left in n], f"{left} is not part of the pack"
    with zipfile.ZipFile(pack) as z:
        srv = z.read(APP + "webui/server/demo_station.py")
    assert srv == (ROOT / "webui" / "server" / "demo_station.py").read_bytes(), "the station is the booth's, unedited"


def test_the_core_copy_is_the_cut_alone_and_agrees_with_the_core(pack):
    with zipfile.ZipFile(pack) as z:
        src = z.read(APP + "Working/discovery/seeded_search.py").decode("utf-8")
    tree = ast.parse(src)
    imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imported <= {"__future__", "numpy"}, f"the copy must not reach for the research code: {imported}"
    ns: dict = {}
    exec(compile(src, "seeded_search (the pack's copy)", "exec"), ns)
    from Working.discovery import seeded_search as SS
    assert ns["CUT_ALPHA"] == SS.CUT_ALPHA
    rng = np.random.default_rng(3)
    for i in range(400):
        d = rng.random(int(rng.integers(0, 30))).tolist()
        null = None if i % 17 == 0 else {"distances": rng.random(int(rng.integers(0, 40))).tolist(),
                                          "draws": int(rng.integers(0, 6))}
        assert ns["recommended_cut"](d, null) == SS.recommended_cut(d, null)
        a = float(rng.choice([0.01, 0.05, 0.2]))
        assert ns["recommended_cut"](d, null, alpha=a) == SS.recommended_cut(d, null, alpha=a)


def test_the_starters_carry_the_line_endings_and_modes_their_systems_need(pack):
    with zipfile.ZipFile(pack) as z:
        bat = z.read(f"{TOP}/Start MycoWave demo (Windows).bat")
        mac_info = z.getinfo(f"{TOP}/Start MycoWave demo (Mac).command")
        mac = z.read(mac_info)
        py_info = z.getinfo(APP + "start_demo.py")
    assert b"\r\n" in bat and bat.count(b"\n") == bat.count(b"\r\n"), "cmd.exe misreads a batch file with bare LF"
    assert b"\r" not in mac and mac.startswith(b"#!/bin/bash\n"), "bash fails on a CR"
    assert mac_info.create_system == 3, "the Unix mode bits are read only from a zip entry made 'on Unix'"
    assert (mac_info.external_attr >> 16) & 0o777 == 0o755, "the Mac starter is executable once unzipped"
    assert (py_info.external_attr >> 16) & 0o777 == 0o644


def test_a_manifest_naming_a_slice_the_pack_cannot_carry_is_refused(tmp_path):
    demo, dist = _demo(tmp_path)
    m = demo / "store" / "manifest.json"
    man = json.loads(m.read_text())
    for bad in (str(tmp_path / "elsewhere.npy"),                   # outside the demo folder: the copy could not find it
                "DATA/neurips_demo/slices/a/CH7.npy"):             # inside, but not there
        man["slices"][0]["npy"] = bad
        m.write_text(json.dumps(man))
        with pytest.raises(ValueError, match="slice"):
            TH.build(tmp_path / "x.zip", demo_dir=demo, dist=dist)
        assert not (tmp_path / "x.zip").exists(), "a refused build leaves no zip behind"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _call(url: str, body: dict | None = None, timeout: float = 10.0) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def test_the_unpacked_copy_starts_on_its_own_and_answers_a_drawn_shape(pack, tmp_path):
    where = tmp_path / "Prof's Downloads (copy)"
    with zipfile.ZipFile(pack) as z:
        z.extractall(where)
    app = where / TOP / "app"
    # -E -P: no PYTHONPATH, no current folder, no script folder on the path - the copy must find its own parts
    # (not -I: it also hides the user site, where this machine's webui/.venv keeps one of fastapi's dependencies)
    chk = subprocess.run([sys.executable, "-E", "-P", str(app / "start_demo.py"), "--check"], cwd=tmp_path,
                         capture_output=True, text=True, timeout=180)
    assert chk.returncode == 0, chk.stdout + chk.stderr
    cut = [ln.split(": ", 1)[1] for ln in chk.stdout.splitlines() if ln.startswith("the cut: ")]
    assert cut and Path(cut[0]).resolve() == (app / "Working" / "discovery" / "seeded_search.py").resolve(), chk.stdout

    port = _free_port()
    log_path = tmp_path / "server.log"
    with log_path.open("w") as log:
        p = subprocess.Popen([sys.executable, "-E", "-P", str(app / "start_demo.py"), "--no-browser",
                              "--port", str(port)], cwd=tmp_path, stdout=log, stderr=subprocess.STDOUT)
        try:
            base = f"http://127.0.0.1:{port}"
            t0 = time.time()
            while True:
                try:
                    status, _ = _call(base + "/api/demo/state", timeout=2)
                    break
                except (OSError, urllib.error.URLError):
                    assert p.poll() is None, log_path.read_text()
                    assert time.time() - t0 < 120, "the copy did not start in 2 minutes:\n" + log_path.read_text()
                    time.sleep(0.5)
            assert status == 200
            status, page = _call(base + "/")
            assert status == 200 and b"MycoWave" in page
            shape = [float(np.sin(t / 6.0)) for t in range(60)]
            status, body = _call(base + "/api/demo/seed/sketch", {"values": shape, "seconds": 60.0}, timeout=120)
            found = json.loads(body)
            assert status == 200 and found["matches"] and found["null_draws"] == 6, found
            assert (app / "DATA" / "neurips_demo" / "state").is_dir(), "the visitor's state lives inside the copy"
        finally:
            p.terminate()
            p.wait(timeout=30)
    assert f"http://127.0.0.1:{port}/" in log_path.read_text(), "the window says where the demo is"
