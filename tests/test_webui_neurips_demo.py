"""The NeurIPS demo's server pieces (webui/server/demo_*.py), on a tiny synthetic store: a station answers from the
store and guards its visitor's writes with the claim; the hub hands each device its own station, returns a device
to the station it already holds, says "busy" when all are taken and frees a station that went idle; the QR encoder
round-trips through OpenCV's decoder. Run with webui/.venv (FastAPI)."""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pytest

fastapi = pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "webui" / "server"))

import demo_hub  # noqa: E402
import demo_station  # noqa: E402
from demo_qr import qr_matrix  # noqa: E402

KEY = "k3y"


def _store(tmp: Path) -> Path:
    """Two datasets x 2 channels, one builder setting, enough of everything for every route."""
    st = tmp / "store"
    (st / "chains" / "c1").mkdir(parents=True)
    (st / "auto").mkdir()
    (st / "stats" / "combos").mkdir(parents=True)
    (st / "surrogates").mkdir()
    (st / "clean" / "drops_w300").mkdir(parents=True)
    rng = np.random.default_rng(0)
    slices, research = [], []
    datasets = [{"key": "a", "name": "A", "latin": "a a", "channels": [0, 1], "hours": [0, 1], "blurb": ""},
                {"key": "b", "name": "B", "latin": "b b", "channels": [0, 1], "hours": [0, 1], "blurb": ""}]
    sid = 0
    for d in datasets:
        for ch in d["channels"]:
            sid += 1
            x = rng.standard_normal(3600) * 0.001
            np.save(tmp / f"s{sid}.npy", x)
            np.save(st / "clean" / "drops_w300" / f"{sid}.npy", x.astype(np.float32))
            np.save(st / "surrogates" / f"{sid}.npy", np.stack([rng.standard_normal(3600)] * 2).astype(np.float32))
            slices.append({"id": sid, "dataset": d["key"], "channel": ch, "label": f"CH{ch + 1}", "fs": 1.0, "n": 3600,
                           "units": "V", "npy": str(tmp / f"s{sid}.npy"), "t0_s": 0.0})
            evs = [{"s": 100 * k, "e": 100 * k + 20, "score": 1.0, "onset_idx": 100 * k + 2, "extremum_idx": 100 * k + 8}
                   for k in range(1, 8)]
            (st / "chains" / "c1" / f"{sid}.json").write_text(json.dumps(
                {"combo": "c1", "slice": sid, "n": len(evs), "events": evs, "null": [1, 2, 0, 1], "letters": None}))
            (st / "auto" / f"{sid}.json").write_text(json.dumps({"slice": sid, "n": 0, "events": []}))
            research.append({"slice": sid, "dataset": d["key"], "start": 100, "end": 120, "verdict": "yes"})
    combos = [{"id": "c1", "look_for": "drops", "window_s": 300.0, "detector": "noise_threshold", "knobs": {"k_sigma": 4.0}}]
    (st / "manifest.json").write_text(json.dumps({
        "datasets": datasets, "slices": slices, "combos": combos, "default_combo": "c1",
        "references": [{"key": "r", "label": "R", "combo": "c1"}, {"key": "auto", "label": "Auto", "combo": None}],
        "menu": {"look_for": [], "clean_windows_s": [300.0], "detectors": []}, "null": {"method": "x", "draws": 4}}))
    (st / "library.json").write_text(json.dumps({"events": [], "families": [], "trains": [], "totals": {}}))
    (st / "seeds.json").write_text(json.dumps({"seeds": [
        {"id": "S1", "name": "A A (typical drop)", "dataset": "a", "family": "a-A", "n_kept": 1, "matches": [], "null": [0.5] * 500},
        {"id": "S2", "name": "CH2 drop", "dataset": "b", "family": None, "n_kept": 7, "matches": [], "null": [0.5] * 500}],
        "k": 25}))
    (st / "researcher_events.json").write_text(json.dumps(research))
    (st / "stats" / "library.json").write_text(json.dumps({"a": {"n": 0}}))
    return st


@pytest.fixture
def store(tmp_path):
    st = _store(tmp_path)
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "demo.html").write_text("<!doctype html><title>demo</title>")
    return st, dist, tmp_path / "state"


def _station(store, n=1, hub="http://hub"):
    st, dist, state = store
    return demo_station.create_station(station=n, admin_key=KEY, hub=hub, dist=dist, store_dir=st, state_dir=state)


