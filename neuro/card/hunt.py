"""A hunt on the second PC (PLAN-card-hunt C4-C7): `serve --card --arduino PORT --brain utility --character NAME`, F7 or
the dashboard's Hunt while observing. The card's perception, the utility brain and the Motor in one program; the keys
through the board, whose owner (card/hands.py) is the bot for the hunt.

THE LOOK is M4b's (runtime/motor_card.py): the newest card frame due at 30 a second, the game window's bytes cut out, its
time handed on = its arrival - L; the Motor's tick, the CardPerceiver, then the hunt's per-look body - the brain's step,
the Door, the record, the snapshot - which the host's loop calls too (runtime/hunt_utility.HuntBody).

THE START (refused with its reason in the log, nothing pressed: no --brain utility, the guard false, the style, the area,
the tracker): the owner at that moment is remembered; the phase "hunt starting", the owner -> `bot`; a fresh perceiver
looks at 8 frames (its GPU parts' first passes); garbage collection frozen (card/live.Collections); then "hunting":
FIRST L - `late_jumps` (12) jumps in place, each asked once we have stood `settle_s`, the take-off seen against the
jump key's sent time (MotorCheck: L = their median less the host's take-off lag; outside `late_band_s` or a jump
with no take-off in `late_takeoff_s`: the hunt ends - PLAN-motor's rules 11, 12, this plan's stop rule 4). A jump during
which our HP fell is made again (at most `late_jumps` times). Until L is known the times handed on are the arrivals
and the perceiver gets no keys of ours (its take-off lag would learn L as the host's); from then on the Motor's
`lateness` and the Situation's `late` (brain/utility/situation.py: the free branch's horizon, the walk up to now) are
L, and our keys go to the tracker up to the moved time. Then the brain, every look.

THE GUARD (motor_card.CardGuard: the board's link, the card's newest frame under 0.1 s, its rate 59.9-60.1, the window
at its column parity). The Motor's `focused()` = the guard AND the owner is `bot` (BotKeys asks the owner again under
the board's lock as it writes). The guard false: every key up, the hunt ends with its reason and the alarm, the owner
`pc1` - nothing is pressed again by itself. A lost board is the guard's too (hands.tick has made the owner `pc1`).

THE PROGRAM'S KEYS AND THE DASHBOARD'S COMMANDS, polled every look and in every wait (C7: no stretch of a loaded map
goes without a poll for longer than a look): Control (Print Screen / `control` on, off, or empty = switch) -> the phase
"control": every key of the bot up, the owner `user` (the user's keyboard types on the second PC), the looks go on
with the user's keys handed to the tracker, no brain step; again -> the owner `bot`, `brain.reset()`, the EXP meter's
pause closed, "hunting". Control in the middle of L's jumps: they begin again once it is off. Stop (F8 / `stop`), the viewer closed, Exit: every key up, the hunt ends, the owner as
remembered. Abort (`abort`): the owner `pc1` at once (the board's all-up), the hunt ends, the ack once the keys are
up. F7 (a hunt runs), F9, F10 (between hunts): said, nothing done. Flag: a numbered line and that number in the
next record. The Lie Detector: every key up, the siren, the hunt ends, the owner `user` (the user answers from this
seat). The brain's own stop, an error: every key up, the alarm, the owner as remembered. The scene camera lost: as on
the host (keys up, no brain step until it is found).

THE END: every key up, the owner switched, then `MotorCheck.after_s` (3 s) more looks with nothing pressed (mode AFTER:
where we stand once every key is up - G2's stop rows, as motor-check's).

THE RUN'S FOLDER (`OUT/<date_time>_card_hunt_<n>/`): log.txt, ticks.jsonl (the host's record + `arrival`, `L`,
`age_ms`; mode CONTROL / LATE / AFTER for the looks with no brain step), keys.jsonl (the Motor's), user/keys.jsonl (the user's
keys through the board in this hunt), numbers.json. The snapshot a look: the host's (link.snapshot) with `L` (s) and
`age_ms` at its top level; in Control the look's (link.look_snapshot) with the user's keys. board.jsonl is the
program's (hands.BoardLog).
"""
from __future__ import annotations

