"""THE SAFE END in the card's program (PLAN-utility step 5b; card/hunt.py `_call_off`, `Ways`; runtime/hunt_utility.py `HuntBody.sound`): the siren from its first look until the game is gone,
the exit after the wait, and what calls it off. tests/test_card_hunt.py's stand-ins; the brain's side (the reasons, the place, the wait): tests/test_safe_end.py."""
import threading
import time
from types import SimpleNamespace

import pytest

from neuro.brain.utility import Utility
from neuro.card.live import Siren
from neuro.runtime import exit_game
from test_card_hunt import check_board, hunt_ticks, in_hunt, quiet_after_the_hunt, serve
from test_card_limit import Menu, short, sirens  # noqa: F401 (a fixture)

WHY = "a test: the stars are out"


class End:
    """The brain's safe end, told by the test: begun at look 20, still from look `still` on, its wait over (or no place reached: `spot`) at look `over`."""

    def __init__(self, monkeypatch, still=30, over=45, spot=False):
        self.k, self.still, self.over, self.is_spot, self.at = 0, still, over, spot, None
        monkeypatch.setattr(Utility, "planned", property(lambda b: f"{WHY}: over" if self.k >= self.over else None))
        monkeypatch.setattr(Utility, "spot", property(lambda b: self.is_spot))
        monkeypatch.setattr(Utility, "hanging", property(lambda b: 9.0 if self.still <= self.k else None))

    def look(self, c, k):
        self.k = k
        if k == 20:
            c.hunts[-1].body.brain.ending = WHY


def play(tmp_path, monkeypatch, end, then=None, exits=True, owner="pc1", deaf=False, seconds=2.8, **cfg):
    """A hunt with that end -> what there is to look at; `then(ctx, k, menu)` at each look."""
    m, horn, beeps = Menu(monkeypatch, deaf=deaf), [], []

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        end.look(c, k)
        if then is not None:
            then(c, k, m)

    def tweak(c):
        c.utility.exit_game, c.utility.exit_siren_s = exits, (0.5, 0.5)
        for a, v in cfg.items():
            setattr(c.utility, a, v)
    _, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), beeps=lambda: beeps.append(1), owner=owner, tweak=tweak, seconds=seconds)
    assert check_board(board)["ok"]
    run, ticks = hunt_ticks(tmp_path)
    return SimpleNamespace(h=ctx.hunts[0], m=m, horn=[x for _, x in horn], horn_t=[t for t, _ in horn], beeps=beeps, hands=hands, board=board, ticks=ticks,
                           log=(run / "log.txt").read_text(encoding="utf-8"))


def test_the_siren_sounds_from_its_first_look_until_the_game_is_gone(tmp_path, monkeypatch, short):  # noqa: F811
    endless = []
    g = play(tmp_path, monkeypatch, End(monkeypatch), lambda c, k, m: endless.append(c.hunts[-1].siren.endless) if k == 40 else None)
    assert endless == [True]
    assert g.h.status == f"STOPPED: {WHY}: over -> the game is exited" and g.m.names == ["esc", "up", "enter", "enter"]
    assert g.horn == [True, False] and g.beeps == [] and not g.h.siren.on and g.hands.owner == "pc1"
    assert g.horn_t[0] < g.m.keys[0][0] - 0.7 and g.horn_t[1] > g.m.keys[-1][0] + 0.3
    assert "THE SAFE END: " + WHY in g.log and len([t for t in g.ticks if t["mode"] != "AFTER"]) >= 45
    quiet_after_the_hunt(g.board)


def test_no_place_reached_ten_to_thirty_seconds_where_we_stand_and_then_the_exit(tmp_path, monkeypatch, short):  # noqa: F811
    g = play(tmp_path, monkeypatch, End(monkeypatch, still=999, over=25, spot=True))
    assert g.h.status.endswith("-> the game is exited") and g.horn == [True, False] and g.beeps == []
    assert g.m.keys[0][0] - g.horn_t[0] >= 0.5 + 0.1


