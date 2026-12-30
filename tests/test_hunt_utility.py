"""The utility brain's hunt loop (runtime/hunt_utility.py; PLAN-utility.md step 1) end to end with a fake screen and
keyboard: the real loop, the real brain and the real Motor (its clock's thread) on a stand-in Perceiver that holds
the tracker's parts the loop reads - us with HP falling by a script and a potion that answers our own key. Then
the command line of a hunt, and serve's marks on graph nodes. No game."""
import json
import re
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

import neuro.runtime.hunt_utility as hunt_utility
import neuro.runtime.runner as runner
from neuro import profile
from neuro.card import live
from neuro.config import Config
from neuro.perception.perceiver import Observation
from neuro.track import facts as F
from neuro.track.graph import Graph
from test_runner import ANT4, FX, FakeKeyboard, FakeScreen, _clean_map, _ticks
from test_utility import a_style
from test_utility_combat import combat_style

ROOT = Path(__file__).resolve().parents[1]
CHARACTER = "JenkinsJob2"
HP_KEY = profile.load(CHARACTER).roles()["hp_potion"]


class Sight:
    """The Perceiver's stand-in: the registry with the character's facts, us (the HUD's HP by `script`, a potion's
    +`heal` `lag` s after each key-down of the profile's HP key that the Motor says it sent), no mobs."""
    script = staticmethod(lambda t: 510)            # the HP the game would show with no potion, by time
    lost = staticmethod(lambda n: False)
    left = 20                                       # HP potions on the key
    heal, lag = 60, 0.25
    dead_at = None                                  # the tracker's shadow stops at this tick
    mobs = ()                                       # the tracker's mob records

    def __init__(self, cfg, self_tag, kit, lie_detector=None, locator=None):
        self.lie, self.n, self.parts, self.facts = lie_detector, 0, {}, None
        self.registry = F.base(cfg)
        prof = profile.load(CHARACTER)
        F.add_profile(self.registry, prof)
        self.profile_watch = SimpleNamespace(profile=prof)
        self.mob_tracker = SimpleNamespace(records=list(type(self).mobs))
        for m in type(self).mobs:
            self.registry.put(f"mob.{m.kind}.body_box", [-30, -40, 30, 0], "px around the feet", "test")
        self.us = SimpleNamespace(state=self.state)
        self.our_events, self.buffs, self.shadow_error = [], None, None
        self.downs, self.keys, self.t, self.next = [], [], 0.0, 0.0
        Sight.last = self

    def state(self):
        hp = type(self).script(self.t) + type(self).heal * sum(1 for d in self.downs if self.t - d >= type(self).lag)
        left = max(0, type(self).left - len(self.downs))
        return {"x": 100.0, "y": 50.0, "seen": True, "place": "stand", "node": 1, "from_node": 1, "facing": 1,
                "act": "stand", "hp": [max(0, min(510, hp)), 510], "mp": [300, 414], "exp": 1000,
                "slots": {HP_KEY: {"kind": "item" if left else "empty", "id": 2000000 if left else None,
                                   "amount": left or None}}}

    def observe(self, frame, t, cursor=None, keys=None):
        while time.perf_counter() < self.next:       # ~200 ticks a second (time.sleep is patched away in these tests)
            pass
        self.next = time.perf_counter() + 0.005
        self.n, self.t = self.n + 1, t
        self.keys += keys
        self.downs += [k["t"] for k in keys if k["down"] and k["key"] == HP_KEY]
        if type(self).dead_at is not None and self.n >= type(self).dead_at:
            self.mob_tracker, self.shadow_error = None, "t 1.00: KeyError: 'x'"
        found = not type(self).lost(self.n)
        return Observation(t=t, me=(683.0, 400.0), lie_detector=False,
                           scene_cam=(0.0, 0.0) if found else None, cam=(0.0, 0.0) if found else None,
                           exp_points=1000)


@pytest.fixture
def hunting(monkeypatch):
    monkeypatch.setattr(runner, "_init_map", _clean_map)
    monkeypatch.setattr(hunt_utility, "Perceiver", Sight)
    monkeypatch.setattr(hunt_utility.styles, "load", lambda name: combat_style())
    monkeypatch.setattr(live, "Siren", lambda: SimpleNamespace(see=lambda *a, **kw: None))         # (no sound: the exit is on)
    for name, v in (("script", staticmethod(lambda t: 510)), ("lost", staticmethod(lambda n: False)), ("left", 20),
                    ("dead_at", None)):
        monkeypatch.setattr(Sight, name, v)
    return Sight


class Numbered(FakeScreen):
    """A capture that numbers its frames (capture.Screen.grab_numbered): frame j exists from j / 60 s on, by the real
    clock, and a grab waits for one newer than the last it gave - dxcam's get_latest_frame."""

    def __init__(self, hwnd):
        super().__init__(hwnd)
        self.t0, self.given = time.perf_counter(), []
        Numbered.last = self

    def grab_numbered(self):
        j = int((time.perf_counter() - self.t0) * 60)
        if self.given and j <= self.given[-1]:
            j = self.given[-1] + 1
            while time.perf_counter() < self.t0 + j / 60:
                pass
        self.given.append(j)
        return self.grab(), 1000 + j


