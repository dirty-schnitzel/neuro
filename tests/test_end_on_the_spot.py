"""THE END ON THE SPOT (PLAN-utility step 5b; runtime/hunt_utility.py, WHERE WE STAND; runtime/exit_game.py): the bot can still see but must not walk - the siren where it stands, the exit
by the exit's own looks and keys. In both loops: tests/test_card_hunt.py's and tests/test_hunt_utility.py's stand-ins. The exit itself: tests/test_game_exit.py, test_card_safe.py."""
import threading
import time
from types import SimpleNamespace

import pytest

from neuro.brain.utility import Utility
from neuro.card import hunt as HUNT
from neuro.card import lateness
from neuro.runtime import exit_game, hunt_utility
from neuro.runtime.motor_card import CardGuard
from test_card_hunt import _breaks, _no_frames, bot_after, quiet_after_the_hunt
from test_card_limit import Menu, planned, short  # noqa: F401 (a fixture)
from test_card_safe import WHY, End
from test_card_window import control, lose, play, walks
from test_hunt_limit import a_body, cfg_with, game, log  # noqa: F401 (a fixture)
from test_hunt_utility import Breaks, _keys, _run, _walks, hunting  # noqa: F401 (a fixture)

EXIT = ["esc", "up", "enter", "enter"]


def bad_rate(h, rate=62.0):
    h.guard.update = lambda: setattr(h.guard, "rate", rate)


def no_tracker(h):
    h.per.mob_tracker, h.per.shadow_error = None, "a test"


def late_stop(h):
    h.late.look = lambda *a: "stopped: the card's lateness, a test"


def brain_breaks(h):
    h.body.brain.step = _breaks


def eyes_break(h):
    h.per.observe = _breaks


CASES = {"the rate": (bad_rate, "stopped by the guard: the card's rate is 62.00"), "the tracker": (no_tracker, "STOPPED: the tracker stopped (a test)"),
         "L": (late_stop, "stopped: the card's lateness, a test"), "the brain": (brain_breaks, "aborted: RuntimeError: a test"),
         "the perceiver": (eyes_break, "aborted: RuntimeError: a test")}


def ends(what, at=25, on=False, then=None):
    """A script: the walk key down, `what` breaks at look `at` (`on`: under Control)."""
    def act(c, k):
        if k == 5:
            walks(c)
        if k == 15 and on:
            control(c)
        if k == at:
            c.held, c.broke_t = sorted(c.hunts[-1].motor.held()), time.perf_counter()
            CASES[what][0](c.hunts[-1])
            if then is not None:
                then(c)
    return act


@pytest.mark.parametrize("what", list(CASES))
def test_the_siren_where_we_stand_then_the_exit(tmp_path, monkeypatch, short, what):  # noqa: F811
    g = play(tmp_path, monkeypatch, ends(what))
    assert g.h.status == f"{g.h.status.split(' -> ')[0]} -> the game is exited" and g.h.status.startswith(CASES[what][1])
    assert g.c.held == ["right"] and g.m.names == EXIT and g.beeps == [1] and g.horn == [True, False] and g.rc == 0
    up = [r["t"] for r in g.board if r.get("op") in ("U", "R") and r["t"] > g.c.broke_t][0]
    assert up - g.c.broke_t < 0.12 and g.m.keys[0][0] - g.horn_t[0] >= 0.5 and g.horn_t[1] > g.m.keys[-1][0]
    downs = [r for r in g.downs if r["t"] > g.c.broke_t]
    assert len(downs) == 4 and g.hands.owner == "pc1"                                        # (nothing but the exit's own keys)
    quiet_after_the_hunt(g.board)


@pytest.mark.parametrize("what", list(CASES))
def test_with_no_exit_the_alarm_alone_as_before(tmp_path, monkeypatch, what):
    g = play(tmp_path, monkeypatch, ends(what), exit_game=False)
    assert g.h.status.startswith(CASES[what][1]) and g.m.names == [] and g.beeps == [1] and g.horn == []


@pytest.mark.parametrize("what", ["the rate", "the tracker"])
def test_under_control_the_alarm_alone_the_user_is_at_the_keys(tmp_path, monkeypatch, what):
    g = play(tmp_path, monkeypatch, ends(what, on=True))
    assert g.h.status.startswith(CASES[what][1]) and g.m.names == [] and g.beeps == [1] and g.horn == []


