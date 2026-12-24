"""THE EXIT FROM THE GAME by the user's own keys (PLAN-utility step 5, B10; recorded three times, 2026-12-24, on the second PC): Esc opens the menu on its
first line, Up goes round to its last ("EXIT GAME"), Enter opens a box ("Are you sure you want to quit?"), Enter; the game's window goes 5.3-5.5 s later.
The gaps from key to key and the holds are drawn from the spans of those three, never replayed.

    e = Exit(hz, press)                 press(key, secs): one press, now
    e.look(t, picture, window)          every look: the picture's brightness (768 x 1366; None: none), is the game's window seen
    e.status                            "run", "gone" (the window unseen for `GONE_S`), "failed" (still there after two tries: `why`)

EVERY KEY BUT ESC GOES ONLY WHEN WHAT IT IS FOR IS ON THE SCREEN (`read`): Up - the menu; the first Enter - the menu with its last line marked; the
second - the box. Esc may close another window instead of opening the menu (with one open): then nothing more is pressed, and a second try begins `AGAIN_S`
after the last key, from whatever is open by then. The window unseen for a moment - 0.27 s while the menu or the box comes up, on 2 of the 3 - is nothing.
THE END OF A HUNT (`leave`, the same for both loops; `ways`: what the loop lends it). PLANNED - the hunt's limit, its last rest made - the exit at
once. ANY OTHER END THAT IS NOT THE USER'S - potions gone, a death, a guard's stop - the siren for config `exit_siren_s`, then the exit; a key of the
user's in that time and nothing is pressed. Never after a Lie Detector: it needs the user. The game still there after two tries: the siren. With
`--exit-game` off (until the exit has been seen live) the limit ends in the siren and every other end is as it was, the alarm alone. The siren sounds until
a key of the user's, `SIREN_S` at most.
`read`: "" / "menu" / "exit" (the menu, "EXIT GAME" marked) / "box", by correlation with the pictures cut from the first recording (assets/exit_*.npy,
tools/brain/rest_exit.py): 0.90 and more when shown, 0.10 at most when not, on every frame of the three; the mark is brighter than the other lines'.
"""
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
GONE_S = 2.0                    # the game's window unseen this long: gone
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
        self.keys: list = []                    # [(when, key)] pressed

    def _key(self, t: float) -> None:
        key = KEYS[self.step][0]
        self.press(key, self.hz.rng.uniform(*HOLD))
        self.keys.append((round(t, 3), key))
        self.say(f"exit: {key}")
        self.due = t + (self.hz.rng.uniform(*GAPS[self.step]) if self.step < len(GAPS) else 0.0)
        self.key_t, self.step = t, self.step + 1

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
        if self.unseen is not None and t - self.unseen >= GONE_S:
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
                return self.status
        elif self.step == 1 and now == "exit":  # (its last line marked already)
            self.step = 2
        want = KEYS[self.step][1]
        if want is None or now in want:
            self._key(t)
        elif t - self.key_t > WAIT_S:
            self._over(t, f"after {self.keys[-1][1]} no {'menu' if self.step == 1 else 'EXIT GAME marked' if self.step == 2 else 'box'} was seen")
        return self.status


def leave(planned: bool, cfg, hz, ways, say) -> bool:
    """The end of a hunt (the module's text) -> was the game exited. `cfg`: config.Utility; `ways`: look() -> (t, the picture's brightness or None, is the
    window seen); user() -> has a key of the user's come; siren(on); press(key, secs); mine(on): the keyboard the bot's, or back as it was."""
    if not planned and not cfg.exit_game:
        return False
    if not planned or not cfg.exit_game:
        secs = hz.rng.uniform(*cfg.exit_siren_s) if cfg.exit_game else SIREN_S
        say(f"the siren for {secs:.0f} s" + (", then the exit from the game: a key of yours stops it" if cfg.exit_game else ": the game is still open, exit it "
                                                                                                           "yourself (--exit-game is off)"))
        if _sound(secs, ways) or not cfg.exit_game:
            say("the siren is over: " + ("a key of yours" if ways.user() else "its time is up") + " - nothing is pressed")
            return False
    ways.mine(True)
    e = Exit(hz, ways.press, say)
    t = None
    while e.status == "run" and not ways.user():
        t, picture, window = ways.look()
        e.look(t, picture, window)
    ways.mine(False)
    if e.status == "gone":
        say("exit: the game's window is gone")
        return True
    if e.status == "run":
        say("exit: stopped by you - nothing more is pressed")
        return False
    say(f"exit: FAILED: {e.why} - the siren; exit the game yourself")
    _sound(SIREN_S, ways)
    return False


def _sound(secs: float, ways) -> bool:
    """The siren for `secs` -> was it ended by a key of the user's."""
    ways.siren(True)
    t0 = t = None
    try:
        while not ways.user():
            t = ways.look()[0]
            t0 = t if t0 is None else t0
            if t - t0 >= secs:
                return False
        return True
    finally:
        ways.siren(False)
