"""Card mode's programs (PLAN-dashboard step 6b, gate G6b.1; D6): the channel in `serve --card --observe`
(neuro/card/live.py) and `record --card` (neuro/card/record.py) on a made-up desktop at the card's pace - the phases,
`about` with the card and the window's place, every `say` line in the log ring, a snapshot a look with the user's
forwarded keys in the Motor's form, `flag`, `quit`, `rec_stop`, every other command dropped with its line, the channel
taken by another program. Every test has its own block names, so a running owner is never touched."""
import itertools
import json
import os
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from neuro.card import live, record, source
from neuro.card.keys import KeyTap
from neuro.config import Config
from neuro.dash import channel as C
from test_card_live import FakePerceiver
from test_card_record import _desktop, paced

N = itertools.count()
AT = (263, 142)


@pytest.fixture
def ends():
    made = []
    prefix = f"neuro.dash.test6b.{os.getpid()}.{next(N)}"
    yield prefix, made
    for x in reversed(made):
        x.close()


@pytest.fixture
def seen(monkeypatch):
    """Every status word, `about` and snapshot the owner writes, in order (the header is read too seldom by a
    dashboard to catch a short phase)."""
    got = SimpleNamespace(phases=[], about=[], snaps=[])
    st, ab, sn = C.Publisher.status, C.Publisher.about, C.Publisher.state

    def status(self, word):
        got.phases.append(C.unpack_status(word))
        st(self, word)

    def about(self, d):
        got.about.append(dict(d))
        ab(self, d)

    def state(self, data, tick):
        got.snaps.append(json.loads(data))
        sn(self, data, tick)

    monkeypatch.setattr(C.Publisher, "status", status)
    monkeypatch.setattr(C.Publisher, "about", about)
    monkeypatch.setattr(C.Publisher, "state", state)
    return got


def _phases(seen):
    out = []
    for p in seen.phases:
        if not out or out[-1] != p["phase"]:
            out.append(p["phase"])
    return out


class Dash:
    """A dashboard: its commands, its reader (opened as soon as the owner makes the blocks), and its beat."""

    def __init__(self, ends):
        self.stop, self.sent = threading.Event(), []
        self.cmd = C.Commands(ends[0])
        self.r = C.Reader(ends[0], retry_s=0)
        ends[1].extend([self.cmd, self.r, self])
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()

    def _run(self):
        while not self.stop.is_set():
            self.cmd.beat(False)
            self.r.attach()
            self.stop.wait(0.05)

    def phase(self):
        b = self.r.bot() if self.r.attach() else None
        return None if b is None else b["phase"]

    def when(self, phase, s=20.0):
        end = time.perf_counter() + s
        while self.phase() != phase:
            assert time.perf_counter() < end, f"never {phase!r} (at {self.phase()!r})"
            time.sleep(0.01)

    def send(self, kind):
        self.sent.append(self.cmd.send(kind))

    def lines(self):
        return [t for _, t in self.r.lines()]

    def close(self):
        self.stop.set()
        self.th.join(1)


class FakeMaps:
    """`which` says "no map" `asks` times, then 104; a perceiver per parity."""

    def __init__(self, per, asks=0):
        self.per, self.asks = per, asks
        self.profile = SimpleNamespace(name="Tester", path="profiles/Tester.toml")

    def picture(self, raw, at):
        return np.zeros((4, 4, 3), np.uint8)

    def which(self, pictures):
        self.asks -= 1
        return SimpleNamespace(map_id=None if self.asks >= 0 else 104, why="the minimap is not seen")

    def warm(self, map_id, reader, finder):
        return False

    def perceiver(self, map_id, parity):
        return self.per, None


def _serve(ends, tmp_path, pics, maps, said=None, **kw):
    said = [] if said is None else said
    rc = live.serve_card(tmp_path / "out", Config(), frames=paced(pics), view=False, maps=maps, say=said.append,
                         rendezvous=tmp_path / "rv.json", dash_prefix=ends[0], **kw)
    runs = sorted((tmp_path / "out").iterdir())
    return rc, runs, said


