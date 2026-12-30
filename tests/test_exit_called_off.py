"""WHAT STOPS THE EXIT FROM THE GAME once its part has begun (PLAN-utility step 5b, the review of 2026-12-30; runtime/exit_game.py `leave`, card/hunt.py `Ways`, runtime/hunt_utility.py `HostWays`):
a key of the user's in the very look an exit key is due, one typed on this PC, a button of the dashboard, our death, a card that dies. In both loops: the stand-ins of tests/test_card_hunt.py
and tests/test_hunt_utility.py."""
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

import neuro.runtime.runner as runner
from neuro.card import source, space
from neuro.card import hunt as HUNT
from neuro.motor.motor import Motor
from neuro.perception import hud
from neuro.runtime import exit_game, hunt_utility
from test_card_hunt import _no_frames, dash  # noqa: F401 (a fixture)
from test_card_limit import Menu, planned, short  # noqa: F401 (a fixture)
from test_card_safe import End, Lie
from test_card_window import play
from test_end_on_the_spot import brain_breaks, ends
from test_hunt_limit import cfg_with, game, log  # noqa: F401 (a fixture)
from test_hunt_utility import _keys, _run, hunting, linked  # noqa: F401 (fixtures)
from test_runner import FakeScreen

EXIT = ["esc", "up", "enter", "enter"]
A = 0x41
VK = {"f5": 0x74, "f6": 0x75, "f8": 0x77, "printscreen": 0x2C, "typed": A}


@pytest.fixture
def exits(monkeypatch):
    """Every Exit made, the last one last."""
    made, real = [], exit_game.Exit

    class Seen(real):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            made.append(self)
    monkeypatch.setattr(exit_game, "Exit", Seen)
    return made


@pytest.fixture
def board(dash):  # noqa: F811
    """The dashboard's hand, there before the program."""
    dash["cmd"] = dash["C"].Commands(dash["prefix"])
    dash["open"] = [dash["cmd"]]
    return dash


def tap(c, key):
    """A key of this PC's keyboard down and up, as its hook tells it."""
    for up in (False, True):
        c.hands.hook.program(VK[key], up)


def downs_after(g, t):
    return [r for r in g.board if r.get("op") == "D" and r.get("by") == "bot" and r["t"] > t]


# ---- the look an exit key is due in ----------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("step", [0, 1, 2, 3])
@pytest.mark.parametrize("how", ["f8", "printscreen", "typed", "Stop"])
def test_a_key_of_the_users_in_the_look_an_exit_key_is_due_and_it_is_not_pressed(tmp_path, monkeypatch, short, exits, board, how, step):  # noqa: F811
    """It comes while the look waits for its picture, the exit key due in it."""
    t, end = {}, End(monkeypatch)

    def act(c, k):
        end.look(c, k)
        if k == 1:
            h = c.hunts[-1]
            real = h.held_picture

            def picture(frame):
                e = exits[-1] if exits else None
                if e is not None and not t and e.step == step and (step == 0 or h.grab.t - h.t0 >= e.key_t + 0.2):
                    e.due, t["t"] = 0.0, time.perf_counter()
                    board["cmd"].send("stop") if how == "Stop" else tap(c, how)
                return real(frame)
            h.held_picture = picture
    g = play(tmp_path, monkeypatch, act, dash=board["prefix"])
    assert t and g.m.names == EXIT[:step] and not downs_after(g, t["t"]) and len(exits[-1].keys) == step
    assert "exited" not in g.h.status and g.horn == [True, False] and "exit: stopped by you" in g.log and g.hands.owner == ("user" if how == "printscreen" else "pc1")


@pytest.mark.parametrize("step, how", [(0, "f8"), (1, "f8"), (2, "f8"), (3, "f8"), (3, "typed"), (3, "printscreen")])
def test_a_key_handed_to_the_motor_and_not_written_yet_does_not_go_out(tmp_path, monkeypatch, short, exits, step, how):  # noqa: F811
    t, end, real = {}, End(monkeypatch), Motor.press_key

    def press_key(m, key, secs):
        with m.lock:                                    # (its clock writes it 2 ms later)
            real(m, key, secs)
            if exits[-1].step == step:
                t["t"] = time.perf_counter()
                tap(t["c"], how)
    monkeypatch.setattr(Motor, "press_key", press_key)
    g = play(tmp_path, monkeypatch, lambda c, k: (t.setdefault("c", c), end.look(c, k)))
    assert "t" in t and g.m.names == EXIT[:step] and not downs_after(g, t["t"]) and "exited" not in g.h.status and g.horn == [True, False]


