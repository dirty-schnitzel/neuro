"""The game's window not seen in a card hunt (PLAN-utility step 5b, the user's word of 2026-12-29; card/hunt.py, WHAT THE HUNT WAITS FOR): under Control it ends nothing; in the bot's
own play every key up, a wait, then our place anew or the alarm. tests/test_card_hunt.py's stand-ins; the recorded losses through the finder itself: tools/perc/card/window_losses.py."""
import threading
import time
from types import SimpleNamespace

import pytest

from neuro.brain.utility import Utility
from neuro.brain.utility.tiers import Walk
from neuro.card import perceiver
from test_card_hunt import Finder, bot_after, check_board, hunt_ticks, in_hunt, quiet_after_the_hunt, serve, switch_t
from test_card_limit import Menu, short, sirens  # noqa: F401 (a fixture)
from test_card_safe import WHY, End

AT = Finder.where


def lose(c, secs=None, back=AT):
    """The window is not seen from now on; `secs` later it is again, at `back`."""
    f = c.hunts[-1].finder
    f.held, f.where = f.where, None
    c.lost_t = time.perf_counter()
    if secs is not None:
        threading.Timer(secs, lambda: (setattr(f, "where", back), setattr(c, "back_t", time.perf_counter()))).start()


def walks(c):
    """The brain wishes to walk right and tells it once, as Combat does: after a fresh start it tells it again."""
    combat = c.hunts[-1].body.brain.combat

    def step(*a, **kw):
        if combat.walk == 1:
            return [], None
        combat.walk = 1
        return [Walk(1)], None
    c.hunts[-1].body.brain.step = step


def play(tmp_path, monkeypatch, act, wait=3.0, owner="pc1", seconds=0.8, menu=None, dash=None, **cfg):
    """A hunt with `act(ctx, k)` at each look -> what there is to look at. (`seconds` of observing: F7 comes at its 15th look, 0.5 s on a quiet PC.)"""
    m, horn, beeps, resets, cuts = menu or Menu(monkeypatch), [], [], [], []
    reset, cut = Utility.reset, perceiver.cut
    monkeypatch.setattr(Utility, "reset", lambda b: resets.append(time.perf_counter()) or reset(b))
    monkeypatch.setattr(perceiver, "cut", lambda f, x, y: cuts.append((x, y)) or cut(f, x, y))

    def first(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        act(c, k)

    def tweak(c):
        c.utility.window_wait_s, c.utility.exit_siren_s = wait, (0.5, 0.5)
        for a, v in cfg.items():
            setattr(c.utility, a, v)
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(first), beeps=lambda: beeps.append(1), owner=owner, tweak=tweak, seconds=seconds, dash=dash)
    assert check_board(board)["ok"], check_board(board)
    run, ticks = hunt_ticks(tmp_path)
    return SimpleNamespace(rc=rc, said=said, c=ctx, h=ctx.hunts[0], m=m, horn=[x for _, x in horn], horn_t=[t for t, _ in horn], beeps=beeps, resets=resets, cuts=cuts, hands=hands, board=board,
                           ticks=ticks, looks=[t for t in ticks if t["mode"] != "AFTER"], log=(run / "log.txt").read_text(encoding="utf-8"),
                           downs=[r for r in board if r.get("by") == "bot" and r.get("op") == "D"])


def clock(g, t):
    """A look's arrival on perf_counter's clock."""
    return t["timings"]["arrival"] + g.h.numbers["t0_perf"]


# ---- the bot's own play --------------------------------------------------------------------------------------------------------------------------
def test_every_key_up_no_brain_step_and_back_at_another_place_the_bot_goes_on_there(tmp_path, monkeypatch):
    new = (AT[0] + 140, AT[1] + 33)

    def act(c, k):
        if k == 5:
            walks(c)
        if k == 25:
            c.held = sorted(c.hunts[-1].motor.held())
            lose(c, 1.0, new)
        if k == 60:
            c.end = sorted(c.hunts[-1].motor.held())
            c.hands.keys.inject("f8")
    g = play(tmp_path, monkeypatch, act)
    assert g.h.status == "stopped by F8" and g.beeps == [] and g.m.names == []
    assert g.c.held == ["right"] and g.c.end == ["right"] and len(g.downs) == 2                    # (pressed again by a brain that starts afresh)
    up = [r["t"] for r in g.board if r.get("op") in ("U", "R") and r["t"] > g.c.lost_t][0]
    assert up - g.c.lost_t < 0.12 and g.downs[1]["t"] > g.c.back_t
    assert not [t for t in g.looks if g.c.lost_t + 0.1 < clock(g, t) < g.c.back_t], "a look with no window"
    assert len(g.resets) in (1, 2) and g.resets[-1] > g.c.back_t                 # (two: the key clock found it first, inside a look)
    assert g.cuts[0] == AT and g.cuts[-1] == new and "the game window is seen again" in g.log and str(new) in g.log
    quiet_after_the_hunt(g.board)


