"""Start the MycoWave demo on this computer: one visitor, at http://127.0.0.1:<port>/, nothing sent anywhere.

    python app/start_demo.py               opens the demo in your browser
    python app/start_demo.py --no-browser  only prints the address
    python app/start_demo.py --check       says what it would use, and stops

The two "Start MycoWave demo" files next to the app folder run this with a Python they find. It needs Python 3.10 or
newer and four packages (numpy, scipy, fastapi, uvicorn). If the Python it was started with lacks any of them (or has
one that fails to import), it makes a private environment in app/.venv once (this needs the internet), installs its
own copies of all four there - never into your own Python - and runs itself with that environment from then on. The
environment does not see your Python's packages, so a broken one there cannot follow the demo in.

This is the booth's station (webui/server/demo_station.py) run for one person, with no hub: packed by
scripts/neurips_demo/make_take_home.py. Kept parseable by old Pythons, so one says it is too old instead of failing.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

APP = Path(__file__).resolve().parent
STORE = APP / "DATA" / "neurips_demo" / "store"
DIST = APP / "webui" / "client" / "dist-neurips"
VENV = APP / ".venv"
NEEDED = ("numpy", "scipy", "fastapi", "uvicorn")
FIRST_PORT = 8960
PORTS = 40
INSTALL_BY_HAND = "    python -m pip install numpy scipy fastapi uvicorn"


def say(*lines):
    for line in lines:
        print(line, flush=True)


def stop(*lines):
    say("", *lines)
    say("")
    sys.exit(1)


def missing_packages():
    out = []
    for name in NEEDED:
        try:
            __import__(name)
        except Exception:           # not there, or an install broken enough to fail on import
            out.append(name)
    return out


def venv_python():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run_in_private_env(argv, missing):
    """This Python lacks some packages: use (or make, once) app/.venv, install all four there, run this with it."""
    if os.environ.get("MYCOWAVE_DEMO_ENV") == "1":
        stop("The private environment in app/.venv still lacks " + ", ".join(missing) + ".",
             "Delete the app/.venv folder and start again. If that fails too, install them into your Python:",
             INSTALL_BY_HAND)
    py = venv_python()
    if not py.exists():
        say("This Python lacks " + ", ".join(missing) + ".",
            "First start: making a private environment in app/.venv with its own copies of " + ", ".join(NEEDED) + ".",
            "This happens once, needs the internet and takes a few minutes. Your own Python is not changed.", "")
        r = subprocess.run([sys.executable, "-m", "venv", str(VENV)])
        if r.returncode != 0 or not py.exists():
            stop("Could not make the private environment (see the message above).",
                 "Install the packages into your Python instead, then start again:", INSTALL_BY_HAND)
    if subprocess.run([str(py), "-c", "pass"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        stop("The private environment in app/.venv does not run (was the Python that made it removed?).",
             "Delete the app/.venv folder and start again.")
    ready = subprocess.run([str(py), "-c", "import " + ", ".join(NEEDED)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if not ready:
        say("Installing " + ", ".join(NEEDED) + " into app/.venv ...", "")
        r = subprocess.run([str(py), "-m", "pip", "install", "--disable-pip-version-check", "--prefer-binary",
                            "-r", str(APP / "requirements.txt")])
        if r.returncode != 0:
            stop("Installing the packages failed (see the messages above).",
                 "Check the internet connection and start again: it carries on from where it stopped.")
    env = dict(os.environ, MYCOWAVE_DEMO_ENV="1")
    child = subprocess.Popen([str(py), str(Path(__file__).resolve())] + list(argv), env=env)
    try:
        sys.exit(child.wait())
    except KeyboardInterrupt:           # Ctrl+C reaches both; the child stops itself
        sys.exit(child.wait())


def free_port():
    for port in range(FIRST_PORT, FIRST_PORT + PORTS):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    stop("No free port between %d and %d." % (FIRST_PORT, FIRST_PORT + PORTS - 1),
         "Close another copy of the demo, or start it with --port and a number.")


def state_dir():
    """Where the visitor's runs are kept: inside this folder, or the temp folder when this one is read-only."""
    for d in (APP / "DATA" / "neurips_demo" / "state", Path(tempfile.gettempdir()) / "mycowave-demo-state"):
        try:
            d.mkdir(parents=True, exist_ok=True)
            probe = d / ".can-write"
            probe.write_text("ok")
            probe.unlink()
            return d
        except OSError:
            continue
    stop("Nowhere to keep the demo's state: this folder and the temp folder are both read-only.")


