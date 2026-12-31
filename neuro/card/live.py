"""`python -m neuro serve --card --observe [OUT]`: the second PC's game perceived live through the capture card while the
user plays it (PLAN-card-perception step 3). Nothing is pressed: no key sender exists here.

This process holds the card, and the card is the second PC's only screen: its window (view.py, the newest frame only) is
what the user plays by. The keys go through `neuro forward`, started from this code's folder in another console; they reach
the trackers and the events through the run's keys.jsonl (keys.py).

THREADS  the reader (source.Reader: the newest frame and its arrival), the window's place (source.Window, 4 looks a
         second), the viewer (`Viewer`: its own thread, it never waits for the perception), and this one: the perception.
A LOOK   runtime/pace.py's Pacer on the card's own 60 a second: every 2nd frame at 30 looks a second. The frame's time is
         its ARRIVAL. The window's bytes are cut out (perceiver.cut) -> CardPerceiver.observe with the keys played since the
         last look -> one line of ticks.jsonl.
A RUN    starts by itself when the game window is found and its map recognised from the minimap (no hotkey: while the keys
         are forwarded this PC sees none), each in its own folder OUT/<date_time>_card_<n>. It ends when the map changes
         (no scene camera for `LOST_S` and the minimap says another map: the next run starts), when the window is closed,
         after --seconds of looking, at Ctrl+C. The game window dragged to the other column parity: the same run, with that
         parity's parts (built once each; seconds without looks). The window not seen: no looks until it is.
LIE DETECTOR  the siren sounds until its window is gone (at most 120 s); the run goes on.
THE DASHBOARD (PLAN-dashboard.md D6, step 6b; share.py, `Panel`; `--no-dash`: none): the card's picture from the reader's
         first tap; every `say` line - the program's and its runs' - into the log ring; the phases ("starting up", "waiting
         for the game window", "asking the map", "observing", "siren", "gone"; every key up in each: nothing is pressed);
         `about`: card, the window's place, the character, the map; a snapshot a look (link.look_snapshot: the look's
         record). Its buttons here: Flag (a numbered line in the run's log and that number in the next look's record) and
         Exit (`quit`: ends it as closing the window does); every other command is dropped with its line. The commands are
         polled once a look, and every 30 ms while it waits. With `--no-view` also PC VIEW (`pc_view`, read wherever Flag
         is, in a hunt too; `PcView`): the second PC's whole screen in a window that opens and ends alone. `about`'s
         `board`: "lost" once the board is lost.

What a run writes: log.txt, ticks.jsonl (runtime/recorder.py: obs, facts, timings: `tick_ms` = the window cut + observe, what
the gate grades; `ev` = the look's events, the casts and hits with our keys; `age_ms` = how old the frame was when taken; `parts`
(+ `publish`, the dashboard's part since the look before, with a dashboard's channel); `gap_ms` = since the frame looked at
before (null after a pause); `keys` = the keys played since the look before, in the Motor's form [t, key, down], `down` = the
keys down now; `mobs` = the mobs the tracker holds; `draw` = the bot's boxes: neuro/dash/draw.py), keys.jsonl, keys.json, session.json, numbers.json.
tools/perc/card/step3.py grades it.

`serve --card --arduino PORT` (PLAN-card-hunt; `hands`, card/hands.py): the same program holding the board too, and HUNTING at F7
or the dashboard's Hunt (card/hunt.py) - with --observe as well it only looks and forwards (`hunts`). No `neuro forward` beside it (the port would be busy). The user's keys are forwarded by a hook on a thread of this process and
reach each look straight from it (hands.RunKeys: the same keys.jsonl); every command the board is told -> OUT/<date_time>_
board.jsonl. The program's keys, caught by the hook in every state: Print Screen = Control (outside a hunt: the keyboard to
the second PC / back to this PC), F7-F10 (hunt, stop, mark, mode); the
dashboard's commands for them come the same way (`Panel.look`). A lost board is said once and the keyboard is this PC's."""
from __future__ import annotations

import ctypes
import gc
import json
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from . import source
from ..dash.channel import PREFIX
from ..dash.draw import drawing_of
from ..dash.link import Link
from .keys import RENDEZVOUS, Announce
from .record import beat
from .hands import HandsError
from .share import Share

LOST_S = 2.0                                        # no scene camera this long: is it another map?
ASK_S = 2.0                                         # ... asked this often
RATE_OK = (59.5, 60.5)                              # the card's frames a second over 5 s (a card at 60.01 read 59.89 and 60.10 there and
                                                    # ended two hunts, 2026-12-27; the fault to catch: 61.3, 62.6 until replugged)


class NoFrame(Exception):
    """The card gave no new frame (stalled, or its source ended)."""


class Frames:
    """The Pacer's grab on the card: `grab()` -> (the frame's bytes, its number), each newest frame once; `t` = its
    arrival, `taken` = when it was taken."""

    def __init__(self, reader, stall_s: float = 1.0):
        self.reader, self.stall_s = reader, stall_s
        self.event = reader.subscribe()
        self.n, self.t, self.taken = 0, 0.0, 0.0

    def grab(self):
        end = time.perf_counter() + self.stall_s
        while True:
            got = self.reader.latest()
            if got is not None and got[0] != self.n:
                self.n, self.t, f = got
                self.taken = time.perf_counter()
                return f, self.n
            if self.reader.ended or time.perf_counter() > end:
                raise NoFrame(self.reader.error or ("the source ended" if self.reader.ended else "no frame from the card"))
            source.k32.WaitForSingleObject(source.w.HANDLE(self.event), 50)