def test_not_back_in_time_the_alarm_alone(tmp_path, monkeypatch, short):  # noqa: F811
    def act(c, k):
        if k == 5:
            walks(c)
        if k == 25:
            lose(c, 2.5)
    g = play(tmp_path, monkeypatch, act, wait=0.8)
    end = switch_t(g.board, "the hunt ended")[0]
    assert g.h.status.startswith("stopped by the guard: the game window is not seen") and g.beeps == [1] and g.horn == [] and g.m.names == []
    assert 0.75 < end - g.c.lost_t < 1.2 and g.hands.owner == "pc1" and not bot_after(g.board, g.c.lost_t + 0.1)
    quiet_after_the_hunt(g.board)


@pytest.mark.parametrize("wait", [0.8, 15.0])
def test_f8_ends_the_wait(tmp_path, monkeypatch, wait):
    def act(c, k):
        if k == 25:
            lose(c, 1.5)
            threading.Timer(0.4, lambda: c.hands.keys.inject("f8")).start()
    g = play(tmp_path, monkeypatch, act, wait=wait)
    assert g.h.status == "stopped by F8" and g.beeps == [] and g.hands.owner == "pc1"


def test_the_wait_is_fifteen_seconds_and_in_the_config():
    from neuro.config import Config
    assert Config().utility.window_wait_s == 15.0


def test_moved_to_the_other_column_parity_the_hunt_ends_as_it_did(tmp_path, monkeypatch, short):  # noqa: F811
    """What the perceiver knows of a map is made for one parity (live.Maps.perceiver: seconds of work, a new tracker and new facts under the brain)."""
    def act(c, k):
        if k == 25:
            c.hunts[-1].finder.where = (AT[0] + 1, AT[1])
            threading.Timer(1.0, lambda: setattr(c.hunts[-1].finder, "where", AT)).start()
    g = play(tmp_path, monkeypatch, act)
    assert "another column parity" in g.h.status and g.beeps == [1] and g.m.names == [] and len(g.looks) <= 27


# ---- Control ---------------------------------------------------------------------------------------------------------------------------------------
def control(c):
    c.hands.keys.inject("printscreen")


def typed(c, down):
    from neuro.forward import LLKHF_UP
    from neuro.keyboard import SCAN
    return c.hands.hook.handle(0, SCAN["q"], 0 if down else LLKHF_UP)


@pytest.mark.parametrize("move", [(0, 0), (140, 33)])
def test_under_control_it_ends_nothing_and_the_users_keyboard_goes_on_typing(tmp_path, monkeypatch, move):
    """14 s of it were seen: the Esc menu, a channel change, a portal."""
    new, seen = (AT[0] + move[0], AT[1] + move[1]), []

    def act(c, k):
        if k == 5:
            walks(c)
        if k == 20:
            control(c)
        if k == 25:
            lose(c, 1.6, new)
            for s, down in ((0.6, True), (0.8, False)):
                threading.Timer(s, lambda down=down: seen.append((typed(c, down), c.hands.owner))).start()
        if k == 40:
            control(c)
        if k == 60:
            c.end = sorted(c.hunts[-1].motor.held())
            c.hands.keys.inject("f8")
    g = play(tmp_path, monkeypatch, act, wait=0.4)
    assert g.h.status == "stopped by F8" and g.beeps == [] and seen == [(True, "user"), (True, "user")]
    mine = [r for r in g.board if r.get("by") == "user" and r.get("op") in ("D", "U")]
    assert [r["op"] for r in mine] == ["D", "U"] and g.c.lost_t < mine[0]["t"] < g.c.back_t
    on, off = switch_t(g.board, "control")
    assert off > g.c.back_t and not [r for r in g.downs if on < r["t"] < off] and g.c.end == ["right"] and g.cuts[-1] == new
    assert [t["mode"] for t in g.looks if clock(g, t) > g.c.back_t][0] == "CONTROL"
    got = [k for t, keys in g.h.per.got for k in keys if k["key"] == "q"]
    assert [k["down"] for k in got] == [True, False]                                       # (the tracker is told them at the first look after it)


