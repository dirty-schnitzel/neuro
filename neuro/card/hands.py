"""Who types on the second PC (PLAN-card-hunt C1-C3): one object holds the board for `serve --card --arduino PORT`.

    hands = open_hands(port, tick_ms, out, say)    the board (leonardo.Leonardo; the port busy -> HandsError, nothing
                                                   pressed), the forwarder (forward.Forwarder, remote=True) and its
                                                   keyboard hook on a thread of THIS process (measurement 3: beside the
                                                   looks under 1 ms), board.jsonl in OUT
    hands.tick()                                   from the program's loop, once a look and in every wait: board.jsonl
                                                   written, a lost board told (once)
    hands.keys.pressed(name)                       the program's own keys, as LinkedKeys on the host
    hands.control()                                Print Screen (and the dashboard's `control`, once the channel has it)
    hands.run_keys(run, t0)                        a run's keys.jsonl and its looks' keys (the user's, through the board)
    hands.bot                                      the bot's way to the board: the hunt's Motor writes through it
                                                   (card/hunt.py) - only while the owner is `bot`
    hands.close()

THE OWNER of the keys: `bot`, `user` (the user's keyboard is forwarded) or `pc1` (nobody types on the second PC; the
keyboard is this PC's). `switch(new)` is the one way it changes, under the board's own lock (`Leonardo.keys`, which every
key write takes): the leaving owner is switched off - the user's held keys go up (`Forwarder.set_enabled(False)`), the
bot's go with the next command - then the board's all-up (`R`), then the new owner is switched on. The bot writes only
while the owner is `bot` (`BotKeys`), the forwarder only while it is `user` (its `enabled`); each asks under the same lock
as its write, so no key of one is written after the hand-over. Every command the board is told goes into board.jsonl with
who made it (`by`) and the owner at that moment; `check_board` reads "never both" from it. A process that dies takes the
hook with it (the keyboard is this PC's again) and the board's dead-man lets go 1 s later.

THE PROGRAM'S KEYS (C3): the hook notes F5 (record), F6 (rec stop; step 2d, C10), F7 (hunt), F8 (stop), F9 (mark), F10
(mode) and Print Screen (control) in every state. F5-F10 are swallowed while the owner is `user` (they would be typed on
the second PC), let through otherwise; a key's
key-up goes where its key-down went. Print Screen is swallowed always, as `neuro forward` does (this PC's Snipping Tool).
A held key's auto-repeat is one press. Outside a hunt, Control switches `user` <-> `pc1` (`neuro forward`'s switch).

A BOARD THAT DOES NOT ANSWER is asked again first (leonardo.py; 0.5 s): every key goes up, whose ever, the owner stays, no
key-down is written; board.jsonl says "asked again".

A LOST BOARD (a failed write, no answer): the forwarder lets every key through (forward.py's rule), the owner becomes
`pc1`, the program says so once; it is started again to use the board (no reconnect, decision 6).
"""
from __future__ import annotations

import json
import threading
import time
from collections import Counter, deque
from pathlib import Path

from ..forward import Forwarder, KeyHook
from ..runtime.keylog import KeyState
from .keys import KEEP_S, name_of

OWNERS = ("bot", "user", "pc1")
PROGRAM_VK = {0x74: "f5", 0x75: "f6", 0x76: "f7", 0x77: "f8", 0x78: "f9", 0x79: "f10", 0x2C: "printscreen"}
KINDS = {"f5": "rec_start", "f6": "rec_stop", "f7": "hunt", "f8": "stop", "f9": "mark", "f10": "mode",
         "printscreen": "control"}                                   # the dashboard's commands


class HandsError(Exception):
    """The board could not be opened: the reason, said to the user; nothing was pressed."""


class BoardLog:
    """board.jsonl: every command the board is told, who made it and the owner; each switch; the board's own news (a
    dead-man, a refusal, the loss). `note` from any thread (an append), `flush` from the program's loop. `path` None:
    the lines are kept in `kept` (tests)."""

    def __init__(self, path: Path | None, clock=time.perf_counter):
        self.clock, self.q, self.kept = clock, deque(), []
        self.path, self.f = (Path(path) if path else None), None
        self.tee = None                                              # also told every line (card/record.py CardTape)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.f = open(self.path, "a", encoding="utf-8")

    def note(self, d: dict) -> None:
        r = {"t": round(self.clock(), 6), **d}
        self.q.append(r)
        if self.tee is not None:
            self.tee(r)

    def flush(self) -> None:
        while self.q:
            r = self.q.popleft()
            if self.f is None:
                self.kept.append(r)
            else:
                self.f.write(json.dumps(r, separators=(",", ":")) + "\n")
        if self.f is not None:
            self.f.flush()

    def close(self) -> None:
        self.flush()
        if self.f is not None:
            self.f.close()
            self.f = None