import json
import statistics
import threading
import time
import traceback
from pathlib import Path

import numpy as np

from ..motor import gestures as G

WARM_LOOKS = 8                                      # the hunt's own perceiver looks this often first (motor_card)


class Lateness:
    """L by the hunt's own jumps (the module's text). `step(view, keys, hp)` once a look -> True once it is over: `L`
    set, or `why` (the hunt does not go on). `motor`: the hunt's Motor; `c`: config.MotorCheck."""

    def __init__(self, motor, c, say):
        self.m, self.c, self.say = motor, c, say
        self.jk = motor.roles.get("jump")
        self.v, self.hp = None, None
        self.downs: list = []
        self.L: float | None = None
        self.why: str | None = None
        self.jumps: list = []
        self.again = 0
        self.gen = self._run()

    def step(self, v, keys, hp) -> bool:
        if keys:
            self.downs += [k["t"] for k in keys if k["key"] == self.jk and k["down"]]
        self.v, self.hp = v, hp
        try:
            next(self.gen)
            return False
        except StopIteration:
            return True

    def _standing(self):
        since = None
        while True:
            v = self.v
            if v.seen and v.place == "stand" and not self.m.held():
                since = v.t if since is None else since
                if v.t - since >= self.c.settle_s:
                    return
            else:
                since = None
            yield

    def _stop(self, why: str) -> None:
        self.m.release_all()
        self.why = why
        self.say(why)

    def _run(self):
        c, lags = self.c, []
        while len(lags) < c.late_jumps:
            yield from self._standing()
            h = self.m.play(G.Jump(None, False))
            if h.refused:
                return self._stop(f"L: jump {len(self.jumps) + 1} was refused ({h.why})")
            j = {"asked": round(self.v.t, 4)}
            self.jumps.append(j)
            n0, low0 = len(self.downs), self.hp
            while len(self.downs) == n0:                # its key-down, as the clock sent it
                yield
            key, prev, low = self.downs[n0], None, self.hp
            j["key"] = round(key, 4)
            while True:
                v = self.v
                low = self.hp if low is None or (self.hp is not None and self.hp < low) else low
                if v.seen and v.place == "air" and prev is not None and prev.place == "stand" and v.t > key:
                    j["air"], j["lag"] = round(v.t, 4), round(v.t - key, 4)
                    break
                if v.t - key > c.late_takeoff_s:
                    if low0 is not None and low is not None and low < low0:
                        break                           # (a mob's hit: the key came in its knock-back, no jump)
                    return self._stop(f"stopped: the jump key at {key:.3f} s (L's jump {len(self.jumps)}) showed no "
                                      f"take-off in {c.late_takeoff_s:g} s - a key the picture must show and does not "
                                      "(PLAN-motor stop rule 11) -> every key up")
                prev = v if v.seen else prev
                yield
            while not (self.v.seen and self.v.place == "stand"):
                low = self.hp if low is None or (self.hp is not None and self.hp < low) else low
                yield
            j["landed"] = round(self.v.t, 4)
            if low0 is not None and low is not None and low < low0:
                j["hit"] = [low0, low]
                self.again += 1
                self.say(f"L: jump {len(self.jumps)}: HP {low0} -> {low} during it - made again")
                if self.again > c.late_jumps:
                    return self._stop(f"stopped: L's jumps were hit {self.again} times - the hunt needs a quiet spot "
                                      "to start")
                continue
            lags.append(j["lag"])
            self.say(f"L: jump {len(self.jumps)}: key {key:.3f} s -> first air look {j['air']:.3f} s "
                     f"({1000 * j['lag']:.0f} ms)")
        lags.sort()
        med = statistics.median(lags)
        L = med - c.host_takeoff_lag_s
        lo, hi = c.late_band_s
        line = (f"the card's lateness L = {1000 * L:.1f} ms: key -> first air look median {1000 * med:.1f} ms (min "
                f"{1000 * lags[0]:.0f}, max {1000 * lags[-1]:.0f}; {len(lags)} jumps, {self.again} made again) less the "
                f"host's {1000 * c.host_takeoff_lag_s:.0f}")
        self.say(line)
        if not lo <= L <= hi:
            return self._stop(f"stopped: the card's lateness {1000 * L:.1f} ms is outside {1000 * lo:.0f}-"
                              f"{1000 * hi:.0f} (stop rule 4: the hardware's state - the card's USB cable, the second "
                              "PC's settings)")
        self.L = L