@pytest.mark.parametrize("step", [0, 1, 2, 3])
def test_a_key_the_exit_holds_comes_up_at_once(tmp_path, monkeypatch, short, step):  # noqa: F811
    monkeypatch.setattr(exit_game, "HOLD", (0.8, 0.8))
    monkeypatch.setattr(exit_game, "GAPS", ((1.0, 1.0),) * 3)
    m, t, end = Menu(monkeypatch), {}, End(monkeypatch)
    press = m.press

    def pressed(c, key):
        press(c, key)
        if key in EXIT and len(m.names) == step + 1:
            t["t"] = time.perf_counter()
            tap(c, "f8")
    m.press = pressed
    g = play(tmp_path, monkeypatch, end.look, menu=m)
    up = [r["t"] for r in g.board if r.get("op") in ("U", "R") and r["t"] > t["t"]][0]
    assert up - t["t"] < 0.2 and g.m.names == EXIT[:step + 1] and not downs_after(g, t["t"] + 0.01) and "exited" not in g.h.status


@pytest.mark.parametrize("step", [0, 1, 2, 3])
def test_on_this_pc_f8_in_the_look_an_exit_key_is_due(tmp_path, monkeypatch, hunting, game, exits, step):  # noqa: F811
    monkeypatch.setattr(hunting, "dead_at", 40)
    stopped, look, real = [], hunt_utility.HostWays.look, hunt_utility.hunt_utility

    def looked(w):
        got = look(w)
        if exits and exits[-1].step == step and (step == 0 or got[0] >= exits[-1].key_t + 0.2) and not stopped:
            exits[-1].due = 0.0
            stopped.append(1)
        return got
    monkeypatch.setattr(hunt_utility.HostWays, "look", looked)
    monkeypatch.setattr(hunt_utility, "hunt_utility", lambda rig, rec, t0, until, area=None: real(rig, rec, t0, lambda: "stopped by F8" if stopped else until(), area=area))
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.3, 0.3)), screen=game.screen)
    assert stopped and game.keys == EXIT[:step] and [k for _, k in exits[-1].keys] == EXIT[:step] and "exit: stopped by you" in log(out) and not kb.held


def test_on_this_pc_what_was_handed_over_goes_with_the_bots_keyboard():
    done = []
    w = hunt_utility.HostWays(None, None, SimpleNamespace(release_all=lambda: done.append(1)), None, lambda: None, 0.0,
                              SimpleNamespace(sound=None, dead=None, link=SimpleNamespace(offered=0)))
    done.clear()
    w.mine(True)
    assert not done
    w.mine(False)
    assert done == [1]


# ---- a key typed on this PC ------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("owner", ["pc1", "user"])
@pytest.mark.parametrize("key", ["typed", "f5", "f6"])
def test_in_the_siren_on_the_spot_a_key_typed_on_this_pc_calls_it_off(tmp_path, monkeypatch, short, key, owner):  # noqa: F811
    g = play(tmp_path, monkeypatch, ends("the tracker", then=lambda c: threading.Timer(0.2, lambda: tap(c, key)).start()), owner=owner)
    assert g.m.names == [] and g.horn == [True, False] and "exited" not in g.h.status and "the siren is over: a key of yours" in g.log and g.hands.owner == owner


@pytest.mark.parametrize("end", ["the limit", "on the spot"])
def test_typed_between_the_two_tries(tmp_path, monkeypatch, short, end):  # noqa: F811
    monkeypatch.setattr(exit_game, "WAIT_S", 0.3)
    monkeypatch.setattr(exit_game, "AGAIN_S", 1.5)
    m, on, spot = Menu(monkeypatch, deaf=True), planned(monkeypatch), ends("the tracker")
    press = m.press

    def pressed(c, key):
        press(c, key)
        if len(m.names) == 1:
            threading.Timer(0.7, lambda: tap(c, "typed")).start()
            threading.Timer(6.0, lambda: tap(c, "f8")).start()          # (a failure ends too)
    m.press = pressed
    g = play(tmp_path, monkeypatch, (lambda c, k: on.update(on=k >= 20)) if end == "the limit" else spot, menu=m, owner="user")
    assert m.names == ["esc"] and "exit: stopped by you" in g.log and "(try 1)" in g.log and g.hands.owner == "user"


def test_typed_while_the_exit_of_the_limit_runs(tmp_path, monkeypatch, short):  # noqa: F811
    m, on = Menu(monkeypatch), planned(monkeypatch)
    press = m.press
    m.press = lambda c, key: (press(c, key), tap(c, "typed") if key == "up" else None)
    g = play(tmp_path, monkeypatch, lambda c, k: on.update(on=k >= 20), menu=m)
    assert m.names == ["esc", "up"] and "exited" not in g.h.status and g.horn == []


