"""`python -m neuro motor-check OUT --card --arduino PORT [--character NAME] [--only PART ...]` - PLAN-motor step M4b:
the Motor with no game window on this PC. The game runs on the second PC; its keys leave through the board (its USB
plug in that PC), its picture comes back only through the capture card. M3's script (runtime/motor_check.py) on the
card's loop - neuro/card/live.py's reader, pacer, `CardPerceiver` and play window (the card is the second PC's only
screen: the user watches by it); no window of this PC is looked for, focused or guarded. F8 on this PC stops it
(GetAsyncKeyState: whatever window is in front here). `neuro forward` must not run: it holds the board's port (a busy
port is said by the command line and nothing is pressed).

THE GUARD (`CardGuard`, handed to the Motor as its `focused()`: the key clock asks it before every key it writes and
every 0.05 s while nothing is due; the loop once a tick): the link to the board alive, the card's newest frame under
0.1 s old, the card's rate 59.5-60.5 a second (over its last 300 frames, missing ones counted by the beat; not known
before 300 = not focused), and the game window found at the window finder's last look, at the column parity the run
started with. Any of them off: every key up at once (the key clock), and the run ENDS - nothing is pressed again by
itself; a new run is the user's word (the second PC may need the user's hands: PLAN-motor stop rule 8). A hunt has the
same guard and waits for a window that is not seen (card/hunt.py, WHAT THE HUNT WAITS FOR).

THE CARD'S LATENESS L (the part `late`, first in every run: motor_check.py): until it is measured the frames' times are
their arrival and the perceiver gets no keys of ours (the tracker's take-off lag would learn the card's lateness as
the host's: `track/measure.py` keeps its newest 200 cases); from then on every frame's time handed on - to the
perceiver, the tracker and its events, the script, `motor.tick` and `motor.confirm` - is its arrival - L, and our keys
go to the tracker up to that time, as on the host. The looks whose moved time is not later than the last one handed on
(two, at the switch) are passed over. The Motor gives an expectation up L after its window and counts the tick's own
time from the arrival (motor.py, "THE CARD'S LATENESS").

BEFORE THE FIRST LOOK the run's own perceiver looks at 8 frames (its GPU parts' first passes took 40-70 ms a look in
M4b's first live runs) and Python's garbage collection is frozen for the run (card/live.py's `Collections`: a full
collection walks the loaded map, ~30 ms inside one tick, once a run in those runs).

AFTER IT STOPS (F8, the guard, the list's end, the cap): `MotorCheck.after_s` (3 s) more looks, nothing pressed and the
script not asked (mode `after` in ticks.jsonl) - where we stand once every key is up (M4b's stop rows); a card that
gives no frame ends them.

THE RUN'S FOLDER (`OUT/<date_time>_card/`): log.txt, ticks.jsonl (the frame's time handed on as `obs.t`; `timings`:
`arrival` = the frame's arrival on the run's clock, `L`, `age_ms` = how old the frame was when taken, `tick_ms` = the
window cut + observe, the script's part, us, the keys held and down), frames, keys.jsonl (the Motor's), check.json (as
the host's, with `card`: the rate, L and the part `late`, the guard's last word, the looks' numbers, the window's line).
No key hook: the board's keys go to the other PC and never come back here.
"""
from __future__ import annotations

import ctypes
import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

import numpy as np

from ..motor import gestures as G
from .motor_check import FACTS, ROOT, Script, cast_cost, view_of

RATE_N = 300                                    # the card's rate over its last this many frames (5 s)
MAX_AGE_S = 0.1                                 # the newest frame older than this: the card has stopped
UNSEEN = "the game window is not seen in the card's picture"
WARM_LOOKS = 8                                  # the run's own perceiver looks this often before the script's first


