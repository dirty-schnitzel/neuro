"""The hunt's limit and the ends nobody is there for in the card's program (PLAN-utility step 5, B10; card/hunt.py `Ways`, runtime/exit_game.leave,
runtime/hunt_utility.py `HuntBody.limit`): tests/test_card_hunt.py's stand-ins, with a game that answers Esc, Up, Enter, Enter as the user's recordings did. The exit's own rules:
tests/test_game_exit.py; the last rest before it: tests/test_utility_rest.py."""
import threading
import time
from pathlib import Path

import pytest

from neuro.brain.utility import Utility
from neuro.runtime import exit_game
from test_card_hunt import NAME, Finder, check_board, hunt_ticks, in_hunt, quiet_after_the_hunt, serve

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def short(monkeypatch):
    monkeypatch.setattr(exit_game, "GONE_S", 0.6)
    monkeypatch.setattr(exit_game, "AGAIN_S", 0.8)
    monkeypatch.setattr(exit_game, "SIREN_S", 0.8)


class Menu:
    """The game's menu and box, driven by the keys the board really wrote; `closes` s after the last Enter the window is gone."""

    def __init__(self, monkeypatch, closes=0.3, deaf=False):
        self.at, self.keys, self.closes, self.deaf = "", [], closes, deaf
        monkeypatch.setattr(exit_game, "read", lambda p: self.at)

    def watch(self, c):
        """Hooked onto the board at the hunt's first look."""
        wrote = c.leo.on_write

        def on_write(op, a, by):
            wrote(op, a, by)
            if op == "D" and by == "bot":
                self.press(c, NAME.get(a))
        c.leo.on_write = on_write

    def press(self, c, key):
        if key not in ("esc", "up", "enter"):
            return
        self.keys.append((time.perf_counter(), key))
        if self.deaf:
            return
        if self.at == "box" and key == "enter":         # ... and a new game's window comes a while later (the program waits for one)
            f = c.hunts[-1].finder
            threading.Timer(self.closes, lambda: setattr(f, "where", None)).start()
            threading.Timer(self.closes + 5.0, lambda: setattr(f, "where", Finder.where)).start()
        self.at = {("", "esc"): "menu", ("menu", "up"): "exit", ("exit", "enter"): "box"}.get((self.at, key), self.at)

    @property
    def names(self):
        return [k for _, k in self.keys]


def sirens(c, box):
    """The Lie Detector's siren of the hunt, its calls noted."""
    s = c.hunts[-1].siren
    see = s.see
    s.see = lambda on: box.append((time.perf_counter(), on)) or see(on)


def planned(monkeypatch, at=20, why="the hunt's limit: a test"):
    """The brain's last rest is over from the hunt's `at`th look on."""
    now = {"on": False}
    monkeypatch.setattr(Utility, "planned", property(lambda self: why if now["on"] else None))
    return now


def test_at_the_limit_the_game_is_exited_by_the_keys_with_no_alarm(tmp_path, monkeypatch, short):
    m, on, beeps, horn = Menu(monkeypatch), planned(monkeypatch), [], []

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        on["on"] = k >= 20
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), owner="pc1", beeps=lambda: beeps.append(1))     # (with no flag)
    h = ctx.hunts[0]
    assert h.status == "ended: the hunt's limit: a test -> the game is exited" and m.names == ["esc", "up", "enter", "enter"]
    assert beeps == [] and horn == [] and hands.owner == "pc1" and check_board(board)["ok"]
    quiet_after_the_hunt(board)
    _, ticks = hunt_ticks(tmp_path)
    assert ticks[-1]["mode"] == "AFTER" or ticks


def test_the_window_lost_for_a_moment_while_the_menu_comes_up_does_not_end_the_exit(tmp_path, monkeypatch, short):
    m, on = Menu(monkeypatch), planned(monkeypatch)
    monkeypatch.setattr(exit_game, "GONE_S", 1.6)

    def act(c, k):
        if k == 1:
            m.watch(c)
            press = m.press

            def blink(c2, key):
                if key == "esc":
                    f = c.hunts[-1].finder
                    f.held, f.where = Finder.where, None
                    threading.Timer(0.8, lambda: setattr(f, "where", Finder.where)).start()     # (0.27 s, and the finder's own looks)
                press(c2, key)
            m.press = blink
        on["on"] = k >= 20
    _, ctx, *_ = serve(tmp_path, monkeypatch, in_hunt(act), tweak=lambda cfg: setattr(cfg.utility, "exit_game", True))
    assert ctx.hunts[0].status.endswith("-> the game is exited") and m.names == ["esc", "up", "enter", "enter"]
    assert m.keys[-1][0] - m.keys[0][0] < 2.6                           # (in one try: a key held back is made up by the second, seconds later)


