"""The exit from the game by the user's recorded keys (runtime/exit_game.py): PLAN-utility
step 5, B10. The pictures of the menu and of the box are cut from the user's three recordings of 2026-12-24 (`assets/exit_*.npy`,
tools/brain/rest_exit.py); a made-up game answers the keys. The loops' side: tests/test_card_hunt.py, tests/test_hunt_utility.py."""
import numpy as np
import pytest

from neuro.humanize import Humanizer
from neuro.motor.motor import Motor
from neuro.runtime import exit_game as X


# ---- the exit --------------------------------------------------------------------------------------------------------------------------
def draw(p, name, line=0):
    """The menu (its line `line` marked) or the box into a picture."""
    x0, y0, x1, y1 = X.AT[name]
    p[y0:y1, x0:x1] = X.template(name)
    if name == "menu":
        for k, y in enumerate(X.MARK_Y):
            p[y - 5:y + 6, X.MARK_X[0] - 1:X.MARK_X[1] + 1] = 213 if k == line else 150


class Game:
    """What the game showed on the recordings: Esc opens the menu on its first line (0.25 s to fade in), Up goes round to the last, Enter opens
    the box, Enter closes the game 5.4 s later. `other`: another window is open, which the first Esc closes."""

    def __init__(self, other=False, stuck=False, blink=(), noise=1, dead=()):
        self.r = np.random.default_rng(noise)
        self.back = self.r.integers(0, 200, (768, 1366), np.uint8)
        self.menu = self.box = None
        self.other, self.stuck, self.blink, self.dead, self.gone_at, self.line = other, stuck, blink, dead, None, 0
        self.keys = []

    def press(self, t, key, secs):
        self.keys.append((round(t, 3), key, round(secs, 3)))
        if len(self.keys) in self.dead:
            return
        if key == "esc":
            if self.other:
                self.other = False
            elif self.menu is None and self.box is None:
                self.menu, self.line = t, 0
            else:
                self.menu = self.box = None
        elif key == "up" and self.menu is not None:
            self.line = (self.line - 1) % 6
        elif key == "enter":
            if self.box is not None and not self.stuck:
                self.gone_at = t + 5.4
            elif self.menu is not None:
                self.menu = None
                self.box = t if self.line == 5 else None

    def look(self, t):
        """(the brightness picture or None, is the game's window seen)."""
        gone = self.gone_at is not None and t >= self.gone_at
        p = self.back.copy()
        if gone:
            return self.r.integers(0, 255, p.shape, np.uint8), False
        if self.menu is not None and t - self.menu >= 0.25:
            draw(p, "menu", self.line)
        if self.box is not None and t - self.box >= 0.07:
            draw(p, "box")
        return p, not any(a <= t <= b for a, b in self.blink)


def play(game, secs=60.0, seed=1, dt=1 / 30):
    t, e = 0.0, None
    e = X.Exit(Humanizer(0.25, seed), lambda key, s: game.press(t, key, s))
    while t < secs and e.status == "run":
        e.look(t, *game.look(t))
        t += dt
    return e, t


def test_the_four_keys_in_the_users_own_gaps_and_the_window_gone_is_the_end():
    gaps, holds, ends = [], [], set()
    for seed in range(40):
        g = Game()
        e, t = play(g, seed=seed)
        assert e.status == "gone" and [k for _, k, _ in g.keys] == ["esc", "up", "enter", "enter"], (e.status, g.keys)
        gaps.append(np.diff([t for t, _, _ in g.keys]))
        holds += [s for _, _, s in g.keys]
        ends.add(round(t - g.gone_at, 1))
    lo, hi = np.min(gaps, axis=0), np.max(gaps, axis=0)
    for k, (a, b) in enumerate(((0.26, 0.43), (0.34, 0.41), (0.43, 0.82))):
        assert a <= lo[k] and hi[k] <= b + 0.07 and hi[k] - lo[k] > 0.04, (k, lo[k], hi[k])        # (+ two looks)
    assert 0.07 <= min(holds) and max(holds) <= 0.14 and len(set(holds)) > 40 and min(ends) >= 2.0