def test_an_error_under_control_too(tmp_path, monkeypatch):
    g = play(tmp_path, monkeypatch, ends("the perceiver", on=True))
    assert g.h.status == "aborted: RuntimeError: a test" and g.m.names == [] and g.beeps == [1] and g.horn == []


def test_no_picture_from_the_card_the_alarm_alone(tmp_path, monkeypatch, short):  # noqa: F811
    def act(c, k):
        if k == 25:
            _no_frames(c, c.hunts[-1])
    g = play(tmp_path, monkeypatch, act)
    assert g.h.status == "stopped: the card: no frame from the card" and g.beeps == [1] and g.m.names == [] and g.horn == []


def test_the_rate_with_the_window_not_seen_waits_for_the_window(tmp_path, monkeypatch, short):  # noqa: F811
    """It cannot see: the rate counts once it is back."""
    def act(c, k):
        if k == 25:
            bad_rate(c.hunts[-1])
            lose(c, 1.0)
    g = play(tmp_path, monkeypatch, act)
    assert g.m.names == EXIT and g.m.keys[0][0] > g.c.back_t + 0.5 and "PAUSED: the game window is not seen" in g.log


def test_in_the_exit_the_guard_asks_for_the_board_and_fresh_pictures_alone():
    now = [10.0]
    reader = SimpleNamespace(latest=lambda: (1, 9.99, b""))
    g = CardGuard(reader, SimpleNamespace(where=None), SimpleNamespace(ok=True), [], clock=lambda: now[0], parity=0)
    g.rate = 62.0
    assert g.off()[0] == "rate"
    g.leaving = True
    assert g() and g.why == ""
    now[0] = 10.2
    assert not g() and g.off()[0] == "card"


@pytest.mark.parametrize("key", ["f8", "f7", "printscreen", "typed into the game"])
def test_a_key_of_the_users_in_the_siren_and_the_game_stays_open(tmp_path, monkeypatch, short, key):  # noqa: F811
    def later(c):
        def do():
            if key == "typed into the game":
                u = c.hunts[-1].user
                read = u.read
                u.read = lambda: read() + [{"t": 0.0, "key": "a", "down": True}]
            else:
                c.hands.keys.inject(key)
        threading.Timer(0.3, do).start()
    g = play(tmp_path, monkeypatch, ends("the brain", then=later))
    assert g.m.names == [] and g.horn == [True, False] and "exited" not in g.h.status and g.hands.owner == ("user" if key == "printscreen" else "pc1")


def test_a_lie_detector_in_the_siren_is_the_users(tmp_path, monkeypatch, short):  # noqa: F811
    def later(c):
        c.hunts[-1].per.lie_detector = SimpleNamespace(check=lambda frame, t, gray=None: (time.perf_counter() > c.broke_t + 0.2, 0.9, None))
    g = play(tmp_path, monkeypatch, ends("the tracker", then=later))
    assert g.h.status == "STOPPED: lie detector" and g.m.names == [] and g.hands.owner == "user" and g.h.siren.on


# ---- an open chat box ------------------------------------------------------------------------------------------------------------------------------
class Chat(Menu):
    """An open chat box takes the jump keys, and the first Esc closes it."""
    open = True

    def press(self, c, key):
        if self.open and key == "esc":
            self.open = False
            self.keys.append((time.perf_counter(), key))
            c.game.deaf_jumps = set()
            return
        super().press(c, key)


def test_two_jump_keys_into_an_open_chat_box_and_the_exit_gets_through(tmp_path, monkeypatch, short):  # noqa: F811
    from neuro.motor import gestures as G
    monkeypatch.setattr(exit_game, "WAIT_S", 0.5)

    def act(c, k):
        c.game.deaf_jumps = {1, 2, 3, 4}
        if k in (10, 40, 70):
            c.hunts[-1].motor.play(G.Jump(None, False))
    g = play(tmp_path, monkeypatch, act, menu=Chat(monkeypatch), seconds=1.0)
    assert "two jump keys in a row showed no take-off" in g.h.status and g.h.status.endswith("-> the game is exited")
    assert g.m.names == ["esc"] + EXIT and g.beeps == [1] and g.horn == [True, False]
    assert not lateness.LAST.exists() or '"cases": 0' in lateness.LAST.read_text(encoding="utf-8")