def test_on_this_pc_any_key_between_the_two_tries(tmp_path, monkeypatch, hunting, game):  # noqa: F811
    """The bot's own keys have been up for a while: it is the user's."""
    monkeypatch.setattr(exit_game, "WAIT_S", 0.2)
    monkeypatch.setattr(exit_game, "AGAIN_S", 1.5)
    monkeypatch.setattr(exit_game, "read", lambda p: "")
    monkeypatch.setattr(hunting, "dead_at", 40)
    t = []
    monkeypatch.setattr(runner, "_key_down", lambda vk: vk == A and bool(game.keys) and (t or t.append(time.perf_counter()) or t)[0] + 0.6 <= time.perf_counter())
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.2, 0.2)), screen=game.screen)
    assert game.keys == ["esc"] and "exit: stopped by you" in log(out) and game.horn == [True, False] and not kb.held


def test_on_this_pc_the_exits_own_keys_are_not_the_users(tmp_path, monkeypatch, hunting, game):  # noqa: F811
    """Windows shows the bot's keys as down as anybody's."""
    from test_runner import FakeKeyboard
    monkeypatch.setattr(hunting, "dead_at", 40)
    monkeypatch.setattr(runner, "_key_down", lambda vk: vk == 0x1B and bool(set(EXIT) & FakeKeyboard.last.held))
    _, _, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.2, 0.2)), screen=game.screen)
    assert game.keys == EXIT and "-> the game is exited" in log(out)


# ---- the buttons of a recording and Flag ---------------------------------------------------------------------------------------------------------------
BUTTONS = ["rec_start", "rec_stop", "flag"]


@pytest.mark.parametrize("press", ["f5", "f6", *BUTTONS])
@pytest.mark.parametrize("where, off", [("the wait", True), ("the way", False)])
def test_a_recordings_keys_and_buttons_and_flag_call_a_safe_end_off_in_its_wait_alone(tmp_path, monkeypatch, short, board, press, where, off):  # noqa: F811
    end = End(monkeypatch)

    def act(c, k):
        end.look(c, k)
        if k == (40 if off else 24):
            board["cmd"].send(press) if press in BUTTONS else tap(c, press)
    g = play(tmp_path, monkeypatch, act, dash=board["prefix"])
    assert g.m.names == ([] if off else EXIT) and g.horn == [True, False]
    who = "a button of the dashboard" if press in BUTTONS else "a key of yours"
    assert (g.h.status == f"stopped by {who}: the exit is called off, the game stays open") == off
    assert press != "flag" or any("FLAG 1" in x for x in g.said)                         # (it does its own work too)


@pytest.mark.parametrize("press", BUTTONS)
def test_the_buttons_in_the_siren_on_the_spot(tmp_path, monkeypatch, short, board, press):  # noqa: F811
    g = play(tmp_path, monkeypatch, ends("the rate", then=lambda c: threading.Timer(0.2, lambda: board["cmd"].send(press)).start()), dash=board["prefix"])
    assert g.m.names == [] and g.horn == [True, False] and "exited" not in g.h.status


@pytest.mark.parametrize("press", ["f5", "rec_start", "flag"])
def test_at_a_lie_detector_they_stop_the_bot(tmp_path, monkeypatch, short, board, press):  # noqa: F811
    lie = Lie(monkeypatch)

    def act(c, k):
        lie.look(c, k)
        if k == 35:
            board["cmd"].send(press) if press in BUTTONS else tap(c, press)
    g = play(tmp_path, monkeypatch, act, dash=board["prefix"])
    assert g.h.status == "STOPPED: lie detector" and "the bot has stopped: a key of yours" in g.log and g.hands.owner == "user"
    assert len([x for x in g.ticks if x["mode"] != "AFTER"]) <= 38