def test_station_reads_the_store_and_hides_file_paths(store):
    c = TestClient(_station(store))
    m = c.get("/api/demo/manifest").json()
    assert len(m["slices"]) == 4 and all("npy" not in s for s in m["slices"])
    env = c.get("/api/demo/signal/1?a=0&b=3600&px=100").json()
    assert len(env["lo"]) == len(env["hi"]) <= 100 and env["step"] == 36
    assert max(env["hi"]) > 0.1, "a V slice is served in mV"
    assert c.get("/api/demo/signal/99").status_code == 404
    assert c.get("/api/demo/chain/nope/1").status_code == 404
    d = c.get("/api/demo/discovery/c1").json()
    assert d["n"] == 28 and abs(d["null"] - 4.0) < 1e-9 and abs(d["ratio"] - 7.0) < 1e-9
    refs = c.get("/api/demo/references").json()
    assert [r["key"] for r in refs] == ["r", "auto"] and refs[1]["ratio"] is None
    assert c.get("/api/demo/stats?source=library").status_code == 200
    assert c.get("/api/demo/stats?source=nope").status_code == 404
    assert c.get("/api/demo/stats?source=../manifest").status_code == 404, "a source never escapes the store"


def test_snippets_answer_many_short_envelopes_in_one_request(store):
    c = TestClient(_station(store))
    r = c.post("/api/demo/snippets", json={"slice": 1, "spans": [[0, 100], [200, 260]], "px": 20})
    assert r.status_code == 200 and [len(e["lo"]) for e in r.json()] == [20, 20]
    assert c.post("/api/demo/snippets", json={"slice": 1, "spans": [[0, 10]] * 201}).status_code == 400
    assert c.post("/api/demo/snippets", json={"slice": 9, "spans": [[0, 10]]}).status_code == 404


def test_client_routes_fall_back_to_the_page_but_api_routes_never_do(store):
    c = TestClient(_station(store))
    assert c.get("/").text.startswith("<!doctype html>")
    assert c.get("/explore/anything").status_code == 200
    assert c.get("/api/demo/nothing-here").status_code == 404


def test_writes_need_the_current_claim(store):
    c = TestClient(_station(store))
    assert c.post("/api/demo/runs", json={"combo": "c1"}).status_code == 409
    assert c.post("/api/demo/admin/claim", json={"token": "T"}).status_code == 403
    assert c.post("/api/demo/admin/claim", json={"token": "T"}, headers={"x-demo-admin": KEY}).status_code == 200
    assert c.post("/api/demo/runs?token=wrong", json={"combo": "c1"}).status_code == 409
    assert c.post("/api/demo/runs?token=T", json={"combo": "c1"}).status_code == 200
    assert c.post("/api/demo/ping", json={"token": "other"}).json()["mine"] is False
    assert c.post("/api/demo/ping", json={"token": "T"}).json()["mine"] is True


def test_judge_five_is_stable_and_verdicts_persist_until_a_reset(store):
    c = TestClient(_station(store, hub=None))   # standalone: no claim needed
    j1 = c.get("/api/demo/judge/c1").json()
    j2 = c.get("/api/demo/judge/c1").json()
    assert len(j1["items"]) == 5 and j1["items"] == j2["items"]
    assert any(it["researcher"] == "yes" for it in j1["items"]), "a researcher-judged detection is preferred"
    assert c.post("/api/demo/judge", json={"combo": "c1", "item": 0, "verdict": "maybe"}).status_code == 400
    assert c.post("/api/demo/judge", json={"combo": "c1", "item": 9, "verdict": "yes"}).status_code == 404
    r = c.post("/api/demo/judge", json={"combo": "c1", "item": 0, "verdict": "yes"}).json()
    assert r["verdicts"] == {"0": "yes"}
    state_file = store[2] / "station-1.json"
    assert json.loads(state_file.read_text())["verdicts"]["c1"] == {"0": "yes"}
    assert c.post("/api/demo/admin/reset", headers={"x-demo-admin": KEY}).status_code == 200
    assert json.loads(state_file.read_text())["verdicts"] == {} and c.get("/api/demo/judge/c1").json()["verdicts"] == {}