def test_with_the_exit_off_the_limit_ends_in_the_siren_and_no_key(tmp_path, monkeypatch, short):
    m, on, horn = Menu(monkeypatch), planned(monkeypatch), []

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        on["on"] = k >= 20
    _, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), tweak=lambda cfg: setattr(cfg.utility, "exit_game", False))
    assert ctx.hunts[0].status == "ended: the hunt's limit: a test" and m.names == [] and [x for _, x in horn] == [True, False]


def test_a_game_that_does_not_go_ends_in_the_siren(tmp_path, monkeypatch, short):
    m, on, horn = Menu(monkeypatch, deaf=True), planned(monkeypatch), []
    monkeypatch.setattr(exit_game, "WAIT_S", 0.4)

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        on["on"] = k >= 20
    _, ctx, *_ = serve(tmp_path, monkeypatch, in_hunt(act), tweak=lambda cfg: setattr(cfg.utility, "exit_game", True))
    assert m.names == ["esc", "esc"] and m.keys[1][0] - m.keys[0][0] >= 0.8 and [x for _, x in horn] == [True, False]
    assert ctx.hunts[0].status == "ended: the hunt's limit: a test"


def own_stop(tmp_path, monkeypatch, then=None, exits=True, lie=False, owner="user"):
    """The brain's own stop (its potions gone) with the siren of 1.0 s -> (the menu, the siren's calls, the hunt)."""
    m, horn = Menu(monkeypatch), []

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        if k == 20 and lie:
            c.lie = True
        elif k == 20:
            c.hunts[-1].body.brain.step = lambda *a, **kw: ([], "a test: the potions are gone")
            if then is not None:
                threading.Timer(0.4, lambda: then(c)).start()

    def tweak(cfg):
        cfg.utility.exit_game, cfg.utility.exit_siren_s = exits, (1.0, 1.0)
    _, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), tweak=tweak, owner=owner)
    return m, horn, ctx.hunts[0], hands, board


def test_an_end_that_is_not_the_users_sounds_the_siren_and_then_exits(tmp_path, monkeypatch, short):
    m, horn, h, hands, board = own_stop(tmp_path, monkeypatch)
    assert m.names == ["esc", "up", "enter", "enter"] and h.status.endswith("-> the game is exited")
    assert [x for _, x in horn] == [True, False] and m.keys[0][0] - horn[0][0] >= 0.95 and hands.owner == "user"


@pytest.mark.parametrize("key", ["f8", "printscreen"])
def test_a_key_of_the_users_in_the_siren_and_nothing_is_pressed(tmp_path, monkeypatch, short, key):
    m, horn, h, *_ = own_stop(tmp_path, monkeypatch, then=lambda c: c.hands.keys.inject(key))
    assert m.names == [] and [x for _, x in horn] == [True, False] and h.status == "STOPPED: a test: the potions are gone"


def test_a_key_typed_into_the_game_in_the_siren_counts_as_the_users(tmp_path, monkeypatch, short):
    from neuro.leonardo import CODES                                    # (only the notes' own key names matter: hands.Notes)
    def typed(c):
        u = c.hunts[-1].user
        read = u.read
        u.read = lambda: read() + [{"t": 0.0, "key": "a", "down": True}]
    assert CODES
    m, *_ = own_stop(tmp_path, monkeypatch, then=typed)
    run, _ = hunt_ticks(tmp_path)
    assert m.names == [] and "the siren is over: a key of yours" in (run / "log.txt").read_text(encoding="utf-8")


def test_never_after_a_lie_detector_nor_with_the_exit_off(tmp_path, monkeypatch, short):
    m, horn, h, *_ = own_stop(tmp_path / "a", monkeypatch, lie=True)
    assert m.names == [] and h.status == "STOPPED: lie detector"


def test_with_the_exit_off_the_brains_own_stop_is_as_it_was(tmp_path, monkeypatch, short):
    m, horn, h, *_ = own_stop(tmp_path, monkeypatch, exits=False)
    assert m.names == [] and horn == [] and h.status == "STOPPED: a test: the potions are gone"