def _run(tmp_path, monkeypatch, seconds=1.5, focus_script=None, cfg=None, screen=FakeScreen, alarm=lambda: None):
    holder = {}

    def make_kb(hwnd, *_):
        holder["kb"] = FakeKeyboard(hwnd, focus_script)
        return holder["kb"]

    monkeypatch.setattr(runner, "find_window", lambda: 1)
    monkeypatch.setattr(runner, "Keyboard", make_kb)
    monkeypatch.setattr(runner, "Screen", screen)
    monkeypatch.setattr(runner, "alarm", alarm)
    monkeypatch.setattr(runner, "foreground_title", lambda: "Some Other Window")
    monkeypatch.setattr(runner.time, "sleep", lambda s: None)
    monkeypatch.setattr(runner, "ASSETS", FX)
    monkeypatch.setattr(runner, "bring_to_front", lambda hwnd: True)
    monkeypatch.setattr(profile, "_active", {"name": CHARACTER, "key": None, "profile": None})
    code = runner.run(tmp_path / "run", seconds, cfg or Config())
    return code, holder["kb"], tmp_path / "run"


def _keys(out):
    return [json.loads(line) for line in (out / "keys.jsonl").read_text(encoding="utf-8").splitlines()]


def test_the_loop_drinks_under_the_line_logs_its_decisions_and_leaves_nothing_down(tmp_path, monkeypatch, hunting):
    monkeypatch.setattr(Sight, "script", staticmethod(lambda t: 510 - 440 * min(t, 1.0)))   # 0.86 of the HP a second
    monkeypatch.setattr(Sight, "heal", 40)          # ... down to 70 of 510: four potions bring it over the line
    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.5)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0, log
    assert kb.events[-1] == ("release_all", None) and not kb.held
    assert {k for e, k in kb.events if k} == {HP_KEY}                   # nothing but the potion was ever pressed
    keys = _keys(out)
    downs = [k["t"] for k in keys if k["down"]]
    ups = [k["t"] for k in keys if not k["down"]]
    assert len(downs) >= 3 and len(ups) == len(downs) and all(k["inj"] and k["key"] == HP_KEY for k in keys)
    assert max(u - d for d, u in zip(downs, ups)) < 0.3                 # short taps: nothing held
    ticks = _ticks(out)
    us = [t["timings"]["u"] for t in ticks]
    assert all(set(u) == {"t", "fg", "rho", "goals", "choices", "options", "fired", "acts", "ms"} for u in us)
    fired = [u for u in us if u["fired"]]
    assert fired and all(u["fired"] == ["potion.hp"] for u in fired)
    first = fired[0]["goals"]["potion.hp"]["terms"]
    assert 0.30 <= first["line"] <= 0.58                                # a line drawn from the style's shares ...
    assert first["line"] - 0.05 < first["share"] < first["line"]        # ... and the first press just under it
    assert {t["mode"] for t in ticks} == {"COMBAT"}                     # the foreground goal (no mob: it waits) ...
    assert all(u["fg"] == "combat" and u["goals"]["combat"]["best"] == "wait" for u in us)      # ... the potion beside it
    assert f"-> HP potion 1" in log and "brain: the Situation + both tiers p50" in log
    p = Sight.last
    assert len(p.downs) == len(downs)                                   # the tracker's side got every key we sent
    steps = json.loads(re.search(r"potions (\{.*\}); taps the hand", log).group(1))["hp"]
    assert steps["steps"] >= 2 and steps["presses"] - len(downs) in (0, 1)      # (the last tap may still be on its way)


def test_every_tick_logs_us_and_the_mob_records_the_brain_acted_on(tmp_path, monkeypatch, hunting):
    """PLAN-utility step 2, row 2: "a seen live mob's body in the box at the release" is graded on the tracker's
    records the brain acts on - their place, body and state, and us."""
    from test_utility import a_mob
    monkeypatch.setattr(Sight, "mobs", (a_mob(4, 640.5, 50.0, node=1), a_mob(5, 2400.0, 88.0, state="offscreen", node=1),
                                        a_mob(6, 300.0, 50.0, state="tentative", node=1)))
    monkeypatch.setattr(Sight, "lost", staticmethod(lambda n: 100 <= n < 120))
    code, kb, out = _run(tmp_path, monkeypatch, seconds=1.5)
    ticks = _ticks(out)
    seen = [t["timings"]["track"] for t in ticks if t["timings"]["paused"] is None]
    assert len(seen) > 50 and all(tr["us"] == [100.0, 50.0, "stand", 1] for tr in seen[:3])
    assert all(tr["mobs"] == [[4, 1210100, 640.5, 50.0, 30.0, "live", True],            # the confirmed records only
                              [5, 1210100, 2400.0, 88.0, 30.0, "offscreen", False]] for tr in seen)
    lost = [t["timings"] for t in ticks if t["timings"]["paused"]]
    assert lost and all(tm["track"] is None for tm in lost)             # no brain step: nothing was acted on