@pytest.mark.parametrize("back", [True, False])
def test_control_given_back_while_it_is_not_seen_is_the_bots_own_case(tmp_path, monkeypatch, short, back):  # noqa: F811
    def act(c, k):
        if k == 5:
            walks(c)
        if k == 20:
            control(c)
        if k == 25:
            lose(c, 1.4 if back else 3.5)
            threading.Timer(1.0, lambda: (setattr(c, "given_t", time.perf_counter()), control(c))).start()
        if k == 60:
            c.hands.keys.inject("f8")
    g = play(tmp_path, monkeypatch, act, wait=0.8)
    assert not [r for r in g.downs if g.c.lost_t < r["t"] < getattr(g.c, "back_t", 1e12)]
    if back:
        assert g.h.status == "stopped by F8" and g.beeps == [] and g.downs[-1]["t"] > g.c.back_t
    else:
        end = switch_t(g.board, "the hunt ended")[0]
        assert "the game window is not seen" in g.h.status and g.beeps == [1] and 0.75 < end - g.c.given_t < 1.2 and g.hands.owner == "pc1"


def test_control_taken_in_the_wait_stops_its_clock(tmp_path, monkeypatch):
    def act(c, k):
        if k == 20:
            lose(c, 1.6)
            threading.Timer(0.3, lambda: control(c)).start()
        if k == 40:
            c.hands.keys.inject("f8")
    g = play(tmp_path, monkeypatch, act, wait=0.7)
    assert g.h.status == "stopped by F8" and g.beeps == [] and "CONTROL" in [t["mode"] for t in g.looks]


def test_under_control_the_other_parity_ends_nothing_until_control_is_given_back(tmp_path, monkeypatch, short):  # noqa: F811
    def act(c, k):
        if k == 20:
            control(c)
        if k == 25:
            f = c.hunts[-1].finder
            f.where = (AT[0] + 1, AT[1])
            threading.Timer(1.0, lambda: (setattr(c, "still_on", c.hunts[-1].status is None), control(c))).start()
            threading.Timer(1.6, lambda: setattr(f, "where", AT)).start()
    g = play(tmp_path, monkeypatch, act)
    assert g.c.still_on and "another column parity" in g.h.status and g.beeps == [1] and len(g.looks) <= 27


# ---- a safe end, the Lie Detector ------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("when", ["on the way", "in the wait"])
@pytest.mark.parametrize("back", [True, False])
def test_in_a_safe_end_it_waits_the_same_with_the_siren_on(tmp_path, monkeypatch, short, when, back):  # noqa: F811
    end = End(monkeypatch)

    def act(c, k):
        end.look(c, k)
        if k == {"on the way": 25, "in the wait": 40}[when]:
            lose(c, 0.6 if back else 2.5)
            c.horn_on = c.hunts[-1].siren.on
    g = play(tmp_path, monkeypatch, act, wait=1.2, exit_game=True)
    assert g.c.horn_on and g.horn == [True, False]
    if back:
        assert g.h.status == f"STOPPED: {WHY}: over -> the game is exited" and g.m.names == ["esc", "up", "enter", "enter"] and g.beeps == []
        assert g.m.keys[0][0] > g.c.back_t
    else:
        assert "the game window is not seen" in g.h.status and g.m.names == [] and g.beeps == [1]


def test_a_lie_detector_that_comes_in_the_wait_is_the_users(tmp_path, monkeypatch, short):  # noqa: F811
    def act(c, k):
        if k == 1:
            c.hunts[-1].per.lie_detector = SimpleNamespace(check=lambda frame, t, gray=None: (time.perf_counter() > getattr(c, "lost_t", 1e12) + 0.4 and gray.shape == (768, 1368), 0.9, None))
        if k == 25:
            lose(c, 2.0)
    g = play(tmp_path, monkeypatch, act)
    assert g.h.status == "STOPPED: lie detector" and g.hands.owner == "user" and g.h.siren.on and g.beeps == [] and g.m.names == []
    assert switch_t(g.board, "lie detector")[0] - g.c.lost_t < 0.8