def test_a_restarted_station_keeps_its_visitor(store):
    c = TestClient(_station(store))
    c.post("/api/demo/admin/claim", json={"token": "T"}, headers={"x-demo-admin": KEY})
    assert c.post("/api/demo/runs?token=T", json={"combo": "c1"}).status_code == 200
    again = TestClient(_station(store))          # the launcher started the process again
    assert again.post("/api/demo/ping", json={"token": "T"}).json()["mine"] is True
    assert len(again.get("/api/demo/state").json()["runs"]) == 1


def test_the_minute_check_does_not_hold_the_station(store):
    """The client checks every minute whether its copy was handed on. That check is not input: a tab left open on a
    table must still let its station go after 10 minutes (probe 2026-12-07: the idle clock went back to 0 every
    minute, so the reset could never happen)."""
    app = _station(store)
    c = TestClient(app)
    c.post("/api/demo/admin/claim", json={"token": "T"}, headers={"x-demo-admin": KEY})
    app.state.visitor.last_input = time.time() - 900
    assert c.post("/api/demo/ping", json={"token": "T", "input": False}).json()["mine"] is True
    idle = c.get("/api/demo/admin/status", headers={"x-demo-admin": KEY}).json()["idle_s"]
    assert idle > 890, "the minute check moved the idle clock"
    c.post("/api/demo/ping", json={"token": "T"})                     # a click (the default) does move it
    assert c.get("/api/demo/admin/status", headers={"x-demo-admin": KEY}).json()["idle_s"] < 5


def test_snippets_refuse_a_span_that_is_not_a_pair(store):
    c = TestClient(_station(store))
    assert c.post("/api/demo/snippets", json={"slice": 1, "spans": [[1]]}).status_code == 400
    assert c.post("/api/demo/snippets", json={"slice": 1, "spans": [[1, 5, 9]]}).status_code == 400


def test_large_answers_are_compressed(store):
    """Seeds, the Library and a busy setting's events are 0.5-1.3 MB of JSON: on a crowded hotspot that alone is
    several seconds. gzip cuts them 3-6x."""
    c = TestClient(_station(store))
    r = c.get("/api/demo/signal/1?a=0&b=3600&px=4000", headers={"accept-encoding": "gzip"})
    assert r.status_code == 200 and r.headers.get("content-encoding") == "gzip"


def test_the_seed_index_names_each_family_seed_without_its_matches(store):
    """The Library only needs to know which family has a seed on the shelf; it should not download every seed's
    matches and null to learn it."""
    c = TestClient(_station(store))
    ix = c.get("/api/demo/seed-index").json()
    assert ix == [{"id": "S1", "name": "A A (typical drop)", "dataset": "a", "family": "a-A", "n_kept": 1},
                  {"id": "S2", "name": "CH2 drop", "dataset": "b", "family": None, "n_kept": 7}]


def test_a_drawn_shape_is_searched_on_every_channel(store):
    """Draw a shape (7 Dec): any curve a visitor draws, given a length in time, is searched on every channel like a
    marked stretch, with the same chance level; its own place is nowhere, so nothing is excluded."""
    c = TestClient(_station(store, hub=None))
    t = np.linspace(0, 1, 200)
    wave = (np.sin(2 * np.pi * 2 * t) * 10).round(3).tolist()
    r = c.post("/api/demo/seed/sketch", json={"values": wave, "seconds": 60})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["id"] == "sketch" and out["dataset"] is None and out["seconds"] == 60
    assert out["n_matches"] > 0 and {m["slice"] for m in out["matches"]} <= {1, 2, 3, 4}
    assert 0 < len(out["exemplar"]["v"]) <= 200 and "kept_by_dataset" in out


def test_a_drawing_that_cannot_be_searched_is_refused_in_words(store):
    c = TestClient(_station(store, hub=None))
    wave = (np.sin(np.linspace(0, 6.3, 200)) * 10).round(3).tolist()
    for body in ({"values": [1.0] * 200, "seconds": 60},          # flat: nothing to look for
                 {"values": wave[:10], "seconds": 60},             # a dot, not a shape
                 {"values": wave * 3, "seconds": 60},              # more points than any drawing pad sends
                 {"values": wave, "seconds": 5},                   # shorter than a seed can usefully be
                 {"values": wave, "seconds": 900}):                # longer than 5 minutes
        r = c.post("/api/demo/seed/sketch", json=body)
        assert r.status_code == 400 and r.json()["detail"], body