def test_the_brain_stops_the_hunt_when_hp_is_critical_and_no_potion_is_left(tmp_path, monkeypatch, hunting):
    monkeypatch.setattr(Sight, "script", staticmethod(lambda t: 510 - 600 * min(t, 0.75)))
    monkeypatch.setattr(Sight, "left", 0)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=3.0)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 2 and "STOPPED: HP" in log and "no HP potion is left" in log
    assert not kb.held and not [e for e in kb.events if e[0] == "down"]
    assert _ticks(out)[-1]["mode"] == "STOP"


def test_a_lost_scene_camera_stops_the_presses_until_it_is_found(tmp_path, monkeypatch, hunting):
    monkeypatch.setattr(Sight, "script", staticmethod(lambda t: 150))   # under the line all the time
    monkeypatch.setattr(Sight, "heal", 0)
    monkeypatch.setattr(Sight, "lost", staticmethod(lambda n: n >= 40))
    code, kb, out = _run(tmp_path, monkeypatch, seconds=1.2)
    ticks = _ticks(out)
    assert code == 0 and "PAUSED: scene camera lost" in (out / "log.txt").read_text(encoding="utf-8")
    lost = [t for t in ticks if t["n"] >= 40]
    assert len(lost) > 20 and all(t["timings"]["u"] is None and t["mode"] == "PAUSED" for t in lost)
    t_lost = lost[0]["obs"]["t"]
    assert not [k for k in _keys(out) if k["down"] and k["t"] > t_lost + 0.05]


@pytest.mark.parametrize("camera", ["seen", "lost"])
def test_a_look_over_a_second_late_presses_the_walk_key_again(tmp_path, monkeypatch, hunting, camera):
    """The program hangs 1.2 s while we walk at a mob: the Motor lets go of every key at its next tick. The brain sends a walk key only when its wish changes:
    believing it still down, it never pressed it again and we stood for good. With the scene camera lost on the late look too: one start afresh, when it is found, not two."""
    from test_utility import a_mob
    from neuro.brain.utility import Utility
    resets, real = [], Utility.reset
    monkeypatch.setattr(Utility, "reset", lambda self: resets.append(1) or real(self))

    class Hangs(Sight):
        def observe(self, frame, t, cursor=None, keys=None):
            until = time.perf_counter() + (1.2 if self.n == 80 else 0.0)
            while time.perf_counter() < until:
                pass
            return super().observe(frame, t, cursor, keys)
    monkeypatch.setattr(hunt_utility, "Perceiver", Hangs)
    monkeypatch.setattr(Sight, "mobs", (a_mob(4, 900.5, 50.0, node=1),))
    monkeypatch.setattr(Sight, "lost", staticmethod(lambda n: camera == "lost" and 82 <= n < 90))   # (look 82: the first after the hang)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=3.0)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0 and "ticks after a gap over 1 s: 1" in log, log
    walk = [(k["down"], k["t"]) for k in _keys(out) if k["key"] == "right"]
    assert [d for d, _ in walk] == [True, False, True, False], walk     # down, let go of at the late tick, down again, the end
    assert walk[2][1] - walk[1][1] < 0.5 and walk[3][1] > 2.8, walk
    assert len(resets) == 1 and log.count("the brain starts afresh") == 1


def test_the_tracker_stopping_stops_the_hunt(tmp_path, monkeypatch, hunting):
    monkeypatch.setattr(Sight, "dead_at", 20)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.0)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 2 and "STOPPED: the tracker stopped (t 1.00: KeyError" in log and not kb.held


def test_no_hunt_without_a_style_a_tracker_or_with_a_node_the_map_lacks(tmp_path, monkeypatch, hunting):
    cfg = Config()
    cfg.utility.area = (999999,)
    code, kb, out = _run(tmp_path / "a", monkeypatch, cfg=cfg)
    assert code == 2 and "NOT STARTED: the area: 999999" in (out / "log.txt").read_text(encoding="utf-8")

    def none(name):
        raise hunt_utility.styles.StyleError("no style x")
    monkeypatch.setattr(hunt_utility.styles, "load", none)
    code, kb, out = _run(tmp_path / "b", monkeypatch)
    assert code == 2 and "NOT STARTED: the style file: no style x" in (out / "log.txt").read_text(encoding="utf-8")
    monkeypatch.setattr(hunt_utility.styles, "load", lambda name: a_style())       # a style fitted before step 2
    code, kb, out = _run(tmp_path / "b2", monkeypatch)
    assert code == 2 and "has no `combat` part" in (out / "log.txt").read_text(encoding="utf-8")
    monkeypatch.setattr(hunt_utility.styles, "load", lambda name: combat_style())

    class NoTracker(Sight):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.mob_tracker = None
    monkeypatch.setattr(hunt_utility, "Perceiver", NoTracker)
    code, kb, out = _run(tmp_path / "c", monkeypatch)
    assert code == 2 and "NOT STARTED: the tracker" in (out / "log.txt").read_text(encoding="utf-8")
    assert kb.events == []


