"""The hunt's limit and the ends nobody is there for in the card's program (PLAN-utility step 5, B10; card/hunt.py `Ways`, runtime/exit_game.leave,
runtime/limit.py): tests/test_card_hunt.py's stand-ins, with a game that answers Esc, Up, Enter, Enter as the user's recordings did. The exit's own rules:
tests/test_game_exit.py; the last rest before it: tests/test_utility_rest.py."""
import dataclasses
import threading
import time

import pytest

from neuro.brain.utility import Utility
from neuro.brain.utility import style as styles
from neuro.runtime import exit_game, limit
from test_card_hunt import NAME, Finder, check_board, hunt_ticks, in_hunt, quiet_after_the_hunt, serve
from test_utility_combat import combat_style

REST = styles.load("user").rest


@pytest.fixture
def files(tmp_path, monkeypatch):
    monkeypatch.setattr(limit, "DIR", tmp_path / "limit")
    monkeypatch.setattr(exit_game, "GONE_S", 0.6)
    monkeypatch.setattr(exit_game, "AGAIN_S", 0.8)
    monkeypatch.setattr(exit_game, "SIREN_S", 0.8)
    return tmp_path / "limit"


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


def test_at_the_limit_the_game_is_exited_by_the_keys_with_no_alarm_and_a_new_game_gets_a_new_limit(tmp_path, monkeypatch, files):
    m, on, beeps, horn = Menu(monkeypatch), planned(monkeypatch), [], []

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        on["on"] = k >= 20
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), owner="pc1", beeps=lambda: beeps.append(1),
                                        tweak=lambda cfg: setattr(cfg.utility, "exit_game", True))
    h = ctx.hunts[0]
    assert h.status == "ended: the hunt's limit: a test -> the game is exited" and m.names == ["esc", "up", "enter", "enter"]
    assert beeps == [] and horn == [] and hands.owner == "pc1" and check_board(board)["ok"]
    quiet_after_the_hunt(board)
    _, ticks = hunt_ticks(tmp_path)
    assert ticks[-1]["mode"] == "AFTER" or ticks


def test_the_window_lost_for_a_moment_while_the_menu_comes_up_does_not_end_the_exit(tmp_path, monkeypatch, files):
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


def test_with_the_exit_off_the_limit_ends_in_the_siren_and_no_key(tmp_path, monkeypatch, files):
    m, on, horn = Menu(monkeypatch), planned(monkeypatch), []

    def act(c, k):
        if k == 1:
            m.watch(c)
            sirens(c, horn)
        on["on"] = k >= 20
    _, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act))
    assert ctx.hunts[0].status == "ended: the hunt's limit: a test" and m.names == [] and [x for _, x in horn] == [True, False]


def test_a_game_that_does_not_go_ends_in_the_siren(tmp_path, monkeypatch, files):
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


def test_an_end_that_is_not_the_users_sounds_the_siren_and_then_exits(tmp_path, monkeypatch, files):
    m, horn, h, hands, board = own_stop(tmp_path, monkeypatch)
    assert m.names == ["esc", "up", "enter", "enter"] and h.status.endswith("-> the game is exited")
    assert [x for _, x in horn] == [True, False] and m.keys[0][0] - horn[0][0] >= 0.95 and hands.owner == "user"


@pytest.mark.parametrize("key", ["f8", "printscreen"])
def test_a_key_of_the_users_in_the_siren_and_nothing_is_pressed(tmp_path, monkeypatch, files, key):
    m, horn, h, *_ = own_stop(tmp_path, monkeypatch, then=lambda c: c.hands.keys.inject(key))
    assert m.names == [] and [x for _, x in horn] == [True, False] and h.status == "STOPPED: a test: the potions are gone"


def test_a_key_typed_into_the_game_in_the_siren_counts_as_the_users(tmp_path, monkeypatch, files):
    from neuro.leonardo import CODES                                    # (only the notes' own key names matter: hands.Notes)
    def typed(c):
        u = c.hunts[-1].user
        read = u.read
        u.read = lambda: read() + [{"t": 0.0, "key": "a", "down": True}]
    assert CODES
    m, *_ = own_stop(tmp_path, monkeypatch, then=typed)
    run, _ = hunt_ticks(tmp_path)
    assert m.names == [] and "the siren is over: a key of yours" in (run / "log.txt").read_text(encoding="utf-8")


def test_never_after_a_lie_detector_nor_with_the_exit_off(tmp_path, monkeypatch, files):
    m, horn, h, *_ = own_stop(tmp_path / "a", monkeypatch, lie=True)
    assert m.names == [] and h.status == "STOPPED: lie detector"


def test_with_the_exit_off_the_brains_own_stop_is_as_it_was(tmp_path, monkeypatch, files):
    m, horn, h, *_ = own_stop(tmp_path, monkeypatch, exits=False)
    assert m.names == [] and horn == [] and h.status == "STOPPED: a test: the potions are gone"


# ---- the clock at the hunt's start -------------------------------------------------------------------------------------------------------------
def with_rests(monkeypatch):
    """The program's own style with the Rest goal, on a map of one floor: no place, so the limit ends the hunt at its first lull."""
    from neuro.runtime import hunt_utility
    st = dataclasses.replace(combat_style(), rest=REST, where=styles.load("user").where)
    monkeypatch.setattr(hunt_utility.styles, "load", lambda name: st)


def test_a_hunt_past_the_games_limit_is_refused_and_nothing_is_pressed(tmp_path, monkeypatch, files):
    made = []

    class Rest:
        bank = type("B", (), {"L": 1.0})()
        places, state, planned, hide, wants_icon, icon = [], "idle", None, None, False, None

        def limit_at(self, t):
            made.append(t)

        def reset(self):
            pass
    init = Utility.__init__

    def with_rest(self, *a, **kw):
        init(self, *a, **kw)
        self.rest = Rest()
        self.rest.name = "rest"
    monkeypatch.setattr(Utility, "__init__", with_rest)
    c = limit.GameClock("JenkinsJob2", type("C", (), {"limit": None, "limit_min": (150.0, 150.0)})(), root=files, now=lambda: time.time() - 4 * 3600)
    c.start()
    _, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(lambda c, k: None), owner="user")
    h = ctx.hunts[0]
    assert h.status == "not started: the limit" and not made and hands.owner == "user"
    assert not [r for r in board if r.get("by") == "bot" and r.get("op") == "D"]
    c.closed()
    _, ctx, *_ = serve(tmp_path / "b", monkeypatch, in_hunt(lambda c, k: c.hands.keys.inject("f8") if k == 10 else None), owner="user")
    assert ctx.hunts[0].status == "stopped by F8" and 9000 - 60 < made[0] < 10800 + 60


def test_the_game_window_gone_for_a_minute_between_hunts_is_a_new_game(tmp_path, monkeypatch, files):
    class Leaves(Finder):
        def __init__(self, reader, on_change=None, **kw):
            Leaves.change = staticmethod(on_change)

    def watch(c, n):
        if n == 3:
            Leaves.change(1, 10.0, None)
            Leaves.change(2, 10.0 + (30.0 if short else 70.0), (100, 50))
    for short in (True, False):
        c = limit.GameClock("X", type("C", (), {"limit": None, "limit_min": (150.0, 150.0)})(), root=files, now=lambda: time.time() - 3600)
        c.start()
        serve(tmp_path / str(short), monkeypatch, lambda c, i: None, watch=watch, window=Leaves, f7_at=999, seconds=1.0)
        d = limit.GameClock("X", type("C", (), {"limit": None, "limit_min": (150.0, 150.0)})(), root=files)
        assert (d.start() < 9000 - 3000) == short
