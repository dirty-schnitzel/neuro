"""The bot's side of the dashboard (PLAN-dashboard.md D1, D4): what serve, record and the hunt loop call. `Link()` with
no publisher is OFF - every call returns at once, the programs run as without it - and a link whose blocks fail turns
itself off and says so once: the dashboard never ends a hunt.

    link = open_link("serve", say)      the blocks taken (another program has them: said, and off)
    link.phase("hunting", False)        what the program is doing, and whether every key of its own is up. A stretch
    with link.during("siren"): ...      that does not poll is announced BEFORE it begins, its keys already released
    link.poll()                         once a pass of every loop: the heartbeat, the commands
    link.take("stop")                   is THIS command asked for on this pass?
    link.log(line)                      a `say` line into the ring
    link.tick(...)                      a hunt's tick: the picture when a dashboard wants it, then the snapshot
    link.look(...)                      a card look's snapshot (`serve --card --observe`; its picture: card/share.py)

THE COMMANDS ARE OFFERED ONE A PASS, in the order they were written, as one press of the key they stand for
(runner.py `LinkedKeys`): the pass's own branches take it or not. Nobody took it -> it is dropped and said ("stop
ignored: not while the bot is at 'idle'"): a Stop clicked between hunts must not end the next one. An `abort` goes
before everything that waits, and what waited before it is dropped. THE ACK is written when a command is taken or
dropped; AN ABORT'S when every key is up (the next `phase(..., keys_up=True)`) - at once where they are up already.

THE SNAPSHOT (`snapshot`) is made of a tick's record - the same values that go into ticks.jsonl, so that a finished run
replays into the same blocks (tools/dash/replay.py calls the same function). `timings.parts.publish` = what this module
cost since the tick before it (log lines, polls, the picture, the snapshot): a tick's own cost is not known while its
record is written, so each record carries the one before.
"""
import json
import time
from collections import deque
from contextlib import contextmanager

from .channel import PREFIX, Publisher, Taken, pack_status

UI_LABEL = "ui-recording"               # the label of a recording the dashboard's button started


def snapshot(n: int, t: float, mode: str, hud: dict, timings: dict, where: dict, flags=()) -> dict:
    """The dashboard's view of one tick. `hud`: hp, hp_max, mp, mp_max; `timings`: the record's; `where`: the hunt's
    number, the map, its name, the character; a card program's also `t0`, its run's t = 0 on perf_counter: t0 +
    `arrival` (a hunt's look; an observing one: + t) = when the look's frame arrived. `draw`: the bot's boxes (draw.py)."""
    tr = timings.get("track") or {}
    return {"tick": n, "t": round(t, 4), **where, "mode": mode, "hud": hud,
            "us": tr.get("us"), "x_cast": tr.get("x_cast"), "mobs": len(tr.get("mobs") or ()),
            "ms": {k: timings.get(k + "_ms") for k in ("grab", "perceive", "brain", "total", "gap")},
            "parts": timings.get("parts"), "serve": timings.get("serve"), "exp": timings.get("exp"),
            "keys": timings.get("keys") or [], "down": timings.get("down") or [], "paused": timings.get("paused"),
            "flags": list(flags), "u": timings.get("u"),
            "arrival": timings.get("arrival"), "draw": timings.get("draw")}


def look_snapshot(n: int, t: float, hud: dict, timings: dict, where: dict, flags=()) -> dict:
    """The dashboard's view of one look of `serve --card --observe` (D6; neuro/card/live.py's record of it): no brain,
    so no `u`, EXP or serve's state; the look's work (the window's cut + observe, `tick_ms`) is the perception's part and
    the whole; the user's keys as `neuro forward` wrote them, in the Motor's form."""
    ms = timings.get("tick_ms")
    return {"tick": n, "t": round(t, 4), **where, "mode": "OBSERVE", "hud": hud, "us": None, "x_cast": None,
            "mobs": timings.get("mobs"),
            "ms": {"grab": None, "perceive": ms, "brain": None, "total": ms, "gap": timings.get("gap_ms")},
            "parts": timings.get("parts"), "serve": None, "exp": None, "keys": timings.get("keys") or [],
            "down": timings.get("down") or [], "paused": None, "flags": list(flags), "u": None,
            "arrival": timings.get("arrival"), "draw": timings.get("draw")}


