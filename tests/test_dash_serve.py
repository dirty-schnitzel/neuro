"""The dashboard's buttons, the phases and the character's file in serve and record (PLAN-dashboard step 1; gates G1.4,
G1.7, G1.8 without the game): the programs' real loops with a fake screen and keyboard, and a headless dashboard on a
thread that writes real commands into a channel of its own name and reads the answers."""
import json
import os
import re
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import cv2
import pytest

import neuro.runtime.record as record
import neuro.runtime.runner as runner
from neuro import profile
from neuro.config import Config
from neuro.dash import channel as C
from neuro.dash.link import Link, open_link
from test_record import FakeVideo
from test_runner import FX, FakeKeyboard, FakeScreen, FakeSight, _clean_map, hunting  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
N = iter(range(10 ** 6))
pause = threading.Event().wait                              # (time.sleep is patched away in these tests)


class Dash:
    """A headless dashboard: `play(self)` runs on a thread while the program runs on the test's."""

    def __init__(self, prefix, play):
        self.prefix, self.play, self.error, self.lines = prefix, play, None, []
        self.r, self.cmd = C.Reader(prefix, retry_s=0), C.Commands(prefix)
        self.th = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        try:
            self.until(self.r.attach)
            self.play(self)
        except Exception as e:                               # noqa: BLE001 - told by the test
            self.error = e
            self.cmd.send("quit")
            self.cmd.beat(False)

    def until(self, what, s=20.0):
        end = time.perf_counter() + s
        while not (got := what()):
            self.cmd.beat(False)
            if self.r.b:
                self.lines += [x for _, x in self.r.lines()]
            assert time.perf_counter() < end, f"never: {what}; {self.r.bot() if self.r.b else None}; {self.lines[-6:]}"
            pause(0.002)
        return got

    def phase(self, name):
        self.until(lambda: self.r.bot()["phase"] == name)

    def said(self, what):
        return self.until(lambda: next((x for x in self.lines if what in x), None))

    def press(self, kind):
        n = self.cmd.send(kind)
        self.until(lambda: self.r.bot()["ack"] >= n)


@pytest.fixture
def world(tmp_path, monkeypatch, hunting):                  # noqa: F811
    """Everything fake but the programs, the recorder, the link and the channel. -> a namespace with `serve(play)`,
    `record(play)` and what they left behind."""
    w = SimpleNamespace(phases=[], filed=[], screen=FakeScreen, focus=None, sirens=[], kb=None)
    prefix = f"neuro.dash.test.{os.getpid()}.serve{next(N)}"

    def make_kb(hwnd, *_):
        w.kb = FakeKeyboard(hwnd, w.focus)
        return w.kb

    def siren(still_there, max_s=120.0):
        while still_there():
            w.sirens.append(1)
            pause(0.005)

    for mod in (runner, record):
        monkeypatch.setattr(mod, "find_window", lambda: 1)
        monkeypatch.setattr(mod, "Keyboard", make_kb)
        monkeypatch.setattr(mod, "Screen", lambda hwnd, **k: w.screen(hwnd))
        monkeypatch.setattr(mod, "chirp", lambda up: None)
        monkeypatch.setattr(mod, "lie_alarm", siren)
        monkeypatch.setattr(mod, "ASSETS", FX)
    monkeypatch.setattr(runner, "alarm", lambda: None)
    monkeypatch.setattr(runner.time, "sleep", lambda s: pause(0.001))
    monkeypatch.setattr(record, "VideoWriter", FakeVideo)
    monkeypatch.setattr(record, "blip", lambda on: None)
    monkeypatch.setattr(record, "free_gb", lambda path: 500.0)
    monkeypatch.setattr(record, "file_later", lambda out, say=print, cmd="add": w.filed.append((Path(out), cmd)))
    monkeypatch.setenv("MAPLE_CORPUS", str(tmp_path / "corpus"))
    monkeypatch.setattr(profile, "_active", {"name": None, "key": None, "profile": None})
    nobody = lambda vk: False                                # noqa: E731 - no key is pressed: only the buttons
    cfg = w.cfg = Config()

    def go(call, play, **kw):
        link = Link(C.Publisher(prefix), kw.pop("program", "serve"))
        real = link.phase

        def phase(name, keys_up):                            # the truth of "keys up" at the moment it is written
            w.phases.append((name, keys_up, set(w.kb.held) if w.kb else set()))
            real(name, keys_up)
        link.phase = phase
        d = w.dash = Dash(prefix, play)
        d.th.start()
        try:
            code = call(link, **kw)
        finally:
            d.th.join(10)
            d.lines += [x for _, x in d.r.lines()] if d.r.b else []
            d.r.close()
            d.cmd.close()
        if d.error is not None:
            raise d.error
        assert not [x.name for x in threading.enumerate() if x.name in ("lie-watch", "lie-siren")]
        for name, up, held in w.phases:
            assert not (up and held), (name, held)
        return code

    w.serve = lambda play, **kw: go(lambda link, **k: runner.serve(
        tmp_path / "manual", cfg, hotkeys=runner.linked_keys(cfg, link, nobody), rec_root=tmp_path / "incoming",
        link=link, **k), play, **kw)
    w.record = lambda play, labels=(): go(lambda link: record.record(
        tmp_path / "incoming", cfg, hotkeys=runner.LinkedKeys(
            [cfg.keys.start, cfg.keys.stop], link, {cfg.keys.start: "rec_start", cfg.keys.stop: "rec_stop"}, nobody),
        labels=labels, link=link), play, program="record")
    w.hunts = lambda: sorted(p for p in (tmp_path / "manual").iterdir() if p.is_dir())
    w.session = lambda out: json.loads((out / "session.json").read_text(encoding="utf-8"))
    return w