def offered_arg(link) -> str | None:
    """The argument of the command the dashboard offers on this pass (`control`: "on" / "off" / ""), None: none."""
    cmd = getattr(link, "_offer", None)
    return None if cmd is None else (cmd[2] or "")


def publish_hunt(link, n: int, obs, mode: str, timings: dict, flags, L, age_ms) -> None:
    """A hunt look's snapshot (link.snapshot, the host's) with `L` (s) and `age_ms` at its TOP level - where the dashboard
    reads them (PLAN-dashboard step 10); the card's picture went to the block on the reader's thread."""
    from ..dash.link import _safe, snapshot
    if not link.on:
        return
    hud = {"hp": obs.hp_now, "hp_max": obs.hp_max, "mp": obs.mp_now, "mp_max": obs.mp_max}
    snap = snapshot(n, obs.t, mode, hud, timings, link.where, flags)
    snap.update(L=None if L is None else round(L, 4), age_ms=age_ms)
    _safe(lambda self, k, d: self._put(k, d))(link, n, snap)


class Hunt:
    """One hunt (the module's text). `run()` -> its status. `panel`: card/live.Panel (the link, the hands, the commands);
    `maps`: card/live.Maps; `area`: the graph nodes (platform mode's marks; None: the whole map); `alarm`, `siren`: the
    stop's beeps and the Lie Detector's siren (tests)."""

    def __init__(self, cfg, run: Path, panel, maps, map_id: int, at, reader, grab, finder, arrivals, over, area=None,
                 alarm=None, siren=None, n: int = 1, every: int = 0):
        self.cfg, self.run_dir, self.panel, self.maps, self.map_id = cfg, Path(run), panel, maps, map_id
        self.at, self.reader, self.grab, self.finder, self.arrivals, self.over = at, reader, grab, finder, arrivals, over
        self.area, self.n, self.every = area, n, every
        if alarm is None:
            from ..runtime.runner import alarm
        # (on its own thread: 1.5 s of beeps, and the switch, the polls and the looks after the end wait for no sound)
        self.alarm = lambda: threading.Thread(target=alarm, name="stop-alarm", daemon=True).start()
        self.siren = siren
        self.hands, self.link = panel.hands, panel.link
        self.status: str | None = None
        self.end_owner: str | None = None               # who gets the keys when it ends (None: as remembered)
        self.control_on = False
        self.polls: list = []                           # when each poll was made (perf_counter): C7's check
        self.numbers: dict = {}

    # ---- the commands, every look and in every wait
    def poll(self, in_hunt: bool = True) -> None:
        """The program's keys and the dashboard's commands (the module's text): Panel.look with this hunt's handler."""
        self.polls.append(time.perf_counter())
        self.panel.look(self._keys if in_hunt else self._keys_before)

    def _keys_before(self, keys) -> None:
        """Before the hunt's keys are the bot's (the warm looks): only a stop, an abort and Exit count."""
        self._keys(keys, starting=True)

    def _keys(self, keys, starting: bool = False) -> None:
        h, link, say = self.hands, self.link, self.say
        arg = offered_arg(link) if link.on else None
        if link.take("abort"):
            self.end_owner = "pc1"
            h.switch("pc1", "abort")
            self.motor_release()
            self.status = self.status or "aborted by the dashboard -> every key up, the keys this PC's"
        if keys.pressed("printscreen") and not starting and self.status is None:
            if arg is None or arg == "" or (arg == "on") != self.control_on:
                self._control(not self.control_on)
        for name in ("f7", "f9", "f10"):
            if keys.pressed(name):
                say(f"{'the dashboard' + chr(39) + 's ' if keys.by_ui else ''}{name.upper()}: "
                    + ("a hunt runs" if name == "f7" else "between hunts only") + " - nothing done")
        if keys.pressed("f8") and self.status is None:
            self.status = "stopped by " + ("the dashboard's Stop" if keys.by_ui else "F8")

    def motor_release(self) -> None:
        m = getattr(self, "motor", None)
        if m is not None:
            m.release_all()

    def _control(self, on: bool) -> None:
        h, say = self.hands, self.say
        if on:
            self.motor_release()
            h.switch("user", "control")
            self.control_on, self.control_t = True, time.perf_counter()
            self.link.phase("control", True)
            say("CONTROL ON: the bot is paused, your keyboard types on the second PC (Print Screen = back to the bot)")
        else:
            h.switch("bot", "control")
            self.control_on = False
            late = getattr(self, "late", None)
            if late is not None and late.L is None and late.why is None:    # L's jumps begin again
                self.late = Lateness(self.motor, self.cfg.check, say)
                say("L's jumps begin again (Control came while they were made)")
            body = getattr(self, "body", None)
            if body is not None:
                body.exp.pause(time.perf_counter() - self.control_t)
                body.tg0 = None
                body.brain.reset()
            self.link.phase("hunting", False)
            say("CONTROL OFF: the bot hunts again (the brain starts afresh)")
        self.controls = getattr(self, "controls", 0) + 1

    # ---- the hunt
    def run(self) -> str:
        from ..runtime.recorder import Recorder
        self.rec = rec = Recorder(self.run_dir, every=self.every, png=True)
        link = self.link
        rec.tee = link.log if link.on else None
        self.t0 = time.perf_counter()
        self.say(f"hunt {self.n} on map {self.map_id}, the game window at {self.at}")
        rec.log.write(f"map {self.map_id}\n")
        if self.area:
            rec.log.write(f"marked nodes {','.join(map(str, sorted(self.area)))}\n")
        try:
            status = self._run()
        except Exception as e:                          # noqa: BLE001 - reported; keys up below
            status = self.status = f"aborted: {type(e).__name__}: {e}"
            rec.log.write(traceback.format_exc())
            self.motor_release()
        finally:
            self._finish()
        return self.status or status

    def say(self, msg) -> None:
        self.rec.say(f"{time.perf_counter() - self.t0:7.2f}s {msg}")

    def _not(self, why: str) -> str:
        self.say(f"NOT STARTED: {why}")
        self.status = "not started: " + why.split(":")[0]
        return self.status

    def _run(self) -> str:
        from ..humanize import Humanizer
        from ..motor.motor import Motor
        from ..runtime import hunt_utility as H
        from ..runtime.motor_card import CardGuard
        from .live import Collections
        cfg, hands, link, say = self.cfg, self.hands, self.link, self.say
        if not cfg.utility.use:
            return self._not("this program hunts with the utility brain: start it with --brain utility")
        if hands is None:
            return self._not("no board: start it with --arduino PORT")
        guard = self.guard = CardGuard(self.reader, self.finder, hands.leo, self.arrivals, parity=self.at[0] & 1)
        guard.update()
        if not guard():
            return self._not(f"the guard: {guard.why}")
        per, why = self.maps.perceiver(self.map_id, self.at[0] & 1)       # a fresh one: the hunt's trackers begin empty
        self.poll()
        if per is None:
            return self._not(f"map {self.map_id}: {why}")
        self.per = per
        hz = self.hz = Humanizer(cfg.humanize.jitter, cfg.humanize.seed)
        graph = getattr(getattr(per, "kit", None), "graph", None)
        try:
            style = H.load_style(cfg)
            area = H.area_of(cfg, graph, self.map_id, self.area)
            brain, lib, prof = H.make_brain(cfg, per, style, hz, self.map_id, graph, area, say)
        except H.NotStarted as e:
            return self._not(str(e))
        self.poll()
        self.before = hands.owner
        link.phase("hunt starting", True)
        hands.switch("bot", "hunt")
        cfg.motor.use = "new"
        self.motor = motor = Motor(hands.bot.send, lambda: guard() and hands.owner == "bot", hz, cfg.humanize,
                                   link=hands.bot, mcfg=cfg.motor, t0=self.t0, log_path=self.rec.out / "keys.jsonl",
                                   style=lib, roles=G.roles_of(prof), facts=per.registry,
                                   period=1.0 / cfg.perception.bot_fps, attack_holds=H.attack_holds(prof)).start()
        door = H.Door(motor, style, hz, cfg.utility, graph)
        self.body = body = H.HuntBody(cfg, self.rec, say, link, per, brain, door, motor, prof, H.Expected(motor),
                                      self._on_lie, self.alarm, publish=self._publish)
        self.user = hands.run_keys(self.rec.out / "user", self.t0)
        self.sent0 = hands.leo.mark()
        say(f"the owner of the keys before the hunt: {self.before} (back to it when the hunt ends by a stop); the bot's "
            "now")
        self._warm()
        if self.status is not None:
            return self.status
        self.swept = Collections().start()
        link.phase("hunting", False)
        return self._loop(per, guard, motor, body, brain)

    def _warm(self) -> None:
        from . import source
        from .perceiver import cut
        seen, warmed = None, 0
        while warmed < WARM_LOOKS and self.status is None:
            self.poll(in_hunt=False)
            got, at = self.reader.latest(), self.finder.where
            if got is None or at is None or self.reader.ended:
                break
            if got[0] == seen:
                time.sleep(0.005)
                continue
            seen = got[0]
            self.per.observe(cut(source.as_frame(got[2]), *at), got[1] - self.t0, None, keys=None)
            warmed += 1
        self.numbers["warmed"] = warmed
        self.given = (self.reader.latest() or (0, self.t0))[1] - self.t0 if warmed else None

    def _loop(self, per, guard, motor, body, brain) -> str:
        from ..runtime.motor_check import view_of
        from ..runtime.pace import Pacer
        from . import source
        from .live import NoFrame
        from .perceiver import cut
        cfg, hands, say = self.cfg, self.hands, self.say
        late = self.late = Lateness(motor, cfg.check, say)
        L, level, passed = None, {}, 0
        pacer = self.pacer = Pacer(self.grab.grab, cfg.perception.bot_fps)
        self.work, self.lates = [], []
        try:
            while self.status is None:
                self.poll()
                if self.status is not None:
                    break
                if self.over():
                    self.status = "stopped: the program is ending (the window closed, Exit)"
                    break
                guard.update()
                if not guard():
                    motor.release_all()
                    self.end_owner = "pc1"
                    self.status = (f"stopped by the guard: {guard.why} -> every key up; nothing is pressed again "
                                   "(a new hunt is your word)")
                    self.alarm()
                    break
                tick0 = time.perf_counter()
                frame, _ = pacer.next()
                arrival = self.grab.t - self.t0
                age = round(1000 * (self.grab.taken - self.grab.t), 2)
                t = arrival - (L or 0.0)
                if self.given is not None and t <= self.given:
                    passed += 1                         # (the switch to moved times)
                    continue
                self.given = t
                at = self.finder.where
                if at is None:
                    continue                            # (the guard ends the hunt at its next look)
                raw = cut(source.as_frame(frame), *at)
                keys = motor.tick(t)
                user = self.user.read()
                mine = keys if L is not None else None
                if self.control_on or user:
                    mine = sorted((mine or []) + user, key=lambda k: k["t"])
                obs = per.observe(raw, t, None, keys=mine)
                tp = time.perf_counter()
                extra = {"arrival": round(arrival, 4), "L": None if L is None else round(L, 4), "age_ms": age}
                self._age = age
                if (L is None or self.control_on) and (obs.lie_detector or per.mob_tracker is None):
                    motor.release_all()                 # (in a brain look the body says it)
                    if obs.lie_detector:
                        self._on_lie(say)
                        self.status = "STOPPED: lie detector"
                    else:
                        self.status = f"STOPPED: the tracker stopped ({per.shadow_error})"
                        self.alarm()
                    break
                if self.control_on:                     # the user's turn: looks, no brain step
                    self._quiet_look(t, obs, user, user, tick0, tp, extra, "CONTROL")
                    continue
                if L is None:                           # FIRST L: the jumps in place, no brain step
                    late = self.late
                    v = view_of(per, obs, t, level)
                    done = late.step(v, keys, obs.hp_now)
                    self._quiet_look(t, obs, keys, user, tick0, tp, extra, "LATE")
                    if done:
                        self.numbers["late"] = {"L": late.L, "jumps": late.jumps, "again": late.again}
                        if late.L is None:
                            self.status = late.why
                            break
                        L = motor.lateness = brain.look.late = late.L
                        say("L set for the rest of the hunt: every frame's time handed on is its arrival - L; the brain "
                            "now")
                    continue
                body.begin(keys)
                if not body.look(t, per.picture if self.every else None, obs, keys, tick0, self.grab.taken, tp, extra):
                    self.status = body.status
                    break
                taken = self.grab.taken                 # (the work of a look: from its frame taken, not the wait)
                self.work.append((1000 * (tp - taken), 1000 * (time.perf_counter() - taken), age))
        except NoFrame as e:
            motor.release_all()
            self.end_owner = "pc1"
            self.status = f"stopped: the card: {e}"
        self.numbers.update(passed_at_the_switch=passed, L=L)
        return self.status

    def _after(self, secs: float) -> None:
        """THE LOOKS AFTER THE END (as motor-check's, M4b): `secs` more looks, nothing pressed and no brain step, the
        commands still polled - where we stand once every key is up (G2's stop rows). Mode AFTER, our place in
        `timings.us`. A card that gives no frame ends them."""
        from . import source
        from .live import NoFrame
        from .perceiver import cut
        per, L, n = self.per, getattr(self.motor, "lateness", 0.0) or 0.0, 0
        end = time.perf_counter() + secs
        try:
            while time.perf_counter() < end:
                self.poll(in_hunt=False)
                tick0 = time.perf_counter()
                frame, _ = self.pacer.next()
                at = self.finder.where
                if at is None:
                    continue
                arrival = self.grab.t - self.t0
                t = arrival - L
                if self.given is not None and t <= self.given:
                    continue
                self.given = t
                obs = per.observe(cut(source.as_frame(frame), *at), t, None, keys=self.user.read())
                p = getattr(per.us, "place", None)
                us = ({"x": round(float(p.x), 1), "y": round(float(p.y), 1), "place": int(p.place)}
                      if p is not None and per.us.seen and p.x is not None else None)
                timings = {"tick_ms": round(1000 * (time.perf_counter() - tick0), 2), "arrival": round(arrival, 4),
                           "L": round(L, 4) if L else None, "us": us, "down": sorted(self.motor.held())}
                self.rec.tick(None, obs, [], "AFTER", timings, facts=None)
                n += 1
        except NoFrame as e:
            self.say(f"the looks after the end: the card: {e}")
        self.numbers["after_looks"] = n
        self.say(f"{n} looks after the end, nothing pressed (where we stand once every key is up)")

    def _quiet_look(self, t, obs, keys, shown, tick0, tp, extra, mode) -> None:
        """A look with no brain step (L's jumps, Control): its record and the look's snapshot."""
        body, link = self.body, self.link
        body.frames_n += 1
        if mode == "LATE":
            body.owed += [[k["t"], k["key"], k["down"]] for k in keys]
        tb = time.perf_counter()
        timings = {"tick_ms": round(1000 * (tp - tick0), 2), "total_ms": round(1000 * (tb - tick0), 2), **extra,
                   "keys": [[k["t"], k["key"], k["down"]] for k in shown] if mode == "CONTROL" else body.owed,
                   "down": sorted(self.motor.held()) if mode == "LATE" else sorted(self.user.state.down),
                   "parts": dict(self.per.parts)}
        if mode == "LATE":
            body.owed = []
        if link.on:
            timings["parts"]["publish"] = link.spent()
            if mode == "CONTROL":
                link.look(self.rec.n + 1, obs, timings, self.rec.flags)
            else:
                publish_hunt(link, self.rec.n + 1, obs, mode, timings, self.rec.flags, extra["L"], extra["age_ms"])
        self.rec.tick(self.per.picture if self.every else None, obs, [], mode, timings, facts=self.per.facts)

    def _publish(self, n, frame, obs, mode, timings, flags=()) -> None:
        publish_hunt(self.link, n, obs, mode, timings, flags, timings.get("L"), timings.get("age_ms"))

    def _on_lie(self, say) -> None:
        """The Lie Detector (the keys are up already): the siren, the keyboard to the second PC for the user."""
        self.end_owner = "user"
        self.hands.switch("user", "lie detector")
        if self.siren is not None:
            self.siren.see(True)
        self.link.phase("siren", True)
        say("LIE DETECTOR on screen -> every key up, the siren; YOUR KEYBOARD TYPES ON THE SECOND PC: answer it; a new "
            "hunt is your word")

    def _finish(self) -> None:
        hands, link, say = self.hands, self.link, self.say
        motor, body = getattr(self, "motor", None), getattr(self, "body", None)
        if motor is not None:
            left = sorted(motor.held())
            motor.release_all()
            motor.stop()
            owner = self.end_owner or self.before
            if hands.lost:
                owner = "pc1"
            if hands.owner != owner:
                hands.switch(owner, "the hunt ended")
            say(f"the hunt ended: keys down before the release {', '.join(left) or 'none'}; the owner of the keys "
                f"now {hands.owner}")
            link.phase("hunt ending", True)             # (every key is up: an abort is acked now, not after the looks)
            if getattr(self, "pacer", None) is not None:
                self._after(self.cfg.check.after_s)
            if getattr(self, "swept", None) is not None:
                self.numbers["gc"] = self.swept.stop()
            if body is not None:
                body.end(time.perf_counter() - self.t0)
            say(f"keys: {motor.sent} key events sent")
            say(motor.late_line())
            say(hands.leo.stats(self.sent0))
            if getattr(self, "user", None) is not None:
                self.numbers["user_keys"] = self.user.end(time.perf_counter())
        status = self.status or "ended"
        if body is not None:
            body.summary(status, time.perf_counter() - self.t0)
        else:
            say(status)
        if getattr(self, "pacer", None) is not None:
            say(self.pacer.line())
        if getattr(self, "work", None):
            w = np.array(self.work)
            p = lambda v: [round(float(q), 2) for q in np.percentile(v, (50, 90, 99, 100))]     # noqa: E731
            self.numbers.update(looks=len(w), tick=p(w[:, 0]), total=p(w[:, 1]), age=p(w[:, 2]),
                                total_over_33=int((w[:, 1] > 33.3).sum()))
            say(f"a look (the cut + observe) p50 / p90 / p99 / max {self.numbers['tick']} ms, with the brain and the "
                f"record {self.numbers['total']}, {self.numbers['total_over_33']} over 33.3; the frame's age when taken "
                f"{self.numbers['age']} ms")
        if self.polls:
            gaps = np.diff(self.polls) if len(self.polls) > 1 else np.zeros(1)
            self.numbers["polls"] = {"n": len(self.polls), "gap_max_ms": round(1000 * float(gaps.max()), 1)}
            say(f"polls: {len(self.polls)}, the longest gap between two {self.numbers['polls']['gap_max_ms']} ms")
        self.numbers.update(status=status, controls=getattr(self, "controls", 0), owner_at_end=hands.owner,
                            t0_perf=self.t0)            # (a look's t + this = perf_counter: board.jsonl's clock)
        (self.rec.out / "numbers.json").write_text(json.dumps(self.numbers, indent=1, default=str), encoding="utf-8")
        link.phase("observing", True)
        self.rec.close()
