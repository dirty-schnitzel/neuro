"""THE EXIT FROM THE GAME by the user's own keys (PLAN-utility step 5, B10; recorded three times, 2026-12-24, on the second PC): Esc opens the menu on its
first line, Up goes round to its last ("EXIT GAME"), Enter opens a box ("Are you sure you want to quit?"), Enter; the game's window goes 5.3-5.5 s later.
The gaps from key to key and the holds are drawn from the spans of those three, never replayed.

    e = Exit(hz, press)                 press(key, secs): one press, now
    e.look(t, picture, window)          every look: the picture's brightness (768 x 1366; None: none), is the game's window seen
    e.status                            "run", "gone" (the last Enter was pressed and the window is unseen for `GONE_S`), "failed" (`why`: still there after two tries, or not seen)

EVERY KEY BUT ESC GOES ONLY WHEN WHAT IT IS FOR IS ON THE SCREEN (`read`): Up - the menu; the first Enter - the menu with its last line marked; the
second - the box. Esc may close another window instead of opening the menu (with one open): then nothing more is pressed, and a second try begins `AGAIN_S`
after the last key, from whatever is open by then. The window unseen for a moment - 0.27 s while the menu or the box comes up, on 2 of the 3 - is nothing.
A WINDOW NOT SEEN BEFORE THE LAST ENTER is no exit of ours: a try begins only with it in sight, one under way ends by its own rules; for `UNSEEN_S` by the time a try is to
begin - the game closed by itself, or something lies over it - it has failed.
THE END OF A HUNT (`leave`, the same for both loops; `ways`: what the loop lends it). `at_once` - the hunt's limit, its last rest made; a safe end, its wait over
(brain/utility/rest.py) -: the exit. Else THE END ON THE SPOT - the brain's stop with no safe place to go to, or none reached; what must not walk but can still see
(hunt_utility.py `HuntBody.end_here`: the tracker stopped, an error of the program in the hunt's loop, our place lost for two minutes; card/hunt.py: the card's
rate, a jump key with no take-off) -: the siren where we stand for config `exit_siren_s`, then the exit; nothing of the brain is used. An open chat box, one
cause of a jump key with no take-off, takes the first Esc; the second try has the menu. THE LIMIT IS QUIET; every other end SOUNDS until the game is gone (a safe end's siren sounds since it began: `ways.loud`).
A key of the user's (`ways.user`; a button of the dashboard's too) at any moment: the siren is over, nothing more is pressed, the game stays open. It is asked for before a look and again after it, when
an exit key may be due in it; what is down comes up and what was handed to the Motor and not written yet is dropped (`ways.mine`). The Lie Detector's window seen meanwhile
(`ways.lied`): the same at once, and the loop hands it to the user. WE DIE in the siren before the exit or in the exit (`ways.died`; `Pulse`): the same, and the alarm (`ways.death`).
The exit failed: the siren until a key of the user's; the limit's for `SIREN_S`. An error in all this (`broke`), or no picture from the card any more: every key up, the siren the same way.
`--no-exit-game`: never an exit - the siren the same way (a stop that has made no more than its alarm: nothing more), the game stays open.
Never after a death or a Lie Detector.
`read`: "" / "menu" / "exit" (the menu, "EXIT GAME" marked) / "box", by correlation with the pictures cut from the first recording (assets/exit_*.npy,
tools/brain/rest_exit.py): 0.90 and more when shown, 0.10 at most when not, on every frame of the three; the mark is brighter than the other lines'.
"""
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

ASSETS = Path(__file__).resolve().parents[2] / "assets"
AT = {"menu": (936, 544, 1007, 718), "box": (558, 342, 812, 426)}               # x0, y0, x1, y1 in the game window: always there
MARK_X, MARK_Y = (930, 935), (577, 603, 628, 655, 680, 706)     # the six lines' marks: their columns, their middle rows
SEEN, SLACK, MARKED = 0.8, 3, 25.0                              # the correlation; px either way; brighter than the other marks by
KEYS = (("esc", None), ("up", ("menu",)), ("enter", ("exit",)), ("enter", ("box",)))    # each key, and what it waits to see
GAPS = ((0.26, 0.43), (0.34, 0.41), (0.43, 0.82))               # s from key to key ...
HOLD = (0.07, 0.14)                                             # ... and each one's hold
WAIT_S = 2.0                    # what a key waits for has not come this long after the last key: the try is over
GONE_S = 2.0                    # the game's window unseen this long after the last Enter: gone
UNSEEN_S = 15.0                 # ... with none pressed, and a try to begin: it is not waited for any longer
CLOSE_S = 12.0                  # the last key, and the window still there this long: the try is over
AGAIN_S = 10.0                  # a second try no sooner than this after the last key
TRIES = 2
SIREN_S = 120.0


