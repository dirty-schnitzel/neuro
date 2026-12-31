"""After a pause of P seconds with no key, which single key taps reach the second PC? (PLAN-second-pc, "The delay over
an hour, and the false starts" (2026-12-17), next step (1); PLAN-motor M4's lost-key check.)

    python tools/hw/lost_key.py PORT --area X,Y,W,H [--pauses 180,60,30,10,180,180] [--taps 5] [--gap 1.5]
                                [--hold 0.07] [--see 1.0] [--closed] [--settle 1.0] [--out DIR] [--label NAME]

The user's part: an EMPTY Notepad in front on the second PC, its caret in it; the second PC's screen saver and display
sleep off for longer than the longest pause; nobody types on either PC. It types nothing but M and Backspace.

How it runs (one clock, time.perf_counter):
- The card's reader is opened first (no key is sent if it gives no picture), then the board's link (`delay.Board`, a
  `neuro.leonardo.Leonardo` that keeps every key command's answer). Both stay open for the whole run, as the bot keeps
  them. `--closed`: the serial port is closed after each block of taps and opened again `--settle` s before the
  pause's end (the case of 2026-12-17, where every start was a new process).
- The start learns the character as `delay.py keys` does (`delay.Watch.look` / `follow`: the pixels that are darker
  with the character than without it in EVERY frame of two 1.2 s looks each way, so Notepad's blinking caret, which
  is dark in some frames and bright in others, never counts; `--area` limits them to where the character appears,
  because Notepad's title (the "*") and status bar ("Col 2") follow the key too). Unlike delay.py, it first checks the
  very first M alone: no pixel follows it = "the run's first key, after an unknown pause: lost", no Backspace for it,
  and the start is tried again, up to 3 times.
- Then for each pause P, in order: nothing is typed for P s (counted from the last key-up), then `--taps` single
  taps `--gap` s apart. CHANGED from "5 Ms, then a Backspace for each M that showed": the learned pixels are the
  FIRST character's place only, so a second M beside it could not be seen. Each tap is therefore the key that
  toggles what is on the screen now - M when the text is empty, Backspace when the M is there (delay.py's own rule):
  every tap is visible, a lost M is followed by another M, and a Backspace is only ever sent for an M that showed.
  The block ends with one Backspace if an M is still there, and the text must read empty before the next pause.
- A tap "showed" when the followed pixels pass half-way from their learned "without" to their "with" value (delay.py's
  test) in a card frame within `--see` s of the key-down being written; its delay = that frame's arrival - the
  key-down command's write. Not within `--see` s = lost; if it shows later, before the next tap, it is recorded as
  `late_ms` (and still counted lost). The board's answers (status, ms after the write) are kept for the down and the
  up: status 0 only means the board got the command over the serial wire - the firmware answers 0 even when its
  USB send failed (logi_hid.cpp drops USB_Send's result) - so it never makes a tap "seen".

What the link sends during a pause, read from the code: `Leonardo`'s own thread writes a heartbeat `H` whenever no
command was written for 0.25 s (it looks every 0.125 s): about 4 a second over the serial wire, each answered. The
firmware's `H` only renews its dead-man clock and answers on Serial1 (leonardo_hid.ino `handle`): NO USB traffic to
the second PC. Its dead-man makes a USB report only when a key is down, and none is during a pause. The commands that
DO make a USB keyboard report are D / U and `R` (release everything sends an all-up report even when nothing is
down): the link's start (`R`, `T`) and its close (`R`, `T`) each send one. So in `--closed` mode the reopen's `R` is
a USB report `--settle` s before the first tap; the JSON keeps, per block, the time from the last USB report to the
first tap (`usb_quiet_s`) beside the time from the last key (`pause_s`).

Ctrl+C or any error: the board releases everything and closes its port, and what was measured is still written.
Outputs: OUT/<label>_<start>.json (every tap, the start's tries, the blocks) and .series.npy (every card frame's
arrival and the followed pixels' value, 0 = without, 1 = with). Prints the expected run time first and a table at
the end. OUT = F:\\dev\\maple-corpus\\work\\utility-plan\\m4-amend\\lost_key.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
sys.path.append(str(HERE.parent.parent))
import card_view  # noqa: E402
from delay import BACKSPACE, M, Board, CardWatch  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\lost_key")
NAME = {M: "M", BACKSPACE: "Backspace"}


class Card(CardWatch):
    """delay.py's card watch, with the frames' arrival counted (the card's rate: 61.3 a second = replug its USB)."""

    def __init__(self, frames, area=None):
        self.count, self.first, self.newest = 0, None, None
        super().__init__(frames)
        self.area = tuple(area) if area else None

    def _tap(self, n, t, f):
        self.count += 1
        self.first = t if self.first is None else self.first
        self.newest = t
        super()._tap(n, t, f)

    def fps(self):
        return None if self.count < 2 else (self.count - 1) / (self.newest - self.first)


def changed(off, on, area) -> int:
    """How many pixels follow the key between two looks (lo, hi) without and with it: delay.Watch.follow's test."""
    if off[0] is None or on[0] is None:
        return 0
    dark = on[1].astype(int) < off[0].astype(int) - 40
    light = on[0].astype(int) > off[1].astype(int) + 40
    if area:
        x, y, w, h = area
        dark, light = dark[y:y + h, x:x + w], light[y:y + h, x:x + w]
    return int(max(dark.sum(), light.sum()))


class Run:
    look_s, settle_s, card_wait_s, rate_s, tries = 1.2, 0.4, 5.0, 2.0, 3

    def __init__(self, open_board, frames, pauses, taps=5, gap=1.5, hold=0.07, see=1.0, closed=False, settle=1.0,
                 area=None, say=print):
        if gap < see + hold + 0.05:
            raise ValueError(f"--gap {gap:g} must be longer than --see + --hold")
        self.open_board, self.frames, self.pauses = open_board, frames, list(pauses)
        self.taps, self.gap, self.hold, self.see = taps, gap, hold, see
        self.closed, self.settle, self.area, self.say = closed, settle, area, say
        self.board = self.watch = None
        self.starts, self.blocks, self.boards = [], [], []
        self.error, self.opens, self.closes = "", 0, 0
        self.last_key = self.last_usb = None           # the last key-up written; the last command making a USB report
        self.started = time.strftime("%Y%m%d_%H%M%S")

    # ---- the link ----------------------------------------------------------------------------------------
    def _open(self):
        t = time.perf_counter()
        self.board = self.open_board()                 # writes R (a USB all-up report) and T
        self.opens += 1
        self.last_usb = t
        return t

    def _close_board(self):
        if self.board is None:
            return
        b, self.board = self.board, None
        try:
            b.close()                                  # release-all (R: a USB report), then the port
        finally:
            self.closes += 1
            self.last_usb = time.perf_counter()
            self.boards.append(b.stats())

    def _check(self):
        if self.watch.error:
            raise RuntimeError(f"the card: {self.watch.error}")
        if self.board is not None and not self.board.ok:
            raise RuntimeError(f"the board's link is lost: {self.board.error}")

    def _idle_until(self, t):
        """Nothing typed until `t`; the card and the link are checked on the way."""
        while True:
            left = t - time.perf_counter()
            if left <= 0:
                return
            time.sleep(min(left, 0.1))
            self._check()

    # ---- one tap -----------------------------------------------------------------------------------------
    def _press(self, code, purpose, into, follow=True):
        """One tap: down, `hold` s, up, its row put in `into` at once. With `follow`: waits up to `see` s for the
        picture, then out to `gap`."""
        w, b = self.watch, self.board
        n, k = len(w.changes), len(b.keylog)
        t0 = time.perf_counter()
        b.send_code(code, False)
        while time.perf_counter() < t0 + self.hold:
            time.sleep(0.001)
        b.send_code(code, True)
        self.last_key = self.last_usb = time.perf_counter()
        row = {"purpose": purpose, "key": NAME[code], "t_cmd": t0, "seen": None, "seen_ms": None, "late_ms": None,
               "changes": None, "_board": b, "_from": k, "_code": code}
        into.append(row)
        if follow:
            want = code == M
            while len(w.changes) <= n and time.perf_counter() - t0 < self.see and not w.error:
                time.sleep(0.002)
            c = w.changes[n] if len(w.changes) > n else None
            row["seen"] = bool(c and c[2] == want)
            row["_change"] = c
            self._idle_until(t0 + self.gap)
            row["changes"] = len(w.changes) - n
            if not row["seen"] and len(w.changes) > n and w.changes[n][2] == want:
                row["_late"] = w.changes[n]
        return row

    @staticmethod
    def _answers(row):
        """The board's answers to the tap's down and up (status, ms after the write); the delay to the picture."""
        b, k, code = row.pop("_board"), row.pop("_from"), row.pop("_code")
        ch, late = row.pop("_change", None), row.pop("_late", None)
        for up in (False, True):
            got = next((e for e in b.keylog[k:] if e[0] == code and e[1] == up and e[2] >= row["t_cmd"] - 0.001), None)
            tag = "up" if up else "down"
            row[f"{tag}_written"] = got[2] if got else None
            row[f"{tag}_status"] = got[4] if got else None
            row[f"{tag}_answer_ms"] = round((got[3] - got[2]) * 1000, 2) if got else None
        t_down = row["down_written"] if row["down_written"] is not None else row["t_cmd"]
        if row["seen"] and ch:
            row["seen_ms"] = round((ch[0] - t_down) * 1000, 1)
        if late:
            row["late_ms"] = round((late[0] - t_down) * 1000, 1)
        return row

    # ---- the start ---------------------------------------------------------------------------------------
    def _learn(self) -> bool:
        w = self.watch
        for attempt in range(1, self.tries + 1):
            off0 = w.look(self.look_s, self.settle_s)
            row = self._press(M, "start", self.starts, follow=False)
            on0 = w.look(self.look_s, self.settle_s)
            px = changed(off0, on0, self.area)
            row.update(attempt=attempt, pixels=px, seen=px >= 6)
            row["note"] = ("the run's first key, after an unknown pause" if attempt == 1 else "the start again") + \
                (": seen" if row["seen"] else ": lost")
            self.say(f"start {attempt}: the first M {'showed' if row['seen'] else 'did NOT show'} ({px} pixels)")
            if not row["seen"]:
                self._check()
                continue
            self._press(BACKSPACE, "start", self.starts, follow=False)
            off1 = w.look(self.look_s, self.settle_s)
            self._press(M, "start", self.starts, follow=False)
            on1 = w.look(self.look_s, self.settle_s)
            self._press(BACKSPACE, "start", self.starts, follow=False)
            time.sleep(0.5)
            why = w.follow([off0, off1], [on0, on1])
            if why:
                self.error = (f"learning the character: {why}" + (" - is --area where the character appears, and "
                              "nothing else in it?" if "not one character" in why else ""))
                return False
            time.sleep(0.5)
            if w.state:
                self.error = "after the start the text is not empty (a Backspace lost?): Notepad must be emptied"
                return False
            self.say(f"the character learned: box {w.box}, {int(w.mask.sum())} pixels")
            return True
        self.error = (f"the first M did not show in {self.tries} tries: an empty Notepad in front on the second PC, "
                      f"its caret in it, and --area where the character appears?")
        return False

    # ---- one pause and its taps ----------------------------------------------------------------------------
    def _block(self, i, p):
        w = self.watch
        blk = {"index": i, "pause_s_asked": p, "closed": self.closed, "reopened_t": None, "taps": [],
               "cleanup": [], "empty_before": not w.state}
        self.blocks.append(blk)
        if self.closed:
            self._close_board()
        end = self.last_key + p
        if self.closed:
            self._idle_until(end - self.settle)
            blk["reopened_t"] = self._open()
        self._idle_until(end)
        blk["value_before"] = round(float(w.series[-1][2]), 3) if w.series else None
        last_key, last_usb = self.last_key, self.last_usb
        for k in range(self.taps):
            row = self._press(M if not w.state else BACKSPACE, "tap", blk["taps"])
            row["tap"] = k + 1
            if k == 0:
                row["pause_s"] = round(row["t_cmd"] - last_key, 3)
                row["usb_quiet_s"] = round(row["t_cmd"] - last_usb, 3)
        for _ in range(2):                             # the text emptied again (a second try if a Backspace is lost)
            if not w.state:
                break
            self._press(BACKSPACE, "cleanup", blk["cleanup"])
        blk["empty_after"] = not w.state
        if w.state:
            raise RuntimeError("the text is not empty after the block's Backspaces: stopped")

    # ---- the whole run -------------------------------------------------------------------------------------
    def run(self) -> dict:
        t_begin = time.perf_counter()
        try:
            self.watch = Card(self.frames, self.area)
            end = time.perf_counter() + self.card_wait_s
            while self.watch.count == 0 and not self.watch.error and time.perf_counter() < end:
                time.sleep(0.01)
            if self.watch.count == 0:
                raise RuntimeError(f"no picture from the card in {self.card_wait_s:g} s "
                                   f"({self.watch.error or 'no error given'}): held by another program?")
            time.sleep(self.rate_s)
            fps = self.watch.fps()
            self.say(f"the card: {fps:.2f} frames a second" + ("" if fps and abs(fps - 60) < 0.5 else
                                                               " - NOT 60: replug the card's USB cable first"))
            self._open()
            if self._learn():
                for i, p in enumerate(self.pauses):
                    self.say(f"pause {i + 1} of {len(self.pauses)}: {p:g} s with no key ...")
                    self._block(i, p)
                    self.say("  " + row_line(self.blocks[-1]))
        except KeyboardInterrupt:
            self.error = "stopped by Ctrl+C"
        except Exception as e:                         # noqa: BLE001 - written into the result
            self.error = f"{type(e).__name__}: {e}"
        finally:
            try:
                self._close_board()
            finally:
                if self.watch is not None:
                    self.watch.close()
        for r in self.starts:
            if "_board" in r:
                self._answers(r)
        for blk in self.blocks:
            for r in blk["taps"] + blk["cleanup"]:
                if "_board" in r:
                    self._answers(r)
        return {"tool": "lost_key", "started": self.started, "error": self.error,
                "seconds": round(time.perf_counter() - t_begin, 1),
                "args": {"pauses": self.pauses, "taps": self.taps, "gap": self.gap, "hold": self.hold,
                         "see": self.see, "closed": self.closed, "settle": self.settle, "area": self.area},
                "card": {"frames": self.watch.count if self.watch else 0,
                         "fps": round(self.watch.fps(), 3) if self.watch and self.watch.fps() else None,
                         "box": self.watch.box if self.watch else None},
                "opens": self.opens, "closes": self.closes, "board": self.boards,
                "starts": self.starts, "blocks": self.blocks}


# ------------------------------------------------------------------------------------------------- the outputs
def symbol(row) -> str:
    if not row["seen"]:
        return "-" if row.get("late_ms") is None else "~"
    return "M" if row["key"] == "M" else "B"


def row_line(blk) -> str:
    taps = blk["taps"]
    syms = " ".join(symbol(r) for r in taps)
    ms = ", ".join("-" if r["seen_ms"] is None and r.get("late_ms") is None else
                   (f"{r['seen_ms']:.0f}" if r["seen_ms"] is not None else f"late {r['late_ms']:.0f}") for r in taps)
    return f"{blk['pause_s_asked']:6g} s   {syms:<{2 * max(len(taps), 1)}}  ms: {ms}"


def table(res) -> str:
    out = ["start: " + ", ".join(f"try {r['attempt']} {'seen' if r['seen'] else 'LOST'}"
                                  for r in res["starts"] if "attempt" in r)]
    out.append("pause      taps (M / B = shown, - = lost, ~ = shown after --see)   key-down written -> card frame")
    for blk in res["blocks"]:
        if blk.get("taps"):
            first = blk["taps"][0]
            bad = [r for r in blk["taps"] + blk["cleanup"] if r.get("down_status") or r.get("up_status")]
            out.append(row_line(blk) + f"   (pause {first.get('pause_s')} s, USB quiet {first.get('usb_quiet_s')} s"
                       + (f", {len(bad)} refused" if bad else "") + ")")
    lost0 = [r for blk in res["blocks"] for r in blk["taps"] if not r["seen"] and r["down_status"] == 0]
    out.append(f"taps the board answered 0 (done) that did not show: {len(lost0)}")
    if res["error"]:
        out.append(f"ERROR: {res['error']}")
    return "\n".join(out)


def save(res, out: Path, label: str, series=None) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    stem = out / f"{label}_{res['started']}"
    Path(f"{stem}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    if series is not None:
        np.save(f"{stem}.series.npy", np.array(series, dtype=np.float64))
    return Path(f"{stem}.json")


def expected_s(pauses, taps, gap, look_s=Run.look_s, settle_s=Run.settle_s) -> float:
    """The card's check, the start (4 looks), and per pause: the pause, the taps and at most one Backspace."""
    return 2.5 + 4 * (look_s + settle_s) + 1.2 + sum(pauses) + len(pauses) * (taps + (taps % 2)) * gap


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("port", help="the USB-to-TTL adapter's port (COM8 on 2026-12-17)")
    ap.add_argument("--area", required=True, metavar="X,Y,W,H",
                    help="where in the card's 1920x1080 picture the character appears (2026-12-17: 529,243,40,20)")
    ap.add_argument("--pauses", default="180,60,30,10,180,180", help="seconds with no key before each block")
    ap.add_argument("--taps", type=int, default=5)
    ap.add_argument("--gap", type=float, default=1.5, help="seconds from one tap's key-down to the next")
    ap.add_argument("--hold", type=float, default=0.07, help="seconds each key is held")
    ap.add_argument("--see", type=float, default=1.0, help="a tap not shown within this many seconds = lost")
    ap.add_argument("--closed", action="store_true", help="the serial port closed during each pause")
    ap.add_argument("--settle", type=float, default=1.0, help="--closed: the port reopened this long before the taps")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--label", default="")
    a = ap.parse_args(argv)
    pauses = [float(v) for v in a.pauses.split(",") if v.strip()]
    area = tuple(int(v) for v in a.area.split(","))
    label = a.label or ("closed" if a.closed else "open")
    run = Run(lambda: Board(a.port), card_view.card_frames(), pauses, a.taps, a.gap, a.hold, a.see, a.closed,
              a.settle, area)
    est = expected_s(pauses, a.taps, a.gap)
    print(f"lost_key on {a.port}{' (port closed in the pauses)' if a.closed else ''}: pauses {a.pauses}, "
          f"{a.taps} taps {a.gap:g} s apart - about {est / 60:.1f} min ({est:.0f} s). An EMPTY Notepad in front on the "
          f"second PC; hands off both keyboards. Ctrl+C stops (everything is released).", flush=True)
    card_view.k32.SetPriorityClass(card_view.k32.GetCurrentProcess(), card_view.HIGH)
    sys.setswitchinterval(0.0005)
    res = run.run()
    path = save(res, a.out, label, run.watch.series if run.watch else None)
    print(table(res))
    for s in res["board"]:
        print(s)
    print(path)
    return 1 if res["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