def test_machine_and_researcher_agree_per_electrode(store):
    """Machine vs human (7 Dec): on one electrode, how many of the researcher's accepted drops Auto-detect found, and of
    Auto-detect's drops on stretches the researcher judged, how many the researcher accepted."""
    st = store[0]
    (st / "auto" / "1.json").write_text(json.dumps({"slice": 1, "n": 3, "events": [
        {"s": 100, "e": 118, "depth_mv": 2.0},      # on the accepted drop e1, and on a stretch judged yes
        {"s": 500, "e": 520, "depth_mv": 1.0},      # on a stretch judged no
        {"s": 900, "e": 910, "depth_mv": 1.0}]}))   # on nothing judged
    lib = json.loads((st / "library.json").read_text())
    lib["events"] = [{"id": "e1", "slice": 1, "dataset": "a", "top": 102, "bottom": 110, "recovery": 116},
                     {"id": "e2", "slice": 1, "dataset": "a", "top": 2000, "bottom": 2010, "recovery": None},
                     {"id": "e3", "slice": 2, "dataset": "a", "top": 100, "bottom": 110, "recovery": 115}]
    (st / "library.json").write_text(json.dumps(lib))
    res = json.loads((st / "researcher_events.json").read_text())
    res.append({"slice": 1, "dataset": "a", "start": 498, "end": 522, "verdict": "no"})
    (st / "researcher_events.json").write_text(json.dumps(res))
    c = TestClient(_station(store))
    assert c.get("/api/demo/agreement/1").json() == {"slice": 1, "accepted": 2, "found": 1, "auto": 3,
                                                      "auto_judged": 2, "auto_accepted": 1, "merged": 0, "merging": 0}
    assert c.get("/api/demo/agreement/2").json()["accepted"] == 1
    assert c.get("/api/demo/agreement/99").status_code == 404


def test_one_long_auto_drop_finds_one_accepted_drop_not_every_one_it_spans(store):
    """Split gill CH4 (7 Dec): one 17-minute Auto-detect drop spans 7 of the researcher's 13 accepted drops, and the
    page said Auto-detect "found 7" though it has 2 drops there. Each Auto-detect drop is credited with at most one
    accepted drop (the largest one-to-one pairing), and the drops it runs together are counted, so the page can say
    "where the researcher saw 3 drops, Auto-detect saw one"."""
    st = store[0]
    (st / "auto" / "1.json").write_text(json.dumps({"slice": 1, "n": 3, "events": [
        {"s": 100, "e": 400, "depth_mv": 2.0},       # spans e1, e2 and e3
        {"s": 1000, "e": 1010, "depth_mv": 1.0},     # on e4 alone
        {"s": 3000, "e": 3010, "depth_mv": 1.0}]}))  # on nothing accepted
    lib = json.loads((st / "library.json").read_text())
    lib["events"] = [{"id": f"e{k}", "slice": 1, "dataset": "a", "top": t, "bottom": t + 5, "recovery": t + 10}
                     for k, t in ((1, 120), (2, 220), (3, 320), (4, 1002), (5, 2000))]
    (st / "library.json").write_text(json.dumps(lib))
    got = TestClient(_station(store)).get("/api/demo/agreement/1").json()
    assert (got["accepted"], got["found"], got["auto"]) == (5, 2, 3)
    assert (got["merged"], got["merging"]) == (3, 1)


def test_live_seed_refuses_stretches_it_cannot_search(store):
    c = TestClient(_station(store, hub=None))
    assert c.post("/api/demo/seed/live", json={"slice": 1, "a": 10, "b": 12}).status_code == 400
    assert c.post("/api/demo/seed/live", json={"slice": 1, "a": 0, "b": 400}).status_code == 400
    assert c.post("/api/demo/seed/live", json={"slice": 1, "a": 3590, "b": 3700}).status_code == 400
    assert c.post("/api/demo/seed/live", json={"slice": 7, "a": 0, "b": 30}).status_code == 404


# ── the hub ──

class _Ports:
    """An httpx transport that reaches in-process stations by port, as the hub reaches real ones."""

    def __init__(self, apps):
        self.clients = {port: TestClient(app) for port, app in apps.items()}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        c = self.clients[request.url.port]
        r = c.request(request.method, request.url.path, content=request.content, headers=dict(request.headers),
                      params=dict(request.url.params))
        return httpx.Response(r.status_code, content=r.content, headers=r.headers)