@pytest.mark.parametrize("key, owner", [("f8", "pc1"), ("printscreen", "user"), ("f7", "pc1")])
@pytest.mark.parametrize("when", ["on the way", "in the wait", "in the exit"])
def test_a_program_key_calls_it_off_and_the_game_stays_open(tmp_path, monkeypatch, short, key, owner, when):  # noqa: F811
    def then(c, k, m):
        if k == {"on the way": 25, "in the wait": 40}.get(when):
            c.hands.keys.inject(key)
        if when == "in the exit" and k == 1:
            press = m.press
            m.press = lambda c2, name: (press(c2, name), c.hands.keys.inject(key) if name == "up" else None)
    g = play(tmp_path, monkeypatch, End(monkeypatch), then)
    assert g.m.names == (["esc", "up"] if when == "in the exit" else []) and g.horn == [True, False] and g.hands.owner == owner and g.beeps == []
    if when != "in the exit":
        assert g.h.status == f"stopped by {key.upper()}: the exit is called off, the game stays open"
    assert "exited" not in g.h.status and len(g.h.panel.link.name) and not g.h.siren.on
    quiet_after_the_hunt(g.board)


@pytest.mark.parametrize("when, off", [(25, False), (40, True)])
def test_a_key_typed_on_this_pc_counts_in_the_wait_alone(tmp_path, monkeypatch, short, when, off):  # noqa: F811
    """On the way it may be the user's work on this PC: the bot would stop among the mobs with its potions out."""
    def then(c, k, m):
        if k == when:
            assert c.hands._program_key(0x41, False) is None and c.hands._program_key(0x41, True) is None
    g = play(tmp_path, monkeypatch, End(monkeypatch), then)
    assert (g.h.status == "stopped by a key of yours: the exit is called off, the game stays open") == off and (g.m.names == []) == off
    assert g.horn == [True, False]


def test_the_lie_detector_in_the_exit_stops_it_and_the_user_answers(tmp_path, monkeypatch, short):  # noqa: F811
    seen = []

    def then(c, k, m):
        if k == 1:
            c.hunts[-1].per.lie_detector = SimpleNamespace(check=lambda frame, t, gray=None: (bool(m.names) and gray.shape[0] == 768 and str(gray.dtype) == "uint8" and not seen.append(t), 0.9, None))
    g = play(tmp_path, monkeypatch, End(monkeypatch), then)
    assert g.h.status == "STOPPED: lie detector" and g.m.names == ["esc"] and g.hands.owner == "user" and seen
    assert g.horn == [True, False, True] and g.h.siren.on and not g.h.siren.endless
    quiet_after_the_hunt(g.board)


def test_with_no_exit_it_sounds_until_a_key_of_the_users(tmp_path, monkeypatch, short):  # noqa: F811
    def then(c, k, m):
        if k == 44:
            threading.Timer(1.5, lambda: c.hands.keys.inject("f8")).start()         # (the limit's own siren would be over: SIREN_S 0.8)
    g = play(tmp_path, monkeypatch, End(monkeypatch), then, exits=False)
    assert g.m.names == [] and g.horn == [True, False] and g.horn_t[1] - g.horn_t[0] > 1.5 and "exited" not in g.h.status


def test_an_exit_that_fails_goes_on_sounding_until_a_key_of_the_users(tmp_path, monkeypatch, short):  # noqa: F811
    monkeypatch.setattr(exit_game, "WAIT_S", 0.3)

    def then(c, k, m):
        if k == 44:
            threading.Timer(4.0, lambda: c.hands.keys.inject("f8")).start()
    g = play(tmp_path, monkeypatch, End(monkeypatch), then, deaf=True)
    assert g.m.names == ["esc", "esc"] and g.horn == [True, False] and "FAILED" in g.log and "a key of yours" in g.log
    assert g.horn_t[1] - g.m.keys[1][0] > 1.3


@pytest.mark.parametrize("what", ["the guard", "a death"])              # (an error, the tracker, the rate: test_end_on_the_spot.py)
def test_what_breaks_it_stops_the_siren_and_sounds_the_alarm_once(tmp_path, monkeypatch, short, what):  # noqa: F811
    def then(c, k, m):
        h = c.hunts[-1]
        if k != 40:
            return
        if what == "a death":
            h.body.brain.reason = WHY
            c.hp = lambda t: 0
        else:
            f, at = h.finder, h.finder.where
            f.where = None
            threading.Timer(0.5, lambda: setattr(f, "where", at)).start()
    g = play(tmp_path, monkeypatch, End(monkeypatch), then, seconds=1.0, window_wait_s=0.2)
    assert g.h.status.startswith({"the guard": "stopped by the guard", "a death": "STOPPED: we died"}[what])
    assert g.horn == [True, False] and g.beeps == [1] and g.m.names == []


