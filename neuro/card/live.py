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

What a run writes: log.txt, ticks.jsonl (runtime/recorder.py: obs, facts, timings: `tick_ms` = the window cut + observe, what
the gate grades; `ev` = the look's events, the casts and hits with our keys; `age_ms` = how old the frame was when taken; `parts`),
keys.jsonl, keys.json, session.json, numbers.json. tools/perc/card/step3.py grades it."""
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
from .keys import RENDEZVOUS, Announce
from .record import beat
from .share import Share

LOST_S = 2.0                                        # no scene camera this long: is it another map?
ASK_S = 2.0                                         # ... asked this often
RATE_OK = (59.9, 60.1)                              # the card's frames a second (it once ran at 61.3 until replugged)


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
        self.closed, self.error, self.shown, self.stop = False, "", [], False
        self.thread = threading.Thread(target=self._run, name="card-view", daemon=True)

    def start(self):
        self.thread.start()
        return self

    def _run(self):
        try:
            from . import view as v
            k = ctypes.WinDLL("kernel32")
            k.GetCurrentThread.restype = ctypes.c_void_p
            k.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
            k.SetThreadPriority(k.GetCurrentThread(), 2)             # THREAD_PRIORITY_HIGHEST
            win = v.Window(*self.args)
            flip = v.Flip(win.hwnd, False, True)
            while not (win.closed or self.stop):
                win.wait(self.reader.event)
                f = self.reader.take()
                if f is not None:
                    flip.show(f[2])
                    self.shown.append((f[0], f[1], time.perf_counter()))
        except Exception as e:                                       # noqa: BLE001 - told by the loop
            self.error = f"{type(e).__name__}: {e}"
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
    """The Lie Detector's siren beside the looks: `see(on)` per look."""

    def __init__(self, alarm=None):
        if alarm is None:
            from ..runtime.runner import lie_alarm as alarm
        self.alarm, self.on, self.thread = alarm, False, None

    def see(self, on: bool) -> bool:
        """-> True when a Lie Detector has just come up."""
        self.on = bool(on)
        if not self.on or (self.thread is not None and self.thread.is_alive()):
            return False
        self.thread = threading.Thread(target=lambda: self.alarm(lambda: self.on), name="lie-siren", daemon=True)
        self.thread.start()
        return True


class Maps:
    """What a map needs for the card, each made once: the host's kit (runner._load_map), the card's kit per parity, the
    drop pass per parity."""

    def __init__(self, cfg, say):
        from ..perception.liedetector import LieDetector
        from ..profile import active
        from ..runtime.runner import ASSETS, Rig
        from ..nav.identify import MapIdentifier
        prof = active()
        say(f"character: {prof.name} ({prof.path})")
        self.cfg, self.say = cfg, say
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
        from ..runtime.runner import _load_map
        from .drops import CardDropFinder
        from .perceiver import CardPerceiver, card_kit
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
        loc.origin = None                                           # the minimap window is measured afresh, as a hunt does
        return CardPerceiver(self.cfg, self.rig.self_tag, self.kits[key], card, lie_detector=self.rig.lie, locator=loc), None


def serve_card(out_root, cfg, seconds: float = 0.0, frames=None, name: str = source.CARD, view: bool = True, x=None, y=None,
               borderless: bool = False, every: int = 0, maps=None, rendezvous=RENDEZVOUS, say=None, alarm=None,
               dash_prefix: str | None = PREFIX) -> int:
    """`seconds`: the looking time after which it ends (0: until the window is closed). `every`: every Nth look's picture
    into the run's frames (0: none). `frames`, `maps`, `alarm`: the source, `Maps`, the siren (tests). `dash_prefix`: the
    dashboard's channel (share.py; None: none)."""
    from ..runtime.pace import Pacer
    out_root = Path(out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    t00 = time.perf_counter()
    say = say or (lambda m: print(f"{time.perf_counter() - t00:7.2f}s {m}".encode("ascii", "replace").decode(), flush=True))
    arrivals = []
    sh = Share("serve", say, dash_prefix) if dash_prefix else None
    reader = source.Reader(frames if frames is not None else source.card_frames(name),
                           ([sh.tap] if sh else []) + [lambda n, t, f: arrivals.append(t)])   # the dashboard's copy first
    grab = Frames(reader)
    reader.start()
    finder = source.Window(reader, lambda n, t, at: say(f"the game window at {at}" if at else "the game window is not seen"))
    if sh:
        sh.finder = finder
    finder.start()
    viewer = Viewer(reader, "neuro serve --card --observe", x, y, borderless).start() if view else None
    say("the card is open" + (": play by its window; close it to end" if view else " (no window: Ctrl+C ends it)"))
    rc, n, looked, told_rate, told_wait = 0, 0, 0.0, False, ""

    def over():
        return bool(viewer and viewer.closed) or bool(seconds and looked >= seconds)

    def wait(why):
        nonlocal told_wait
        if why != told_wait:
            told_wait = why
            if why:
                say(why)
        if why:
            time.sleep(0.25)

    try:
        maps = maps or Maps(cfg, say)
        while not over():
            if reader.ended:
                rc = 1 if reader.error else 0
                break
            if not told_rate and len(arrivals) > 300:
                told_rate, r = True, beat(arrivals[:301])["fps"]
                say(f"the card's rate: {r:.2f} frames a second" + ("" if RATE_OK[0] <= r <= RATE_OK[1] else
                    " - NOT 60: replug the card's USB cable before anything is measured (PLAN-second-pc P4)"))
            at = finder.where
            if at is None:
                wait("waiting for the game window (the hotkey bar uncovered, 1366x768)")
                continue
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
            per, why = maps.perceiver(m.map_id, at[0] & 1)
            if per is None:
                wait(f"map {m.map_id}: {why}: no looks here")
                time.sleep(1.0)
                continue
            wait("")
            if maps.warm(m.map_id, reader, finder):               # the first looks of a map's parts on the GPU are slow
                per, _ = maps.perceiver(m.map_id, at[0] & 1)       # (a fresh one: the run's trackers begin empty)
            n += 1
            run = out_root / f"{datetime.now():%Y%m%d_%H%M%S}_card_{n}"
            status, took = _observe(run, cfg, maps, per, m.map_id, at, grab, finder, over, Pacer, seconds and seconds - looked,
                                    every, rendezvous, alarm, arrivals, t00, viewer)
            looked += took
            say(f"run {n} ended after {took:.0f} s of looks: {status} -> {run}")
    except KeyboardInterrupt:
        say("quit")
    finally:
        if viewer:
            viewer.close()
            if viewer.error:
                say(f"the window: {viewer.error}")
                rc = 1
        finder.close()
        reader.close()
        if sh:
            sh.close()
    if reader.error:
        say(f"the card: {reader.error}")
    if viewer:
        say(viewer.line())
    b = beat(arrivals)
    if "fps" in b:
        say(f"the card: {b['n']} frames, {b['fps']:.3f} a second, missing {b['missing']}; farthest from its beat "
            f"{b['off_max_ms']:.2f} ms")
    return rc


def _observe(run: Path, cfg, maps, per, map_id, at, grab, finder, over, Pacer, seconds, every, rendezvous, alarm,
             arrivals, t00, viewer) -> tuple:
    """One run on one map -> (how it ended, the seconds it looked)."""
    from ..runtime import session
    from ..runtime.recorder import Recorder
    from ..runtime.runner import ASSETS, _map_name
    rec = Recorder(run, every=every, png=True)
    t0, epoch = time.perf_counter(), time.time()
    first = len(arrivals)

    def say(msg):
        rec.say(f"{time.perf_counter() - t0:7.2f}s {msg}")

    facts = session.facts(cfg, "serve --card --observe", ASSETS, (), {"kind": "card"})
    facts["inputs"] = {**facts.get("inputs", {}), "keys.jsonl": "the keys played through `neuro forward`: t, key, down"}
    session.write(run, facts, epoch)
    keys = Announce(run, t0, rendezvous)
    tail, siren = KeysTail(keys.keys), Siren(alarm)
    rec.log.write(f"map {map_id} {_map_name(map_id)}\n")
    say(f"observing map {map_id} {_map_name(map_id)}, the window at {at}; nothing is pressed")
    pacer = Pacer(grab.grab, cfg.perception.bot_fps)
    say(f"looks {pacer.bot_fps} times a second; the frames' times are their arrival")
    parity, status, start, heard, lost_t, ask_t = at[0] & 1, "stopped", time.perf_counter(), None, None, 0.0
    paused, work, shadow = 0.0, [], per.mob_tracker is not None
    from .perceiver import cut
    swept = Collections().start()
    try:
        while not over():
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
                    while finder.where is None and not over():
                        time.sleep(0.05)
                else:
                    say(f"the window moved to {at}: the other column parity, its parts are made")
                    per, _ = maps.perceiver(map_id, at[0] & 1)
                    parity = at[0] & 1
                paused += time.perf_counter() - w0
                pacer.reset()
                continue
            raw = cut(source.as_frame(f), *at)
            ks = tail.read()
            obs = per.observe(raw, t, None, keys=ks)
            b = time.perf_counter()
            timings = {"tick_ms": round(1000 * (b - a), 2), "age_ms": round(age, 2), "parts": dict(per.parts)}
            events = (per.mob_events if ks is None else per.our_events) or None
            if events:
                timings["ev"] = events
            rec.tick(per.picture if every else None, obs, [], "OBSERVE", timings, facts=per.facts)
            c = time.perf_counter()
            work.append((1000 * (b - a), 1000 * (c - a), age, per.parts.get("self_wide", 0) > 0 or per.parts.get("locate", 0) > 2))
            if heard is None and (ks is not None or t > 2.0):
                heard = ks is not None
                say("your keys through `neuro forward` -> keys.jsonl, the trackers and the events" if heard else
                    "NO KEYS: `neuro forward` is not running from this folder: no casts, no hits by us, until it does")
            elif heard is False and ks is not None:
                heard = True
                say("your keys come now")
            if siren.see(obs.lie_detector):
                say(f"LIE DETECTOR on screen (score {per.facts.lie[1]:.2f}): the siren, until its window is gone")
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
            status = "the window was closed" if viewer and viewer.closed else "time"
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
        nums = {"gc": swept.stop(), "map": map_id, "status": status, "seconds": round(took, 1), "keys": got, "card": beat(arrivals[first:])}
        if work:
            W = np.array([x[:3] for x in work])
            lost = np.array([x[3] for x in work], bool)
            p = lambda v: [round(float(q), 2) for q in np.percentile(v, (50, 90, 99, 100))] if len(v) else []      # noqa: E731
            nums.update(looks=len(work), lost_tag=int(lost.sum()), tick=p(W[~lost, 0]), total=p(W[~lost, 1]), age=p(W[:, 2]),
                        over_33=int((W[~lost, 0] > 33.3).sum()), total_over_33=int((W[~lost, 1] > 33.3).sum()))
            say(f"a tick p50 / p90 / p99 / max {nums['tick']} ms without the {nums['lost_tag']} looks of a lost tag, "
                f"{nums['over_33']} of {len(work) - nums['lost_tag']} over 33.3 (with its line written {nums['total']}, "
                f"{nums['total_over_33']}); the frame's age when taken {nums['age']} ms")
        say(f"keys: {got['lines']} key events from neuro forward" if got else "keys: none (no `neuro forward` answered)")
        (run / "numbers.json").write_text(json.dumps(nums, indent=1), encoding="utf-8")
        rec.close()
    return status, took


def main(a, cfg) -> int:
    """`serve --card --observe` from the command line (neuro/__main__.py; this process is on the performance cores)."""
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    sys.setswitchinterval(0.0005)                                    # the viewer's and the reader's turns come at once
    every = a.frames_every if a.frames_every is not None else (3 if a.frames or a.frames_png else 0)
    return serve_card(a.out, cfg, a.seconds, name=a.card_name, view=not a.no_view, x=a.x, y=a.y, borderless=a.borderless,
                      every=every, dash_prefix=None if getattr(a, "no_dash", False) else PREFIX)
