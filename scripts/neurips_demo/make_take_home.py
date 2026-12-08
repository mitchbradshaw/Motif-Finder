"""Pack the NeurIPS demo for one person on one computer (8 Dec): one station, one port, 127.0.0.1, no hub.

    python scripts/neurips_demo/make_take_home.py --out "<folder>/MycoWave demo.zip" [--dist <built client>]

Build the client first: `npm run build:neurips` in webui/client, or `npx vite build --mode neurips --outDir <dir>`
and pass that folder as --dist (which leaves the booth's dist-neurips alone). The zip holds one folder,
"MycoWave demo/":

    Read me first.txt                           how to start it, for someone who has never seen the repo
    Start MycoWave demo (Windows).bat           CRLF; finds a Python 3.10+ and runs app/start_demo.py
    Start MycoWave demo (Mac).command           LF, executable; the same for a Mac
    app/start_demo.py, requirements.txt         one station, no hub, 127.0.0.1; a private app/.venv when needed
    app/webui/server/demo_station.py, demo_live.py      the booth's, unedited
    app/webui/client/dist-neurips/              the built client
    app/DATA/neurips_demo/store/                the pre-cooked store, whole
    app/DATA/neurips_demo/slices/               the slices the store's manifest names, and only those
    app/Working/discovery/seeded_search.py      the core's recommended_cut, copied alone
    app/BUILD.txt                               when and from which commit

The cut is the one thing the station takes from the core (demo_live imports it): the pack carries a copy of that
function and CUT_ALPHA, so it runs without the research code, and the build checks the copy against the core on random
cases. What stays out: the hub, the seed worker, the visitors' state, logs, probes, screenshots and work files. The
templates live in scripts/neurips_demo/take_home/; tests/test_webui_neurips_take_home.py builds a pack from a fake
demo folder and starts it.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "DATA" / "neurips_demo"
DIST = ROOT / "webui" / "client" / "dist-neurips"
TEMPLATES_DIR = Path(__file__).resolve().parent / "take_home"
TOP = "MycoWave demo"
SLICES = "DATA/neurips_demo/slices/"          # how the manifest names a slice: relative to the station's repo root
SERVER = ("demo_station.py", "demo_live.py")

# template -> its name in the pack, its line ending, its mode
TEMPLATES = [
    ("README.txt", "Read me first.txt", "\r\n", 0o644),
    ("start_windows.bat", "Start MycoWave demo (Windows).bat", "\r\n", 0o644),   # cmd.exe misreads bare LF
    ("start_mac.command", "Start MycoWave demo (Mac).command", "\n", 0o755),      # bash fails on CR
    ("start_demo.py", "app/start_demo.py", "\n", 0o644),
    ("requirements.txt", "app/requirements.txt", "\n", 0o644),
]

CUT_HEADER = '''"""The one function the take-home demo takes from the MycoWave core, copied alone.

The live search keeps the matches closer than this cut. It is Working.discovery.seeded_search.recommended_cut,
copied here by scripts/neurips_demo/make_take_home.py - and checked against the core on random cases when this copy
was made - so the demo runs without the research code.
"""
from __future__ import annotations

import numpy as np

'''


# ── the cut, copied alone ────────────────────────────────────────────────────────────────────────────────────────────

def cut_module_source(core: Path = ROOT / "Working" / "discovery" / "seeded_search.py") -> str:
    """CUT_ALPHA and recommended_cut, cut out of the core's source as they are."""
    src = core.read_text(encoding="utf-8")
    alpha = fn = None
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CUT_ALPHA" for t in node.targets):
            alpha = ast.get_source_segment(src, node)
        elif isinstance(node, ast.FunctionDef) and node.name == "recommended_cut":
            if node.decorator_list:
                raise ValueError(f"{core}: recommended_cut has grown a decorator; the pack's copy cannot carry it")
            fn = ast.get_source_segment(src, node)
    if alpha is None or fn is None:
        raise ValueError(f"{core} no longer defines CUT_ALPHA and recommended_cut at the top level: the pack's copy "
                         "of the cut needs both")
    return CUT_HEADER + alpha + "\n\n\n" + fn + "\n"


def check_cut(src: str, cases: int = 500) -> None:
    """The copy against the core, on random distances, nulls and alphas: the same answer every time, or no pack."""
    import numpy as np

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from Working.discovery import seeded_search as SS

    ns: dict = {}
    exec(compile(src, "the pack's seeded_search", "exec"), ns)
    if ns["CUT_ALPHA"] != SS.CUT_ALPHA:
        raise ValueError("the pack's CUT_ALPHA is not the core's")
    rng = np.random.default_rng(0)
    for i in range(cases):
        d = rng.random(int(rng.integers(0, 40))).tolist()
        null = None if i % 19 == 0 else {"distances": rng.random(int(rng.integers(0, 60))).tolist(),
                                          "draws": int(rng.integers(0, 8))}
        kw = {} if i % 2 else {"alpha": float(rng.choice([0.01, 0.05, 0.1, 0.3]))}
        mine, core = ns["recommended_cut"](d, null, **kw), SS.recommended_cut(d, null, **kw)
        if mine != core:
            raise ValueError(f"the pack's cut disagrees with the core's on case {i}: {mine} vs {core}")


# ── what goes in ─────────────────────────────────────────────────────────────────────────────────────────────────────