def test_a_pause_starts_the_brain_afresh_once_though_the_guard_saw_the_focus_go_first(tmp_path, monkeypatch, hunting):
    """The key clock's own thread finds the game not focused between two looks and lets go of the walk key; the loop's next frame finds it too and pauses."""
    from neuro.brain.utility import Utility
    resets, real, look, back = [], Utility.reset, hunt_utility.HuntBody.look, [0.0]
    monkeypatch.setattr(Utility, "reset", lambda self: resets.append(1) or real(self))
    _walks(monkeypatch)

    def then_the_focus_goes(body, *a, **kw):
        got = look(body, *a, **kw)
        if body.frames_n == 80:
            back[0] = time.perf_counter() + 0.5
            while not body.motor.dropped and time.perf_counter() < back[0]:
                pass
        return got
    monkeypatch.setattr(hunt_utility.HuntBody, "look", then_the_focus_goes)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.5, focus_script=lambda n: time.perf_counter() >= back[0])
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0 and "PAUSED: game not focused" in log and "resumed" in log, log
    assert [k["down"] for k in _keys(out) if k["key"] == "right"] == [True, False, True, False]
    assert len(resets) == 1 and "the brain starts afresh" not in log, log


# ---- an error in the hunt: the alarm -----------------------------------------------------------------------------------
class Breaks(Sight):
    """A look of the hunt fails, the walk key down."""
    at = 80

    def observe(self, frame, t, cursor=None, keys=None):
        if self.n == self.at:
            raise RuntimeError("a test")
        return super().observe(frame, t, cursor, keys)


def _walks(monkeypatch, sight=Sight):
    from test_utility import a_mob
    monkeypatch.setattr(hunt_utility, "Perceiver", sight)
    monkeypatch.setattr(Sight, "mobs", (a_mob(4, 900.5, 50.0, node=1),))


def test_an_error_in_the_hunt_lets_go_of_every_key_and_sounds_the_alarm_once(tmp_path, monkeypatch, hunting, linked):
    """The bot stands among the mobs with nobody told: an error ended the hunt with a line in the log and no sound."""
    link, _, _ = linked
    beeps = []
    _walks(monkeypatch, Breaks)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=5.0,
                         alarm=lambda: beeps.append((set(FakeKeyboard.last.held), link.name, link.keys_up)))
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert "aborted: RuntimeError: a test" in log and [k["down"] for k in _keys(out) if k["key"] == "right"] == [True, False]
    assert beeps == [(set(), "siren", True)], beeps


@pytest.mark.parametrize("end", ["f8", "lie"])
def test_an_error_after_the_users_own_end_or_a_lie_detector_sounds_no_alarm(tmp_path, monkeypatch, hunting, end):
    """F8, the dashboard's Stop, Abort and Exit are one question to serve (`until`): asked for in the very look that breaks. A Lie Detector has had its own siren."""
    beeps, asked = [], []
    real, look = hunt_utility.hunt_utility, hunt_utility.HuntBody.look

    def breaks(body, *a, **kw):
        got = look(body, *a, **kw)
        if body.frames_n == 40:
            asked.append(1)
            if end == "lie":
                body.status, body.end_kind = "STOPPED: lie detector", "lie"
            raise RuntimeError("a test")
        return got
    monkeypatch.setattr(hunt_utility.HuntBody, "look", breaks)
    monkeypatch.setattr(hunt_utility, "hunt_utility", lambda rig, rec, t0, until, area=None: real(
        rig, rec, t0, lambda: "stopped by F8" if asked and end == "f8" else until(), area=area))
    _, kb, out = _run(tmp_path, monkeypatch, seconds=5.0, alarm=lambda: beeps.append(1))
    assert "aborted: RuntimeError: a test" in (out / "log.txt").read_text(encoding="utf-8") and asked and beeps == []


# ---- the rate (runtime/pace.py; PLAN-utility step 1's close) ---------------------------------------------------------
def _rate(log):
    """The log's closing `rate:` line -> (asked, reached, the longest gap ms, late ticks, ticks, frames taken)."""
    m = re.search(r"rate: asked (\d+) a second, reached ([\d.]+); gap between perceived frames p50 [\d.]+ / p90 [\d.]+ / "
                  r"max ([\d.]+) ms; late ticks (\d+) of (\d+) .*frames taken (\d+)", log)
    assert m, log
    return int(m[1]), float(m[2]), float(m[3]), int(m[4]), int(m[5]), int(m[6])