def card_rate(arrivals) -> float | None:
    """The card's frames a second over its last RATE_N + 1 arrivals: 1 / the slope of a straight line through
    (the frame's number, its arrival). The arrival is when this process's reader thread got the frame: while the main
    thread holds the interpreter (a map loading) frames come late, then in a burst - counting gaps by the beat read
    67.33 a second on a card at 60.01 (2026-12-20, M4b's first run); the line is moved by such a burst only in
    proportion to its share of the frames. A frame the card never gave lowers it (one in 300: 59.8). None: fewer than
    RATE_N + 1."""
    a = np.asarray(arrivals[-(RATE_N + 1):], float)
    if len(a) < RATE_N + 1:
        return None
    k = np.arange(len(a), dtype=float)
    k -= k.mean()
    slope = float((k * (a - a.mean())).sum() / (k * k).sum())
    return 1.0 / slope if slope > 0 else None


class KeyWatch:
    """The bot's stop key (F8) on its own thread, looked at every `every_s` (GetAsyncKeyState: down now): a press is
    held from its key-down until `pressed` is asked. Asked once a look (33 ms) it missed a short press (2026-12-20, M4b's
    second F8 run: the user pressed, the run walked on)."""

    def __init__(self, names, every_s: float = 0.005, key_down=None):
        import threading
        from .runner import VK, _key_down
        self.key_down, self.every_s = key_down or _key_down, every_s
        self.vk = {n: VK[n] for n in names}
        self.hit = {n: False for n in names}
        self.was = {n: self.key_down(v) for n, v in self.vk.items()}      # a key already down does not count
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="stop-key", daemon=True)

    def start(self) -> "KeyWatch":
        self.thread.start()
        return self

    def look(self) -> None:
        for n, v in self.vk.items():
            now = self.key_down(v)
            if now and not self.was[n]:
                self.hit[n] = True
            self.was[n] = now

    def _run(self) -> None:
        while not self.stop.wait(self.every_s):
            self.look()

    def pressed(self, name) -> bool:
        hit, self.hit[name] = self.hit.get(name, False), False
        return hit

    def close(self) -> None:
        self.stop.set()
        self.thread.join(1)


class CardGuard:
    """The Motor's `focused()` on the card (the module's text). `update()` once a tick: the card's rate; `__call__`
    (from any thread) -> True when keys may be written; `why` = what is off ("" when nothing). `parity`: the column
    parity of the game window the run started with (None: any)."""

    def __init__(self, reader, finder, link, arrivals, clock=time.perf_counter, max_age: float = MAX_AGE_S,
                 rate_ok: tuple | None = None, parity: int | None = None):
        if rate_ok is None:
            from ..card.live import RATE_OK as rate_ok
        self.reader, self.finder, self.link, self.arrivals, self.clock = reader, finder, link, arrivals, clock
        self.max_age, self.rate_ok, self.parity = max_age, rate_ok, parity
        self.rate: float | None = None
        self.why = ""
        self.leaving = False            # the exit from the game (runtime/exit_game.py): the window gone or elsewhere and the card's rate are no reason

    def update(self) -> None:
        self.rate = card_rate(self.arrivals)

    def off(self) -> tuple:
        """(what is off, the words for it), ("", ""): nothing. "board": lost; "asked": it does not answer and is asked again (leonardo.py); "card": no fresh picture; "rate"; "window": not seen; "moved": to the other
        column parity. A hunt waits for some of them (card/hunt.py `_held_up`)."""
        got = self.reader.latest()
        at = self.finder.where
        if self.link is not None and not self.link.ok:
            return "board", "the link to the board is lost"
        if getattr(self.link, "unsure", False):
            return "asked", "the board does not answer, it is asked again"
        if got is None or self.clock() - got[1] > self.max_age:
            return "card", ("no frame from the card" if got is None else
                            f"the card's newest frame is {1000 * (self.clock() - got[1]):.0f} ms old")
        if self.leaving:
            return "", ""
        if self.rate is None:
            return "card", "the card's rate is not known yet (300 frames)"
        if not self.rate_ok[0] <= self.rate <= self.rate_ok[1]:
            return "rate", f"the card's rate is {self.rate:.2f} frames a second (not {self.rate_ok[0]:g}-{self.rate_ok[1]:g})"
        if at is None:
            return "window", UNSEEN
        if self.parity is not None and at[0] & 1 != self.parity:
            return "moved", f"the game window moved to {at}: another column parity"
        return "", ""

    def __call__(self) -> bool:
        kind, self.why = self.off()
        return not kind


