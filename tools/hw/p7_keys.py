"""PLAN-motor M4a = PLAN-second-pc P7: the held key and the hand's cases on the second PC. Exact key sequences written
straight to the board (its USB plug in the second PC, the adapter on this PC), read from the card's picture.

    python tools/hw/p7_keys.py rate [--seconds 20]                        the card's rate; types nothing
    python tools/hw/p7_keys.py notepad PORT --area X,Y,W,H [--holds 2] [--rolls 5]
    python tools/hw/p7_keys.py game PORT [--character Neuralz] [--parts attack,walk,chord,both]

`rate`: the card's frames a second from their arrivals (59.9-60.1 = PLAN-motor stop rule 12; 61.3 = replug its USB).

`notepad` (an EMPTY Notepad in front on the second PC, maximized, its caret on the first line; `--area` = where in the
card's picture the first character appears): reads the card itself (nothing else may hold it). The rate is read first,
then the first character is learned as delay.py does (M, Backspace twice; then M, M, Backspace, Backspace for the
advance from one character to the next, from the brightest frame of each look, so Notepad's blinking caret never
counts). Then:
  - M held `--hold` s (3.0), `--holds` times: per card frame, the rightmost dark column of the text line (`ink_right`;
    columns dark with no text are left out). A new character moves it by one advance; the caret by 1-2 px, which rounds
    to 0. So the characters and the time each first showed (`char_times`) -> the repeat delay (the second character's
    time less the first's) and the rate (the slope of the rest): within 10 % of this PC's own settings
    (SystemParametersInfo, `nominal_repeat`) is the row.
  - four letter keys (H, N, U, W) down 20 ms apart and up together 0.25 s after the last (under any repeat delay),
    `--rolls` times: 4 characters, no more and no fewer, each time. A PNG of the line after each roll.
  Each trial is cleared with Ctrl+A, Backspace, and must read empty (over 1.2 s, so the caret's off phase is in it).
  The run's first key not shown, a trial with no character, or a line read not empty after the clear: every key up,
  stop (PLAN-motor stop rule 11).

`game` (the game in front on the second PC, `python -m neuro record --card` already running on this PC, the user
watching its window): the character's attack and jump keys from its profile, the walk keys left / right. Nothing is
read here: the recording keeps the frames, and this tool writes the keys it sends into the recording's keys.jsonl by
the rendezvous `neuro forward` uses (neuro/card/keys.py; the time = this tool's write). No recording heard within 2 s =
nothing is sent. The parts, 2 s apart:
  attack  the attack key held 3.0 s, 3 times (4 casts each by the swing's 0.75 s)
  walk    a walk key held 3.0 s: right, left, right (450 px each at Speed 100)
  chord   the jump key, the attack key 37 ms after it, 10 times
  both    one walk key down, the other 0.2 s later, the first let go 1.0 s after that, the second 0.5 s later; 5 times,
          starting with left, then right, ...
The rows are graded afterwards from the recording.

Every typing run: three beeps, then the keys; F8 on THIS PC or Ctrl+C stops it at once; it ends with release-all and
the board's counters (its "0 refused" says only that the board got the commands over the serial wire, never that a key
arrived: stop rule 11). Outputs: OUT/<mode>_<start>.json (every key written: due, written, answered), the Notepad
series (.series.npy) and PNGs. OUT = F:\\dev\\maple-corpus\\work\\second-pc\\p7.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
sys.path.append(str(HERE.parent.parent))
from neuro.forward import KEYS  # noqa: E402
from neuro.keyboard import EXTENDED, SCAN  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\second-pc\p7")
RATE_OK = (59.9, 60.1)                       # neuro/card/live.py's: the card once ran at 61.3 until replugged
OTHER = {"backspace": (0x0E, False)}
ROLL = ("h", "n", "u", "w")
VK_F8 = 0x77


class Stopped(Exception):
    pass


# --------------------------------------------------------------------------------------------------- the keys
def ident(name: str) -> tuple:
    """A key's name -> (scan, extended): what the key log (neuro/card/keys.py) and the board's table take."""
    if name in OTHER:
        return OTHER[name]
    if name in EXTENDED:
        return EXTENDED[name], True
    return SCAN[name], False


def code(name: str) -> int:
    return KEYS[ident(name)]


def hold(key: str, s: float):
    return [(0.0, key, False), (s, key, True)], s


def roll(keys, gap: float = 0.02, hold: float = 0.25):
    """Down `gap` apart, up together `hold` after the last down (written back to back)."""
    ev = [(i * gap, k, False) for i, k in enumerate(keys)]
    end = (len(keys) - 1) * gap + hold
    return ev + [(end, k, True) for k in keys], end


def chord(first: str, second: str, lag: float = 0.037, hold_first: float = 0.08, hold_second: float = 0.10):
    ev = [(0.0, first, False), (lag, second, False), (hold_first, first, True), (lag + hold_second, second, True)]
    return sorted(ev, key=lambda e: e[0]), max(hold_first, lag + hold_second)


def both(first: str, second: str, lag: float = 0.2, then: float = 1.0, after: float = 0.5):
    ev = [(0.0, first, False), (lag, second, False), (lag + then, first, True), (lag + then + after, second, True)]
    return ev, lag + then + after


def game_items(attack: str, jump: str) -> list:
    """[(part, events, length)] in the order they are played."""
    items = [("attack", *hold(attack, 3.0)) for _ in range(3)]
    items += [("walk", *hold(k, 3.0)) for k in ("right", "left", "right")]
    items += [("chord", *chord(jump, attack)) for _ in range(10)]
    items += [("both", *both(*(("left", "right") if i % 2 == 0 else ("right", "left")))) for i in range(5)]
    return items


def flatten(items: list, gap: float = 2.0):
    """-> events [(t, key, up, part)] from 0, and marks [(part, start, end)]."""
    events, marks, t = [], [], 0.0
    for part, ev, length in items:
        events += [(t + dt, k, up, part) for dt, k, up in ev]
        marks.append((part, t, t + length))
        t += length + gap
    return sorted(events, key=lambda e: e[0]), marks


def length(events) -> float:
    return max(e[0] for e in events) if events else 0.0


def f8_down() -> bool:
    return bool(ctypes.windll.user32.GetAsyncKeyState(VK_F8) & 0x8000)


def play(events, send, clock=time.perf_counter, sleep=time.sleep, stop=lambda: False, note=None, idle=None) -> list:
    """Each key written at its due time (sleep, then spin the last 2 ms). `stop()` true = Stopped before the next key
    (the caller lets go of everything). `note(key, up, t)` = the key log; `idle()` between keys (the log's poll)."""
    t0 = clock() + 0.05
    out = []
    for due, key, up, part in events:
        at = t0 + due
        while True:
            if stop():
                raise Stopped(f"stopped before {key} {'up' if up else 'down'} at {due:.3f} s")
            left = at - clock()
            if left <= 0:
                break
            if idle is not None and left > 0.01:
                idle()
            sleep(min(left - 0.002, 0.01) if left > 0.003 else 0.0)
        t = clock()
        send(key, up)
        if note is not None:
            note(key, up, t)
        out.append({"due": round(due, 4), "late_ms": round((t - at) * 1000, 3), "key": key, "up": up, "part": part,
                    "t": t})
    return out


# ------------------------------------------------------------------------------------------- reading Notepad
def static_columns(empty_bright, thr: float) -> np.ndarray:
    """Columns of the line dark with no text in it (a border, a scroll bar): never read as text."""
    return (empty_bright < thr).any(axis=0)


def ink_right(strip, thr: float, static) -> int:
    """The rightmost column of the line with a dark pixel, -1 when none."""
    cols = (strip < thr).any(axis=0) & ~static
    nz = np.flatnonzero(cols)
    return int(nz[-1]) if nz.size else -1


def advance(one_bright, two_bright, thr: float, static):
    """From the brightest frames of a look with one character and one with two: (the advance, the first's ink end)."""
    e1, e2 = ink_right(one_bright, thr, static), ink_right(two_bright, thr, static)
    return e2 - e1, e1


def char_times(rows, adv: float, e1: float) -> list:
    """[(t, ink_right)] per frame -> the time each character first showed. `e1` = where one character's ink ends:
    less than half an advance short of it is the caret alone on an empty line. After the first, a step of the ink's
    end rounds to whole advances (the caret's 1-2 px round to 0; each step is taken from the last one SEEN, so an
    advance that is not a whole number of px never adds up); the count never goes down (the caret's off phase)."""
    times, last = [], None
    for t, e in rows:
        if last is None:
            if e < e1 - adv / 2:
                continue
            k = 1 + int(round((e - e1) / adv))
        else:
            k = int(round((e - last) / adv))
        if k > 0:
            times += [t] * k
            last = e
    return times


def repeat_of(times) -> dict:
    """The first repeat's delay (2nd char less the 1st) and the rate (the slope of the 2nd on)."""
    out = {"chars": len(times), "delay_s": None, "rate_hz": None}
    if len(times) >= 2:
        out["delay_s"] = times[1] - times[0]
    if len(times) >= 4:
        k = np.arange(len(times) - 1)
        slope = np.polyfit(k, np.asarray(times[1:]), 1)[0]
        out["rate_hz"] = 1.0 / slope if slope > 0 else None
    return out


def nominal_repeat(delay_setting: int, speed_setting: int) -> tuple:
    """Windows' keyboard settings -> (delay s, rate a second): delay 0-3 = 250-1000 ms; speed 0-31 = about 2.5-30."""
    return (delay_setting + 1) * 0.25, 2.5 + speed_setting * 27.5 / 31


def this_pc_repeat() -> tuple:
    d, s = ctypes.c_int(), ctypes.c_uint()
    ctypes.windll.user32.SystemParametersInfoW(0x16, 0, ctypes.byref(d), 0)       # SPI_GETKEYBOARDDELAY
    ctypes.windll.user32.SystemParametersInfoW(0x0A, 0, ctypes.byref(s), 0)       # SPI_GETKEYBOARDSPEED
    return d.value, s.value


def within(v, ref, rel: float) -> bool:
    return v is not None and abs(v - ref) <= rel * ref


def rate_of(arrivals) -> float:
    return (len(arrivals) - 1) / (arrivals[-1] - arrivals[0]) if len(arrivals) > 1 else 0.0


# ------------------------------------------------------------------------------------------------- the card
class Card:
    """The card's frames on a thread: arrivals counted; until a line is set the full Y plane goes to delay's Watch
    (look / follow), then only the line's `ink_right` per frame, into `rows` while `armed`."""

    def __init__(self, frames):
        from delay import Watch
        import card_view
        self.H, self.W = card_view.H, card_view.W
        self.watch = Watch()
        self.arrivals, self.line, self.rows, self.armed, self.last = [], None, [], False, None
        self.reader = card_view.Reader(frames, [self._tap]).start()

    def _tap(self, n, t, f):
        self.arrivals.append(t)
        g = np.frombuffer(f, np.uint8).reshape(self.H, self.W, 2)[..., 0]
        if self.line is None:
            self.watch.frame(t, t, np.ascontiguousarray(g))
            return
        y0, y1, x0, x1, thr, static = self.line
        s = g[y0:y1, x0:x1]
        self.last = s.copy()
        if self.armed:
            self.rows.append((t, ink_right(s, thr, static)))

    def bright(self, seconds: float = 1.2) -> np.ndarray:
        """The brightest value of every pixel of the line over `seconds` (the caret's off phase)."""
        time.sleep(0.02)
        hi = None
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            s = self.last
            if s is not None:
                hi = s.copy() if hi is None else np.maximum(hi, s)
            time.sleep(0.008)
        return hi

    def error(self):
        return self.reader.error

    def close(self):
        self.reader.close()


def read_rate(card, seconds: float, say=print) -> float:
    card.arrivals.clear()
    time.sleep(seconds)
    r = rate_of(list(card.arrivals))
    say(f"the card's rate: {r:.2f} frames a second over {seconds:g} s ({len(card.arrivals)} frames)"
        + ("" if RATE_OK[0] <= r <= RATE_OK[1] else " - NOT 60: replug the card's USB cable (stop rule 12)"))
    return r


# -------------------------------------------------------------------------------------------- the board
def open_board(port: str):
    from delay import Board
    return Board(port)


def sender(board):
    return lambda key, up: board.send_code(code(key), up)


def beeps(n: int = 3) -> None:
    import winsound
    for _ in range(n):
        winsound.Beep(1200, 120)
        time.sleep(0.25)


def stop_now() -> bool:
    return f8_down()


def tap_keys(send, keys, hold_s: float = 0.07, gap: float = 0.0) -> None:
    """A few keys typed one after another (a clear, a learning tap), through `play`."""
    ev, t = [], 0.0
    for k in keys:
        if isinstance(k, tuple):                         # a chord: (ctrl, a)
            ev += [(t, k[0], False, "clear"), (t + 0.04, k[1], False, "clear"), (t + 0.04 + hold_s, k[1], True,
                   "clear"), (t + 0.08 + hold_s, k[0], True, "clear")]
            t += 0.12 + hold_s + gap
        else:
            ev += [(t, k, False, "tap"), (t + hold_s, k, True, "tap")]
            t += hold_s + 0.12 + gap
    play(ev, send, stop=stop_now)


# --------------------------------------------------------------------------------------------- notepad
def notepad(port: str, area, holds: int, rolls: int, hold_s: float, width: int = 1300, say=print) -> int:
    import card_view
    from delay import Watch
    Watch.area = tuple(area)
    stem = OUT / f"notepad_{time.strftime('%Y%m%d_%H%M%S')}"
    OUT.mkdir(parents=True, exist_ok=True)
    rec = {"area": list(area), "this_pc": None, "holds": [], "rolls": [], "keys": [], "error": ""}
    d, s = this_pc_repeat()
    ref_delay, ref_rate = nominal_repeat(d, s)
    rec["this_pc"] = {"delay_setting": d, "speed_setting": s, "delay_s": ref_delay, "rate_hz": ref_rate}
    say(f"this PC's keyboard: delay {d} = {ref_delay * 1000:.0f} ms, speed {s} = {ref_rate:.1f} a second")
    card = Card(card_view.card_frames())
    board = None
    series = []
    try:
        time.sleep(1.0)
        if card.error():
            raise Stopped(f"the card: {card.error()}")
        rec["rate"] = read_rate(card, 5.0, say)
        if not RATE_OK[0] <= rec["rate"] <= RATE_OK[1]:
            raise Stopped("the card's rate is off: nothing typed")
        board = open_board(port)
        send = sender(board)

        def log_send(k, up):
            send(k, up)
            rec["keys"].append((time.perf_counter(), k, up))
        say("hands off both keyboards: typing into the second PC's Notepad (F8 here stops it)")
        beeps()
        w = card.watch
        off, on = [], []
        for i in range(2):
            off.append(w.look())
            tap_keys(log_send, ["m"])
            on.append(w.look())
            tap_keys(log_send, ["backspace"])
        time.sleep(0.4)
        why = w.follow(off, on)
        if why:
            raise Stopped(f"learning the character: {why} - the run's first key may be LOST: every key is up. First "
                          "to check (the user, on the second PC): Device Manager, the keyboard device, Power "
                          "Management, 'Allow the computer to turn off this device to save power'")
        x0, y0, x1, y1 = w.box
        ly0, ly1 = max(0, y0 - 3), min(card.H, y1 + 3)
        lx0, lx1 = max(0, x0 - 4), min(card.W, x0 + width)
        thr = (w.off + w.on) / 2
        say(f"the first character: box {w.box}, without {w.off:.0f} / with {w.on:.0f}; the line x {lx0}-{lx1}, "
            f"y {ly0}-{ly1}")
        card.line = (ly0, ly1, lx0, lx1, thr, np.zeros(lx1 - lx0, bool))
        empty = card.bright()
        static = static_columns(empty, thr)
        card.line = (ly0, ly1, lx0, lx1, thr, static)
        tap_keys(log_send, ["m"])
        one = card.bright()
        tap_keys(log_send, ["m"])
        two = card.bright()
        tap_keys(log_send, ["backspace", "backspace"])
        adv, e1 = advance(one, two, thr, static)
        rec.update(box=list(w.box), line=[lx0, ly0, lx1, ly1], thr=thr, adv=adv, e1=e1,
                   static_cols=int(static.sum()))
        say(f"one character ends at {e1}, the advance is {adv} px ({int(static.sum())} columns dark with no text)")
        if not 4 <= adv <= 40 or e1 < 0:
            raise Stopped(f"the advance {adv} px / the first end {e1}: not a text line - nothing more typed")

        def cleared(what: str):
            tap_keys(log_send, [("ctrl", "a"), "backspace"])
            b = card.bright()
            e = ink_right(b, thr, static)
            if e > e1 - adv // 2:
                raise Stopped(f"after {what} the line still shows ink to x {e}: not empty")

        cleared("the learning")
        for i in range(holds):
            card.rows, card.armed = [], True
            time.sleep(0.3)
            ev, _ = hold("m", hold_s)
            keys = play([(t, k, up, "hold") for t, k, up in ev], log_send, stop=stop_now)
            time.sleep(0.9)
            card.armed = False
            rows = [r for r in card.rows if r[0] >= keys[0]["t"]]
            series.append(np.array(rows))
            times = char_times(rows, adv, e1)
            rep = repeat_of(times)
            rep["first_ms"] = round((times[0] - keys[0]["t"]) * 1000, 1) if times else None
            rep["max_ink"] = max((e for _, e in rows), default=-1)
            rep["ok"] = within(rep["delay_s"], ref_delay, 0.10) and within(rep["rate_hz"], ref_rate, 0.10)
            rec["holds"].append(rep)
            say(f"M held {hold_s:g} s ({i + 1}/{holds}): {rep['chars']} characters, the first {rep['first_ms']} ms "
                f"after the key; repeat delay {fmt(rep['delay_s'], 1000, 'ms')}, rate "
                f"{fmt(rep['rate_hz'], 1, 'a second')} -> {'within' if rep['ok'] else 'NOT within'} 10 % of this PC's")
            if not times:
                raise Stopped("M held showed no character: every key up")
            if rep["max_ink"] >= (lx1 - lx0) - 20:
                say("  the line reached the strip's end: Notepad wrapped or scrolled - maximize it, the count is short")
            cleared(f"M held ({i + 1})")
        for i in range(rolls):
            card.rows, card.armed = [], True
            time.sleep(0.3)
            ev, _ = roll(ROLL)
            keys = play([(t, k, up, "roll") for t, k, up in ev], log_send, stop=stop_now)
            time.sleep(0.8)
            card.armed = False
            rows = [r for r in card.rows if r[0] >= keys[0]["t"]]
            times = char_times(rows, adv, e1)
            b = card.bright()
            end = ink_right(b, thr, static)
            by_end = 1 + int(round((end - e1) / adv)) if end >= 0 else 0
            png = f"{stem}_roll{i + 1}.png"
            import cv2
            cv2.imwrite(png, cv2.resize(b, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
            r = {"chars": len(times), "by_end": by_end, "times_ms": [round((t - keys[0]["t"]) * 1000, 1)
                                                                       for t in times], "png": png}
            r["ok"] = r["chars"] == 4 and by_end == 4
            rec["rolls"].append(r)
            say(f"four keys rolled ({i + 1}/{rolls}): {r['chars']} characters by the steps, {by_end} by the line's end"
                f", at {r['times_ms']} ms -> {'4 of 4' if r['ok'] else 'NOT 4'}")
            if r["chars"] == 0:
                raise Stopped("the roll showed no character: every key up")
            cleared(f"the roll ({i + 1})")
        return 0
    except Stopped as e:
        rec["error"] = str(e)
        say(f"STOPPED: {e}")
        return 1
    except KeyboardInterrupt:
        rec["error"] = "Ctrl+C"
        say("stopped (Ctrl+C)")
        return 1
    finally:
        if board is not None:
            board.close()
            rec["board"] = board.stats()
            say(f"every key released; {board.stats()}")
        card.close()
        for i, s in enumerate(series):
            np.save(f"{stem}_hold{i + 1}.series.npy", s)
        Path(f"{stem}.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        say(f"-> {stem}.json")


def fmt(v, mul, unit):
    return "-" if v is None else f"{v * mul:.1f} {unit}"


# ------------------------------------------------------------------------------------------------ the game
def game(port: str, character: str, parts, say=print) -> int:
    from neuro.card.keys import KeyTap
    from neuro.profile import load
    roles = load(character).roles()
    attack, jump = roles["attack"], roles["jump"]
    items = [it for it in game_items(attack, jump) if it[0] in parts]
    events, marks = flatten(items)
    say(f"{character}: attack {attack}, jump {jump}; {len(items)} items, {length(events):.0f} s of keys")
    tap = KeyTap(say=say)
    end = time.perf_counter() + 2.0
    while tap.rec is None and time.perf_counter() < end:
        tap.poll()
        time.sleep(0.03)
    if tap.rec is None:
        say("no card recording heard: start `python -m neuro record --card` first - nothing sent")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    stem = OUT / f"game_{time.strftime('%Y%m%d_%H%M%S')}"
    rec = {"character": character, "attack": attack, "jump": jump, "recording": tap.rec.get("keys"),
           "t0": tap.rec.get("t0"), "marks": marks, "keys": [], "error": ""}
    board = open_board(port)
    send = sender(board)
    try:
        say("hands off: keys to the second PC's game (F8 here stops it)")
        beeps()
        rec["keys"] = play(events, send, stop=stop_now, note=lambda k, up, t: tap.note(ident(k), up, t),
                           idle=tap.poll)
        return 0
    except Stopped as e:
        rec["error"] = str(e)
        say(f"STOPPED: {e}")
        return 1
    except KeyboardInterrupt:
        rec["error"] = "Ctrl+C"
        say("stopped (Ctrl+C)")
        return 1
    finally:
        board.close()
        rec["board"] = board.stats()
        say(f"every key released; {board.stats()}")
        tap.poll()
        tap.close()
        for r in rec["keys"]:
            r["t_rec"] = round(r["t"] - (rec["t0"] or 0), 4)
        Path(f"{stem}.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        say(f"-> {stem}.json")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rate")
    r.add_argument("--seconds", type=float, default=20.0)
    n = sub.add_parser("notepad")
    n.add_argument("port")
    n.add_argument("--area", required=True, metavar="X,Y,W,H")
    n.add_argument("--holds", type=int, default=2)
    n.add_argument("--rolls", type=int, default=5)
    n.add_argument("--hold", type=float, default=3.0)
    n.add_argument("--width", type=int, default=1300, help="px of the text line read from the first character on: inside Notepad's text area (the game moves beyond it)")
    g = sub.add_parser("game")
    g.add_argument("port")
    g.add_argument("--character", default="Neuralz")
    g.add_argument("--parts", default="attack,walk,chord,both")
    a = ap.parse_args()
    import card_view
    card_view.u32.SetProcessDpiAwarenessContext(card_view.P(-4))
    card_view.k32.SetPriorityClass(card_view.k32.GetCurrentProcess(), card_view.HIGH)
    sys.setswitchinterval(0.0005)
    if a.cmd == "rate":
        card = Card(card_view.card_frames())
        try:
            time.sleep(1.0)
            if card.error():
                print(f"the card: {card.error()}")
                return 1
            r = read_rate(card, a.seconds)
            return 0 if RATE_OK[0] <= r <= RATE_OK[1] else 1
        finally:
            card.close()
    if a.cmd == "notepad":
        return notepad(a.port, tuple(map(int, a.area.split(","))), a.holds, a.rolls, a.hold, a.width)
    return game(a.port, a.character, set(a.parts.split(",")))


if __name__ == "__main__":
    sys.exit(main())