@pytest.mark.parametrize("bot_fps, every", [(30, 2), (20, 3)])
def test_the_loop_looks_at_the_bots_rate_and_a_recording_gets_every_frame(tmp_path, monkeypatch, hunting, bot_fps,
                                                                          every):
    """The capture gives 60 frames a second; the loop perceives every 2nd at 30 (every 3rd at 20) - not as many as
    the stand-in Perceiver could take, ~200 a second - and serve's recording (`rig.tap`) gets every frame."""
    tapped, looked = [], []

    def clean_map_with_a_recording(rig, say=None, **kw):
        rig.tap = lambda frame, t: tapped.append(t)
        return _clean_map(rig, say, **kw)

    class Looks(Sight):
        def observe(self, frame, t, cursor=None, keys=None):
            looked.append(Numbered.last.given[-1])          # the frame this tick perceives: the last one taken
            return super().observe(frame, t, cursor, keys)

    monkeypatch.setattr(runner, "_init_map", clean_map_with_a_recording)
    monkeypatch.setattr(hunt_utility, "Perceiver", Looks)
    cfg = Config()
    cfg.perception.bot_fps = bot_fps
    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.0, cfg=cfg, screen=Numbered)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0, log
    assert f"rate: the bot looks {bot_fps} times a second (1 of every {every} frames of the capture's 60" in log
    asked, reached, _, late, ticks, frames = _rate(log)
    assert asked == bot_fps and abs(reached - bot_fps) < 1.5
    assert ticks == len(looked) == len(_ticks(out)) and 1.6 * bot_fps < ticks <= 2 * bot_fps + 3
    steps = [b - a for a, b in zip(looked, looked[1:])]
    assert sum(1 for d in steps if d != every) <= 2 * late <= 0.2 * ticks   # off the grid only by a late tick
    given = Numbered.last.given
    assert frames == len(given) == len(tapped)                          # every frame taken went to the recording ...
    assert len(given) >= 0.9 * (given[-1] - given[0] + 1)               # ... and the loop took the capture's frames
    assert json.loads(re.search(r"stats (\{.*\})", log).group(1))["frames"] == ticks


def test_at_30_a_second_the_potion_goal_waits_in_seconds(tmp_path, monkeypatch, hunting):
    """The same falling HP as above with the loop at the bot's rate: the line, the wait for the HUD step and the next
    press are in seconds, so the presses and their steps come out as they do at ~200 ticks a second."""
    monkeypatch.setattr(Sight, "script", staticmethod(lambda t: 510 - 440 * min(t, 1.0)))
    monkeypatch.setattr(Sight, "heal", 40)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.5, screen=Numbered)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0 and _rate(log)[0] == 30 and len(_ticks(out)) < 90, log
    assert {k for e, k in kb.events if k} == {HP_KEY} and not kb.held
    keys = _keys(out)
    downs = [k["t"] for k in keys if k["down"]]
    ups = [k["t"] for k in keys if not k["down"]]
    assert len(downs) >= 3 and len(ups) == len(downs) and max(u - d for d, u in zip(downs, ups)) < 0.3
    first = next(u for u in (t["timings"]["u"] for t in _ticks(out)) if u["fired"])["goals"]["potion.hp"]["terms"]
    assert first["line"] - 0.06 < first["share"] < first["line"]        # one look later at most: 0.86 / 30 of the HP
    steps = json.loads(re.search(r"potions (\{.*\}); taps the hand", log).group(1))["hp"]
    assert steps["steps"] >= 2 and steps["presses"] - len(downs) in (0, 1)      # (the last tap may still be on its way)
    assert all(b - a > 0.15 for a, b in zip(downs, downs[1:]))         # never a press a tick: the style's gap


def test_a_pause_resets_the_rate_no_gap_is_counted_across_it(tmp_path, monkeypatch, hunting):
    """The game not focused for 0.4 s: keys up, the pause; the Pacer starts afresh on the frame after it - the pause
    is no gap between perceived frames and no late tick."""
    start = []

    def focused(n):
        start.append(time.perf_counter())
        return not 0.5 <= time.perf_counter() - start[0] < 0.9

    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.0, focus_script=focused, screen=Numbered)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0 and "PAUSED: game not focused" in log and "resumed" in log, log
    asked, reached, longest, late, ticks, _ = _rate(log)
    assert asked == 30 and longest < 200 and abs(reached - 30) < 1.5 and late <= 0.2 * ticks
    assert 30 < ticks < 55                                              # 2.0 s less the 0.4 s pause


# ---- the command line --------------------------------------------------------------------------------------------
@pytest.fixture
def cli(monkeypatch):
    import neuro.__main__ as main
    got = {}
    monkeypatch.setattr(profile, "_active", dict(profile._active))
    monkeypatch.setattr("neuro.procperf.prefer_performance", lambda: "")
    monkeypatch.setattr(runner, "run", lambda out, seconds, cfg, **kw: got.update(cfg=cfg) or 0)
    monkeypatch.setattr(runner, "serve", lambda out, cfg, **kw: got.update(cfg=cfg) or 0)
    monkeypatch.setattr("neuro.dash.link.open_link", lambda program: None)     # (never the real blocks in a test)
    return main.main, got