def _hub(store, n=2):
    apps = {8900 + k: _station(store, n=k) for k in range(1, n + 1)}
    http = httpx.Client(transport=httpx.MockTransport(_Ports(apps)))
    stations = [demo_hub.Station(k, 8900 + k) for k in range(1, n + 1)]
    hub = demo_hub.create_hub(stations=stations, admin_key=KEY, port=8900, public_url="http://booth:8900/",
                              http=http, poll=False)
    return hub, apps


def test_hub_gives_each_device_its_own_station_and_returns_a_device_to_its_own(store):
    hub, apps = _hub(store, n=2)
    d1, d2, d3 = (TestClient(hub, follow_redirects=False) for _ in range(3))
    r1 = d1.get("/claim")
    r2 = d2.get("/claim")
    assert r1.status_code == r2.status_code == 303
    p1, p2 = httpx.URL(r1.headers["location"]).port, httpx.URL(r2.headers["location"]).port
    assert {p1, p2} == {8901, 8902}
    assert d1.get("/claim").headers["location"].split("?")[0] == r1.headers["location"].split("?")[0]
    assert d3.get("/claim").headers["location"] == "/busy"
    assert "busy" in d3.get("/busy").text.lower()
    tok = httpx.URL(r1.headers["location"]).params["claim"]
    assert apps[p1].state.visitor.claim == tok


def test_an_idle_station_is_reset_and_handed_on(store):
    hub, apps = _hub(store, n=1)
    d1, d2 = TestClient(hub, follow_redirects=False), TestClient(hub, follow_redirects=False)
    assert d1.get("/claim").status_code == 303
    assert d2.get("/claim").headers["location"] == "/busy"
    apps[8901].state.visitor.last_input = time.time() - demo_hub.IDLE_RESET_S - 5
    loc = d2.get("/claim").headers["location"]
    assert httpx.URL(loc).port == 8901
    assert apps[8901].state.visitor.claim == httpx.URL(loc).params["claim"]


def test_a_station_that_dies_at_claim_time_is_skipped(store):
    """The hub thinks a station is free (its last poll said so) but the station died since: the visitor gets the
    next free station, not a server error."""
    apps = {8900 + k: _station(store, n=k) for k in (1, 2)}
    ports = _Ports(apps)

    def transport(request: httpx.Request) -> httpx.Response:
        if request.url.port == 8901 and request.url.path.endswith("/admin/claim"):
            raise httpx.ConnectError("station 1 is gone")
        return ports(request)

    http = httpx.Client(transport=httpx.MockTransport(transport))
    stations = [demo_hub.Station(k, 8900 + k) for k in (1, 2)]
    hub = demo_hub.create_hub(stations=stations, admin_key=KEY, port=8900, public_url="http://booth:8900/",
                              http=http, poll=False)
    r = TestClient(hub, follow_redirects=False).get("/claim")
    assert r.status_code == 303 and httpx.URL(r.headers["location"]).port == 8902


def test_hub_front_page_carries_the_qr_and_the_admin_page_needs_the_key(store):
    hub, _ = _hub(store, n=1)
    c = TestClient(hub)
    assert "http://booth:8900/" in c.get("/").text
    assert c.get("/qr.svg").headers["content-type"].startswith("image/svg+xml")
    assert c.get("/admin").status_code == 403
    assert "Stations" in c.get(f"/admin?key={KEY}").text


@pytest.mark.parametrize("text", ["http://192.168.137.1:8900/", "MycoWave", "http://127.0.0.1:8900/claim?x=" + "a" * 40])
def test_the_qr_code_decodes_back_to_its_text(text):
    cv2 = pytest.importorskip("cv2")
    m = np.array(qr_matrix(text), dtype=np.uint8)
    n = m.shape[0]
    img = np.full(((n + 8) * 8, (n + 8) * 8), 255, dtype=np.uint8)
    img[32:32 + n * 8, 32:32 + n * 8] = np.kron(1 - m, np.ones((8, 8), dtype=np.uint8)) * 255
    val, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    assert val == text


def _website_bucket(v, n):
    """Dwij's website's bucket() (fungikit-website js/modules/bundle.js), sample k at time k: n evenly spaced points,
    each sample to the nearest (Math.round: half up), the mean of each, a gap carried forward, a leading gap the first
    value."""
    m = len(v)
    sums, cnt = [0.0] * n, [0] * n
    for k, z in enumerate(v):
        b = min(n - 1, math.floor(k / ((m - 1) or 1) * (n - 1) + 0.5))
        sums[b] += z
        cnt[b] += 1
    out, last = [], None
    for b in range(n):
        if cnt[b]:
            last = sums[b] / cnt[b]
        out.append(last)
    first = next((z for z in out if z is not None), 0.0)
    return [first if z is None else z for z in out]