def check_board(lines) -> dict:
    """board.jsonl's lines -> "never both": `overlaps` (a key down while another owner's key is down), `stale` (a key
    down by the bot or the user while not the owner), `no_all_up` (a key down after a switch before its all-up);
    `ok` when all three are empty. A dead-man and an all-up let go of everything."""
    out = {"overlaps": [], "stale": [], "no_all_up": [], "switches": 0, "downs": 0, "commands": 0}
    down: dict = {}
    owner, pending = None, None
    for r in lines:
        if "owner" in r and "op" not in r and "switch" not in r:
            owner = r["owner"]                                       # the header
        if "switch" in r:
            owner, pending = r["switch"][1], r
            out["switches"] += 1
            continue
        if r.get("board") == "deadman":
            down.clear()
            continue
        op = r.get("op")
        if op is None:
            continue
        out["commands"] += 1
        by = r.get("by", "")
        if op == "R":
            down.clear()
            pending = None
        elif op == "D":
            out["downs"] += 1
            if pending is not None:
                out["no_all_up"].append(r)
            if any(v for b, v in down.items() if b != by):
                out["overlaps"].append(r)
            if by in ("bot", "user") and by != owner:
                out["stale"].append(r)
            down.setdefault(by, set()).add(r["a"])
        elif op == "U":
            down.get(by, set()).discard(r["a"])
    out["held_at_end"] = {b: sorted(v) for b, v in down.items() if v}
    out["ok"] = not (out["overlaps"] or out["stale"] or out["no_all_up"])
    return out


class ProgramKeys:
    """The program's keys as the hook noted them, and the dashboard's commands for them: `pressed(name)` is True once per
    press, or for the command offered on this pass that stands for it (runner.LinkedKeys). `by_ui`: the last one was the
    dashboard's. `inject(name)`: a press from elsewhere (tests; the `control` command until the channel has it)."""

    def __init__(self, link=None):
        self.link, self.by_ui = link, False
        self._n, self._lock = Counter(), threading.Lock()

    def note(self, name: str) -> None:
        with self._lock:
            self._n[name] += 1

    inject = note

    def waiting(self, name: str) -> bool:
        """Has this key been pressed and nobody asked yet (any thread)."""
        return self._n[name] > 0

    def pressed(self, name: str) -> bool:
        with self._lock:
            key = self._n[name] > 0
            if key:
                self._n[name] -= 1
        ui = not key and self.link is not None and name in KINDS and self.link.take(KINDS[name])
        if key or ui:
            self.by_ui = not key
        return key or bool(ui)


class BotKeys:
    """The bot's way to the board: a key is written only while the owner is `bot`, asked under the board's lock, the
    lock the switch holds. Everything else of the board (`mark`, `stats`, `beat` ...) is the board's."""

    def __init__(self, hands: "Hands"):
        self.hands, self.refused = hands, 0

    def __getattr__(self, name):
        return getattr(self.hands.leo, name)

    @property
    def ok(self) -> bool:
        return self.hands.leo.ok

    @property
    def own_beat(self) -> bool:
        """Who feeds the board's dead-man (the Motor sets it: motor._beats) - the board's own flag."""
        return self.hands.leo.own_beat

    @own_beat.setter
    def own_beat(self, on: bool) -> None:
        self.hands.leo.own_beat = on

    def mine(self) -> bool:
        return self.hands.owner == "bot"

    def send(self, key: str, up: bool) -> bool:
        leo = self.hands.leo
        with leo.keys:
            if not self.mine():
                self.refused += 1
                return False
            leo.send(key, up)
            return True

    def release_all(self) -> None:
        leo = self.hands.leo
        with leo.keys:
            if self.mine():
                leo.release_all()


class Notes:
    """The forwarder's tap: every key event the board is told to make for the user (`note`, on the hook's thread: an
    append). A run takes them (`RunKeys`); with no run, those older than `KEEP_S` go."""

    def __init__(self):
        self.q: deque = deque()
        self.reading = False                                         # a run takes them: none go

    def note(self, key: tuple, up: bool, t: float, why: str = "") -> None:
        self.q.append((t, key, up, why))

    def trim(self, now: float) -> None:
        while not self.reading and self.q and now - self.q[0][0] > KEEP_S:
            self.q.popleft()