def card_check(out, cfg, frames_every: int = 3, video: bool = False, frames=None, maps=None, hotkeys=None,
               view: bool = True, wait_s: float = 180.0) -> int:
    """The command (the module's text). `frames`, `maps`, `hotkeys`, `view`: the card's source, card.live.Maps, the
    F8 poller and the play window (tests)."""
    from .. import keyboard
    from ..card import source
    from ..card.live import Frames, Maps, Viewer
    from .recorder import Recorder
    out = Path(out) / f"{datetime.now():%Y%m%d_%H%M%S}_card"
    rec = Recorder(out, every=frames_every, video=video)
    t0 = time.perf_counter()

    def say(msg):
        rec.say(f"{time.perf_counter() - t0:7.2f}s {msg}")

    link = keyboard.sender()
    if link is None:
        say("NOT STARTED: --card sends its keys through the board only (--arduino PORT): SendInput would type on THIS PC")
        rec.close()
        return 1
    try:
        ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))    # (as serve --card: the window)
    except (OSError, AttributeError):
        pass
    switch = sys.getswitchinterval()
    sys.setswitchinterval(0.0005)                   # the card's reader and the window get their turns at once (live.py)
    arrivals: list = []
    reader = source.Reader(frames if frames is not None else source.card_frames(), [lambda n, t, f: arrivals.append(t)])
    grab = Frames(reader)
    reader.start()
    finder = source.Window(reader, lambda n, t, at: say(f"the game window at {at}" if at else
                                                          "the game window is not seen"), lose=1)
    finder.start()
    viewer = Viewer(reader, "neuro motor-check --card").start() if view else None
    say("the card is open" + (": the second PC's game is in its window" if view else ""))
    status = "not started"
    try:
        guard = CardGuard(reader, finder, link, arrivals)
        end, told = time.perf_counter() + wait_s, ""
        while True:
            guard.update()
            if guard():
                break
            if reader.ended or time.perf_counter() > end or (viewer is not None and viewer.closed):
                say(f"NOT STARTED: {guard.why}" + (f" ({reader.error})" if reader.error else ""))
                return 1
            if guard.why != told:
                told = guard.why
                say(f"waiting: {told}")
            time.sleep(0.25)
        say(f"the card's rate: {guard.rate:.3f} frames a second; the link: {getattr(link, 'port', 'the board')}")
        at = finder.where
        guard.parity = at[0] & 1
        maps = maps or Maps(cfg, say)
        map_id = cfg.perception.map_id
        if map_id is None:
            shots, seen = [], 0
            for _ in range(3):                      # three moments of the minimap, 0.1 s apart (live.py)
                got = reader.latest()
                if got is None or got[0] == seen:
                    time.sleep(0.05)
                    continue
                seen = got[0]
                shots.append(maps.picture(source.as_frame(got[2]), at))
                time.sleep(0.1)
            m = maps.which(shots) if shots else None
            if m is None or m.map_id is None:
                say(f"NOT STARTED: which map? {m.why if m else 'no frame'} - the minimap open and uncovered")
                return 1
            map_id = m.map_id
        per, why = maps.perceiver(map_id, at[0] & 1)
        if per is None:
            say(f"NOT STARTED: map {map_id}: {why}")
            return 1
        if maps.warm(map_id, reader, finder):       # the first looks of a map's parts on the GPU are slow (live.py)
            per, _ = maps.perceiver(map_id, at[0] & 1)
        cfg.perception.map_id = map_id
        mark, end = len(arrivals), time.perf_counter() + 30.0     # the rate again on frames that came after the load
        while not (len(arrivals) - mark > RATE_N and (guard.update() or guard())):
            if reader.ended or time.perf_counter() > end:
                say(f"NOT STARTED: {guard.why or 'no frames from the card after the map was loaded'}")
                return 1
            time.sleep(0.1)
        say(f"map {map_id}; the game window at {at}; the card's rate after the load {guard.rate:.3f} a second")
        status = _live(cfg, rec, t0, say, link, per, reader, grab, finder, guard, arrivals, viewer, hotkeys)
    finally:
        if viewer is not None:
            viewer.close()
        finder.close()
        reader.close()
        sys.setswitchinterval(switch)
        if viewer is not None:
            say(viewer.line())
        rec.close()
    print(f"-> {out}")
    return 0 if status == "ok" else 2