# ---- in a safe end ---------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("what", ["the rate", "the brain", "the tracker"])
def test_in_a_safe_end_its_siren_goes_on_and_the_exit_comes_where_we_stand(tmp_path, monkeypatch, short, what):  # noqa: F811
    end = End(monkeypatch, over=9999)

    def act(c, k):
        end.look(c, k)
        if k == 40:
            c.broke_t = time.perf_counter()
            CASES[what][0](c.hunts[-1])
    g = play(tmp_path, monkeypatch, act)
    assert g.h.status.startswith(CASES[what][1]) and g.h.status.endswith("-> the game is exited") and g.m.names == EXIT
    assert g.horn == [True, False] and g.beeps == [] and g.m.keys[0][0] - g.c.broke_t >= 0.5 and "THE SAFE END: " + WHY in g.log


# ---- an error in the exit itself -------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("limit, when", [(False, "the siren"), (False, "the keys"), (True, "the keys")])        # (the limit has no siren before its exit)
def test_an_error_in_the_exit_ends_in_the_siren_until_a_key_of_the_users(tmp_path, monkeypatch, short, limit, when):  # noqa: F811
    on, m = planned(monkeypatch), Menu(monkeypatch)

    def act(c, k):
        on["on"] = limit and k >= 20
        if k == 25 and not limit:
            brain_breaks(c.hunts[-1])
        if k == 1:
            h = c.hunts[-1]
            real = h.held_picture

            def picture(frame):
                if h.ways is not None and (when == "the siren" or m.names):
                    if not hasattr(c, "broke_t"):
                        c.broke_t = time.perf_counter()
                        threading.Timer(0.5 if limit else 1.6, lambda: c.hands.keys.inject("f8")).start()
                    raise RuntimeError("another test")
                return real(frame)
            h.held_picture = picture
    monkeypatch.setattr(exit_game, "SIREN_S", 1.0)
    g = play(tmp_path, monkeypatch, act, menu=m)
    assert g.h.status == "aborted: RuntimeError: another test" and g.rc == 0 and "exit: AN ERROR: RuntimeError: another test" in g.log
    assert m.names == (["esc"] if when == "the keys" else []) and g.horn == [True, False] and g.beeps == ([] if limit else [1])
    assert g.horn_t[1] - g.c.broke_t > (0.4 if limit else 1.5) and "a key of yours" in g.log
    assert not [r for r in bot_after(g.board, g.c.broke_t)]


def test_an_error_before_the_hunt_has_begun_exits_nothing(tmp_path, monkeypatch, short):  # noqa: F811
    m, beeps = Menu(monkeypatch), []
    from test_card_hunt import serve
    monkeypatch.setattr(HUNT.Hunt, "_warm", _breaks)
    _, ctx, *_ = serve(tmp_path, monkeypatch, lambda c, i: None, beeps=lambda: beeps.append(1), seconds=0.5)
    assert ctx.hunts[0].status == "aborted: RuntimeError: a test" and beeps == [1] and m.names == [] and ctx.hunts[0].body.end_kind is None


# ---- our place lost --------------------------------------------------------------------------------------------------------------------------------
def hide_tag(c, on):
    us = c.hunts[-1].per.us
    if not hasattr(c, "real_state"):
        c.real_state = us.state
    us.state = (lambda: {**c.real_state(), "seen": False}) if on else c.real_state


def hide_camera(c, on):
    per = c.hunts[-1].per
    if not hasattr(c, "real_observe"):
        c.real_observe = per.observe

    def blind(*a, **kw):
        o = c.real_observe(*a, **kw)
        o.scene_cam = None
        return o
    per.observe = blind if on else c.real_observe


@pytest.mark.parametrize("hide, words", [(hide_tag, "our name tag is not seen"), (hide_camera, "the scene camera is not seen")])
def test_our_place_lost_for_two_minutes_ends_it_where_we_stand(tmp_path, monkeypatch, short, hide, words):  # noqa: F811
    def act(c, k):
        if k == 20:
            c.broke_t = time.perf_counter()
            hide(c, True)
    g = play(tmp_path, monkeypatch, act, limit_camera_s=0.8)
    assert g.h.status.startswith(f"STOPPED: {words}") and g.h.status.endswith("-> the game is exited") and g.m.names == EXIT and g.beeps == [1]
    assert 0.8 - 1 / 30 <= g.horn_t[0] - g.c.broke_t < 1.2            # (the looks' own clock: the frames' arrival)