def test_the_sound_is_the_websites_bucket_means_over_the_stretchs_full_range(store):
    """Listen (10 Dec) plays a stretch as Dwij's MycoKit listen pages play theirs: 20 values a second of sound, each
    the mean of its share of the samples (his website's bucket()), on a scale from the stretch's lowest sample to its
    highest. Served in mV, whatever the slice is stored in."""
    c = TestClient(_station(store))
    x = demo_station.Store(store[0]).x(1)
    for a, b, n in ((0, 3600, 400), (100, 250, 400), (7, 3000, 900)):     # 150 samples on 400 points: gaps
        r = c.get(f"/api/demo/sound/1?a={a}&b={b}&n={n}")
        assert r.status_code == 200, r.text
        out = r.json()
        assert len(out["values"]) == n and out["units"] == "mV"
        assert np.allclose(out["values"], _website_bucket(list(x[a:b]), n), atol=1e-4)
        assert abs(out["lo"] - x[a:b].min()) < 1e-4 and abs(out["hi"] - x[a:b].max()) < 1e-4
    for q in ("a=0&b=3600&n=1", "a=0&b=3600&n=5000", "a=10&b=5&n=400", "a=0&b=99999&n=400", "a=0&b=1&n=400"):
        r = c.get(f"/api/demo/sound/1?{q}")
        assert r.status_code == 400 and r.json()["detail"], q
    assert c.get("/api/demo/sound/99?a=0&b=10&n=400").status_code == 404


def test_the_shapes_with_names_come_from_the_store_or_say_why_not(store):
    """Shapes with names (10 Dec): the lab's named shapes with Dwij's graphs and sound, pre-computed into the store by
    scripts/neurips_demo/precompute_named.py. A store without them says so in words, never with a blank."""
    st = store[0]
    r = TestClient(_station(store)).get("/api/demo/named")
    assert r.status_code == 404 and "precompute_named" in r.json()["detail"]
    named = {"credit": "x", "shapes": [{"key": "sharkfin", "name": "Sharkfin", "clips": [], "seed": None}]}
    (st / "named.json").write_text(json.dumps(named))
    assert TestClient(_station(store)).get("/api/demo/named").json() == named


def test_a_seed_longer_than_a_visitor_can_mark_is_still_searched_exactly():
    """The named shapes' seeds run to 17 minutes, past the 5 minutes the live index is sized for: the cached FFT still
    gives the exact z-normalised distance, because its circular wrap stays below the first window it reads."""
    import demo_live as L

    rng = np.random.default_rng(5)
    x = np.cumsum(rng.standard_normal(3000)) * 0.02 - 450.0
    q = x[1200:2100].copy()                     # 900 samples against an index sized for 100
    d = L.Series(x, m_max=100).profile(q)
    m = len(q)
    qz = (q - q.mean()) / q.std()
    brute = [np.sqrt(np.sum(((w - w.mean()) / w.std() - qz) ** 2))
             for w in (x[i:i + m] for i in range(len(x) - m + 1))]
    assert np.allclose(d, brute, atol=1e-4)          # 2.5e-5 at the self-match itself: a square root of ~0
    assert int(np.argmin(d)) == 1200


def test_the_live_search_finds_what_the_core_finds():
    """demo_live's cached-FFT distance and greedy exclusion reproduce the core's match_exemplar (stumpy.match)."""
    pytest.importorskip("stumpy")
    sys.path.insert(0, str(ROOT))
    from Working.discovery import seeded_search as SS
    import demo_live as L

    rng = np.random.default_rng(3)
    x = np.cumsum(rng.standard_normal(20000)) * 0.01 - 400.0     # a drifting trace with a large offset, as in V*1000
    shape = -np.exp(-np.arange(40) / 6.0) * 3.0
    for at in (1200, 5000, 9100, 15000):
        x[at:at + 40] += shape * rng.uniform(0.5, 2.0)
    q = x[5000 - 5:5000 + 45]
    ser = L.Series(x, m_max=200)
    mine = L.top_k(ser.profile(q), 11, len(q))
    core = SS.candidates(x, q, k=11)
    assert [i for _, i in mine] == [c["index"] for c in core]
    assert np.allclose([d for d, _ in mine], [c["distance"] for c in core], atol=1e-5)