class Viewer:
    """The window the user plays by, on its own thread: each newest frame as it comes (view.Flip), never the
    perception's pace. `closed`: the user closed it. `shown`: (the frame's number, its arrival, Present returned)."""

    def __init__(self, reader, title: str, x=None, y=None, borderless=False):
        self.reader, self.args = reader, (title, x, y, borderless)
        self.closed, self.error, self.shown, self.stop, self.hwnd = False, "", [], False, None
        self.thread = threading.Thread(target=self._run, name="card-view", daemon=True)

    def start(self):
        self.thread.start()
        return self

    def _run(self):
        win = flip = None
        try:
            from . import view as v
            k = ctypes.WinDLL("kernel32")
            k.GetCurrentThread.restype = ctypes.c_void_p
            k.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
            k.SetThreadPriority(k.GetCurrentThread(), 2)             # THREAD_PRIORITY_HIGHEST
            win = v.Window(*self.args)
            self.hwnd = win.hwnd
            flip = v.Flip(win.hwnd, False, True)
            while not (win.closed or self.stop):
                win.wait(self.reader.event)
                f = self.reader.take()
                if f is not None:
                    flip.show(f[2])
                    self.shown.append((f[0], f[1], time.perf_counter()))
        except Exception as e:                                       # noqa: BLE001 - told by the loop
            self.error = f"{type(e).__name__}: {e}"
        try:                                                         # (PC View comes and goes: nothing is left behind)
            if flip is not None:
                flip.close()
            if win is not None:
                win.destroy()
        except Exception as e:                                       # noqa: BLE001
            self.error = self.error or f"{type(e).__name__}: {e}"
        self.closed = True

    def close(self):
        self.stop = True
        self.thread.join(2)

    def line(self) -> str:
        if not self.shown:
            return "the window: no frame shown"
        s = np.array(self.shown)
        ms = 1000 * (s[:, 2] - s[:, 1])
        return (f"the window: {len(s)} frames shown, {int(s[-1, 0] - s[0, 0]) + 1 - len(s)} passed over; arrival -> shown p50 / "
                f"p99 / max " + " / ".join(f"{x:.1f}" for x in np.percentile(ms, (50, 99, 100))) + " ms")


class PcView:
    """PC View (PLAN-card-hunt C9): the second PC's whole screen in a window of this program (`Viewer`: the card's full
    frame, on the main monitor), opened and closed by the dashboard's `pc_view` command (`press`: "on", "off", empty = the
    other one). Its X, or a failure, ends the window alone: `look`, once a look and in every wait, notices it. It does not
    move the keyboard (Control does). `about`'s `pc_view`: its window is open. Nothing here waits for the window - it opens
    and ends on its own thread, a hunt's looks go on."""

    def __init__(self, reader, link, say):
        self.reader, self.link, self.say, self.v = reader, link, say, None
        link.about(pc_view=False)

    def press(self, arg: str = "") -> None:
        on = {"on": True, "off": False}.get(arg, self.v is None)
        if on and self.v is None:
            self.v = Viewer(self.reader, "neuro PC View - the second PC's screen").start()
            self.link.about(pc_view=True)
            self.say("PC View: open (the keyboard stays where it is; Control moves it)")
        elif not on and self.v is not None:
            self.v.stop = True                                       # (it ends itself within 0.1 s)
            self._gone("closed")

    def look(self) -> None:
        if self.v is not None and self.v.closed:
            self._gone(f"FAILED ({self.v.error})" if self.v.error else "closed by its window")

    def _gone(self, how: str) -> None:
        self.v = None
        self.link.about(pc_view=False)
        self.say(f"PC View: {how}")

    def close(self) -> None:
        if self.v is not None:
            self.v.close()
            self._gone("closed, the program ends")


class KeysTail:
    """The run's keys.jsonl as `neuro forward` writes it: `read()` -> the key events since the last call (perceiver's
    `keys`), None until a forward took the run (our keys are then not known)."""

    def __init__(self, path: Path):
        self.path, self.f, self.rest, self.n = Path(path), None, "", 0

    def read(self):
        if self.f is None:
            try:
                self.f = open(self.path, encoding="utf-8")
            except OSError:
                return None
        self.rest += self.f.read()
        *lines, self.rest = self.rest.split("\n")                   # (a line half written waits for its end)
        out = [{"t": r["t"], "key": r["key"], "down": r["down"]} for r in map(json.loads, filter(None, lines))]
        self.n += len(out)
        return out

    def close(self):
        if self.f is not None:
            self.f.close()


class Collections:
    """Python's garbage collector during the looks. A full collection walks every object there is: the ~195,000 of a loaded
    map (its graph, its pictures' tables) took 27 ms in the middle of a tick, about once a minute (measured on walk3,
    2026-12-17: the plan's "one tick of 30 ms in the tracker"). `start` collects once and sets everything loaded aside
    (gc.freeze): from then on a collection walks what the run itself made. `ms`: each one's time."""

    def __init__(self):
        self.ms, self._t = [], 0.0

    def _seen(self, phase, info):
        if phase == "start":
            self._t = time.perf_counter()
        else:
            self.ms.append(1000 * (time.perf_counter() - self._t))

    def start(self):
        gc.collect()
        gc.freeze()
        gc.callbacks.append(self._seen)
        return self

    def stop(self) -> dict:
        if self._seen in gc.callbacks:
            gc.callbacks.remove(self._seen)
        gc.unfreeze()
        return {"n": len(self.ms), "max_ms": round(max(self.ms, default=0.0), 2), "over_5ms": sum(x > 5 for x in self.ms)}