def test_a_hunt_on_the_command_line(cli, tmp_path, capsys):
    """`run` and `serve` hunt with the utility brain on the Motor: nothing has to be said for it."""
    main, got = cli
    assert main(["run", str(tmp_path), "--character", CHARACTER, "--likeness", "0.5", "--area", "5, 7"]) == 0
    cfg = got["cfg"]
    assert cfg.utility.use and cfg.utility.likeness == 0.5 and cfg.utility.area == (5, 7) and cfg.motor.use == "new"
    assert main(["serve", str(tmp_path), "--character", CHARACTER]) == 0
    assert got["cfg"].utility.use and got["cfg"].utility.likeness is None and got["cfg"].motor.use == "new"
    assert got["cfg"].utility.walk_on                                   # on; one option turns it off
    assert main(["serve", str(tmp_path), "--character", CHARACTER, "--no-walk-on"]) == 0
    assert not got["cfg"].utility.walk_on
    for bad in (["--likeness", "1.5"], ["--area", "five"]):
        with pytest.raises(SystemExit) as e:
            main(["run", str(tmp_path), "--character", CHARACTER, *bad])
        assert e.value.code == 2, bad


@pytest.mark.parametrize("gone", [["--brain", "utility"], ["--motor", "new"], ["--attack", "q"], ["--basic-attack", "q"], ["--jump", "x"], ["--hp-stop", "0.4"],
                                  ["--weapon", "claw"], ["--attack-speed", "6"]])
def test_the_options_of_the_first_bot_are_gone(cli, tmp_path, capsys, gone):
    """They did nothing with this brain: its keys and its weapon come from the character's file."""
    for cmd in ("run", "serve"):
        with pytest.raises(SystemExit) as e:
            cli[0]([cmd, str(tmp_path), "--character", CHARACTER, *gone])
        assert e.value.code == 2 and "unrecognized arguments" in capsys.readouterr().err, (cmd, gone)


def test_the_commands_goto_and_livemap_are_gone(cli, tmp_path, capsys):
    for cmd in ("goto", "livemap"):
        with pytest.raises(SystemExit) as e:
            cli[0]([cmd, str(tmp_path)])
        assert e.value.code == 2 and "invalid choice" in capsys.readouterr().err


def test_with_observe_nothing_hunts_and_a_hunts_options_are_refused(cli, tmp_path, monkeypatch, capsys):
    main, got = cli
    assert main(["serve", str(tmp_path), "--observe", "--character", "JenkinsJob"]) == 0        # (he can be watched)
    for bad in (["--likeness", "0.5"], ["--area", "5"], ["--no-walk-on"], ["--body-logs"], ["--no-rest"], ["--limit", "5"]):
        with pytest.raises(SystemExit):
            main(["serve", str(tmp_path), "--observe", "--character", CHARACTER, *bad])
        assert f"{bad[0]}: a hunt's" in capsys.readouterr().err


def test_the_spearman_is_refused_in_one_sentence_that_names_his_branch(cli, tmp_path, monkeypatch, capsys):
    """PLAN-utility step 7: his weapon throws nothing and he is the default character - every program that hunts says so before anything starts."""
    from neuro.card import live as card
    main, got = cli
    monkeypatch.delenv("MAPLE_CHARACTER", raising=False)
    monkeypatch.setattr(card, "main", lambda a, cfg: got.update(card=a) or 0)
    for args in (["run", str(tmp_path)], ["serve", str(tmp_path)], ["serve", "--card", "--arduino", "COM8"]):
        monkeypatch.setattr(profile, "_active", {"name": None, "key": None, "profile": None})
        for who in ([], ["--character", "JenkinsJob"]):
            with pytest.raises(SystemExit) as e:
                main([*args, *who])
            said = capsys.readouterr().err.strip().splitlines()[-1]
            assert e.value.code == 2 and "JenkinsJob cannot hunt" in said and said.endswith("on the branch spearman-old-bot"), said
    assert not got
    assert main(["serve", "--card", "--arduino", "COM8", "--character", "Beeperz"]) == 0 and not got["card"].observe
    assert main(["serve", "--card", "--arduino", "COM8", "--observe", "--character", "JenkinsJob"]) == 0 and got["card"].observe
    for who in ("JenkinsJob2", "Beeperz", "Neuralz"):
        assert hunt_utility.cannot_play(profile.load(who), Config()) is None


def test_a_character_file_that_turns_into_a_spearmans_starts_no_hunt(tmp_path, monkeypatch, hunting):
    """The command line is not the only door: serve reads the file again between hunts."""
    init = Sight.__init__

    def spearman(self, *a, **k):
        init(self, *a, **k)
        self.profile_watch = SimpleNamespace(profile=profile.load("JenkinsJob"))
    monkeypatch.setattr(Sight, "__init__", spearman)
    code, kb, out = _run(tmp_path, monkeypatch)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 2 and "NOT STARTED: the character: JenkinsJob cannot hunt" in log and "spearman-old-bot" in log and kb.events == []


