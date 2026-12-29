"""The hunt's limit and the exit from the game in this PC's loop (runtime/hunt_utility.py `HuntBody.limit`, `HostWays`) and on the command line
(PLAN-utility step 5): tests/test_hunt_utility.py's stand-ins. The card's program: tests/test_card_limit.py."""
import time
from types import SimpleNamespace

import pytest

import neuro.runtime.runner as runner
from neuro.brain.utility import Utility
from neuro.card import live
from neuro.config import Config
from neuro.runtime import exit_game, hunt_utility
from test_hunt_utility import _keys, _run, cli, hunting  # noqa: F401 (fixtures)
from test_runner import FakeScreen


@pytest.fixture
def game(monkeypatch):
    """The menu and the box, driven by the keys the loop's keyboard was told."""
    g = SimpleNamespace(at="", keys=[], gone=False, horn=[], user=False)
    monkeypatch.setattr(exit_game, "GONE_S", 0.3)
    monkeypatch.setattr(exit_game, "SIREN_S", 0.4)
    monkeypatch.setattr(exit_game, "read", lambda p: g.at)
    monkeypatch.setattr(runner, "_key_down", lambda vk: g.user)
    monkeypatch.setattr(live, "Siren", lambda: SimpleNamespace(see=g.horn.append))
    from test_runner import FakeKeyboard
    send = FakeKeyboard.send

    def sent(self, key, up):
        if not up and key in ("esc", "up", "enter"):
            g.keys.append(key)
            if g.at == "box":
                g.gone = True
            g.at = {("", "esc"): "menu", ("menu", "up"): "exit", ("exit", "enter"): "box"}.get((g.at, key), g.at)
        return send(self, key, up)
    monkeypatch.setattr(FakeKeyboard, "send", sent)

    class Screen(FakeScreen):
        box = {"left": 0, "top": 0, "width": 1366, "height": 768}

        def check(self):
            return ("gone", None) if g.gone else ("ok", self.box)
    g.screen = Screen
    return g


def planned(monkeypatch, after=0.3):
    t0 = time.perf_counter()
    monkeypatch.setattr(Utility, "planned", property(lambda self: "the hunt's limit: a test" if time.perf_counter() - t0 > after else None))


def cfg_with(**kw):
    c = Config()
    for k, v in kw.items():
        setattr(c.utility, k, v)
    return c


def log(out):
    return (out / "log.txt").read_text(encoding="utf-8")


def test_at_the_limit_the_game_is_exited_and_no_alarm(tmp_path, monkeypatch, hunting, game):  # noqa: F811
    beeps = []
    planned(monkeypatch)
    monkeypatch.setattr(runner, "alarm", lambda: beeps.append(1))
    code, kb, out = _run(tmp_path, monkeypatch, 20.0, screen=game.screen)       # (with no flag)
    assert game.keys == ["esc", "up", "enter", "enter"] and "ended: the hunt's limit: a test -> the game is exited" in log(out)
    assert not beeps and not game.horn and not kb.held
    down = [k["key"] for k in _keys(out) if k["down"]]
    assert down[-4:] == ["esc", "up", "enter", "enter"]


def test_without_the_exit_the_siren_and_no_key(tmp_path, monkeypatch, hunting, game):  # noqa: F811
    planned(monkeypatch)
    _, _, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_game=False), screen=game.screen)
    assert game.keys == [] and game.horn == [True, False] and "exit it yourself" in log(out)


@pytest.mark.parametrize("user", [False, True])
def test_the_brains_own_stop_the_siren_then_the_exit_unless_a_key_is_down(tmp_path, monkeypatch, hunting, game, user):  # noqa: F811
    monkeypatch.setattr(hunting, "script", staticmethod(lambda t: 510 if t < 0.3 else 100))
    monkeypatch.setattr(hunting, "left", 0)
    game.user = user
    _, _, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_game=True, exit_siren_s=(0.4, 0.4)), screen=game.screen)
    assert "STOPPED: HP" in log(out) and game.horn == [True, False]
    assert game.keys == ([] if user else ["esc", "up", "enter", "enter"])


@pytest.mark.parametrize("end, user, sounds", [("the limit", False, 1), ("the limit", True, 0), ("own", False, 1)])
def test_an_error_on_the_way_out_of_the_game_ends_in_the_siren(tmp_path, monkeypatch, hunting, game, end, user, sounds):  # noqa: F811
    """The game is still open: the siren (the limit's for `SIREN_S`), unless the user has stopped the exit. The brain's own stop has sounded its alarm too."""
    beeps, asked = [], []
    real = hunt_utility.hunt_utility
    if end == "own":
        monkeypatch.setattr(hunting, "script", staticmethod(lambda t: 510 if t < 0.3 else 100))
        monkeypatch.setattr(hunting, "left", 0)
    else:
        planned(monkeypatch)

    def leave(*a):
        asked.append(1)
        raise RuntimeError("a test")
    monkeypatch.setattr(exit_game, "leave", leave)
    monkeypatch.setattr(hunt_utility, "hunt_utility", lambda rig, rec, t0, until, area=None: real(
        rig, rec, t0, lambda: "stopped by F8" if asked and user else until(), area=area))
    _, _, out = _run(tmp_path, monkeypatch, 3.0, cfg=cfg_with(exit_game=True), screen=game.screen, alarm=lambda: beeps.append(1))
    assert "aborted: RuntimeError: a test" in log(out) and len(beeps) == (end == "own") and game.horn == [True] * sounds + [False]