@pytest.mark.parametrize("blink", [((0.35, 0.62),), ((1.0, 1.27),), ((1.8, 2.05),)])
def test_trap_a_the_window_lost_for_a_moment_does_not_cut_it_off(blink):
    g = Game(blink=blink)
    e, _ = play(g)
    assert e.status == "gone" and len(g.keys) == 4


def test_trap_b_with_another_window_open_no_further_key_goes_until_the_menu_is_seen():
    g = Game(other=True)
    e, t = play(g)
    assert [k for _, k, _ in g.keys] == ["esc", "esc", "up", "enter", "enter"] and e.status == "gone"
    assert g.keys[1][0] - g.keys[0][0] >= 10.0                          # the second try ten seconds later


def test_enter_goes_only_with_the_last_line_marked_and_only_on_the_box():
    g = Game(dead=(2,))                                                 # the Up is lost: "change channel" stays marked
    e, _ = play(g, secs=9.0)
    assert [k for _, k, _ in g.keys] == ["esc", "up"]
    g = Game(dead=(3,))                                                 # the first Enter is lost: no box
    e, _ = play(g, secs=9.0)
    assert [k for _, k, _ in g.keys] == ["esc", "up", "enter"]


def test_the_menu_left_open_by_the_first_try_is_not_closed_by_the_second():
    g = Game(dead=(3,))
    e, _ = play(g)
    assert [k for _, k, _ in g.keys] == ["esc", "up", "enter", "enter", "enter"] and e.status == "gone"


def test_still_there_after_two_tries_it_has_failed():
    for g in (Game(stuck=True), Game(dead=range(1, 99))):
        e, t = play(g, secs=90.0)
        assert e.status == "failed" and 10.0 < t < 45.0 and e.why
        n = len(g.keys)
        e.look(t + 5, *g.look(t + 5))
        assert len(g.keys) == n


def test_a_window_not_seen_before_the_first_key_is_waited_for_and_never_called_exited():
    """The game closed by itself, or another window lies over it: nobody can tell (the review of 2026-12-30, finding 6)."""
    g = Game()
    g.gone_at = 0.0
    e, t = play(g)
    assert e.status == "failed" and "not seen" in e.why and g.keys == [] and t == pytest.approx(X.UNSEEN_S, abs=0.1)
    g = Game(blink=((0.0, 9.0),))
    e, _ = play(g)
    assert e.status == "gone" and len(g.keys) == 4 and g.keys[0][0] >= 9.0


def test_a_window_that_goes_before_the_last_enter_is_not_exited_by_us():
    """After Esc: the try ends by its own rule, the next one has nothing to begin with."""
    g = Game()
    look = g.look
    g.look = lambda t: look(t) if t < 0.2 else (g.back, False)
    e, t = play(g)
    assert e.status == "failed" and "not seen" in e.why and [k for _, k, _ in g.keys] == ["esc"] and t < 20.0


def test_unseen_since_before_the_last_enter_it_is_gone_only_two_seconds_after_it():
    g = Game(blink=((0.9, 60.0),))                                      # (its picture is looked at where it was: held_picture)
    e, t = play(g)
    assert e.status == "gone" and len(g.keys) == 4 and t - g.keys[-1][0] >= X.GONE_S


def test_the_windows_are_read_off_the_users_own_pictures_and_off_nothing_else():
    g = Game()
    p, _ = g.look(0.0)
    assert X.read(p) == ""
    for line in range(6):
        q = p.copy()
        draw(q, "menu", line)
        assert X.read(q) == ("exit" if line == 5 else "menu")
        host = np.clip((q.astype(float) - 16) * 255 / 219, 0, 255).astype(np.uint8)         # the host's full range
        assert X.read(host) == X.read(q)
    draw(p, "box")
    assert X.read(p) == "box"


def test_the_motor_presses_a_key_that_is_no_role_at_once_for_its_time():
    sent, now = [], [0.0]
    m = Motor(lambda key, up: sent.append((round(now[0], 4), key, up)), lambda: True, Humanizer(0.25, 1), clock=lambda: now[0])
    m.press_key("esc", 0.1)
    for k in range(200):
        now[0] = k / 1000
        m.keys.pump(now[0])
    assert [(k, u) for _, k, u in sent] == [("esc", False), ("esc", True)] and sent[1][0] - sent[0][0] == pytest.approx(0.1, abs=0.002)