@pytest.mark.parametrize("endless", [False, True])
def test_the_siren_goes_on_past_its_two_minutes_only_when_it_is_endless(endless):
    n = []
    s = Siren(lambda still: n.append(still()))                          # (one call: runner.lie_alarm's 120 s)
    s.endless = endless
    s.see(True)
    end = time.perf_counter() + 2.0
    while len(n) < 4 and time.perf_counter() < end and (endless or s.thread.is_alive()):
        time.sleep(0.01)
    s.see(False)
    s.thread.join(1)
    assert not s.thread.is_alive() and (len(n) >= 4 if endless else len(n) == 1)


# ---- the Lie Detector: to a safe place while it is only announced --------------------------------------------------------------------------------------------------
class Lie:
    """A Lie Detector at look 20: the announcement, its mini-game from look `game` on; the brain knows a way to a safe place and hangs there from look `still` on."""

    def __init__(self, monkeypatch, game=999, still=999, place=True):
        self.k, self.game, self.at_still, self.fled = 0, game, still, []
        monkeypatch.setattr(Utility, "flee", lambda b, secs: place and not self.fled.append(secs) or place)
        monkeypatch.setattr(Utility, "still", property(lambda b: self.k >= self.at_still))

    def look(self, c, k):
        self.k = k
        if k == 1:
            c.hunts[-1].per.lie_detector = SimpleNamespace(is_game=lambda: self.k >= self.game, check=lambda *a, **kw: (c.lie, 0.9, (1101, 489)))
        c.lie = k >= 20


def when(g):
    """The look the hunt's last tick was, after the one the Lie Detector came at."""
    return len([t for t in g.ticks if t["mode"] != "AFTER"]) - 20


@pytest.mark.parametrize("what, why", [("the game", "the mini-game is open"), ("still", "it hangs still"), ("f8", "a key of yours"), ("printscreen", "a key of yours"), ("typed", "a key of yours"),
                                       ("the mouse", "your hand: the mouse"), ("gone", "the announcement is gone"), ("the camera", "the scene camera is lost"),
                                       ("the guard", "the game window is not seen")])
def test_announced_the_bot_goes_on_to_a_safe_place_until_it_must_stop(tmp_path, monkeypatch, short, what, why):  # noqa: F811
    end = Lie(monkeypatch, game=35 if what == "the game" else 999, still=35 if what == "still" else 999)

    def then(c, k, m):
        h = c.hunts[-1]
        if k == 1:
            h.hand_finder = SimpleNamespace(look=lambda plane: ("0_0", 500 + 10 * (what == "the mouse" and end.k >= 35), 300))
            import numpy as np
            h.per.K = np.zeros((768, 1366, 3), np.uint8)
        if k == 22:
            h.motor.hold({"left"})                      # (its way)
        if k == 35:
            c.held = sorted(h.motor.held())
            if what in ("f8", "printscreen"):
                c.hands.keys.inject(what)
            elif what == "typed":
                c.hands._program_key(0x41, False)
            elif what == "gone":
                c.lie = False
            elif what == "the guard":
                f, at = h.finder, h.finder.where
                f.where = None
                threading.Timer(0.5, lambda: setattr(f, "where", at)).start()
            elif what == "the camera":
                real = h.per.observe
                h.per.observe = lambda *a, **kw: (lambda o: (setattr(o, "scene_cam", None), o)[1])(real(*a, **kw))
        if k > 35 and what == "gone":
            c.lie = False
    g = play(tmp_path, monkeypatch, end, then)
    assert g.h.status == "STOPPED: lie detector" and g.hands.owner == "user" and g.beeps == [] and g.m.names == []
    assert f"the bot has stopped: {why}" in g.log and 13 <= when(g) <= 18 and 5.0 <= end.fled[0] <= 8.0
    assert g.horn[0] is True and False not in g.horn and g.h.siren.on and not g.h.siren.endless
    downs = [r for r in g.board if r.get("by") == "bot" and r.get("op") == "D"]
    assert len(downs) == 1 and g.h.body.lie["t"] < g.h.body.lie["until"]
    quiet_after_the_hunt(g.board)