def _ticks(out):
    return [json.loads(x) for x in (out / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]


def test_every_button_does_what_its_key_does(world, monkeypatch):
    monkeypatch.setattr(runner, "_platform_here", lambda rig, say, frame=None: (10005063, 3, "platform 3"))

    def play(d):
        d.phase("idle")
        d.press("mode")
        assert d.until(lambda: d.r.bot()["mode"] == "platform")
        d.press("mark")
        d.said("marked platform 3")
        d.press("mode")
        d.until(lambda: d.r.bot()["mode"] == "auto")
        d.press("flag")                                     # between hunts: a line
        d.said("FLAG 1")
        d.press("hunt")
        d.phase("hunting")
        assert not d.r.bot()["keys_up"] and d.r.bot()["program"] == "serve"
        d.press("rec_start")
        d.until(lambda: d.r.bot()["rec"])
        d.press("flag")
        d.press("flag")
        d.press("mode")
        d.said("F10 ignored: a hunt is running")
        d.press("rec_stop")
        d.until(lambda: not d.r.bot()["rec"])
        d.press("hunt")                                     # nothing takes it in a hunt
        d.until(lambda: any("hunt (the dashboard) ignored: not while the bot is at 'hunting'" in x for x in d.lines))
        d.press("stop")
        d.said("hunt #1 ended: stopped by F8")
        d.phase("idle")
        d.press("quit")
    assert world.serve(play) == 0
    (out,) = world.hunts()
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert "stopped by F8" in log and "FLAG 2" in log and "FLAG 3" in log and "FLAG 1" not in log
    assert [x["flags"] for x in _ticks(out) if "flags" in x] in ([[2], [3]], [[2, 3]])
    for line in log.splitlines():                            # every `say` line of the hunt is in the ring too
        assert line in world.dash.lines or re.match(r"(map|marked) ", line), line
    ((rec, cmd),) = world.filed
    assert cmd == "add" and world.session(rec)["labels"] == ["ui-recording"]
    assert "FLAG 2" in (rec / "log.txt").read_text(encoding="utf-8")
    names = [n for n, _, _ in world.phases]
    names = [n for n, was in zip(names, [None, *names]) if n != was]             # (the loop and serve both say "hunt ending")
    assert names[0] == "starting up" and names[-1] == "gone" and "marking a platform" in names
    k = names.index("hunt starting")
    assert names[k:k + 4] == ["hunt starting", "hunting", "hunt ending", "idle"]
    assert world.dash.lines[-1].endswith("quit") and world.kb.events[-1] == ("release_all", None)


def test_two_clicks_in_one_tick_are_taken_in_their_order(world):
    def play(d):
        d.phase("idle")
        d.press("hunt")
        d.phase("hunting")
        d.cmd.send("stop")
        d.cmd.send("hunt")                                  # stop this one, start another
        d.said("hunt #2 started")
        d.phase("hunting")
        d.press("stop")
        d.said("hunt #2 ended")
        d.press("quit")
    world.serve(play)
    assert len(world.hunts()) == 2


def test_a_stop_clicked_between_hunts_does_not_end_the_next(world):
    def play(d):
        d.phase("idle")
        d.press("stop")
        d.said("stop (the dashboard) ignored: not while the bot is at 'idle'")
        d.press("hunt")
        d.phase("hunting")
        t = time.perf_counter()
        d.until(lambda: time.perf_counter() - t > 0.3)
        assert d.r.bot()["phase"] == "hunting"
        d.press("quit")                                     # Exit in a hunt: it ends as on F8, then serve quits
    assert world.serve(play) == 0
    (out,) = world.hunts()
    assert "stopped by the dashboard's Exit" in (out / "log.txt").read_text(encoding="utf-8")


def test_an_abort_ends_the_hunt_with_every_key_up_and_goes_before_what_waits(world):
    def play(d):
        d.phase("idle")
        d.press("hunt")
        d.phase("hunting")
        d.cmd.send("mark")
        n = d.cmd.send("abort")
        d.until(lambda: d.r.bot()["ack"] >= n)
        assert d.r.bot()["phase"] != "hunting" and d.r.bot()["keys_up"]     # the ack says: the keys are up
        d.said("hunt #1 ended: ABORT by the dashboard")
        d.phase("idle")
        d.press("abort")
        d.said("no hunt is running; every key released")
        d.press("quit")
    world.serve(play)
    assert any("mark (the dashboard) ignored" in x for x in world.dash.lines)
    assert "ABORT by the dashboard" in (world.hunts()[0] / "log.txt").read_text(encoding="utf-8")


def test_an_abort_while_the_map_loads_starts_nothing(world, monkeypatch):
    def slow(rig, say, **k):
        d = world.dash
        assert d.r.bot()["phase"] == "hunt starting" and d.r.bot()["keys_up"]
        d.cmd.send("abort")
        return _clean_map(rig)
    monkeypatch.setattr(runner, "_init_map", slow)

    def play(d):
        d.phase("idle")
        d.press("hunt")
        d.said("not started: an abort came while the map loaded")
        d.phase("idle")
        d.press("quit")
    world.serve(play)
    assert world.hunts() == []


def test_a_stop_while_the_hunt_is_paused_ends_it(world):
    """The pause asks `until` too: the answer it got was lost, and the hunt went on when the game came back - with the
    dashboard a click IS such a pause (it takes the focus)."""
    state = {"away": False}
    world.focus = lambda n: not state["away"]

    def play(d):
        d.phase("idle")
        d.press("hunt")
        d.phase("hunting")
        state["away"] = True
        d.said("PAUSED: game not focused")
        d.press("stop")
        t = time.perf_counter()
        d.until(lambda: time.perf_counter() - t > 0.1)
        state["away"] = False
        d.said("hunt #1 ended: stopped by F8")
        d.press("quit")
    world.serve(play)


class LieScreen(FakeScreen):
    there = True

    def __init__(self, hwnd):
        super().__init__(hwnd)
        self.lie = cv2.imread(str(FX / "lie_detector_game.jpg"))
        self.none = cv2.imread(str(FX / "lie_detector_none.jpg"))

    def grab(self):
        pause(0.002)
        return self.lie if LieScreen.there else self.none


def test_an_abort_ends_a_lie_detector_clip_and_its_window_gets_no_second_one(world, monkeypatch):
    monkeypatch.setattr(LieScreen, "there", True)
    world.screen = LieScreen
    world.cfg.perception.lie_gone_s = 0.5

    def play(d):
        d.phase("lie detector")
        d.until(lambda: world.sirens)
        d.press("abort")
        t = time.perf_counter()
        d.said("the Lie Detector clip ended: ABORT by the dashboard")
        assert time.perf_counter() - t < 2.0                # the siren ends with the clip, its window still there
        assert not [x for x in threading.enumerate() if x.name == "lie-watch"]
        d.phase("idle")
        t = time.perf_counter()
        d.until(lambda: time.perf_counter() - t > 1.5)      # still on screen: looked at, not filmed again
        assert d.r.bot()["phase"] == "idle" and len(world.filed) == 1
        LieScreen.there = False
        t = time.perf_counter()
        d.until(lambda: time.perf_counter() - t > 1.0)
        LieScreen.there = True                              # the next one is
        d.phase("lie detector")
        LieScreen.there = False
        d.until(lambda: len(world.filed) == 2)
        d.phase("idle")
        d.press("quit")
    world.serve(play)
    assert [c for _, c in world.filed] == ["lie-add", "lie-add"]


def test_an_abort_in_an_observe_runs_clip_ends_the_run_too(world, monkeypatch):
    """Going on, the run would meet the same window at its next look: clip after clip of nothing."""
    monkeypatch.setattr(LieScreen, "there", True)
    world.screen = LieScreen
    world.cfg.perception.lie_gone_s = 0.5
    monkeypatch.setattr(runner, "Perceiver", FakeSight)

    def play(d):
        d.phase("lie detector")
        LieScreen.there = False                             # (met while idle: let it go, then observe)
        d.phase("idle")
        d.press("hunt")
        d.phase("hunting")
        LieScreen.there = True
        d.phase("lie detector")
        d.press("abort")
        d.said("hunt #1 ended: ABORT by the dashboard")
        n = len(world.filed)
        t = time.perf_counter()
        d.until(lambda: time.perf_counter() - t > 1.0)
        assert len(world.filed) == n and d.r.bot()["phase"] == "idle"
        d.press("quit")
    world.serve(play, observe=True)
    assert world.kb.events == []                            # the player plays: never a key of ours


def _thief(tmp_path):
    p = tmp_path / "Thief.toml"
    text = (ROOT / "profiles" / "recorded" / "JenkinsJob2-2026-12-10.toml").read_text(encoding="utf-8")
    text = text.replace('tag = "../', f'tag = "{(ROOT / "profiles").as_posix()}/')
    p.write_text(text, encoding="utf-8")
    return p, text


def _save(p, text):
    was = p.stat().st_mtime_ns
    while p.stat().st_mtime_ns == was:
        p.write_text(text, encoding="utf-8")


def test_the_characters_file_is_read_between_hunts_and_a_bad_one_refuses_the_start(world, tmp_path):
    p, text = _thief(tmp_path)
    profile.set_active(str(p))
    up = re.sub(r'(name = "Keen Eyes"[^\n]*\nlevel = )6', r"\g<1>7", text)

    def play(d):
        d.phase("idle")
        assert d.r.about()["file"] == str(p) and d.r.about()["file_ok"]
        t = time.perf_counter()
        _save(p, up)
        d.said("character file read: Keen Eyes 6 -> 7")
        assert time.perf_counter() - t < 2.0
        _save(p, up + "\n[[skill]\nname = ")
        d.said("character file NOT read: ProfileError")
        d.until(lambda: not d.r.about()["file_ok"])
        d.press("hunt")
        d.said("F7 refused: the character file does not read")
        d.press("rec_start")                                # a recording is not refused: it stores what is there
        d.until(lambda: d.r.bot()["rec"])
        d.press("rec_stop")
        d.until(lambda: len(world.filed) == 1)
        _save(p, up + "\n")
        d.said("character file read: nothing in it changed")
        d.until(lambda: d.r.about()["file_ok"])
        d.press("rec_start")
        d.until(lambda: d.r.bot()["rec"])
        d.press("rec_stop")
        d.until(lambda: len(world.filed) == 2)
        d.press("hunt")
        d.phase("hunting")
        d.press("quit")
    assert world.serve(play) == 0
    bad, good = (world.session(out)["profile"] for out, _ in world.filed)
    assert "error" in bad and bad["text"].endswith("name = ")
    assert "error" not in good and good["text"] == up + "\n" and good["name"] == profile.load(p).name
    assert len(world.hunts()) == 1


# ---- record -----------------------------------------------------------------------------------------------------
def test_records_buttons_its_label_and_exit(world):
    def play(d):
        d.phase("idle")
        assert d.r.bot()["program"] == "record" and d.r.bot()["keys_up"]
        d.press("hunt")                                     # serve's: not here
        d.said("hunt (the dashboard) ignored: not while the bot is at 'idle'")
        d.press("abort")
        d.said("ABORT: `record` presses no key")
        d.press("rec_start")
        d.phase("recording")
        d.until(lambda: d.r.bot()["rec"])
        d.press("flag")
        d.said("FLAG 1")
        d.press("rec_stop")
        d.said("recording #1 ended: stopped by F8")
        d.phase("idle")
        d.press("rec_start")
        d.phase("recording")
        d.press("quit")                                     # the running recording ends and is filed first
    assert world.record(play, labels=("thief",)) == 0
    (one, _), (two, _) = world.filed
    assert world.session(one)["labels"] == world.session(two)["labels"] == ["thief", "ui-recording"]
    log = (one / "log.txt").read_text(encoding="utf-8")
    assert "FLAG 1" in log and all(x in world.dash.lines for x in log.splitlines())
    assert "stopped by the dashboard's Exit" in (two / "log.txt").read_text(encoding="utf-8")
    assert world.kb.events == []                            # never a key
    assert {"recording", "recording ending"} <= {n for n, _, _ in world.phases}


def test_a_recording_by_the_key_has_no_label_of_the_dashboards(world, tmp_path, monkeypatch):
    t0 = time.perf_counter()
    down = lambda vk: vk == runner.VK["f5"] and 0.3 < time.perf_counter() - t0 < 0.6     # noqa: E731
    monkeypatch.setattr(runner, "linked_keys", lambda cfg, link, key_down=None, real=runner.linked_keys: real(
        cfg, link, down))

    def play(d):
        d.until(lambda: d.r.bot()["rec"])
        d.press("rec_stop")
        d.until(lambda: world.filed)
        d.press("quit")
    world.serve(play)
    assert world.session(world.filed[0][0])["labels"] == []


def test_the_button_in_an_idle_lie_detector_clip_labels_the_recording_it_becomes(world, monkeypatch):
    monkeypatch.setattr(LieScreen, "there", True)
    world.screen = LieScreen

    def play(d):
        d.phase("lie detector")
        d.press("rec_start")
        d.phase("recording")
        LieScreen.there = False
        d.press("rec_stop")
        d.until(lambda: world.filed)
        d.press("quit")
    world.record(play)
    ((out, cmd),) = world.filed
    assert cmd == "add" and world.session(out)["labels"] == ["ui-recording"]


def test_an_abort_ends_records_idle_clip_once(world, monkeypatch):
    monkeypatch.setattr(LieScreen, "there", True)
    world.screen = LieScreen

    def play(d):
        d.phase("lie detector")
        d.press("abort")
        d.phase("idle")
        t = time.perf_counter()
        d.until(lambda: time.perf_counter() - t > 2.5)
        assert len(world.filed) == 1 and d.r.bot()["phase"] == "idle"
        d.press("quit")
    world.record(play)
    assert world.filed[0][1] == "lie-add"


# ---- no dashboard, two programs, a channel that breaks -----------------------------------------------------------
def test_a_second_program_says_so_and_runs_without_the_channel():
    prefix, said = f"neuro.dash.test.{os.getpid()}.two", []
    one = open_link("serve", said.append, prefix)
    r = C.Reader(prefix, retry_s=0)
    assert r.attach()
    two = open_link("record", said.append, prefix)
    assert one.on and not two.on and len(said) == 1 and "runs without it" in said[0]
    two.phase("idle", True)
    two.log("x")
    two.poll()
    assert not two.take("stop") and r.bot()["program"] != "record" and r.lines() == []
    two.close()
    one.phase("idle", True)
    assert r.bot()["program"] == "serve"
    r.close()
    one.close()


def test_a_channel_that_fails_is_said_once_and_the_bot_goes_on():
    said = []
    link = Link(C.Publisher(f"neuro.dash.test.{os.getpid()}.bad"), "serve")
    link.say = lambda m: (said.append(m), link.log(m))
    link.pub.state = lambda data, tick: 1 / 0
    obs = SimpleNamespace(t=1.0, hp_now=1, hp_max=2, mp_now=1, mp_max=2)
    for n in range(1, 4):
        link.tick(n, None, obs, "COMBAT", {})
        link.poll()
    link.phase("idle", True)
    assert len(said) == 1 and "FAILED (ZeroDivisionError" in said[0] and not link.on
    link.close()
