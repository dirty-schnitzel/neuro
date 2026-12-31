"""THE SAFE END in this PC's loop (PLAN-utility step 5b; runtime/hunt_utility.py `HuntBody.sound`, `waits`, `HostWays`): tests/test_hunt_utility.py's stand-ins and tests/test_hunt_limit.py's
game. The card's program: tests/test_card_safe.py; the brain's side: tests/test_safe_end.py."""
import time
from types import SimpleNamespace

import pytest

import neuro.runtime.runner as runner
from neuro.brain.utility import Utility
from neuro.runtime import hunt_utility
from test_hunt_limit import a_body, cfg_with, game, log  # noqa: F401 (a fixture)
from test_hunt_utility import _keys, _run, hunting  # noqa: F401 (a fixture)

WHY = "a test: the stars are out"


@pytest.fixture
def end(monkeypatch):
    """The brain's safe end by the clock: begun at 0.3 s, still from 0.8 s, over at 1.6 s."""
    e = SimpleNamespace(t0=time.perf_counter(), begins=0.3, still=0.8, over=1.6, spot=False)
    now = lambda: time.perf_counter() - e.t0                                                    # noqa: E731
    step = Utility.step

    def stepped(self, *a, **kw):
        self.ending = WHY if now() >= e.begins else None
        return step(self, *a, **kw)
    monkeypatch.setattr(Utility, "step", stepped)
    monkeypatch.setattr(Utility, "planned", property(lambda b: f"{WHY}: over" if now() >= e.over else None))
    monkeypatch.setattr(Utility, "spot", property(lambda b: e.spot))
    monkeypatch.setattr(Utility, "hanging", property(lambda b: now() - e.still if now() >= e.still else None))
    e.now = now
    return e


def test_the_siren_the_wait_and_the_exit(tmp_path, monkeypatch, hunting, game, end):  # noqa: F811
    beeps = []
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, screen=game.screen, alarm=lambda: beeps.append(1))
    assert f"STOPPED: {WHY}: over -> the game is exited" in log(out) and "THE SAFE END: " + WHY in log(out)
    assert game.keys == ["esc", "up", "enter", "enter"] and game.horn == [True, False] and not beeps and not kb.held


@pytest.mark.parametrize("when, off", [(0.4, False), (1.2, True)])
def test_a_key_down_counts_as_the_users_in_the_wait_alone(tmp_path, monkeypatch, hunting, game, end, when, off):  # noqa: F811
    """On the way the bot's own keys are down."""
    monkeypatch.setattr(runner, "_key_down", lambda vk: vk == 65 and when <= end.now() <= when + 0.3)
    _, _, out = _run(tmp_path, monkeypatch, 20.0, screen=game.screen)
    assert ("stopped by a key of yours: the exit is called off, the game stays open" in log(out)) == off
    assert (game.keys == []) == off and game.horn == [True, False]


@pytest.mark.parametrize("when", [0.5, 1.2, "the exit"])
def test_f8_or_a_button_calls_it_off_at_any_moment(tmp_path, monkeypatch, hunting, game, end, when):  # noqa: F811
    real = hunt_utility.hunt_utility
    pressed = lambda: bool(game.keys) if when == "the exit" else end.now() >= when              # noqa: E731
    monkeypatch.setattr(hunt_utility, "hunt_utility", lambda rig, rec, t0, until, area=None: real(
        rig, rec, t0, lambda: "stopped by F8" if pressed() else until(), area=area))
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, screen=game.screen)
    assert game.keys == (["esc"] if when == "the exit" else []) and game.horn == [True, False] and not kb.held and "-> the game is exited" not in log(out)
    assert when == "the exit" or "stopped by F8: the exit is called off, the game stays open" in log(out)


def test_no_place_reached_the_siren_where_we_stand_and_the_exit(tmp_path, monkeypatch, hunting, game, end):  # noqa: F811
    end.spot, end.still = True, 99.0
    _, _, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.5, 0.5)), screen=game.screen)
    assert game.keys == ["esc", "up", "enter", "enter"] and game.horn == [True, False] and "the siren for" in log(out)