class Siren:
    """The Lie Detector's siren beside the looks: `see(on)` per look. It sounds 120 s at most (runner.lie_alarm); `endless` set before `see(True)`: until
    `see(False)` (the end of a hunt nobody may be there for: runtime/hunt_utility.py `HuntBody.sound`)."""
    endless = False

    def __init__(self, alarm=None):
        if alarm is None:
            from ..runtime.runner import lie_alarm as alarm
        self.alarm, self.on, self.thread = alarm, False, None

    def see(self, on: bool) -> bool:
        """-> True when a Lie Detector has just come up."""
        self.on = bool(on)
        if not self.on or (self.thread is not None and self.thread.is_alive()):
            return False
        self.thread = threading.Thread(target=self._run, name="lie-siren", daemon=True)
        self.thread.start()
        return True

    def _run(self) -> None:
        self.alarm(lambda: self.on)
        while self.on and self.endless:
            threading.Event().wait(0.02)
            self.alarm(lambda: self.on)


class Panel:
    """The dashboard's buttons and phases in `serve --card --observe` (the module's text). `look()` once a look and from
    every wait: the window's place into `about`, the commands - Flag, Exit; the rest dropped with its line. `run_say`:
    the run's own log while a run is on (a FLAG goes there, its number into the run's next look)."""

    def __init__(self, sh, say, hands=None, hunts: bool = False):
        """`hands`: card/hands.Hands with `serve --card --arduino` (its keys and the program's own keys), else None.
        `hunts`: the program can hunt (with the board, and not told to `--observe` alone)."""
        from ..runtime.marks import Marks
        self.sh, self.say, self.hands = sh, say, hands
        self.link = sh.link if sh is not None else Link()
        self.quit = False
        self.run_say = self.rec = None
        self.hunts = bool(hunts and hands is not None)
        self.hunt_asked = False                                     # F7 / Hunt while observing: the run ends, a hunt starts
        self.marks = Marks()                                        # F10's mode, F9's graph nodes (runtime/marks.py)
        self.here = None                                            # () -> (map id, node, label) we stand on, or None
        self.view = None                                            # PcView, in a program with no window of its own
        self.tape = None                                            # record.CardTape: Record / Rec stop (step 2d, C10)
        if hands is not None:
            hands.keys.link = self.link
            hands.on_owner = lambda owner: self.link.about(keys=owner)
            self.link.about(keys=hands.owner, hunts=self.hunts)
            self.link.set(mode=self.marks.mode)

    def phase(self, name: str) -> None:
        if name != self.link.name:
            self.link.phase(name, True)

    def _observing(self, keys) -> None:
        """The program's keys and the dashboard's commands for them while observing (hands.py): Control switches the
        keyboard; F7 asks for a hunt; F9 marks / unmarks the graph node we stand on (platform mode), F10 the next mode;
        F8 has no hunt to stop; an abort makes the keys this PC's."""
        h, say = self.hands, self.say
        if self.link.on and self.link.take("abort"):
            h.switch("pc1", "abort")
            say("ABORT (the dashboard): every key up, your keyboard is this PC's")
        if keys.pressed("printscreen"):
            h.control()
        by = "the dashboard's " if keys.by_ui else ""
        if keys.pressed("f7"):
            if self.hunts:
                self.hunt_asked = True
                say(f"{by}hunt (F7): the hunt starts")
            else:
                say(f"{by}hunt (F7): this program only looks (--observe) - nothing done")
        if keys.pressed("f8"):
            say(f"{by}stop (F8): no hunt runs - nothing done")
        if keys.pressed("f10"):
            say(f"{by}mode: {self.marks.next_mode()}" + (" - F9 on each graph node to hunt on"
                                                          if self.marks.mode == "platform" else ""))
            self.link.set(mode=self.marks.mode)
        if keys.pressed("f9"):
            self._mark(by)

    def _mark(self, by: str) -> None:
        if self.marks.mode != "platform":
            self.say(f"{by}mark (F9): marks are for platform mode (F10 to switch)")
            return
        got = self.here() if self.here is not None else None
        if got is None:
            self.say(f"{by}mark (F9): not standing on a node of the map's graph (rope / air / no map): stand on it and "
                     "try again")
            return
        map_id, node, label = got
        on = self.marks.toggle(map_id, node)
        self.say(f"{'marked' if on else 'unmarked'} {label}; marked on map {map_id}: "
                 + (", ".join(map(str, sorted(self.marks.area(map_id)))) or "none"))

    def _keys(self, handler=None) -> None:
        h = self.hands
        h.tick()
        if h.lost:
            self.link.about(board="lost")                           # (the dashboard's Hunt button reads "Start" then: C9)
        cmd =getattr(self.link, "_offer", None)                    # (n, kind, arg, the sender's perf_counter_ns)
        (handler or self._observing)(h.keys)
        self._record(h.keys)
        if cmd is not None and getattr(self.link, "_offer", None) is None:     # taken: in board.jsonl on one clock
            h.log.note({"command": cmd[1], "arg": cmd[2], "sent": round(cmd[3] / 1e9, 6)})

    def _record(self, keys) -> None:
        """Record / F5 and Rec stop / F6 in every state (C10): a recording of the card's frames and the board's keys; one
        at a time. A Lie Detector's clip (`lie`) is no recording of the user's: Rec stop leaves it, Record waits for it."""
        tape = self.tape
        if tape is None:
            return
        if keys.pressed("f5"):
            from ..dash.link import UI_LABEL
            tape.start(labels=[UI_LABEL] if keys.by_ui else ())
        if keys.pressed("f6"):
            by = "the dashboard's Rec stop" if keys.by_ui else "F6"
            if not tape.stop(f"stopped by {by}"):
                self.say(f"{by}: no recording runs - nothing done" + (" (a Lie Detector's clip ends by itself once its "
                                                                      "window is gone)" if tape.clip else ""))
        tape.tick()
        self.link.set(rec=tape.on)

    def lie(self, there) -> None:
        """A look's word on the Lie Detector: its clip, or a note in the running recording (record.CardTape)."""
        if self.tape is not None:
            self.tape.lie_seen(bool(there))

    def look(self, handler=None) -> None:
        """Once a look and from every wait. `handler(keys)`: the state's own (a hunt's: card/hunt.py); None: observing."""
        if not self.link.on:
            if self.hands is not None:
                self._keys(handler)
            return
        self.sh.place()
        self.link.poll()
        if self.hands is not None:
            self._keys(handler)
        if self.link.take("flag"):
            line = f"FLAG {self.link.flag()}"
            if self.rec is not None:
                self.run_say(line)
                self.rec.flags.append(self.link.flagged)
            else:
                self.say(line)
        if self.view is not None:
            self.view.look()
            cmd = getattr(self.link, "_offer", None)
            if self.link.take("pc_view"):
                self.view.press(cmd[2] or "")
        if self.link.take("quit"):
            self.quit = True
        self.link.settle()

    def wait(self, s: float, over) -> None:
        """`s` seconds of nothing but the buttons (every 30 ms)."""
        end = time.perf_counter() + s
        while not over():
            self.look()
            left = end - time.perf_counter()
            if left <= 0:
                return
            time.sleep(min(0.03, left))