@pytest.mark.parametrize("where", ["the wait", "the siren on the spot"])
def test_on_this_pc_a_button_of_the_dashboard(tmp_path, monkeypatch, hunting, game, linked, where):  # noqa: F811
    """serve's `until` takes the Record and Flag buttons itself and has no reason to end the hunt for them."""
    from neuro.brain.utility import Utility
    from neuro.dash import channel as C
    link, r, _ = linked
    cmd, real, t0 = C.Commands(r.prefix), hunt_utility.hunt_utility, time.perf_counter()
    now, sent = lambda: time.perf_counter() - t0, []                    # noqa: E731
    if where == "the wait":
        step = Utility.step
        monkeypatch.setattr(Utility, "step", lambda b, *a, **kw: (setattr(b, "ending", "a test"), step(b, *a, **kw))[1])
        monkeypatch.setattr(Utility, "planned", property(lambda b: "a test: over" if now() > 6.0 else None))
        monkeypatch.setattr(Utility, "spot", property(lambda b: False))
        monkeypatch.setattr(Utility, "hanging", property(lambda b: 9.0 if now() > 1.0 else None))
    else:
        monkeypatch.setattr(hunting, "dead_at", 40)

    def hunt(rig, rec, t, until, area=None):
        def asked():
            link.poll()
            link.take("flag")
            if not sent and (now() > 2.5 if where == "the wait" else bool(game.horn)):
                sent.append(cmd.send("flag"))
            return until()
        return real(rig, rec, t, asked, area=area)
    monkeypatch.setattr(hunt_utility, "hunt_utility", hunt)
    _, _, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(3.0, 3.0)), screen=game.screen)
    cmd.close()
    assert sent and game.keys == [] and game.horn == [True, False] and "-> the game is exited" not in log(out)


# ---- our death ---------------------------------------------------------------------------------------------------------------------------------------
HURT = cv2.imread(str(Path(__file__).parent / "fixtures" / "look_snails" / "f087.png"))


def numbers(text: str):
    """The HUD's row of numbers with that text between HP's brackets, drawn with the readers' own digits."""
    digits, slash = (np.load(Path(hud.__file__).resolve().parents[2] / "assets" / f"{n}.npy") for n in ("exp_digits", "hud_slash"))
    f, x = np.full((768, 1366, 3), 40, np.uint8), hud.HP_TEXT[0] + 25
    green = (40, 200, 160)
    f[hud.NUM_Y:hud.NUM_Y + 7, x - 4:x - 2] = green
    for ch in text:
        cell = slash if ch == "/" else digits[int(ch)]
        f[hud.NUM_Y:hud.NUM_Y + 7, x:x + 6] = np.clip(cell, 0, 255).astype(np.uint8)[..., None]
        x += 6
    f[hud.NUM_Y:hud.NUM_Y + 7, x + 1:x + 3] = green
    return f


ALIVE, DEAD = numbers("409/783"), numbers("0/783")


def test_the_pictures_of_these_tests_read_as_they_say():
    assert hud.read_pair(ALIVE, hud.HP_TEXT) == (409, 783) and hud.read_pair(DEAD, hud.HP_TEXT) == (0, 783)


def test_one_looks_misread_is_no_death():
    p = exit_game.Pulse()
    assert [p.dead(f) for f in (ALIVE, DEAD, ALIVE, DEAD, None, DEAD, np.zeros_like(DEAD), DEAD, DEAD)] == [False] * 8 + [True]


@pytest.mark.parametrize("at", [(120, 40), (121, 41)])
def test_the_cards_hud_reads_as_the_games_does(at):
    """The row cut out of the card's bytes, its sharpening undone on the cut alone."""
    for f, hp in ((ALIVE, (409, 783)), (DEAD, (0, 783))):
        desk = np.full((1080, 1920, 3), 90, np.uint8)
        desk[at[1]:at[1] + 768, at[0]:at[0] + 1366] = f
        raw = space.yuyv(desk[..., ::-1]).tobytes()
        h = SimpleNamespace(finder=SimpleNamespace(where=at), per=SimpleNamespace(card=space.Card(at[0], dev="cpu")))
        assert hud.HudText().hp(HUNT.Hunt.hud_there(h, source.as_frame(raw))) == hp
        h.finder.where = None
        assert HUNT.Hunt.hud_there(h, raw) is None


@pytest.mark.parametrize("where", ["the siren on the spot", "the exit", "the limit's exit"])
def test_we_die_in_the_end_and_the_game_stays_open_with_the_alarm(tmp_path, monkeypatch, short, where):  # noqa: F811
    m, on, spot = Menu(monkeypatch), planned(monkeypatch), ends("the rate")

    def act(c, k):
        if k == 1:
            c.hunts[-1].hud_there = lambda frame: DEAD if (c.hunts[-1].ways is not None if where == "the siren on the spot" else len(m.names) >= 2) else ALIVE
        on["on"] = where == "the limit's exit" and k >= 20
        if where != "the limit's exit":
            spot(c, k)
    g = play(tmp_path, monkeypatch, act, menu=m)
    limit = where == "the limit's exit"
    assert m.names == ([] if where == "the siren on the spot" else ["esc", "up"]) and g.h.status.startswith("STOPPED: we died") and "exited" not in g.h.status
    assert g.beeps == [1] * (1 if limit else 2) and g.horn == ([] if limit else [True, False]) and g.h.body.end_kind == "alarm" and g.hands.owner == "pc1"