def test_an_error_in_it_and_its_siren_goes_on_to_the_exit_where_we_stand(tmp_path, monkeypatch, hunting, game, end):  # noqa: F811
    beeps, look = [], hunt_utility.HuntBody.look

    def breaks(body, *a, **kw):
        if end.now() > 1.0:
            raise RuntimeError("a test")
        return look(body, *a, **kw)
    monkeypatch.setattr(hunt_utility.HuntBody, "look", breaks)
    _, _, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.4, 0.4)), screen=game.screen, alarm=lambda: beeps.append(1))
    assert "aborted: RuntimeError: a test -> the game is exited" in log(out) and beeps == [] and game.horn == [True, False] and game.keys == ["esc", "up", "enter", "enter"]


def test_the_lie_detector_in_the_exit_stops_it_and_is_the_users(tmp_path, monkeypatch, hunting, game, end):  # noqa: F811
    handed = []
    monkeypatch.setattr(runner, "_on_lie", lambda rig, say, what: handed.append(what))
    from neuro.perception.liedetector import LieDetector
    monkeypatch.setattr(LieDetector, "check", lambda self, frame, t, **kw: (bool(game.keys), 0.9, None))
    _, _, out = _run(tmp_path, monkeypatch, 20.0, screen=game.screen)
    assert game.keys == ["esc"] and len(handed) == 1 and game.horn[:2] == [True, False] and not any(game.horn[2:]) and "STOPPED: lie detector" in log(out)


def test_the_scene_camera_lost_for_two_minutes_ends_it_where_we_stand():
    said = []
    b = a_body(cfg_with(limit="off"), said)
    b.siren, horn = SimpleNamespace(), []
    b.siren.see = horn.append
    b.brain.ending, b.brain.hanging = WHY, None
    b.sound(True)
    obs = SimpleNamespace(exp_points=None, hp_now=500, hp_max=500, lie_detector=False, scene_cam=None)
    went = [t for t in range(90, 300) if b.look(float(t), None, obs, [], 0.0, 0.0, 0.0)]
    assert went[-1] == 209 and b.end_kind == "spot" and b.status == f"STOPPED: {WHY}: the scene camera is lost" and horn == [True]


# ---- the Lie Detector ------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("what, why", [("the mouse", "your hand: the mouse"), ("a click", "your hand: a click"), ("the game", "the mini-game is open"), ("still", "it hangs still"),
                                       ("its time", "its seconds are over")])
def test_announced_the_bot_goes_on_to_a_safe_place_until_it_must_stop(tmp_path, monkeypatch, hunting, game, what, why):  # noqa: F811
    t0 = time.perf_counter()
    now, handed, fled = lambda: time.perf_counter() - t0, [], []                                # noqa: E731
    past = lambda what_: what == what_ and now() >= 1.2                                         # noqa: E731

    class Sees(hunting):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.lie_detector = SimpleNamespace(is_game=lambda: past("the game"))

        def observe(self, *a, **kw):
            obs = super().observe(*a, **kw)
            obs.lie_detector = now() >= 0.6
            return obs

    class Screen(game.screen):
        def cursor(self):
            return (505.0 + 20 * past("the mouse"), 300.0)
    monkeypatch.setattr(hunt_utility, "Perceiver", Sees)
    monkeypatch.setattr(Utility, "flee", lambda b, secs: not fled.append(secs))
    monkeypatch.setattr(Utility, "still", property(lambda b: past("still")))
    monkeypatch.setattr(runner, "_key_down", lambda vk: vk == 1 and past("a click"))
    monkeypatch.setattr(runner, "_on_lie", lambda rig, say, what: handed.append(now()))
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(lie_go_s=(0.7, 0.7)), screen=Screen)
    assert "STOPPED: lie detector" in log(out) and f"the bot has stopped: {why}" in log(out) and len(handed) == 1 and handed[0] >= 1.1
    assert game.horn == [True, False] and fled == [0.7] and not kb.held and game.keys == []        # (its own siren until serve's takes over)