@pytest.mark.parametrize("what", ["a death", "the tracker"])
def test_after_a_death_the_alarm_alone_after_the_trackers_stop_the_siren_and_the_exit(tmp_path, monkeypatch, hunting, game, what):  # noqa: F811
    beeps = []
    if what == "a death":
        monkeypatch.setattr(hunting, "script", staticmethod(lambda t: 510 if t < 0.3 else 0))
        monkeypatch.setattr(hunting, "heal", 0)
    else:
        monkeypatch.setattr(hunting, "dead_at", 40)
    _, _, out = _run(tmp_path, monkeypatch, 6.0, cfg=cfg_with(exit_siren_s=(0.2, 0.2)), screen=game.screen, alarm=lambda: beeps.append(1))
    assert ("we died" if what == "a death" else "the tracker stopped") in log(out)
    assert beeps == [1] and game.keys == ([] if what == "a death" else ["esc", "up", "enter", "enter"]) and game.horn == ([] if what == "a death" else [True, False])


def a_body(cfg, said):
    """A hunt's body with stand-ins for all but the limit."""
    from neuro.brain.utility import value
    motor = SimpleNamespace(release_all=lambda: None, want=set(), held=lambda: set())
    link = SimpleNamespace(on=False, phase=lambda *a: None, state=lambda: {}, tick=lambda *a: None)
    told = []
    brain = SimpleNamespace(rest=SimpleNamespace(limit_at=told.append, told=told), mode="IDLE", log={}, still=False, rho=value.Rho(1.0))
    per = SimpleNamespace(profile_watch=SimpleNamespace(profile=None, error=None), mob_tracker=object(), parts={}, facts=None, shadow_error=None, registry={})
    rec = SimpleNamespace(n=0, flags=[], tick=lambda *a, **k: None)
    prof = SimpleNamespace(items=(), skills=(), pet=None)
    with pytest.MonkeyPatch.context() as m:
        m.setattr(hunt_utility.profile, "News", lambda w: SimpleNamespace(lines=lambda w: []))
        return hunt_utility.HuntBody(cfg, rec, said.append, link, per, brain, None, motor, prof, None, lambda s: None, lambda: None)


def test_each_hunt_draws_its_own_limit_and_counts_it_from_its_own_start():
    cfg, said, drawn = Config(), [], []
    for k in range(60):                                                 # one program: the config is the same object
        b, start = a_body(cfg, said), 10.0 * k
        b.limit(start)
        assert b.brain.rest.told == [b.limit_t]
        drawn.append(b.limit_t - start)
    assert min(drawn) >= 150 * 60 and max(drawn) <= 180 * 60 and len({round(x) for x in drawn}) > 40
    assert max(drawn) - min(drawn) > 15 * 60 and f"{drawn[-1] / 60:.0f} min" in said[-1]


def test_limit_off_is_none_and_minutes_are_that_long_from_each_start():
    cfg, said = cfg_with(limit="off"), []
    b = a_body(cfg, said)
    b.limit(5.0)
    assert b.limit_t is None and b.brain.rest.told == [] and "OFF" in said[-1]
    cfg.utility.limit = 2.0
    for start in (5.0, 5000.0):
        b = a_body(cfg, said)
        b.limit(start)
        assert b.limit_t == start + 120.0 and b.brain.rest.told == [start + 120.0]


def test_the_scene_camera_lost_holds_the_limit_back_two_minutes_at_most():
    b = a_body(cfg_with(limit=100.0 / 60), [])
    b.limit(5.0)
    assert b.limit_t == pytest.approx(105.0)
    obs = SimpleNamespace(exp_points=None, hp_now=500, hp_max=500, lie_detector=False, scene_cam=None)
    went = [t for t in range(90, 300) if b.look(float(t), None, obs, [], 0.0, 0.0, 0.0)]
    assert went[-1] == 224 and b.end_kind == "planned" and "camera" in b.status


def test_a_style_without_rests_has_no_limit():
    said = []
    b = a_body(Config(), said)
    b.brain.rest = None
    b.limit(0.0)
    assert b.limit_t is None and "OFF" in said[0]


def test_the_flags(cli, tmp_path):  # noqa: F811
    main, got = cli

    def cli(*a):
        assert main(list(a)) == 0
        return got["cfg"]
    c = cli("serve", str(tmp_path), "--brain", "utility", "--character", "JenkinsJob2").utility
    assert c.rest and not c.rest_test and c.limit is None and c.exit_game and not c.dark_sight       # (the exit: on by default, step 5b)
    assert cli("serve", str(tmp_path), "--brain", "utility", "--character", "Beeperz", "--dark-sight").utility.dark_sight
    c = cli("serve", str(tmp_path), "--brain", "utility", "--character", "JenkinsJob2", "--no-rest", "--limit", "2", "--exit-game").utility
    assert not c.rest and c.limit == 2.0 and c.exit_game
    assert not cli("serve", str(tmp_path), "--brain", "utility", "--character", "JenkinsJob2", "--no-exit-game").utility.exit_game
    c = cli("run", str(tmp_path), "--brain", "utility", "--character", "JenkinsJob2", "--rest-test", "--limit", "off").utility
    assert c.rest and c.rest_test and c.limit == "off"
    for bad in (["--no-rest"], ["--limit", "5"], ["--no-exit-game"]):
        with pytest.raises(SystemExit):
            cli("serve", str(tmp_path), *bad)
    for bad in (["--limit", "soon"], ["--limit", "new"], ["--limit", "-3"], ["--no-rest", "--rest-test"], ["--no-exit-game", "--exit-game"]):
        with pytest.raises(SystemExit):
            cli("serve", str(tmp_path), "--brain", "utility", "--character", "JenkinsJob2", *bad)