def test_one_look_of_it_and_the_exit_goes_on(tmp_path, monkeypatch, short):  # noqa: F811
    n = []

    def act(c, k):
        if k == 1:
            c.hunts[-1].hud_there = lambda frame: DEAD if c.hunts[-1].ways is not None and not n.append(1) and len(n) % 5 == 0 else ALIVE
        ends("the rate")(c, k)
    g = play(tmp_path, monkeypatch, act)
    assert g.m.names == EXIT and len(n) > 20 and g.beeps == [1]


def test_with_no_exit_to_follow_the_siren_calls_the_user_on(tmp_path, monkeypatch, short):  # noqa: F811
    """Dead or not, nothing is pressed any more: only the user ends it."""
    end = End(monkeypatch)

    def act(c, k):
        end.look(c, k)
        if k == 1:
            c.hunts[-1].hud_there = lambda frame: DEAD
        if k == 44:
            threading.Timer(1.5, lambda: tap(c, "f8")).start()
    g = play(tmp_path, monkeypatch, act, exit_game=False)
    assert g.m.names == [] and g.horn == [True, False] and g.horn_t[1] - g.horn_t[0] > 1.5 and g.beeps == [] and "a key of yours" in g.log


@pytest.mark.parametrize("where", ["the siren on the spot", "the exit"])
def test_on_this_pc_we_die_in_the_end(tmp_path, monkeypatch, hunting, game, where):  # noqa: F811
    beeps = []

    class Screen(game.screen):
        def grab(self):
            return DEAD if (game.horn if where == "the siren on the spot" else game.keys) else ALIVE
    monkeypatch.setattr(hunting, "dead_at", 40)
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.5, 0.5)), screen=Screen, alarm=lambda: beeps.append(1))
    assert "STOPPED: we died" in log(out) and "exited" not in log(out) and beeps == [1, 1] and game.horn == [True, False] and not kb.held
    assert game.keys == ([] if where == "the siren on the spot" else ["esc"])


# ---- the game's window not seen, the card dead ---------------------------------------------------------------------------------------------------------
def test_the_window_not_seen_when_the_siren_is_over_is_waited_for(tmp_path, monkeypatch, short):  # noqa: F811
    """Something lies over it: the game is not exited, and the siren goes on."""
    def hidden(c):
        f = c.hunts[-1].finder
        f.held, f.where = f.where, None
        threading.Timer(3.0, lambda: (setattr(c, "back_t", time.perf_counter()), setattr(f, "where", f.held))).start()
    g = play(tmp_path, monkeypatch, ends("the tracker", then=hidden))
    assert g.m.names == EXIT and g.m.keys[0][0] >= g.c.back_t and g.h.status.endswith("-> the game is exited") and g.horn == [True, False]


def test_a_game_that_closed_by_itself_ends_in_the_siren_and_is_not_said_to_be_exited(tmp_path, monkeypatch, short):  # noqa: F811
    monkeypatch.setattr(exit_game, "UNSEEN_S", 1.0, raising=False)

    def gone(c):
        c.hunts[-1].finder.where = None
        threading.Timer(4.0, lambda: tap(c, "f8")).start()
        threading.Timer(5.0, lambda: setattr(c.hunts[-1].finder, "where", (100, 50))).start()
    g = play(tmp_path, monkeypatch, ends("the tracker", then=gone))
    assert g.m.names == [] and "exited" not in g.h.status and "is not seen for" in g.log and g.horn == [True, False] and g.horn_t[1] - g.horn_t[0] > 3.5


def test_the_card_dies_in_the_exits_part_and_f8_ends_its_siren(tmp_path, monkeypatch, short):  # noqa: F811
    def dies(c):
        _no_frames(c, c.hunts[-1], 6.0)
        threading.Timer(2.5, lambda: (setattr(c, "f8_t", time.perf_counter()), tap(c, "f8"))).start()
    g = play(tmp_path, monkeypatch, ends("the brain", then=dies))
    assert g.m.names == [] and g.horn == [True, False] and not g.h.siren.on and 0.0 <= g.horn_t[1] - g.c.f8_t < 0.3 and "the siren is over: a key of yours" in g.log
    assert brain_breaks and g.rc == 0