@pytest.mark.parametrize("missed", [1, 2])
def test_one_answer_of_the_detector_that_misses_the_announcement_stops_nothing(tmp_path, monkeypatch, short, missed):  # noqa: F811
    """It answers every 0.3 s (here every 8th look) and the looks between show its last answer again. Recorded: one answer at 0.71 under the bar 0.75, those around it 0.85."""
    end = Lie(monkeypatch, still=64)

    def then(c, k, m):
        c.hunts[-1].per.lie_detector.answers = k // 8
        if 32 <= k < 32 + 8 * missed:
            c.lie = False
    g = play(tmp_path, monkeypatch, end, then, lie_go_s=(8.0, 8.0))
    assert g.h.status == "STOPPED: lie detector" and ("it hangs still" if missed == 1 else "the announcement is gone") in g.log
    assert when(g) in ((43, 44) if missed == 1 else (19, 20))


def test_the_detector_counts_its_answers():
    import numpy as np
    from neuro.perception.liedetector import LieDetector
    d = LieDetector([np.random.default_rng(1).integers(0, 255, (8, 20), np.uint8)], every_s=0.3, background=False)
    f, n = np.zeros((60, 80), np.uint8), []
    for k in range(20):
        d.check(f, 0.1 * k)
        n.append(d.answers)
    assert n[0] == 1 and n[-1] in (6, 7) and all(b - a in (0, 1) for a, b in zip(n, n[1:]))


def test_its_seconds_over_it_stops_where_it_is(tmp_path, monkeypatch, short):  # noqa: F811
    g = play(tmp_path, monkeypatch, Lie(monkeypatch), lie_go_s=(0.8, 0.8))
    assert "its seconds are over" in g.log and 22 <= when(g) <= 27 and g.h.status == "STOPPED: lie detector"


@pytest.mark.parametrize("what", ["the game", "no place"])
def test_with_the_game_open_or_no_place_it_stops_at_once(tmp_path, monkeypatch, short, what):  # noqa: F811
    end = Lie(monkeypatch, game=0 if what == "the game" else 999, place=what == "the game")
    g = play(tmp_path, monkeypatch, end)
    assert g.h.status == "STOPPED: lie detector" and when(g) <= 0 and not end.fled and g.hands.owner == "user"


@pytest.mark.parametrize("where", ["the way", "the wait"])
def test_in_a_safe_end_it_wins_and_nothing_exits(tmp_path, monkeypatch, short, where):  # noqa: F811
    safe, lie = End(monkeypatch, still=999 if where == "the way" else 15, over=40), Lie(monkeypatch, still=15 if where == "the wait" else 30)
    safe.look = lambda c, k: (setattr(safe, "k", k), setattr(c.hunts[-1].body.brain, "ending", WHY if k >= 10 else None), lie.look(c, k))
    g = play(tmp_path, monkeypatch, safe)
    assert g.h.status == "STOPPED: lie detector" and g.m.names == [] and g.hands.owner == "user" and False not in g.horn and not g.h.siren.endless
    assert when(g) <= (0 if where == "the wait" else 13)
    quiet_after_the_hunt(g.board)


def test_abort_on_the_way_at_a_lie_detector_is_an_abort(tmp_path, monkeypatch, short):  # noqa: F811
    def then(c, k, m):
        if k == 25:
            link = c.hunts[-1].link
            take = link.take
            link.take = lambda kind: kind == "abort" or take(kind)
        if k > 25:
            c.hunts[-1].link.__dict__.pop("take", None)
    g = play(tmp_path, monkeypatch, Lie(monkeypatch), then)
    assert g.h.status.startswith("aborted by the dashboard") and g.hands.owner == "pc1" and g.m.names == []


def test_the_second_pcs_mouse_is_read_off_the_looks_own_picture(tmp_path, monkeypatch, short):  # noqa: F811
    """The finder itself, made at the hunt's start: a recorded hand on the card picture K, resting, then moved."""
    import numpy as np
    import test_card_hunt
    from test_hand import FIX, finder, placed
    torch, k = finder().torch, list(FIX["name"]).index("0_0")
    pictures = [torch.from_numpy(np.repeat(placed(FIX["cut"][k], 300 + d, 200)[..., None], 3, 2)).cuda() for d in (0, 9)]
    lie = Lie(monkeypatch)
    monkeypatch.setattr(test_card_hunt.Sight, "dev", finder().dev, raising=False)
    monkeypatch.setattr(test_card_hunt.Sight, "K", property(lambda s: pictures[lie.k >= 35]), raising=False)
    g = play(tmp_path, monkeypatch, lie)
    assert "the bot has stopped: your hand: the mouse" in g.log and 13 <= when(g) <= 16 and g.h.hand_finder is not None
    assert [t for t in g.ticks if "hand" in (t["timings"].get("parts") or {})]