# ---- the marks on graph nodes -----------------------------------------------------------------------------------
def test_f9_marks_the_graph_node_we_stand_on(capsys):
    g = Graph.for_map(ANT4, ROOT / "assets" / "mcw", edges=False)
    cfg = Config()
    cfg.perception.map_id = ANT4
    rig = SimpleNamespace(cfg=cfg, kit=SimpleNamespace(graph=g))
    i = int((g.right[:g.n_chains] - g.left[:g.n_chains]).argmax())      # the longest chain
    node = int(g.ids[i])
    x = float((g.left[i] + g.right[i]) / 2)
    y = float(g.surface_y([node], [x])[0])
    here = runner._node_here(rig, print, SimpleNamespace(x=x, y=y + 4.0))
    assert here[:2] == (ANT4, node) and here[2].startswith(f"node {node} (y ")
    assert runner._node_here(rig, print, SimpleNamespace(x=x, y=-1e5)) is None      # far above every surface
    assert "not standing on a node" in capsys.readouterr().out
    rig.kit.graph = None
    assert runner._node_here(rig, print, SimpleNamespace(x=x, y=y)) is None


# ---- the dashboard's side of a hunt (PLAN-dashboard D1) -----------------------------------------------------------
@pytest.fixture
def linked(monkeypatch):
    """A real channel under a name of its own, its link and a reader on it; `run` is given the link through the Rig
    (serve makes it; tests/test_dash_serve.py)."""

    import os
    from neuro.dash import channel as C
    from neuro.dash.link import Link
    prefix = f"neuro.dash.test.{os.getpid()}.hunt{next(linked_n)}"
    link, r = Link(C.Publisher(prefix)), C.Reader(prefix, retry_s=0)
    assert r.attach()
    real = runner._setup

    def setup(cfg, say, focus):
        rig = real(cfg, say, focus)
        rig.link = link
        return rig
    monkeypatch.setattr(runner, "_setup", setup)
    put, snaps = link._put, []
    link._put = lambda n, d: (put(n, d), snaps.append(json.loads(r.state()[2])))
    yield link, r, snaps
    link.close()
    r.close()


linked_n = iter(range(1000))


def test_the_snapshots_hold_what_the_records_hold_and_every_key_once(tmp_path, monkeypatch, hunting, linked):
    link, r, snaps = linked
    monkeypatch.setattr(Sight, "script", staticmethod(lambda t: 510 - 440 * min(t, 1.0)))
    monkeypatch.setattr(Sight, "heal", 40)
    put, order = link._put, []
    link._put = lambda n, d: (order.append(n), put(n, d))
    monkeypatch.setattr(time, "sleep", lambda s: None)
    real = runner._setup

    def setup(cfg, say, focus):                              # (after `_run`'s own patch of sleep)
        monkeypatch.setattr(time, "sleep", lambda s: order.append(s))
        return real(cfg, say, focus)
    monkeypatch.setattr(runner, "_setup", setup)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.0)
    ticks = _ticks(out)
    assert code == 0 and len(snaps) == len(ticks) + 1 and snaps[-1]["end"]
    assert order[-3] == len(ticks) and order[-2] >= 1 / 30 and order[-1] == len(ticks) + 1   # a tick's time between
    for s, k in zip(snaps, ticks):
        tm = k["timings"]
        assert (s["tick"], s["mode"], s["u"], s["exp"], s["parts"], s["keys"], s["down"]) == \
            (k["n"], k["mode"], tm["u"], tm["exp"], tm["parts"], tm["keys"], tm["down"])
        assert s["draw"] == tm["draw"] and s["draw"]["us"] == [100, 50, 1] and tm["parts"]["draw"] > 0
        assert s["hud"] == {"hp": k["obs"]["hp_now"], "hp_max": k["obs"]["hp_max"], "mp": k["obs"]["mp_now"],
                            "mp_max": k["obs"]["mp_max"]} and s["ms"]["gap"] == tm["gap_ms"]
    assert ticks[0]["timings"]["gap_ms"] is None and ticks[1]["timings"]["gap_ms"] > 0
    assert set(ticks[5]["timings"]["exp"]) == {"total", "hour", "last5", "level_ups"}
    assert ticks[5]["timings"]["parts"]["publish"] > 0 and ticks[5]["timings"]["serve"] == {"mode": "auto", "rec": False, "dash": 0}
    sent = [(k["t"], k["key"], k["down"]) for k in _keys(out)]
    assert sent and sorted(tuple(x) for s in snaps for x in s["keys"]) == sorted(sent)      # every one, once


def test_a_hunt_without_a_dashboard_writes_the_same_record_but_the_publishers_time(tmp_path, monkeypatch, hunting):
    code, kb, out = _run(tmp_path, monkeypatch, seconds=0.6)
    tm = _ticks(out)[5]["timings"]
    assert {"keys", "exp", "gap_ms", "serve"} <= set(tm) and "publish" not in tm.get("parts", {})