def _safe(fn=None, *, apart: bool = False):
    """A call into the blocks: off -> nothing; an error -> off, said once; its time is the publisher's (`apart`: not
    counted - a card program's reader thread, whose copy is no part of a look)."""
    if fn is None:
        return lambda f: _safe(f, apart=apart)

    def call(self, *a, **k):
        if self.pub is None:
            return None
        t = time.perf_counter()
        try:
            return fn(self, *a, **k)
        except Exception as e:                               # noqa: BLE001 - the dashboard never ends a hunt
            self.pub, pub = None, self.pub
            try:
                pub.close()
            except Exception:                                # noqa: BLE001
                pass
            self.say(f"the dashboard's channel FAILED ({type(e).__name__}: {e}): the bot goes on without it")
            return None
        finally:
            if not apart:
                self._spent += time.perf_counter() - t
    call.__doc__ = fn.__doc__
    return call


class Link:
    def __init__(self, pub: Publisher | None = None, program: str = "serve", say=print):
        self.pub, self.program, self.say = pub, program, say
        self.name, self.keys_up, self.rec, self.mode = "none", True, False, "auto"
        self._word, self._about = None, {}
        self._queue, self._offer, self._abort = deque(), None, None
        self._spent, self._owed = 0.0, []
        self.where = {}                 # the hunt's part of every snapshot
        self.flagged = 0                # FLAGs so far in this program
        self.offered = 0                # the dashboard's buttons pressed so far, whoever takes them (an exit is called off by any: runtime/exit_game.py)

    @property
    def on(self) -> bool:
        return self.pub is not None

    @property
    def seen_by(self) -> int:
        """0: no dashboard is watching; 1: one is; 2: and it asks for the picture."""
        return 0 if self.pub is None else int(self.pub.watched) + int(self.pub.want_frame)

    def state(self) -> dict:
        """serve's part of a tick's record."""
        return {"mode": self.mode, "rec": self.rec, "dash": self.seen_by}

    # ---- what the program is doing
    def phase(self, name: str, keys_up: bool) -> None:
        self.name, self.keys_up = name, keys_up
        self._status()
        if keys_up and self._abort is not None:              # an abort is done when the keys are up
            cmd, self._abort = self._abort, None
            self._ack(cmd)

    @contextmanager
    def during(self, name: str):
        """A stretch with every key up that ends where it began."""
        was = self.name, self.keys_up
        self.phase(name, True)
        try:
            yield
        finally:
            self.phase(*was)

    def set(self, rec: bool | None = None, mode: str | None = None) -> None:
        """A recording runs or not; F10's mode."""
        rec, mode = self.rec if rec is None else bool(rec), mode or self.mode
        if (rec, mode) != (self.rec, self.mode):
            self.rec, self.mode = rec, mode
            self._status()

    @_safe
    def _status(self) -> None:
        word = pack_status(self.program, self.name, self.keys_up, self.rec, self.mode)
        if word != self._word:
            self._word = word
            self.pub.status(word)

    @_safe
    def about(self, **kw) -> None:
        """What changes seldom: the character's file and whether it reads, the map ..."""
        new = {**self._about, **kw}
        if new != self._about:
            self._about = new
            self.pub.about({"program": self.program, **new})

    def character(self, watch) -> None:
        """The character's file as its watcher last read it."""
        if self.on:
            self.about(character=watch.profile.name, file=str(watch.profile.path), file_ok=watch.error is None,
                       file_error=None if watch.error is None else str(watch.error)[:600])

    @_safe
    def log(self, line: str) -> None:
        self.pub.log(line)

    # ---- what the dashboard asks
    @_safe
    def _ack(self, cmd) -> None:
        self.pub.ack(cmd[0], cmd[3])

    def _drop(self, cmd, why: str) -> None:
        self.say(f"{cmd[1]} (the dashboard) ignored: {why}")
        self._ack(cmd)

    def poll(self) -> None:
        """Once a pass: what nobody took on the last one is dropped, the next command is offered."""
        if self.pub is None:
            return
        self.settle()
        self._queue += self._news() or ()
        k = next((k for k, c in enumerate(self._queue) if c[1] == "abort"), 0)
        for _ in range(k):
            self._drop(self._queue.popleft(), "an abort came after it")
        self._offer = self._queue.popleft() if self._queue else None
        self.offered += self._offer is not None

    def settle(self) -> None:
        """The pass is over: a command none of its branches took is dropped (a hunt says so at once; elsewhere the next
        `poll` does)."""
        if self._offer is not None:
            cmd, self._offer = self._offer, None
            self._drop(cmd, f"not while the bot is at {self.name!r}")

    @_safe
    def _news(self) -> list:
        return self.pub.poll()

    def take(self, kind: str) -> bool:
        cmd = self._offer
        if cmd is None or cmd[1] != kind:
            return False
        self._offer = None
        if kind == "abort" and not self.keys_up:
            self._abort = cmd
        else:
            self._ack(cmd)
        return True

    def aborting(self) -> bool:
        """After a stretch that did not poll: has an abort come meanwhile? (It is offered by the next `poll`.)"""
        self._queue += self._news() or ()
        return any(c[1] == "abort" for c in self._queue)

    def flag(self) -> int:
        """The user marked this moment: its number, for the log's line and the next tick's record."""
        self.flagged += 1
        return self.flagged

    # ---- a hunt's ticks
    def spent(self) -> float:
        """What this module cost since the last call, ms."""
        ms, self._spent = 1000 * self._spent, 0.0
        return round(ms, 3)

    @_safe
    def tick(self, n: int, frame, obs, mode: str, timings: dict, flags=()) -> None:
        self.pub.frame(frame, n)
        hud = {"hp": obs.hp_now, "hp_max": obs.hp_max, "mp": obs.mp_now, "mp_max": obs.mp_max}
        self._put(n, snapshot(n, obs.t, mode, hud, timings, self.where, flags))

    @_safe
    def look(self, n: int, obs, timings: dict, flags=()) -> None:
        """A card look's snapshot (`look_snapshot`); its picture went to the block on the card reader's thread."""
        hud = {"hp": obs.hp_now, "hp_max": obs.hp_max, "mp": obs.mp_now, "mp_max": obs.mp_max}
        self._put(n, look_snapshot(n, obs.t, hud, timings, self.where, flags))

    @_safe
    def last(self, n: int, t: float, keys: list, exp=None) -> None:
        """The hunt's end: one more snapshot, with the key events no tick carried (the release)."""
        self._put(n, {"tick": n, "t": round(t, 4), **self.where, "mode": "END", "end": True, "keys": keys, "down": [],
                      "exp": exp})

    # ---- a card program's picture (D6: neuro/card/share.py, on the card reader's thread: its time is not a look's)
    @_safe(apart=True)
    def watch(self) -> bool:
        """The heartbeat; -> a dashboard asks for frames."""
        self.pub.watch()
        return self.pub.want_frame

    @_safe(apart=True)
    def card(self, cut, n: int, t: float, x: int, y: int, seen: bool, corner: bool = False) -> bool:
        return self.pub.card(cut, n, t, x, y, seen, corner)

    def _put(self, n: int, d: dict) -> None:
        self.pub.state(json.dumps(d, separators=(",", ":"), default=str).encode(), n)

    def close(self) -> None:
        if self.pub is not None:
            self.phase("gone", True)
            pub, self.pub = self.pub, None
            pub.close()


def open_link(program: str, say=print, prefix: str = PREFIX) -> Link:
    """The channel of this program, or an OFF one when another program has it (said)."""
    try:
        return Link(Publisher(prefix), program, say)
    except Taken:
        say(f"another bot program has the dashboard's channel: this `{program}` runs without it")
    except OSError as e:
        say(f"no channel for the dashboard ({type(e).__name__}: {e}): `{program}` runs without it")
    return Link(None, program, say)
