"""THE SAFE END in the card's program (PLAN-utility step 5b; card/hunt.py `_call_off`, `Ways`; runtime/hunt_utility.py `HuntBody.sound`): the siren from its first look until the game is gone,
the exit after the wait, and what calls it off. tests/test_card_hunt.py's stand-ins; the brain's side (the reasons, the place, the wait): tests/test_safe_end.py."""
import threading
import time
from types import SimpleNamespace

import pytest

from neuro.brain.utility import Utility
from neuro.card.live import Siren
from neuro.runtime import exit_game
from test_card_hunt import _breaks, check_board, hunt_ticks, in_hunt, quiet_after_the_hunt, serve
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
    g = play(tmp_path, monkeypatch, End(monkeypatch))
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


@pytest.mark.parametrize("what", ["an error", "the guard", "a death"])
def test_what_breaks_it_stops_the_siren_and_sounds_the_alarm_once(tmp_path, monkeypatch, short, what):  # noqa: F811
    def then(c, k, m):
        h = c.hunts[-1]
        if k != 40:
            return
        if what == "an error":
            h.body.brain.step = _breaks
        elif what == "a death":
            h.body.brain.reason = WHY
            c.hp = lambda t: 0
        else:
            f, at = h.finder, h.finder.where
            f.where = None
            threading.Timer(0.5, lambda: setattr(f, "where", at)).start()
    g = play(tmp_path, monkeypatch, End(monkeypatch), then, seconds=1.0)
    assert g.h.status.startswith({"an error": "aborted: ", "the guard": "stopped by the guard", "a death": "STOPPED: we died"}[what])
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