def test_one_look_of_it_begins_the_time_anew_and_control_does(tmp_path, monkeypatch):
    def act(c, k):
        if k in (10, 26, 60):                   # 0.5 s without it, a look with it, 0.5 s, then lost over Control's 1 s
            hide_tag(c, True)
        if k == 25:
            hide_tag(c, False)
        if k in (41, 59):
            hide_tag(c, False)
        if k in (70, 100):
            control(c)
        if k == 115:
            c.hands.keys.inject("f8")
    g = play(tmp_path, monkeypatch, act, limit_camera_s=0.8)
    assert g.h.status == "stopped by F8" and g.beeps == []


def test_hidden_in_a_still_rest_is_no_fault(tmp_path, monkeypatch):
    monkeypatch.setattr(Utility, "still", property(lambda b: True))

    def act(c, k):
        if k == 10:
            hide_tag(c, True)
        if k == 60:
            c.hands.keys.inject("f8")
    g = play(tmp_path, monkeypatch, act, limit_camera_s=0.8)
    assert g.h.status == "stopped by F8" and g.beeps == []


def test_it_is_the_limits_two_minutes_and_the_limit_a_safe_end_and_a_lie_detector_have_their_own_rules():
    from neuro.config import Config
    assert Config().utility.limit_camera_s == 120.0
    obs = SimpleNamespace(exp_points=None, hp_now=500, hp_max=500, lie_detector=False, scene_cam=None)
    blind = lambda b, a, z: [t for t in range(a, z) if b.look(float(t), None, obs, [], 0.0, 0.0, 0.0)]     # noqa: E731
    b = a_body(cfg_with(limit="off"), [])
    assert blind(b, 90, 400)[-1] == 209 and b.end_kind == "spot" and b.beeped and "the scene camera" in b.status
    b = a_body(cfg_with(limit=200.0 / 60), [])                          # its limit comes at 205 s: quiet, 120 s after it
    b.limit(5.0)
    assert blind(b, 90, 400)[-1] == 324 and b.end_kind == "planned" and not b.beeped
    b = a_body(cfg_with(limit="off"), [])
    b.lie = {"t": 90.0, "until": 1e9, "why": None}
    b._lie = lambda t, obs: None
    assert blind(b, 90, 400)[-1] == 209 and b.end_kind == "lie" and not b.beeped


# ---- this PC's loop --------------------------------------------------------------------------------------------------------------------------------
def test_on_this_pc_an_error_in_the_loop(tmp_path, monkeypatch, hunting, game):  # noqa: F811
    beeps = []
    _walks(monkeypatch, Breaks)
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.4, 0.4)), screen=game.screen, alarm=lambda: beeps.append(1))
    assert "aborted: RuntimeError: a test -> the game is exited" in log(out) and game.keys == EXIT and beeps == [1] and game.horn == [True, False] and not kb.held
    assert [k["down"] for k in _keys(out) if k["key"] == "right"] == [True, False]


def test_on_this_pc_our_place_lost(tmp_path, monkeypatch, hunting, game):  # noqa: F811
    beeps = []
    monkeypatch.setattr(hunting, "lost", staticmethod(lambda n: n >= 40))
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.4, 0.4), limit_camera_s=0.7), screen=game.screen, alarm=lambda: beeps.append(1))
    assert "STOPPED: the scene camera is not seen" in log(out) and game.keys == EXIT and beeps == [1]


@pytest.mark.parametrize("broken", ["cv2", "leave"])
def test_on_this_pc_an_error_in_the_exit(tmp_path, monkeypatch, hunting, game, broken):  # noqa: F811
    t = {}
    monkeypatch.setattr(hunting, "dead_at", 40)
    if broken == "cv2":
        monkeypatch.setattr(exit_game, "read", _breaks)
    else:
        monkeypatch.setattr(exit_game, "leave", _breaks)
    real_idle = hunt_utility.HostWays.idle
    monkeypatch.setattr(hunt_utility.HostWays, "idle", lambda w: (t.setdefault("t", time.perf_counter()), real_idle(w), setattr(game, "user", time.perf_counter() - t["t"] > 0.6)))
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=cfg_with(exit_siren_s=(0.3, 0.3)), screen=game.screen)
    assert "exit: AN ERROR: RuntimeError: a test" in log(out) and "aborted: RuntimeError: a test" in log(out) and game.keys == [] and game.horn == [True, False] and not kb.held
    assert t