class RunKeys:
    """A run's keys.jsonl from the forwarder's notes, in this process (what card/keys.py's KeyTap writes for `neuro
    forward`): `read()` -> the key events since the last call, as the perceiver takes them; `end(t)` closes the keys still
    down, writes keys.json -> its counts."""

    def __init__(self, notes: Notes, out: Path, t0: float, by: str = "serve --card --arduino"):
        self.notes, self.t0, self.by = notes, t0, by
        self.keys = Path(out) / "keys.jsonl"
        self.keys.parent.mkdir(parents=True, exist_ok=True)
        self.f = open(self.keys, "a", buffering=1, encoding="utf-8")
        self.state, self.n = KeyState(), 0
        while notes.q and notes.q[0][0] < t0:
            notes.q.popleft()
        notes.reading = True

    def heard(self) -> bool:
        return True

    def read(self) -> list:
        out = []
        while self.notes.q and self.f is not None:
            t, key, up, why = self.notes.q.popleft()
            name = name_of(key)
            if not self.state.feed(name, up, True):
                continue
            rec = {"t": round(t - self.t0, 4), "key": name, "down": not up}
            self.f.write(json.dumps({**rec, **({why: True} if why else {})}) + "\n")
            self.n += 1
            out.append(rec)
        return out

    def end(self, t_end: float) -> dict:
        self.read()
        held = sorted(self.state.down)
        for name in held:
            self.f.write(json.dumps({"t": round(t_end - self.t0, 4), "key": name, "down": False, "end": True}) + "\n")
        self.f.close()
        self.f = None
        self.notes.reading = False
        got = {"by": self.by, "lines": self.n + len(held), "held_at_end": held}
        (self.keys.parent / "keys.json").write_text(json.dumps(got), encoding="utf-8")
        return got

    def close(self) -> None:
        self.notes.reading = False
        if self.f is not None:
            self.f.close()
            self.f = None