def _live(cfg, rec, t0, say, link, per, reader, grab, finder, guard, arrivals, viewer, hotkeys) -> str:
    from ..card import source
    from ..card.live import Collections, NoFrame, Siren
    from ..card.perceiver import cut
    from ..card.record import beat
    from ..humanize import Humanizer
    from ..keyboard import Keyboard, sender_mark, sender_stats
    from ..motor.library import Library
    from ..motor.motor import Motor
    from ..profile import active
    from .pace import speed_line
    from .pace import Pacer
    from .runner import alarm
    c = cfg.check
    hz = Humanizer(cfg.humanize.jitter, cfg.humanize.seed)
    kb = Keyboard(None, hz, cfg.humanize)           # (its send and release_all only: no window to guard)
    prof = active()
    roles = G.roles_of(prof)
    if per.us is None or per.registry is None:
        say("NOT STARTED: the tracker does not run (no clean scene, no graph of the map): our place and the facts come from it")
        return "not started: no tracker"
    facts = per.registry
    skill, cost = cast_cost(prof, roles.get("attack"))
    if cost is None:
        say(f"NOT STARTED: {prof.path or prof.name} gives no MP cost for the attack skill")
        return "not started: no cast cost"
    style = ROOT / "styles" / f"{cfg.motor.style or c.style}.json"
    if not style.exists():
        say(f"NOT STARTED: no style file {style} (tools/brain/style_fit.py builds it)")
        return "not started: no style"
    lib = Library.load(style, seed=cfg.humanize.seed, smooth=cfg.motor.smooth)
    period = 1.0 / cfg.perception.bot_fps
    start = {n: facts.get(n) for n in FACTS}
    say(f"motor-check --card: {prof.name} ({skill.name}, {cost} MP a cast, the key "
        f"{'casts again while held' if skill.hold else 'casts once a press'}), style {style.name}, the bot looks "
        f"{cfg.perception.bot_fps} times a second; keys through the board on the second PC ({cfg.motor.link_ms:g} ms "
        "added to a write: its \"sent\" time); F8 here stops it")
    say("facts of this character (track/facts.py): " + ", ".join(f"{n} {start[n]}" for n in FACTS))
    motor = Motor(kb.send, guard, hz, cfg.humanize, link=link, mcfg=cfg.motor, t0=t0,
                  log_path=rec.out / "keys.jsonl", style=lib, roles=roles, facts=facts, period=period,
                  attack_holds=bool(skill.hold)).start()
    script = Script(motor, c, hz, cost, say, card=True)
    say("the list: " + ", ".join(script.list))
    stop_key = cfg.keys.stop
    hk = hotkeys or KeyWatch([stop_key]).start()
    sent0 = sender_mark()
    pacer = Pacer(grab.grab, cfg.perception.bot_fps)
    siren = Siren()
    status, speed, work, potion_t, hp_was, level, given, passed = None, [], [], 0.0, None, {}, None, 0
    first = len(arrivals)

    def look(mode: str):
        """One look: the newest frame due, its time handed on (arrival - L), the Motor's tick, the perceiver ->
        (obs, view, the tick's start, the perceiver's end, the timings) or None (no look this time)."""
        nonlocal given, passed
        frame, _ = pacer.next()
        a, arrival = time.perf_counter(), grab.t - t0
        age = 1000 * (grab.taken - grab.t)
        L = script.lateness
        t = arrival - (L or 0.0)
        if given is not None and t <= given:
            passed += 1                             # (the switch to moved times)
            return None
        given = t
        at = finder.where
        if at is None:
            return None                             # (the guard ends a run at its next tick)
        raw = cut(source.as_frame(frame), *at)
        keys = motor.tick(t)
        obs = per.observe(raw, t, None, keys=keys if L is not None else None)
        tp = time.perf_counter()
        v = view_of(per, obs, t, level)
        parts = dict(per.parts)
        timings = {"tick_ms": round(1000 * (tp - a), 2), "age_ms": round(age, 2), "arrival": round(arrival, 4),
                   "L": None if L is None else round(L, 4),
                   "us": {"seen": v.seen, "place": v.place, "x": v.x, "y": v.y, "node": int(per.us.place.node),
                          "mp": [obs.mp_now, obs.mp_max], "hp": [obs.hp_now, obs.hp_max]},
                   "check": {"phase": mode if mode == "after" else script.phase, "attempt": script.attempt},
                   "held": sorted(motor.want), "down": sorted(motor.held()),
                   "events": list(per.our_events or ()), "parts": parts}
        return obs, v, keys, a, tp, timings

    def write(obs, mode, timings, a, tp, tb):
        timings.update(brain_ms=round(1000 * (tb - tp), 2), total_ms=round(1000 * (tb - a), 2))
        parts = timings["parts"]
        speed.append((1000 * (tb - a), parts))
        work.append((1000 * (tp - a), 1000 * (tb - a), timings["age_ms"],
                     parts.get("self_wide", 0) > 0 or parts.get("locate", 0) > 2))
        rec.tick(per.picture if rec.every else None, obs, [], mode, timings, facts=per.facts)

    warmed = 0                                      # THE RUN'S OWN PERCEIVER'S FIRST PASSES: its GPU parts' first
    seen_n = None                                   # looks took 40-70 ms (M4b's first live runs, 2026-12-20) - made
    while warmed < WARM_LOOKS:                      # here, before the script's first look, on the newest frames
        got, at = reader.latest(), finder.where
        if got is None or at is None or reader.ended:
            break
        if got[0] == seen_n:
            time.sleep(0.005)
            continue
        seen_n = got[0]
        per.observe(cut(source.as_frame(got[2]), *at), got[1] - t0, None, keys=None)
        warmed += 1
    given = (reader.latest() or (0, t0))[1] - t0 if warmed else None
    swept = Collections().start()                   # a full garbage collection walks the loaded map: ~30 ms in a tick
    say(f"the perceiver warmed on {warmed} looks; garbage collection frozen for the run (card/live.py's Collections)")
    end = time.perf_counter() + c.seconds
    after, left = False, None
    try:
        while status is None:
            if time.perf_counter() >= end:
                status = f"stopped: the run's cap of {c.seconds:g} s (in part `{script.phase}`)"
                break
            if hk.pressed(stop_key):
                motor.release_all()
                status = f"stopped by {stop_key.upper()} (in part `{script.phase}`) -> every key up"
                break
            guard.update()
            if not guard() or motor.keys.lost_focus:
                motor.release_all()
                status = (f"stopped by the guard: {guard.why or 'a key was refused for it'} -> every key up; nothing is "
                          "pressed again (a new run is the user's word)")
                break
            got = look(script.phase)
            if got is None:
                continue
            obs, v, keys, a, tp, timings = got
            if per.shadow_error:
                status = f"aborted: the tracker stopped ({per.shadow_error})"
                break
            if obs.lie_detector:
                motor.release_all()
                siren.see(True)                     # (it sounds on after the run: at most 120 s)
                status = "STOPPED: lie detector -> every key up"
                break
            if obs.hp_now is not None:
                if hp_was is not None and obs.hp_now < hp_was:
                    say(f"HP {hp_was} -> {obs.hp_now}: we were hit - this stretch is not quiet")
                hp_was = obs.hp_now
                if obs.hp < cfg.safety.hp_potion_at and obs.hp_potions and "hp" in roles and v.t >= potion_t:
                    motor.play(G.Tap("hp", urgent=True))
                    potion_t = v.t + hz.between(1.5, 3.0)
                    say(f"HP {obs.hp:.0%} -> an HP potion")
                if obs.hp < cfg.safety.hp_stop and not obs.hp_potions:
                    motor.release_all()
                    status = f"STOPPED: HP {obs.hp:.0%}"
                    alarm()
                    break
            going = script.step(v, keys=keys)
            write(obs, script.phase, timings, a, tp, time.perf_counter())
            if not going:
                status = script.status
        left = sorted(motor.held())
        motor.release_all()
        after = True
        say(f"{status} -> {c.after_s:g} s more of looks, nothing pressed (where we stand once every key is up)")
        t_end = time.perf_counter() + c.after_s
        while time.perf_counter() < t_end:
            got = look("after")
            if got is not None:
                obs, v, keys, a, tp, timings = got
                write(obs, "after", timings, a, tp, time.perf_counter())
    except NoFrame as e:
        if after:
            say(f"the looks after it ended: the card: {e}")
        else:
            status = f"stopped: the card: {e}"
    except Exception as e:                          # noqa: BLE001 - report it; keys are released below
        if after:
            say(f"the looks after it ended: {type(e).__name__}: {e}")
        else:
            status = f"aborted: {type(e).__name__}: {e}"
        rec.log.write(traceback.format_exc())
    finally:
        gc_line = swept.stop()
        if hotkeys is None:
            hk.close()
        left = sorted(motor.held()) if left is None else left
        motor.release_all()
        motor.stop()
        kb.release_all()
    say(status)
    late = sorted(motor.late)
    q = (lambda p: round(1000 * late[min(len(late) - 1, int(p * len(late)))], 3)) if late else (lambda p: None)
    nums = {"looks": len(work), "passed_at_the_switch": passed, "card": beat(arrivals[first:]), "gc": gc_line,
            "warmed": warmed}
    if work:
        W = np.array([x[:3] for x in work])
        lost = np.array([x[3] for x in work], bool)
        p = lambda v: [round(float(x), 2) for x in np.percentile(v, (50, 90, 99, 100))] if len(v) else []    # noqa: E731
        nums.update(lost_tag=int(lost.sum()), tick=p(W[~lost, 0]), total=p(W[~lost, 1]), age=p(W[:, 2]),
                    over_33=int((W[~lost, 0] > 33.3).sum()), total_over_33=int((W[~lost, 1] > 33.3).sum()))
    board = sender_stats(sent0)
    measure = per.ours[0] if per.ours else None
    out = script.record()
    out.update({
        "status": status, "character": prof.name, "profile": str(prof.path), "map": cfg.perception.map_id,
        "style": style.name, "bot_fps": cfg.perception.bot_fps, "period": period, "board": True,
        "link_ms": cfg.motor.link_ms, "skill": skill.name, "cost": cost, "attack_holds": bool(skill.hold),
        "roles": roles, "facts_start": start, "facts": {n: facts.get(n) for n in FACTS},
        "measured": measure.report() if measure else {}, "fact_lines": measure.lines if measure else [],
        "held_at_exit": left, "late_ms": {"n": len(late), "p50": q(0.5), "p99": q(0.99), "max": q(1.0)},
        "motor_line": motor.late_line(), "board_line": board, "hook": {"line": "none: the keys go to the other PC"},
        "rate_line": pacer.line(),
        "card": {"rate": guard.rate, "lateness": script.lateness, "late": script.late, "guard": guard.why,
                 "numbers": nums, "window": viewer.line() if viewer is not None else None}})
    (rec.out / "check.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    say("keys down when the run ended, before the release: " + (", ".join(left) or "none"))
    say(f"confirmed: {out['confirmed']['takeoff']} take-offs, {out['confirmed']['cast']} casts; expected and not seen: "
        f"{len(out['missed'])}; refused gestures: {sum(1 for g in out['gestures'] if g['refused'])}")
    say(motor.late_line())
    if board:
        say(board)
    say(speed_line(speed))
    say(pacer.line())
    if work:
        say(f"a tick (the cut + observe) p50 / p90 / p99 / max {nums['tick']} ms without the {nums['lost_tag']} looks of "
            f"a lost tag, {nums['over_33']} of {len(work) - nums['lost_tag']} over 33.3; the frame's age when taken "
            f"{nums['age']} ms; looks passed over at the switch to moved times: {passed}")
    b = nums["card"]
    if "fps" in b:
        say(f"the card: {b['n']} frames, {b['fps']:.3f} a second, missing {b['missing']}")
    return status