@lru_cache(None)
def template(name: str) -> np.ndarray:
    return np.load(ASSETS / f"exit_{name}.npy")


def read(picture) -> str:
    import cv2

    def shown(name):
        x0, y0, x1, y1 = AT[name]
        part = picture[y0 - SLACK:y1 + SLACK, x0 - SLACK:x1 + SLACK]
        return float(cv2.matchTemplate(np.ascontiguousarray(part), template(name), cv2.TM_CCOEFF_NORMED).max()) >= SEEN
    if shown("box"):
        return "box"
    if not shown("menu"):
        return ""
    marks = [float(picture[y - 4:y + 5, MARK_X[0]:MARK_X[1]].mean()) for y in MARK_Y]
    return "exit" if marks[-1] - max(marks[:-1]) >= MARKED else "menu"


class Exit:
    def __init__(self, hz, press, say=lambda line: None):
        self.hz, self.press, self.say = hz, press, say
        self.status, self.why = "run", None
        self.step, self.tries, self.due, self.key_t = 0, 1, 0.0, None       # the next key; no sooner than; the last key's time
        self.unseen = None                      # the window unseen since
        self.told = False                       # the last Enter was pressed: the game is to close
        self.keys: list = []                    # [(when, key)] pressed

    def _key(self, t: float) -> None:
        key = KEYS[self.step][0]
        self.press(key, self.hz.rng.uniform(*HOLD))
        self.keys.append((round(t, 3), key))
        self.say(f"exit: {key}")
        self.due = t + (self.hz.rng.uniform(*GAPS[self.step]) if self.step < len(GAPS) else 0.0)
        self.key_t, self.step = t, self.step + 1
        self.told = self.told or self.step == len(KEYS)

    def _over(self, t: float, why: str) -> None:
        """This try is over."""
        self.say(f"exit: {why} (try {self.tries})")
        if self.tries >= TRIES:
            self.status, self.why = "failed", why
        else:
            self.tries, self.step, self.due = self.tries + 1, 0, self.key_t + AGAIN_S

    def look(self, t: float, picture, window: bool) -> str:
        if self.status != "run":
            return self.status
        self.unseen = None if window else t if self.unseen is None else self.unseen
        if self.told and self.unseen is not None and t - max(self.unseen, self.key_t) >= GONE_S:
            self.status = "gone"
            return self.status
        if self.step == len(KEYS):              # every key is made: the window goes
            if window and t - self.key_t > CLOSE_S:
                self._over(t, "the game's window is still there")
            return self.status
        if t < self.due:
            return self.status
        now = "" if picture is None else read(picture if picture.dtype == np.uint8 else np.clip(picture, 0, 255).astype(np.uint8))
        if self.step == 0:                      # a second try begins with what the first left open
            self.step = {"menu": 1, "exit": 2, "box": 3}.get(now, 0)
            if self.step == 0 and not window:
                if t - self.unseen >= UNSEEN_S:
                    self.status, self.why = "failed", f"the game's window is not seen for {UNSEEN_S:g} s"
                return self.status
        elif self.step == 1 and now == "exit":  # (its last line marked already)
            self.step = 2
        want = KEYS[self.step][1]
        if want is None or now in want:
            self._key(t)
        elif t - self.key_t > WAIT_S:
            self._over(t, f"after {self.keys[-1][1]} no {'menu' if self.step == 1 else 'EXIT GAME marked' if self.step == 2 else 'box'} was seen")
        return self.status