def test_the_potions_steps_the_goals_and_a_hit_on_us_are_lines_of_the_log(tmp_path, monkeypatch, hunting):
    monkeypatch.setattr(Sight, "script", staticmethod(lambda t: 510 if t < 0.4 else 430 if t < 1.5 else 150))
    monkeypatch.setattr(Sight, "observe", _with_hp(Sight.observe))
    code, kb, out = _run(tmp_path, monkeypatch, seconds=2.6)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert "goal: none -> combat" in log
    assert re.search(r"hit on us at 0\.4\d s: HP 510 -> 430", log) and re.search(r"hit on us at 1\.5\d s: HP 430 -> 150", log)
    steps = json.loads(re.search(r"potions (\{.*\}); taps the hand", log).group(1))["hp"]["steps"]
    assert steps >= 1 and len(re.findall(r"HP potion: its step, \+60", log)) == steps
    assert log.count("under its line") + log.count("under the critical line ->") == \
        json.loads(re.search(r"potions (\{.*\}); taps the hand", log).group(1))["hp"]["asked"]


def _with_hp(observe):
    """The stand-in's frame shows the same HP its tracker reads (the hits are read off the observation)."""
    def f(self, frame, t, cursor=None, keys=None):
        obs = observe(self, frame, t, cursor, keys)
        obs.hp_now, obs.hp_max = self.state()["hp"]
        return obs
    return f


def test_an_edit_of_the_characters_file_in_a_hunt_is_said(tmp_path, monkeypatch, hunting):
    p = tmp_path / "Thief.toml"
    text = (ROOT / "profiles" / "recorded" / "JenkinsJob2-2026-12-10.toml").read_text(encoding="utf-8")
    p.write_text(text, encoding="utf-8")
    real, init, done = Sight.observe, Sight.__init__, []

    def start(self, *a, **k):
        init(self, *a, **k)
        self.profile_watch = profile.Watcher(profile.load(p), every_s=0.0)
    monkeypatch.setattr(Sight, "__init__", start)

    def observe(self, frame, t, cursor=None, keys=None):
        if t > 0.5 and not done:
            done.append(p.write_text(re.sub(r'(name = "Keen Eyes"[^\n]*\nlevel = )6', r"\g<1>7", text), encoding="utf-8"))
        if t > 1.0 and len(done) == 1:
            done.append(p.write_text(text + "\n[[skill]\nname = ", encoding="utf-8"))
        self.profile_watch.poll(t)
        return real(self, frame, t, cursor, keys)
    monkeypatch.setattr(Sight, "observe", observe)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=1.6)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0 and "character file read: Keen Eyes 6 -> 7" in log
    assert re.search(r"character file NOT read: ProfileError.*the last good one stays", log)


def test_the_pet_taken_out_of_the_characters_file_and_put_back_does_not_end_the_hunt(tmp_path, monkeypatch, hunting):
    p = tmp_path / "Thief.toml"
    text = (ROOT / "profiles" / "recorded" / "JenkinsJob2-2026-12-10.toml").read_text(encoding="utf-8")
    pet = text + "\n[pet]\nloots = true\nhp = 40\n"
    p.write_text(pet, encoding="utf-8")
    real, init, edits = _with_hp(Sight.observe), Sight.__init__, [(0.4, text), (0.9, pet)]

    def start(self, *a, **k):
        init(self, *a, **k)
        self.profile_watch = profile.Watcher(profile.load(p), every_s=0.0)
        self.us.slots = SimpleNamespace(keys={})
    monkeypatch.setattr(Sight, "__init__", start)

    def observe(self, frame, t, cursor=None, keys=None):
        if edits and t > edits[0][0]:
            p.write_text(edits.pop(0)[1], encoding="utf-8")
        self.profile_watch.poll(t)
        return real(self, frame, t, cursor, keys)
    monkeypatch.setattr(Sight, "observe", observe)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=1.4)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert "aborted" not in log, log[log.index("aborted"):][:200]
    assert code == 0 and "the pet removed" in log and "the pet added" in log


def test_a_flag_reaches_the_hunts_snapshot_and_its_record(tmp_path, monkeypatch, hunting, linked):
    """The dashboard's FLAG (serve puts its number on the Recorder) goes into that tick's snapshot and its record - the
    shared hunt body (PLAN-card-hunt C8) hands the flags on as the loop did."""
    from neuro.runtime import recorder
    link, r, snaps = linked
    real = recorder.Recorder.tick

    def tick(self, *a, **k):
        out = real(self, *a, **k)
        if self.n == 3:                         # pressed between the third tick and the fourth
            self.flags.append(7)
        return out
    monkeypatch.setattr(recorder.Recorder, "tick", tick)
    real_put = link._put
    link._put = lambda n, d: (real_put(n, d), d.get("flags") and snaps.append(("flags", n, d["flags"])))
    code, kb, out = _run(tmp_path, monkeypatch, seconds=0.6)
    assert code == 0
    assert any(s == ("flags", 4, [7]) for s in snaps if isinstance(s, tuple)), [s for s in snaps if isinstance(s, tuple)]
    assert [k.get("flags") for k in _ticks(out) if k.get("flags")] == [[7]]