class Maps:
    """What the map we are on needs for the card, each made once while we stay on it: the host's kit (runner._load_map), the
    card's kit per parity; and the drop pass per parity, once a program. The maps before it are let go (runner._leave_maps)."""

    def __init__(self, cfg, say, hunts: bool = False):
        """`hunts`: the program can hunt: what it was told about that is said."""
        from ..perception.liedetector import LieDetector
        from ..profile import active
        from ..runtime.runner import ASSETS, Rig
        from ..nav.identify import MapIdentifier
        prof = active()
        say(f"character: {prof.name} ({prof.path})")
        if hunts:
            u = cfg.utility
            say(f"the walk through the last kill: {'on' if u.walk_on else 'OFF (--no-walk-on)'}; the body model "
                + ("acts" if u.body_acts else "ONLY LOGS (--body-logs)") + "; rests: "
                + ("OFF (--no-rest)" if not u.rest else "on, short and often (--rest-test)" if u.rest_test else "on")
                + f"; the hunt's limit: {'drawn at its start' if u.limit is None else u.limit}, then "
                + ("the exit from the game" if u.exit_game else "the siren (the exit is off: --no-exit-game)"))
        self.cfg, self.say, self.profile = cfg, say, prof
        self.rig = Rig(cfg, None, None, None, None, LieDetector.load(ASSETS), prof.self_tag())
        self.rig.drops = False                                      # (not None: runner builds no drop pass of the host's)
        self.ident = MapIdentifier.load(ASSETS / "mcw")
        self.kits, self.drops, self.cards = {}, {}, {}

    def card(self, parity: int):
        from .space import Card
        if parity not in self.cards:
            self.cards[parity] = Card(parity)
        return self.cards[parity]

    def picture(self, raw, at):
        """The BGR picture made back from a raw card frame with the game window at `at`."""
        from .space import k_of
        torch, c = self.card(at[0] & 1).torch, self.card(at[0] & 1)
        return c.to_bgr_gpu(torch.from_numpy(k_of(raw, *at)).to(c.dev)).cpu().numpy()

    def which(self, pictures):
        """The map the minimap shows (nav.identify.MapMatch)."""
        return self.ident.identify(pictures)

    def warm(self, map_id: int, reader, finder, looks: int = 8) -> bool:
        """A throw-away Perceiver looks at the newest frames first: the first passes of the GPU's parts at the picture's size
        took 49-56 ms (2026-12-18, livecheck.py: 4 looks over 33.3 ms in a run's first 0.4 s), and they are no part of a run.
        -> True when it looked."""
        from .perceiver import cut
        at = finder.where
        per = None if at is None else self.perceiver(map_id, at[0] & 1)[0]
        seen, i = 0, 0
        while per is not None and i < looks:
            got, now = reader.latest(), finder.where
            if got is None or now != at or reader.ended:
                break
            if got[0] == seen:
                time.sleep(0.005)
                continue
            seen, i = got[0], i + 1
            per.observe(cut(source.as_frame(got[2]), *at), i / 30.0)
        return per is not None

    def perceiver(self, map_id: int, parity: int):
        """-> (CardPerceiver, None), or (None, why) when the map has no clean scene model."""
        from ..perception import pet
        from ..profile import active
        from ..runtime.runner import _load_map
        from .drops import CardDropFinder
        from .perceiver import CardPerceiver, card_kit
        if any(m != map_id for m, _ in self.kits):
            self.kits = {}
            for d in self.drops.values():
                d.leave_maps()
        if not _load_map(self.rig, map_id, self.say):
            return None, "the map is not in assets/mcw"
        kit, loc, card = self.rig.kit, self.rig.locator, self.card(parity)
        if not kit.clean:
            return None, kit.why
        key = (map_id, parity)
        if key not in self.kits:
            if self.cfg.perception.drops and parity not in self.drops:
                self.drops[parity] = CardDropFinder(card)
                self.drops[parity].warm()
            self.kits[key] = card_kit(kit, card, self.drops.get(parity))
            self.kits[key].fitter.warm()
        pet.give(self.kits[key], active(), say=self.say)            # (made once a map, as the kit is)
        loc.origin = None                                           # the minimap window is measured afresh, as a hunt does
        return CardPerceiver(self.cfg, self.rig.self_tag, self.kits[key], card, lie_detector=self.rig.lie, locator=loc), None