class Pulse:
    """Our death in the end's looks, with no brain and no tracker: the HUD's HP number, by the hunt's own reader (perception/hud.py; it reads again only what changed).
    A 0 on two looks in a row: one look's misread is none, nor is a number that is not read."""

    def __init__(self):
        from ..perception.hud import HudText
        self.text, self.n = HudText(), 0

    def dead(self, frame) -> bool:
        """`frame`: the game window's picture (BGR), or its rows of the HUD's numbers alone at their place; None: none."""
        hp = None if frame is None else self.text.hp(frame)
        self.n = self.n + 1 if hp is not None and hp[0] == 0 else 0
        return self.n >= 2


def _ended(ways) -> bool:
    """Is the end not to go on: a key of the user's, the Lie Detector, our death."""
    return bool(ways.user() or ways.lied or ways.died)


def leave(at_once: bool, cfg, hz, ways, say) -> bool:
    """The end of a hunt (the module's text) -> was the game exited. `cfg`: config.Utility; `ways`: look() -> (t, the picture's brightness or None, is the
    window seen); idle(): a moment with the user's keys asked for and no picture; user() -> has a key of the user's come; lied: the Lie Detector was seen; died: we are
    dead, death(): the hunt's end is that; siren(on); loud: it sounds; press(key, secs); mine(on): the keyboard the bot's, or every key up and back as it was."""
    if not (at_once or ways.loud or cfg.exit_game):
        return False
    most = None if ways.loud or not at_once else SIREN_S            # (the limit's siren alone has an end of its own)
    if not cfg.exit_game:
        say("the siren: the game is still open, exit it yourself (--no-exit-game)")
        return _quiet(_sound(most, ways), ways, say)
    if not at_once:
        secs = hz.rng.uniform(*cfg.exit_siren_s)
        say(f"the siren for {secs:.0f} s, then the exit from the game: a key of yours stops it")
        if _sound(secs, ways, dying=True):
            _quiet(True, ways, say)
            if ways.died:
                ways.death()
            return False
    ways.mine(True)
    e = Exit(hz, ways.press, say)
    while e.status == "run" and not _ended(ways):
        t, picture, window = ways.look()
        if not _ended(ways):                     # (it came while the look waited for its picture: no key after it)
            e.look(t, picture, window)
    ways.mine(False)
    if e.status == "failed":
        say(f"exit: FAILED: {e.why} - the siren; exit the game yourself")
        return _quiet(_sound(most, ways), ways, say)
    if ways.loud:
        ways.siren(False)
    say("exit: the game's window is gone" if e.status == "gone" else f"exit: stopped by {_who(ways)} - nothing more is pressed")
    if e.status != "gone" and ways.died:
        ways.death()
    return e.status == "gone"


def broke(why: str, at_once: bool, ways, say) -> None:
    """An error in `leave` itself, or no picture any more; every key up: nothing more is pressed, the siren as after an exit that failed - with no picture looked at, that may be what broke."""
    most, t0 = None if ways.loud or not at_once else SIREN_S, time.perf_counter()
    ways.mine(False)
    say(f"exit: {why} - the siren; exit the game yourself")
    if not (ways.loud or ways.user()):
        ways.siren(True)
    while not ways.user() and (most is None or time.perf_counter() - t0 < most):
        ways.idle()
    _quiet(ways.user(), ways, say)


def _who(ways) -> str:
    return "the Lie Detector" if ways.lied else "you" if ways.user() or not ways.died else "our death"


def _quiet(called: bool, ways, say) -> bool:
    ways.siren(False)
    who = _who(ways)
    say("the siren is over: " + (("a key of yours" if who == "you" else who) if called else "its time is up") + " - nothing is pressed")
    return False


def _sound(secs: float | None, ways, dying: bool = False) -> bool:
    """The siren for `secs` (None: with no end), it sounds on after them -> was it ended by a key of the user's or the Lie Detector (`dying`: or our death; where no exit follows
    it calls the user on)."""
    if not ways.loud:
        ways.siren(True)
    t0 = None
    while not (ways.user() or ways.lied or dying and ways.died):
        t = ways.look()[0]
        t0 = t if t0 is None else t0
        if secs is not None and t - t0 >= secs:
            return False
    return True