def manifest_slices(demo_dir: Path) -> list[Path]:
    """The slice files the store's manifest names. The station loads each relative to its own repo root, so each
    must sit under DATA/neurips_demo/slices/ for the pack to carry it to the same place."""
    man = json.loads((demo_dir / "store" / "manifest.json").read_text(encoding="utf-8"))
    out = []
    for s in man["slices"]:
        npy = str(s.get("npy") or "")
        rel = npy.replace("\\", "/")
        if not rel.startswith(SLICES) or ".." in rel.split("/"):
            raise ValueError(f"slice {s.get('id')}: {npy!r} is not under {SLICES}; the station reads a slice relative "
                             "to its own folder, so the pack could not carry this one")
        f = demo_dir / "slices" / rel[len(SLICES):]
        if not f.is_file():
            raise ValueError(f"slice {s.get('id')}: {f} is not there")
        out.append(f)
    return out


def _git(*args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def build_note(demo_dir: Path, dist: Path) -> str:
    man = json.loads((demo_dir / "store" / "manifest.json").read_text(encoding="utf-8"))
    commit, branch = _git("rev-parse", "--short", "HEAD") or "unknown", _git("rev-parse", "--abbrev-ref", "HEAD")
    dirty = " (with uncommitted changes)" if _git("status", "--porcelain", "--untracked-files=no") else ""
    page = dist / "demo.html"
    return "\n".join([
        "MycoWave demo, take-home copy",
        f"made:    {time.strftime('%Y-%m-%d %H:%M')} by scripts/neurips_demo/make_take_home.py",
        f"code:    {branch or '?'} at {commit}{dirty}",
        f"client:  built {time.strftime('%Y-%m-%d %H:%M', time.localtime(page.stat().st_mtime))}",
        f"store:   built {man.get('built', '?')}: {len(man['datasets'])} recordings, {len(man['slices'])} electrodes",
        ""])


def entries(demo_dir: Path, dist: Path, code_root: Path = ROOT) -> list[tuple[str, Path | bytes, int]]:
    """(name inside the pack's folder, a file or the bytes, mode) for everything the pack holds. Raises before
    anything is written when the store names a slice the pack cannot carry or the client is not built."""
    slices = manifest_slices(demo_dir)
    if not (dist / "demo.html").is_file():
        raise ValueError(f"{dist} holds no demo.html: build the client first (npm run build:neurips)")
    cut = cut_module_source(code_root / "Working" / "discovery" / "seeded_search.py")
    check_cut(cut)
    out: list[tuple[str, Path | bytes, int]] = []
    for tpl, name, eol, mode in TEMPLATES:
        text = (TEMPLATES_DIR / tpl).read_text(encoding="utf-8").replace("\r\n", "\n")
        out.append((name, text.replace("\n", eol).encode("utf-8"), mode))
    for name in SERVER:
        out.append((f"app/webui/server/{name}", code_root / "webui" / "server" / name, 0o644))
    out.append(("app/Working/__init__.py", b"", 0o644))
    out.append(("app/Working/discovery/__init__.py", b'"""The take-home copy of the core: the cut alone."""\n', 0o644))
    out.append(("app/Working/discovery/seeded_search.py", cut.encode("utf-8"), 0o644))
    for f in sorted(p for p in dist.rglob("*") if p.is_file() and p.suffix != ".map"):
        out.append((f"app/webui/client/dist-neurips/{f.relative_to(dist).as_posix()}", f, 0o644))
    store = demo_dir / "store"
    for f in sorted(p for p in store.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        out.append((f"app/DATA/neurips_demo/store/{f.relative_to(store).as_posix()}", f, 0o644))
    for f in slices:
        out.append((f"app/DATA/neurips_demo/slices/{f.relative_to(demo_dir / 'slices').as_posix()}", f, 0o644))
    out.append(("app/BUILD.txt", build_note(demo_dir, dist).encode("utf-8"), 0o644))
    return out


# ── the zip ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def build(out: Path, *, demo_dir: Path = DEMO, dist: Path = DIST, code_root: Path = ROOT) -> dict:
    """Write the pack to `out` (via a .part file, so a failed build leaves no zip). Every entry is marked as made on
    Unix with its mode, which is what makes the Mac starter executable once unzipped; Windows ignores the mode."""
    items = entries(demo_dir, dist, code_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    raw = 0
    try:
        with zipfile.ZipFile(part, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, src, mode in items:
                data = src if isinstance(src, bytes) else src.read_bytes()
                when = time.localtime(src.stat().st_mtime if isinstance(src, Path) else time.time())[:6]
                zi = zipfile.ZipInfo(f"{TOP}/{name}", date_time=when)
                zi.create_system = 3
                zi.external_attr = (0o100000 | mode) << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, data, compresslevel=6)
                raw += len(data)
        os.replace(part, out)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    return {"zip": str(out), "files": len(items), "bytes": raw, "zip_bytes": out.stat().st_size}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True, help="the zip to write")
    ap.add_argument("--dist", default=str(DIST), help="the built client (default: webui/client/dist-neurips)")
    ap.add_argument("--demo", default=str(DEMO), help="the demo folder holding store/ and slices/")
    a = ap.parse_args()
    info = build(Path(a.out), demo_dir=Path(a.demo), dist=Path(a.dist))
    print(f"{info['zip']}: {info['files']} files, {info['bytes'] / 1e6:.1f} MB packed into "
          f"{info['zip_bytes'] / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