def check():
    import fastapi
    import numpy
    import scipy
    import uvicorn
    from Working.discovery import seeded_search
    say("Python %s at %s" % (sys.version.split()[0], sys.executable),
        "packages: numpy %s, scipy %s, fastapi %s, uvicorn %s"
        % (numpy.__version__, scipy.__version__, fastapi.__version__, uvicorn.__version__),
        "the cut: %s" % Path(seeded_search.__file__).resolve())
    m = json.loads((STORE / "manifest.json").read_text(encoding="utf-8"))
    page = DIST / "demo.html"
    say("the store: %s (built %s): %d recordings, %d electrodes"
        % (STORE, m.get("built", "?"), len(m["datasets"]), len(m["slices"])),
        "the page: %s%s" % (page, "" if page.exists() else "  <- MISSING"))
    if not page.exists():
        sys.exit(1)
    say("ok")


def serve(port, open_browser):
    import demo_live
    import demo_station
    import uvicorn
    app = demo_station.create_station(station=1, admin_key=secrets.token_urlsafe(24), hub=None, dist=DIST,
                                      store_dir=STORE, state_dir=state_dir(), state_name="take-home-%d.json" % port)
    # the live search's index (a few seconds), built before the first visitor asks
    threading.Thread(target=demo_live.warm, args=(app.state.store,), name="warm", daemon=True).start()
    url = "http://127.0.0.1:%d/" % port

    def announce():
        t0 = time.time()
        while time.time() - t0 < 120:
            try:
                socket.create_connection(("127.0.0.1", port), timeout=1).close()
                break
            except OSError:
                time.sleep(0.25)
        else:
            return
        say("", "  The MycoWave demo is running at   " + url, "",
            "  " + ("Your browser should open it now; if not, open that address yourself." if open_browser
                    else "Open that address in your browser."),
            "  Keep this window open while you use the demo. Close it, or press Ctrl+C, to stop.", "")
        if open_browser:
            webbrowser.open(url)

    threading.Thread(target=announce, name="announce", daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    ap = argparse.ArgumentParser(description="Start the MycoWave demo on this computer.")
    ap.add_argument("--port", type=int, default=None, help="default: the first free port from %d" % FIRST_PORT)
    ap.add_argument("--no-browser", action="store_true", help="only print the address")
    ap.add_argument("--check", action="store_true", help="say what would be used, and stop")
    a = ap.parse_args(argv)
    if sys.version_info < (3, 10):
        stop("This is Python %s; the demo needs Python 3.10 or newer." % sys.version.split()[0],
             "Install one from https://www.python.org/downloads/ and start again.")
    sys.path[:0] = [str(APP / "webui" / "server"), str(APP)]       # this copy's parts, before anything else
    missing = missing_packages()
    if a.check:
        if missing:
            stop("This Python lacks " + ", ".join(missing) + ".",
                 "Start the demo normally to install them into app/.venv, or install them yourself:", INSTALL_BY_HAND)
        check()
        return
    if missing:
        run_in_private_env(argv, missing)
    port = a.port or free_port()
    say("Starting the MycoWave demo (Python %s) ..." % sys.version.split()[0])
    try:
        serve(port, not (a.no_browser or os.environ.get("MYCOWAVE_NO_BROWSER") == "1"))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