def _ticks(run):
    return [json.loads(x) for x in (run / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]


def _card_frame(seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, 256, (source.H, source.W, 2), np.uint8)


def _desk(seed: int) -> np.ndarray:
    return _desktop(AT, seed)


def _many(make, n: int) -> list:
    """n frames of three made ones, by reference (a card frame is 4 MB: n made ones would hold GBs)."""
    three = [make(s) for s in range(3)]
    return [three[i % 3] for i in range(n)]


# ------------------------------------------------------------------------------------------- serve --card --observe
def test_serve_card_says_each_stretch_its_window_and_every_line(ends, tmp_path, seen):
    d = Dash(ends)
    per = FakePerceiver(lie=lambda i: 10 <= i < 25)
    pics = _many(_card_frame, 60) + [_desktop(AT, 0)] * 240     # the window not seen for 1 s
    rc, runs, said = _serve(ends, tmp_path, pics, FakeMaps(per, asks=2), alarm=lambda there: [time.sleep(0.01)
                                                                                                 for _ in iter(there, False)])
    assert rc == 0 and len(runs) == 1
    ph = _phases(seen)
    assert ph[:2] == ["none", "starting up"] and ph[-1] == "gone"
    want = ["waiting for the game window", "asking the map", "observing", "siren", "observing"]
    it = iter(ph)
    assert all(w in it for w in want), ph                                   # each, in this order
    assert all(p["program"] == "serve" and p["keys_up"] for p in seen.phases[1:])
    ab = seen.about[-1]
    assert ab["card"] is True and ab["character"] == "Tester" and ab["map"] == 104
    places = [a.get("window") for a in seen.about]
    assert None in places and list(AT) in places                            # not seen, then where it is
    log = (runs[0] / "log.txt").read_text(encoding="utf-8").splitlines()
    ring = d.lines()
    assert [x for x in said if x in ring] == said                           # every line of the program's own
    run_lines = [x for x in log if "s " in x[:12]]
    assert run_lines and all(x in ring for x in run_lines)                  # and every line of the run's log


def test_a_snapshot_a_look_with_the_forwarded_keys_in_the_motors_form(ends, tmp_path, seen):
    Dash(ends)
    tap, stop = KeyTap(tmp_path / "rv.json", say=lambda m: None), threading.Event()

    def forward():
        while not stop.is_set():
            t = time.perf_counter()
            tap.note((0x2C, False), False, t)                               # z down ... up 10 ms later
            tap.note((0x2C, False), True, t + 0.01)
            tap.poll()
            time.sleep(0.1)
        tap.close()

    th = threading.Thread(target=forward, daemon=True)
    th.start()
    per = FakePerceiver()
    rc, runs, _ = _serve(ends, tmp_path, _many(_desk, 200), FakeMaps(per))
    stop.set()
    th.join(2)
    ticks = _ticks(runs[0])
    looks = [s for s in seen.snaps if not s.get("end")]
    assert rc == 0 and len(looks) == len(ticks) >= 40
    kj = [[r["t"], r["key"], r["down"]] for r in map(json.loads, (runs[0] / "keys.jsonl").read_text(
        encoding="utf-8").splitlines())]
    got = [k for s in looks for k in s["keys"]]
    assert len(got) > 10 and got == kj[:len(got)]                           # each once, in order, as keys.jsonl
    assert [s["keys"] for s in looks] == [r["timings"]["keys"] for r in ticks]
    assert all(s["down"] == r["timings"]["down"] for s, r in zip(looks, ticks))
    for s, r in zip(looks, ticks):                                          # the snapshot is the look's record
        tm = r["timings"]
        assert s["ms"]["perceive"] == tm["tick_ms"] and s["ms"]["gap"] == tm["gap_ms"]
        assert s["parts"] == tm["parts"] and "publish" in tm["parts"] and s["mobs"] == tm["mobs"]
        assert s["t"] == round(r["obs"]["t"], 4) and s["mode"] == "OBSERVE" and s["map"] == 104
        assert s["draw"] == tm["draw"] == {} and s["t0"] > 0 and tm["parts"]["draw"] >= 0   # (a perceiver with no tracks)
    assert ticks[1]["timings"]["gap_ms"] > 0


def test_flag_is_a_line_and_the_looks_field_others_are_dropped_and_quit_ends_it(ends, tmp_path, seen):
    d = Dash(ends)
    per = FakePerceiver()
    out = {}
    th = threading.Thread(target=lambda: out.update(zip(("rc", "runs", "said"), _serve(
        ends, tmp_path, _many(_desk, 60 * 30), FakeMaps(per)))), daemon=True)
    th.start()
    d.when("observing")
    time.sleep(0.3)
    for kind in ("flag", "hunt", "abort", "rec_start", "flag"):
        d.send(kind)
        time.sleep(0.1)
    time.sleep(0.2)
    t_quit = time.perf_counter()
    d.send("quit")
    th.join(10)
    assert not th.is_alive() and time.perf_counter() - t_quit < 1.0     # quit ends it as closing its window does
    rc, runs, said = out["rc"], out["runs"], out["said"]
    assert rc == 0 and len(runs) == 1
    log = (runs[0] / "log.txt").read_text(encoding="utf-8")
    assert "FLAG 1" in log and "FLAG 2" in log and "stopped by the dashboard's Exit" in log
    flags = [r["flags"] for r in _ticks(runs[0]) if "flags" in r]
    assert flags == [[1], [2]]
    ring = d.lines()                                                        # (only the lines not read before)
    for kind in ("hunt", "abort", "rec_start"):
        assert any(f"{kind} (the dashboard) ignored" in s for s in ring), kind
    n = json.loads((runs[0] / "numbers.json").read_text(encoding="utf-8"))
    assert n["looks"] == len(_ticks(runs[0])) and n["status"] == "stopped by the dashboard's Exit"
    assert d.r.bot()["ack"] == d.sent[-1]                                   # every command answered


def test_quit_while_it_waits_for_the_window_ends_it(ends, tmp_path):
    d = Dash(ends)
    out = {}
    th = threading.Thread(target=lambda: out.update(rc=_serve(ends, tmp_path, _many(_card_frame, 900),
                                                               FakeMaps(FakePerceiver()))[0]), daemon=True)
    th.start()
    d.when("waiting for the game window")
    t = time.perf_counter()
    d.send("quit")
    th.join(5)
    assert not th.is_alive() and out["rc"] == 0 and time.perf_counter() - t < 1.0


def test_serve_card_with_the_channel_taken_says_so_and_runs(ends, tmp_path):
    other = C.Publisher(ends[0])
    ends[1].append(other)
    per = FakePerceiver()
    rc, runs, said = _serve(ends, tmp_path, [_desktop(AT, 0)] * 120, FakeMaps(per))
    assert rc == 0 and len(per.got) > 20 and any("runs without it" in s for s in said)


# ------------------------------------------------------------------------------------------- record --card
def _record(ends, tmp_path, pics, said, **kw):
    return record.record_card(tmp_path / "card", frames=paced(pics), view=False, gop=10, chunk=60, say=said.append,
                              rendezvous=tmp_path / "rv.json", dash_prefix=ends[0], **kw)


@pytest.mark.parametrize("kind", ["rec_stop", "quit"])
def test_record_card_ends_by_the_dashboard_with_its_video_closed(ends, tmp_path, seen, kind):
    d = Dash(ends)
    said, out = [], {}
    pics = _many(_desk, 60 * 20)
    th = threading.Thread(target=lambda: out.update(rc=_record(ends, tmp_path, pics, said)), daemon=True)
    th.start()
    d.when("recording")
    time.sleep(1.0)
    d.send("flag")                                                          # not offered in `record --card`: dropped
    time.sleep(0.1)
    t = time.perf_counter()
    d.send(kind)
    th.join(15)
    assert not th.is_alive() and out["rc"] == 0
    rec = next((tmp_path / "card").iterdir())
    n = json.loads((rec / "numbers.json").read_text(encoding="utf-8"))
    assert n["beat"]["n"] < 60 * 5 and n["video"]["dropped"] == 0 and not n["video"]["error"]
    assert 0 <= n["beat"]["n"] - n["video"]["frames"] <= 30        # (before the window's first find: not cut, C11)
    assert (rec / "frames_0000.mkv").stat().st_size > 0 and json.loads((rec / "video.json").read_text("utf-8"))
    assert n["t0"] < t                                                      # the recording's clock, for the click's delay
    ph = _phases(seen)
    assert ph[-3:] == ["recording", "recording ending", "gone"] and all(p["program"] == "record" for p in seen.phases[1:])
    assert all(p["rec"] for p in seen.phases if p["phase"] == "recording")
    assert [a.get("window") for a in seen.about][-1] == list(AT) and seen.about[-1]["card"] is True
    log = (rec / "log.txt").read_text(encoding="utf-8").splitlines()
    ring = d.lines()
    assert log and [x for x in log if x in ring] == log                     # every line, the numbers at the end too
    assert any("flag (the dashboard) ignored" in x for x in ring)
    assert any(("Rec stop" if kind == "rec_stop" else "Exit") in x for x in log)
    assert d.r.bot()["ack"] == d.sent[-1]


def test_record_card_with_the_channel_taken_says_so_and_records(ends, tmp_path):
    other = C.Publisher(ends[0])
    ends[1].append(other)
    said = []
    rc = _record(ends, tmp_path, [_desktop(AT, 0)] * 30, said)
    assert rc == 0 and any("runs without it" in s for s in said)
    rec = next((tmp_path / "card").iterdir())
    n = json.loads((rec / "numbers.json").read_text(encoding="utf-8"))
    assert n["beat"]["n"] == 30 and 0 < n["video"]["frames"] <= 30   # (before the window's first find: not cut, C11)