@pytest.mark.parametrize("what, status", [("a death", "STOPPED: we died"), ("the guard", "stopped by the guard: the game window is not seen")])
def test_after_a_death_or_the_guards_stop_the_alarm_alone_and_the_game_stays_open(tmp_path, monkeypatch, short, what, status):
    m, horn, beeps = Menu(monkeypatch), [], []

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        if k == 20 and what == "a death":
            c.hp = lambda t: 0
        elif k == 20:
            f = c.hunts[-1].finder
            f.where = None
            threading.Timer(0.5, lambda: setattr(f, "where", Finder.where)).start()
    _, ctx, *_ = serve(tmp_path, monkeypatch, in_hunt(act), beeps=lambda: beeps.append(1), seconds=1.0,
                       tweak=lambda cfg: (setattr(cfg.utility, "exit_siren_s", (0.3, 0.3)), setattr(cfg.utility, "window_wait_s", 0.2)))
    assert ctx.hunts[0].status.startswith(status) and beeps == [1] and horn == [] and m.names == []


@pytest.mark.parametrize("end, user, sounds", [("the limit", False, 1), ("the limit", True, 0), ("own", False, 1)])
def test_an_error_on_the_way_out_of_the_game_ends_in_the_siren(tmp_path, monkeypatch, short, end, user, sounds):
    """The game is still open: the siren (the limit's for `SIREN_S`), unless a key of the user's came. The brain's own stop has sounded its alarm too. Until a key: test_end_on_the_spot.py."""
    on, beeps, horn = planned(monkeypatch), [], []

    def leave(was_planned, cfg, hz, ways, say):
        ways.stopped = user
        raise RuntimeError("a test")
    monkeypatch.setattr(exit_game, "leave", leave)

    def act(c, k):
        if k == 1:
            sirens(c, horn)
        if end == "own" and k == 20:
            c.hunts[-1].body.brain.step = lambda *a, **kw: ([], "a test: the potions are gone")
            threading.Timer(1.5, lambda: c.hands.keys.inject("f8")).start()
        on["on"] = end != "own" and k >= 20
    _, ctx, *_ = serve(tmp_path, monkeypatch, in_hunt(act), beeps=lambda: beeps.append(1), seconds=0.5,
                       tweak=lambda cfg: setattr(cfg.utility, "exit_game", True))
    assert ctx.hunts[0].status == "aborted: RuntimeError: a test" and len(beeps) == (end == "own")
    assert [t for t in horn if t[1]] == horn[:sounds] and not horn[-1][1] and not ctx.hunts[0].siren.on
    assert not sounds or horn[-1][0] - horn[0][0] > (1.0 if end == "own" else 0.7)


# ---- one hunt's limit ------------------------------------------------------------------------------------------------------------------------
class Goal:
    """The Rest goal's stand-in: it is told the limit, and at it the hunt is over (the goal's own way there: tests/test_utility_rest.py)."""
    name, bank = "rest", type("B", (), {"L": 1.0})()
    places, state, hide, wants_icon, icon, at, last, limit_t = [], "idle", None, False, None, None, False, None

    def limit_at(self, t):
        self.at = t

    def reset(self):
        pass


def test_two_hunts_in_one_program_each_reach_their_own_limit_and_nothing_is_kept_on_disk(tmp_path, monkeypatch, short):
    """The second F7 comes after a hunt that reached its limit: not refused, and its limit is counted from its own start."""
    init, again = Utility.__init__, []

    def with_goal(self, *a, **kw):
        init(self, *a, **kw)
        self.rest = Goal()

    def over(self):
        s, at = self.situation, self.rest.at
        return "the hunt's limit: a test" if s is not None and at is not None and s.now >= at else None
    monkeypatch.setattr(Utility, "__init__", with_goal)
    monkeypatch.setattr(Utility, "planned", property(over))

    def watch(c, n):
        if len(c.hunts) == 1 and c.hunts[0].status and not again:
            again.append(n)
            c.hands.keys.inject("f7")
    _, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(lambda c, k: None), watch=watch, seconds=2.8,
                                       tweak=lambda cfg: setattr(cfg.utility, "limit_min", (0.01, 0.02)))
    assert [h.status for h in ctx.hunts] == ["ended: the hunt's limit: a test"] * 2
    for h in ctx.hunts:
        assert 0.6 <= h.body.limit_t <= 1.2 + 0.5                       # (+ what the hunt's start took)
    assert not (ROOT / "runs" / "limit").exists()