class Hands:
    """The module's text. `leo`: the board (leonardo.Leonardo); `log`: BoardLog; `signal(on)`: sounds a switch between
    `user` and `pc1` (the user looks at the other PC; None: silent); `on_owner(owner)`: told every change (the dashboard's
    `about`)."""

    def __init__(self, leo, log: BoardLog, say=print, owner: str = "user", clock=time.perf_counter, signal="beep",
                 on_owner=None):
        if owner not in OWNERS:
            raise ValueError(f"owner {owner!r}: one of {OWNERS}")
        self.leo, self.log, self.say, self.clock, self.on_owner = leo, log, say, clock, on_owner
        self.signal = _beeps if signal == "beep" else signal
        self.owner, self.lost = owner, False
        self.fwd = Forwarder(leo, clock=clock, remote=True)
        self.fwd.enabled = owner == "user"
        self.notes = Notes()
        self.fwd.tap = self.notes
        self.keys = ProgramKeys()
        self.bot = BotKeys(self)
        self.hook = KeyHook(self.fwd, say=say, program=self._program_key)
        self._down, self._swallowed = set(), set()
        self.typed = 0                                               # the key-downs of this PC's keyboard that are no program key's of a hunt's: F5 / F6 count
        reset, drop, doubt = leo.on_reset, leo.on_drop, leo.on_doubt            # (the forwarder's: the board's news logged too)
        leo.on_reset = lambda: (reset(), log.note({"board": "deadman"}))
        leo.on_doubt = lambda: (doubt(), log.note({"board": "asked again"}))
        leo.on_drop = lambda code, up: (drop(code, up), log.note({"board": "refused", "a": code, "up": up}))
        leo.on_write = self._wrote
        log.note({"t0": clock(), "epoch": time.time(), "port": getattr(leo, "port", ""), "owner": owner})

    def _wrote(self, op: str, a: int, by: str) -> None:
        self.log.note({"op": op, "a": a, "by": by, "owner": self.owner})

    # ---- the owner
    def switch(self, new: str, why: str = "") -> bool:
        """The owner becomes `new` (the module's text); False when it already is."""
        if new not in OWNERS:
            raise ValueError(f"owner {new!r}: one of {OWNERS}")
        with self.leo.keys:
            old = self.owner
            if new == old:
                return False
            self.log.note({"switch": [old, new], "why": why})
            if old == "user":
                self.fwd.set_enabled(False)                         # the user's held keys up, one by one
            self.leo.all_up("switch")                                # (the bot's keys go with it)
            self.owner = new
            if new == "user":
                self.fwd.set_enabled(True)
        if self.on_owner is not None:
            self.on_owner(new)
        return True

    def control(self) -> None:
        """Control outside a hunt: `user` <-> `pc1`, said and sounded."""
        if self.lost:
            self.say(f"Control: the board is lost ({self.leo.error}) - your keyboard is this PC's; start the program "
                     f"again to use it")
            return
        new = "pc1" if self.owner == "user" else "user"
        self.switch(new, "control")
        self.say("keys -> the second PC: your typing goes into the game (Print Screen = back to this PC)" if new == "user"
                 else "keys -> this PC: your typing stays here (Print Screen = to the second PC again)")
        if self.signal is not None:
            threading.Thread(target=self.signal, args=(new == "user",), daemon=True).start()

    # ---- the hook's side
    def _program_key(self, vk: int, up: bool):
        """KeyHook's `program`: True / False = swallow / let through, None = not the program's key."""
        name = PROGRAM_VK.get(vk)
        if name is None:
            self.typed += not up
            return None
        if up:
            self._down.discard(name)
            if name in self._swallowed:
                self._swallowed.discard(name)
                return True
            return False
        if name not in self._down:                                   # (a held key's auto-repeat is no new press)
            self._down.add(name)
            self.keys.note(name)
            self.typed += name in ("f5", "f6")
            if name == "printscreen" or self.owner == "user":
                self._swallowed.add(name)
            else:
                self._swallowed.discard(name)
        return name in self._swallowed

    def start(self) -> "Hands":
        self.hook.start()
        if self.hook.error:
            raise HandsError(f"the keyboard hook: {self.hook.error}")
        return self

    # ---- the program's loop
    def tick(self) -> None:
        if not self.lost and not self.leo.ok:
            self.lost = True
            with self.leo.keys:
                old, self.owner = self.owner, "pc1"
                self.fwd.enabled = False
            self.log.note({"board": "lost", "why": self.leo.error, "switch": [old, "pc1"]})
            self.say(f"THE BOARD IS LOST ({self.leo.error}): your keyboard is this PC's again; nothing more is typed on "
                     f"the second PC - start the program again to use the board")
            if self.on_owner is not None:
                self.on_owner("pc1")
        self.notes.trim(self.clock())
        self.log.flush()

    def run_keys(self, run: Path, t0: float) -> RunKeys:
        return RunKeys(self.notes, run, t0)

    def lines(self) -> list:
        """What the board and the hook did: the closing lines of the program's log."""
        slow = [lag for _, lag in self.hook.slow]
        return [self.fwd.stats(),
                f"the hook: {self.hook.events} key events, the longest wait {self.hook.lag_max} ms, "
                f"{len(slow)} of 50 ms or more, {sum(x > 100 for x in slow)} over 100 ms"
                + (f"; error {self.hook.error}" if self.hook.error else ""),
                self.leo.stats() + (f"; the bot's keys refused (not its turn) {self.bot.refused}" if self.bot.refused
                                    else "")]

    def close(self, keep_log: bool = False) -> None:
        """The hook out (the user's held keys up), the board let go and closed; board.jsonl too unless `keep_log` (the
        program's closing lines still to come: `log.close()` then)."""
        self.hook.stop()
        self.leo.close()
        self.log.flush() if keep_log else self.log.close()


def _beeps(on: bool) -> None:
    import winsound
    for f in ((700, 1100) if on else (1100, 700)):
        winsound.Beep(f, 90)


def open_hands(port: str, tick_ms: float, out: Path, say=print, owner: str = "user", on_owner=None) -> Hands:
    """The board on `port`, the forwarder, its hook started; board.jsonl in `out`. -> Hands, or HandsError (said why;
    nothing pressed)."""
    import ctypes
    from datetime import datetime

    from ..leonardo import Leonardo
    if not ctypes.windll.shell32.IsUserAnAdmin():
        say("note: not elevated - while an elevated window of this PC is in front, its keys are not forwarded")
    try:
        leo = Leonardo(port, tick_ms=tick_ms, say=say)
    except Exception as e:                                            # noqa: BLE001 - the reason is the message
        if "PermissionError" in repr(e) or "Access is denied" in str(e):
            raise HandsError(f"--arduino {port}: the port is BUSY - another program holds it (`neuro forward`?): close "
                             f"it first; nothing was pressed ({e})") from e
        raise HandsError(f"--arduino {port}: {e}") from e
    log = BoardLog(Path(out) / f"{datetime.now():%Y%m%d_%H%M%S}_board.jsonl")
    hands = Hands(leo, log, say, owner=owner, on_owner=on_owner)
    try:
        return hands.start()
    except HandsError:
        leo.close()
        log.close()
        raise