def serve_card(out_root, cfg, seconds: float = 0.0, frames=None, name: str = source.CARD, view: bool = True, x=None, y=None,
               borderless: bool = False, every: int = 0, maps=None, rendezvous=RENDEZVOUS, say=None, alarm=None,
               dash_prefix: str | None = PREFIX, port: str | None = None, port_tick: float = 0.0, hands=None,
               stop_alarm=None, rec_root=None, lie_root=None, hunts: bool = True) -> int:
    """`seconds`: the looking time after which it ends (0: until the window is closed). `every`: every Nth look's picture
    into the run's frames (0: none). `frames`, `maps`, `alarm`: the source, `Maps`, the siren (tests). `dash_prefix`: the
    dashboard's channel (share.py; None: none). `port`: the board's (`--arduino`; `port_tick` its `--arduino-tick`) - the
    program holds it (card/hands.py); `hands`: one made already (tests). Either is closed by this call. `stop_alarm`: a
    hunt's stop beeps (tests; None: runner.alarm). `rec_root`, `lie_root`: with the board, Record / Rec stop's recordings and
    the Lie Detector's clips go there (record.CardTape; main: the bank's card\\ and lie\\); None: nothing is recorded.
    `hunts`: F7 / Hunt starts a hunt when the board is there; False (`--observe`): the program only looks and forwards."""
    from ..runtime.pace import Pacer
    out_root = Path(out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    t00 = time.perf_counter()
    out = say or (lambda line: print(line.encode("ascii", "replace").decode(), flush=True))
    sh, kept = None, []

    def say(m):                                                     # (from the finder's thread too: the ring has a lock)
        line = f"{time.perf_counter() - t00:7.2f}s {m}"
        out(line)
        if sh is not None:
            sh.link.log(line)
        if kept:                                                    # the program's lines in board.jsonl too (one clock)
            kept[0].log.note({"say": m})

    arrivals = []
    sh = Share("serve", say, dash_prefix, phase="starting up") if dash_prefix else None
    if hands is None and port:
        from .hands import open_hands
        try:
            hands = open_hands(port, port_tick, out_root, say)
        except HandsError as e:
            say(f"NOT STARTED: {e}")
            if sh:
                sh.close()
            return 1
    hunts_here = hunts and hands is not None
    panel = Panel(sh, say, hands, hunts=hunts_here)
    tape = None
    if hands is not None and rec_root is not None:
        from ..runtime import session
        from ..runtime.runner import ASSETS, blip
        from .record import CardTape
        facts = session.facts(cfg, "serve --card --arduino", ASSETS, (), {"kind": "card", "device": name})
        tape = panel.tape = CardTape(rec_root, lie_root if lie_root is not None else Path(rec_root).parent / "lie", facts,
                                     say, gone_s=cfg.perception.lie_gone_s, max_s=cfg.perception.lie_clip_max_s,
                                     beep=None if frames is not None else blip, lost_s=cfg.perception.rec_lost_s)
        hands.log.tee = tape.board
    if hands is not None:
        kept.append(hands)
        say(f"keys: the board on {getattr(hands.leo, 'port', '?')}, this program holds it; board.jsonl: "
            f"{getattr(hands.log, 'path', None)}")
        say("WITH THE KEYBOARD FORWARDED YOUR TYPING GOES INTO THE GAME on the second PC. Print Screen = your keyboard to "
            "this PC / back to the game; F7-F10 are this program's; Ctrl+C here works only while "
            "the keyboard is this PC's")
    reader = source.Reader(frames if frames is not None else source.card_frames(name),
                           ([sh.tap] if sh else []) + [lambda n, t, f: arrivals.append(t)]    # the dashboard's copy first
                           + ([tape.tap] if tape else []))
    grab = Frames(reader)
    reader.start()

    def moved(n, t, at):
        say(f"the game window at {at}" if at else "the game window is not seen")
        if tape is not None:
            tape.moved(n, t, at)
    finder = source.Window(reader, moved)
    if tape is not None:
        tape.finder = finder
        say(f"Record (F5) / Rec stop (F6): the card's frames and the board's keys -> {rec_root}; every Lie Detector is "
            f"recorded -> {tape.lie_root}")
    if sh:
        sh.finder = finder
    finder.start()
    viewer = Viewer(reader, "neuro serve --card --observe", x, y, borderless).start() if view else None
    if sh and not view:
        panel.view = PcView(reader, panel.link, say)
    say("the card is open" + (": play by its window; close it to end" if view else " (no window: Ctrl+C ends it)"))
    rc, n, looked, told_rate, told_wait, hunts = 0, 0, 0.0, False, "", 0

    def over():
        return panel.quit or bool(viewer and viewer.closed) or bool(seconds and looked >= seconds)

    def wait(why, phase=None, s=0.25):
        nonlocal told_wait
        if phase:
            panel.phase(phase)
        if why != told_wait:
            told_wait = why
            if why:
                say(why)
        if why:
            panel.wait(s, over)

    per = None
    try:
        maps = maps or Maps(cfg, say, hunts=hunts_here)
        prof = getattr(maps, "profile", None)
        if prof is not None:
            panel.link.about(character=prof.name, file=str(prof.path), file_ok=True)
        while not over():
            panel.look()
            if over():
                break
            if reader.ended:
                rc = 1 if reader.error else 0
                break
            if not told_rate and len(arrivals) > 300:
                told_rate, r = True, beat(arrivals[:301])["fps"]
                say(f"the card's rate: {r:.2f} frames a second" + ("" if RATE_OK[0] <= r <= RATE_OK[1] else
                    " - NOT 60: replug the card's USB cable before anything is measured (PLAN-second-pc P4)"))
            at = finder.where
            if at is None:
                wait("waiting for the game window (the hotkey bar uncovered, 1366x768)", "waiting for the game window")
                continue
            panel.phase("asking the map")
            shots, seen = [], 0
            for _ in range(3):                                      # three moments of the minimap, 0.1 s apart
                got, at = reader.latest(), finder.where
                if got is None or at is None or got[0] == seen:
                    break
                seen = got[0]
                shots.append(maps.picture(source.as_frame(got[2]), at))
                time.sleep(0.1)
            if len(shots) < 3:
                wait("no new frame from the card")
                continue
            m = maps.which(shots)
            if m.map_id is None:
                wait(f"which map? {m.why} - the minimap open and uncovered")
                continue
            per = None                                              # (the last run's: it would keep its map on the GPU)
            per, why = maps.perceiver(m.map_id, at[0] & 1)
            if per is None:
                wait(f"map {m.map_id}: {why}: no looks here", s=1.25)
                continue
            wait("")
            if maps.warm(m.map_id, reader, finder):               # the first looks of a map's parts on the GPU are slow
                per, _ = maps.perceiver(m.map_id, at[0] & 1)       # (a fresh one: the run's trackers begin empty)
            n += 1
            run = out_root / f"{datetime.now():%Y%m%d_%H%M%S}_card_{n}"
            status, took = _observe(run, cfg, maps, per, m.map_id, at, grab, finder, over, Pacer, seconds and seconds - looked,
                                    every, rendezvous, alarm, arrivals, t00, viewer, panel, n)
            looked += took
            say(f"run {n} ended after {took:.0f} s of looks: {status} -> {run}")
            if panel.hunt_asked:
                panel.hunt_asked = False
                hunts += 1
                status = _hunt(cfg, out_root, hunts, panel, maps, m.map_id, grab, finder, reader, arrivals, over,
                               alarm, stop_alarm, every)
                say(f"hunt {hunts} ended: {status}")
        if panel.quit:
            say("stopped by the dashboard's Exit")
    except KeyboardInterrupt:
        say("quit")
    finally:
        if tape is not None:
            tape.close()                                            # a recording ends complete before the program
        if panel.view is not None:
            panel.view.close()
        if viewer:
            viewer.close()
            if viewer.error:
                say(f"the window: {viewer.error}")
                rc = 1
        finder.close()
        reader.close()
        if hands is not None:
            hands.close(keep_log=True)                              # (every key up on the board, the hook out)
        if sh and sys.exc_info()[0] is not None and not isinstance(sys.exc_info()[1], KeyboardInterrupt):
            sh.close()                                              # (an error on its way out: the channel freed now)
    if hands is not None:
        for line in hands.lines():
            say(line)
        hands.log.close()
    if reader.error:
        say(f"the card: {reader.error}")
    if viewer:
        say(viewer.line())
    b = beat(arrivals)
    if "fps" in b:
        say(f"the card: {b['n']} frames, {b['fps']:.3f} a second, missing {b['missing']}; farthest from its beat "
            f"{b['off_max_ms']:.2f} ms")
    if sh:
        sh.close()                                                  # (after the last line: it goes to the log ring too)
    return rc


def _here(per, map_id: int):
    """F9's node: the graph node we stand on, by the tracker's own placement -> (map id, node, label) or None."""
    from ..track.graph import STAND
    u = getattr(per, "us", None)
    p = None if u is None else u.place
    if p is None or not u.seen or p.place != STAND or not int(p.node):
        return None
    g, node = p.g, int(p.node)
    k = g.index.get(node)
    return map_id, node, f"node {node}" + ("" if k is None or k >= len(g.left) else
                                           f" (x {g.left[k]:.0f}..{g.right[k]:.0f})")


def _hunt(cfg, out_root: Path, n: int, panel, maps, map_id: int, grab, finder, reader, arrivals, over, alarm, stop_alarm,
          every) -> str:
    """A hunt on this map (card/hunt.py), in its own folder; then observing again. Platform mode: on the marked nodes
    only (none marked: not started)."""
    from .hunt import Hunt
    at = finder.where
    if at is None:
        panel.say("hunt: the game window is not seen - not started")
        return "not started: the game window is not seen"
    area = None
    if panel.marks.mode == "platform":
        area = panel.marks.area(map_id)
        if not area:
            panel.say("platform mode: no graph node marked on this map - F9 on at least one first (not started)")
            return "not started: no node marked"
    run = out_root / f"{datetime.now():%Y%m%d_%H%M%S}_card_hunt_{n}"
    from ..runtime.runner import _map_name
    panel.link.where = {"hunt": n, "map": map_id, "map_name": _map_name(map_id),
                        "character": getattr(getattr(maps, "profile", None), "name", None)}
    panel.say(f"hunt {n} -> {run}")
    h = Hunt(cfg, run, panel, maps, map_id, at, reader, grab, finder, arrivals, over, area=area, alarm=stop_alarm,
             siren=Siren(alarm), n=n, every=every)
    if panel.tape is not None:
        panel.tape.hunt_began(n, run)
    status = "ended"
    try:
        status = h.run()
    finally:
        if panel.tape is not None:
            panel.tape.hunt_ended(status)
    return status


def _observe(run: Path, cfg, maps, per, map_id, at, grab, finder, over, Pacer, seconds, every, rendezvous, alarm,
             arrivals, t00, viewer, panel=None, n_run: int = 1) -> tuple:
    """One run on one map -> (how it ended, the seconds it looked)."""
    from ..runtime import session
    from ..runtime.recorder import Recorder
    from ..runtime.runner import ASSETS, _map_name
    panel = panel or Panel(None, print)
    link = panel.link
    rec = Recorder(run, every=every, png=True)
    rec.tee = link.log if link.on else None
    t0, epoch = time.perf_counter(), time.time()
    first = len(arrivals)

    def say(msg):
        rec.say(f"{time.perf_counter() - t0:7.2f}s {msg}")

    panel.rec, panel.run_say = rec, say
    link.where = {"run": n_run, "t0": round(t0, 4), "map": map_id, "map_name": _map_name(map_id),
                  "character": getattr(getattr(maps, "profile", None), "name", None)}
    link.about(map=map_id, map_name=_map_name(map_id))
    panel.phase("observing")

    hands = panel.hands
    by = "neuro forward" if hands is None else "this program's hook (--arduino)"
    facts = session.facts(cfg, "serve --card --observe" if hands is None else "serve --card --arduino", ASSETS, (),
                          {"kind": "card"})
    facts["inputs"] = {**facts.get("inputs", {}), "keys.jsonl": f"the keys played through {by}: t, key, down"}
    session.write(run, facts, epoch)
    if hands is None:
        keys = Announce(run, t0, rendezvous)
        tail = KeysTail(keys.keys)
    else:
        keys = tail = hands.run_keys(run, t0)                       # (the hook's keys straight: one process)
    siren = Siren(alarm)
    rec.log.write(f"map {map_id} {_map_name(map_id)}\n")
    say(f"observing map {map_id} {_map_name(map_id)}, the window at {at}; nothing is pressed")
    pacer = Pacer(grab.grab, cfg.perception.bot_fps)
    say(f"looks {pacer.bot_fps} times a second; the frames' times are their arrival")
    parity, status, start, heard, lost_t, ask_t = at[0] & 1, "stopped", time.perf_counter(), None, None, 0.0
    paused, work, shadow = 0.0, [], per.mob_tracker is not None
    t_prev, down = None, set()                          # the frame looked at before (None after a pause); keys down
    from .perceiver import cut
    panel.here = lambda: _here(per, map_id)
    swept = Collections().start()
    try:
        while not over():
            panel.look()
            if panel.hunt_asked:
                status = "a hunt is asked (F7 / Hunt)"
                break
            if over():
                continue                                # (the loop's `else` says why it ended)
            if seconds and time.perf_counter() - start - paused >= seconds:
                status = "time"
                break
            f, _ = pacer.next()
            a, t = time.perf_counter(), grab.t - t0
            age = 1000 * (grab.taken - grab.t)
            at = finder.where
            if at is None or at[0] & 1 != parity:
                w0 = time.perf_counter()
                if at is None:
                    say("the game window is not seen: no looks")
                    panel.phase("waiting for the game window")
                    while finder.where is None and not over():
                        panel.wait(0.05, over)
                    panel.phase("observing")
                else:
                    say(f"the window moved to {at}: the other column parity, its parts are made")
                    per, _ = maps.perceiver(map_id, at[0] & 1)
                    parity = at[0] & 1
                paused += time.perf_counter() - w0
                pacer.reset()
                t_prev = None
                continue
            raw = cut(source.as_frame(f), *at)
            ks = tail.read()
            obs = per.observe(raw, t, None, keys=ks)
            b = time.perf_counter()
            keyed = [[k["t"], k["key"], k["down"]] for k in ks or ()]          # the Motor's form (D6)
            for _, key, is_down in keyed:
                (down.add if is_down else down.discard)(key)
            timings = {"tick_ms": round(1000 * (b - a), 2), "age_ms": round(age, 2),
                       "draw": drawing_of(per, say).look(obs, keys=ks), "parts": dict(per.parts),
                       "gap_ms": None if t_prev is None else round(1000 * (grab.t - t_prev), 2),
                       "keys": keyed, "down": sorted(down),
                       "mobs": None if per.mob_tracker is None else
                       sum(1 for m in getattr(per.mob_tracker, "records", ()) if m.confirmed)}
            p = getattr(getattr(per, "us", None), "place", None)          # our place by the tracker (PLAN-card-hunt
            if p is not None and per.us.seen and p.x is not None:         # G2: where we stand after a hunt's end)
                timings["us"] = {"x": round(float(p.x), 1), "y": round(float(p.y), 1), "place": int(p.place)}
            t_prev = grab.t
            events = (per.mob_events if ks is None else per.our_events) or None
            if events:
                timings["ev"] = events
            if link.on:
                timings["parts"]["publish"] = link.spent()
                link.look(rec.n + 1, obs, timings, rec.flags)
            rec.tick(per.picture if every else None, obs, [], "OBSERVE", timings, facts=per.facts)
            c = time.perf_counter()
            work.append((1000 * (b - a), 1000 * (c - a), age, per.parts.get("self_wide", 0) > 0 or per.parts.get("locate", 0) > 2))
            if heard is None and (ks is not None or t > 2.0):
                heard = ks is not None
                say(f"your keys through {by} -> keys.jsonl, the trackers and the events" if heard else
                    "NO KEYS: `neuro forward` is not running from this folder: no casts, no hits by us, until it does")
            elif heard is False and ks is not None:
                heard = True
                say("your keys come now")
            panel.lie(obs.lie_detector)
            if siren.see(obs.lie_detector):
                say(f"LIE DETECTOR on screen (score {per.facts.lie[1]:.2f}): the siren, until its window is gone")
            panel.phase("siren" if siren.on else "observing")
            if shadow and per.mob_tracker is None:
                shadow = False
                say(f"THE TRACKERS STOPPED: {per.shadow_error}")
            if obs.scene_cam is not None:
                if lost_t is not None and t - lost_t > 0.5:
                    say(f"the scene camera is back after {t - lost_t:.1f} s")
                lost_t = None
            else:
                lost_t = t if lost_t is None else lost_t
                if t - lost_t >= LOST_S and t >= ask_t:
                    ask_t = t + ASK_S
                    m = maps.which([per.picture.copy()])
                    if m.map_id is not None and m.map_id != map_id:
                        status = f"another map ({m.map_id})"
                        break
                    say(f"no scene camera for {t - lost_t:.1f} s (the minimap: {m.map_id or m.why})")
                    pacer.reset()
        else:
            status = ("stopped by the dashboard's Exit" if panel.quit else
                      "the window was closed" if viewer and viewer.closed else "time")
    except NoFrame as e:
        status = f"the card: {e}"
    except KeyboardInterrupt:
        status = "Ctrl+C"
        raise
    except Exception as e:                              # noqa: BLE001 - reported, the run's files closed
        import traceback
        status = f"aborted: {type(e).__name__}: {e}"
        rec.log.write(traceback.format_exc())
    finally:
        took = time.perf_counter() - start - paused
        siren.see(False)
        got = keys.end(time.perf_counter())
        tail.close()
        say(status)
        say(pacer.line())
        nums = {"gc": swept.stop(), "map": map_id, "status": status, "seconds": round(took, 1), "keys": got, "card": beat(arrivals[first:]),
                "t0_perf": t0}                          # (a look's t + this = perf_counter: board.jsonl's clock)
        if work:
            W = np.array([x[:3] for x in work])
            lost = np.array([x[3] for x in work], bool)
            p = lambda v: [round(float(q), 2) for q in np.percentile(v, (50, 90, 99, 100))] if len(v) else []      # noqa: E731
            nums.update(looks=len(work), lost_tag=int(lost.sum()), tick=p(W[~lost, 0]), total=p(W[~lost, 1]), age=p(W[:, 2]),
                        over_33=int((W[~lost, 0] > 33.3).sum()), total_over_33=int((W[~lost, 1] > 33.3).sum()))
            say(f"a tick p50 / p90 / p99 / max {nums['tick']} ms without the {nums['lost_tag']} looks of a lost tag, "
                f"{nums['over_33']} of {len(work) - nums['lost_tag']} over 33.3 (with its line written {nums['total']}, "
                f"{nums['total_over_33']}); the frame's age when taken {nums['age']} ms")
        say(f"keys: {got['lines']} key events from {by}" if got else "keys: none (no `neuro forward` answered)")
        (run / "numbers.json").write_text(json.dumps(nums, indent=1), encoding="utf-8")
        panel.rec = panel.run_say = panel.here = None   # (a FLAG between runs goes to the program's own log)
        rec.close()
    return status, took


def main(a, cfg) -> int:
    """`serve --card --observe` from the command line (neuro/__main__.py; this process is on the performance cores)."""
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    sys.setswitchinterval(0.0005)                                    # the viewer's and the reader's turns come at once
    every = a.frames_every if a.frames_every is not None else (3 if a.frames or a.frames_png else 0)
    from ..config import corpus_root
    from ..runtime.record import file_later
    from .record import CardTape
    CardTape.file = staticmethod(file_later)
    bank = getattr(a, "corpus", None) or corpus_root()
    return serve_card(a.out, cfg, a.seconds, name=a.card_name, view=not a.no_view, x=a.x, y=a.y, borderless=a.borderless,
                      every=every, dash_prefix=None if getattr(a, "no_dash", False) else PREFIX,
                      port=getattr(a, "arduino", None), port_tick=getattr(a, "arduino_tick", 0.0) or 0.0,
                      rec_root=Path(bank) / "card", lie_root=Path(bank) / "lie", hunts=not a.observe)
