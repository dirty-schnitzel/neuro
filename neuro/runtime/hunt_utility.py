"""The live loop of a hunt with the utility brain (`run` / `serve --brain utility`; PLAN-utility.md B1):

    capture -> the Perceiver + the tracker (us, mobs, players, spawn points, slots, meters; our sent keys handed in)
            -> brain/utility: the Situation, tier 1, tier 2 -> intents
            -> the Door: each intent to the Motor (neuro/motor/), by the profile's key for its role
            -> ticks.jsonl: the tick with the decision log (timings.u), what the brain cost (timings.brain_ms) and
               what the brain acted on (timings.track, `track_log`: us and the tracker's mob records as the Situation
               took them - a gate's row on "a seen live mob's body in the box" is graded on these, not on world.py's)

THE RECORD OF A TICK also holds what the dashboard shows (PLAN-dashboard.md D1; neuro/dash/link.py puts the same values
into its snapshot, so a finished run replays): timings.keys = OUR key events sent since the last tick, [t, key, down] -
the last ones, the release at the end, are in keys.jsonl alone -, timings.exp = the ExpMeter's total, rate over the hunt
and over the last 5 minutes, timings.gap_ms = since the frame perceived before (null after a pause), timings.serve =
F10's mode, a recording runs, a dashboard watches (1) and takes the picture (2); timings.parts.publish = the
dashboard's own cost.
THE EVENTS ARE LINES OF THE LOG: one a cast with its result and a potion's step (the brain's own words), the active
goal's changes, a hit on us (runtime/hits.py: said half a second after it, once it is sure), every re-read of the
character's file (profile.News).

It reads THE TRACKER'S STATE directly (the Perceiver's `us`, `mob_tracker.records`, `registry`, `our_events`: until
PLAN-utility's switch they run in the Perceiver's shadow beside world.py) and always runs on the Motor - the tracker
needs our keys as they were sent. It does not start without them: no tracker (config Track.shadow off, no graph),
no style file, an `--area` node the map does not have.

OUTSIDE THE BRAIN, as in every hunt (runtime/hunt_v2.py): the Lie Detector -> keys up, siren, stop; the game not
focused, its window moved or not 1366x768 -> keys up, pause; the scene camera not found -> every key released and no
brain step until it is found again (so no potion is pressed meanwhile either: PLAN-utility B1, "as today"); the
tracker stopped by an error -> stop. THE BRAIN'S STOPS (B12): its own reason -> keys up, the alarm.

THE DOOR (`Door`). The brain names roles, never keys, and what the hand does, never a skill: every intent goes to
the Motor's gestures (`motor.play`, PLAN-motor E4; the Motor is built with the HANDS' style - config Motor.style, else
Utility.hands - the profile's roles and the facts registry, as `motor-check` builds it):
    Tap(role, n, urgent)      -> play(Tap(role)): a potion beside the body - in a flight at its own place, urgent at once
    Play(what, side, ...)     -> play(JumpShot / BackShot / GroundShot / HeldShot / Jump / Turn), anchor ("free", None)
                                 for a run; a jump-shot's spans (`off`, `lead`) and a jump's (`lead`) go with it
    Cast(role, gap)           -> play(BuffCast(role)): a buff's own key; the taps left at its HUD step are dropped (`see`)
    Walk(side)                -> hold({the side's walk key}) or hold(nothing)
    Keep(play) / LetGo(play)  -> keep(handle) / let_go(handle): the hold goes on one more cast / ends now
The handle goes back on the intent (the goal reads: refused, and until when its attack key is planned down).
`Door.see`: the brain's part of E4 - the first air frame after a standing one confirms a take-off, an MP fall of the
skill's cost a cast; the Motor's expectations nobody saw are counted in the log. `Expected` gives the Situation the
Motor's swing and air on the run's clock. With no hands' style file the hunt does not start.

THE RATE (runtime/pace.py, as runtime/hunt_v2.py): the loop looks cfg.perception.bot_fps times a second (30;
`--bot-fps`). The Pacer takes the capture's 60 frames one at a time, hands every one to serve's recording (`rig.tap`)
and gives the loop every Nth; a pause resets it. The log's `rate:` line at the end: the rate asked and reached, the gap
between perceived frames, the late ticks; the `speed:` line is a tick's WORK, without the wait for its frame. Nothing
here or in the brain counts ticks - every wait is in seconds and the tick period is measured (Situation.period).
"""
import json
import math
import time
import traceback

from pathlib import Path

from .. import keyboard, profile
from ..brain.utility import Utility
from ..brain.utility import style as styles
from ..brain.utility.tiers import Cast, Keep, LetGo, Play, Tap, Walk
from ..dash.link import Link
from ..keyboard import FocusLost, foreground_title, sender_mark, sender_stats
from ..motor import gestures as G
from ..motor.library import Library
from ..motor.motor import Motor
from ..perception.perceiver import Perceiver
from . import window
from .exp_meter import ExpMeter
from .hits import HitWatch
from .hunt_v2 import speed_line
from .pace import Pacer, checked_grab


SIDE = {-1: "left", 1: "right"}


class Expected:
    """The Motor's expectations on the RUN's clock, for the Situation (brain/utility/situation.py): until when a
    swing runs and we are in the air, as the keys PLANNED give it (PLAN-motor E4)."""

    def __init__(self, motor):
        self.m = motor

    @property
    def swing_until(self) -> float:
        return self.m.expect.swing_until - self.m.t0

    @property
    def air_until(self) -> float:
        return self.m.expect.air_until - self.m.t0

    @property
    def facing(self) -> int:
        """The side we will face once every walk key PLANNED has gone down (-1 / +1; 0: none planned yet) - the
        tracker's belief follows the keys already sent, a tick or two behind a gesture just handed over."""
        return {"left": -1, "right": 1}.get(self.m.expect.facing(float("inf")), 0)

    @property
    def walking(self) -> int:
        """The side of a walk key the Motor has PLANNED and not yet let go - down now or still to go down, its
        key-up not yet due (-1 / +1; 0: none): a turn tap or a gesture's own walk key handed over, whether or not it
        has been sent (the Situation's `drift`: a jump made meanwhile can travel)."""
        m = self.m
        with m.lock:
            now = m.clock()
            for side, role in ((-1, "left"), (1, "right")):
                if any(e[1] > now for e in m.plan.get(m.roles.get(role, role), ())):
                    return side
        return 0


class Door:
    """The brain's intents -> the Motor's verbs, and - the brain's part of PLAN-motor E4 - what perception saw of
    the Motor's expectations handed back to it (`see`). `roles`: the profile's role -> key (motor/gestures.roles_of)."""

    def __init__(self, motor, style, hz, cfg=None, graph=None):
        self.motor, self.style, self.hz, self.cfg, self.graph = motor, style, hz, cfg, graph
        self.refused = 0
        self.confirmed = {"takeoff": 0, "cast": 0}
        self.missed = 0                         # the Motor's expectations unseen in their window, counted
        self.lines: list = []
        self.last_play = None                   # the last body gesture handed to the Motor
        self.last_buff = None                   # the last buff's cast, until its step is seen
        self.late_landings = 0                  # gestures taken back: we were still in the air at the landing expected
        self._place = self._place_t = self._mp = None

    def _until(self, play) -> None:
        u = self.motor.attack_until(play.handle)
        play.key_until = None if u is None else u - self.motor.t0

    def do(self, acts, s) -> None:
        m = self.motor
        for a in acts:
            if isinstance(a, Tap):
                role = a.role if a.n == 0 else f"{a.role}:{a.n + 1}"
                if m.lib is None:               # the Motor's shell (no gestures): the old verb
                    if not m.tap(s.items[a.role][a.n][0], self.hz.between(*self.style.potion["hold_s"])):
                        self.refused += 1
                    continue
                if m.busy(role):                # a press of that key is on its way or down
                    self.refused += 1
                    continue
                a.handle = m.play(G.Tap(role, urgent=a.urgent))
                self.refused += bool(a.handle.refused)
            elif isinstance(a, Play):
                side = SIDE[a.side]
                intent = (G.Turn(side) if a.what == "turn"
                          else G.JumpShot(side, a.moving, off=a.off, lead=a.lead, gap=a.gap) if a.what == "jump_shot"
                          else G.BackShot(side, a.off) if a.what == "back_shot"
                          else G.Jump(side, a.moving, lead=a.lead) if a.what == "jump"
                          else G.GroundShot(side) if a.what == "ground_shot" else G.HeldShot(side, a.casts, False))
                a.handle = m.play(intent, ("free", None) if a.anchor == "free" else None)
                self.last_play = a
                if a.handle.refused:
                    self.refused += 1
                    self.lines.append(f"REFUSED {a.what} {side}: {a.handle.why}")
                else:
                    self._until(a)
            elif isinstance(a, Cast):
                a.handle = m.play(G.BuffCast(a.role), None if a.gap is None else ("free", a.gap))
                self.last_buff = a
                if a.handle.refused:
                    self.refused += 1
                    self.lines.append(f"REFUSED {a.role}: {a.handle.why}")
            elif isinstance(a, Walk):
                m.hold({SIDE[a.side]} if a.side else set())
            elif isinstance(a, Keep):
                a.ok = a.play is not None and a.play.handle is not None and m.keep(a.play.handle, a.more)
                if a.ok:
                    self._until(a.play)
            elif isinstance(a, LetGo):
                if a.play is not None and a.play.handle is not None and m.let_go(a.play.handle):
                    self._until(a.play)

    def _air(self, s) -> float | None:
        """This jump's own air time when the floor under its landing is lower or higher than under its take-off (a
        moving jump on a slope: the jump's curve - the registry's take-off speed and gravity - down to that
        height, where that air time itself lands us: a longer flight down a slope carries us on to a lower floor, a
        shorter one up it stops short of the higher - 2b-2's offline pass, item `early`); None: level, or not known
        - the Motor's `us.air_s` stands."""
        g, f = self.graph, s.f
        if g is None or not (f.jump_speed and f.gravity and f.air_s) or abs(s.vx) < 20.0 or s.floor_y is None:
            return None
        air, drop = f.air_s, None
        for _ in range(6):                      # (a fixed point: 2-3 rounds to the millisecond on the map's slopes)
            y1 = float(g.surface_y([int(s.floor)], [s.x + s.vx * air])[0])
            disc = f.jump_speed ** 2 + 2.0 * f.gravity * (y1 - s.floor_y)
            if y1 != y1 or disc <= 0:           # past the floor's end, or above the curve: the last air time stands
                break
            drop, was = y1 - s.floor_y, air     # (+: the landing is lower)
            air = (f.jump_speed + math.sqrt(disc)) / f.gravity
            if abs(air - was) < 5e-4:
                break
        if drop is None or abs(drop) < 3.0:
            return None
        return air

    def see(self, s) -> None:
        """A take-off (the first air frame after a standing one) and a cast's MP step (a fall of the skill's cost, the
        registry's) confirm the Motor's expectations; the unseen ones are counted - never a retry (E4)."""
        m = self.motor
        if m.lib is None:
            return
        b = self.last_buff
        if b is not None and b.over:            # its HUD step: the taps still to come are dropped
            m.cancel(b.handle)
            self.last_buff = None
        if s.seen:
            if self._place == "stand" and s.place == "air" and s.t - self._place_t < 0.2:
                self.confirmed["takeoff"] += m.confirm("takeoff", s.t, self._air(s)) is not None
            self._place, self._place_t = s.place, s.t
            # A LANDING WHERE AND WHEN THE JUMP SAID (B12; E4): still in the air at the moment the Motor expected us
            # down (a landing lower on a slope, a knock-back) -> the body gesture placed on that landing is taken
            # back while none of its keys has gone out; the brain plans again once we stand
            p = self.last_play
            h = None if p is None else p.handle
            if (s.place == "air" and h is not None and p.anchor == "free" and not (h.refused or h.cancelled)
                    and s.t >= m.expect.air_until - m.t0 and h.presses
                    and min(e[0] for e in h.presses) > m.clock()):
                m.cancel(h)
                self.late_landings += 1
        if s.mp is not None:
            cost, less = s.f.cast_mp, (self.cfg.mp_recover if self.cfg is not None else 0)
            if self._mp is not None and cost and cost - less <= self._mp - s.mp - s.mp_buff <= cost + 1:
                self.confirmed["cast"] += m.confirm("cast", s.t) is not None
            self._mp = s.mp
        self.missed = len(m.missed)


def track_log(s, records, half) -> dict | None:
    """What the brain acted on, for the tick's record - no more than a row on "a seen live mob's body in the box at a
    moment" needs: us = [x, y, place, the side faced] (the Situation's) and every mob record the Situation took (the
    tracker's confirmed ones) = [id, kind, x, y of its feet, its body's half width (`half(kind)`: the Look's), its
    state, seen on this frame]; x_cast = the Situation's forecast of our x at the next cast's key; x_off = [left, right]
    where a moving jump-shot to that side takes off, x_turn = where a turning ground shot's key is taken (None: we face
    no side) - the moving and turning shots' own forecasts (PLAN-damage D-6; each option's row holds its `x` and `end`).
    The box itself is the registry's (`us.throw_px`; the brain's: the star's band,
    `us.throw_band`; the tracker's: `us.throw_box`)."""
    if s is None:
        return None
    r = lambda v: None if v is None else round(float(v), 1)             # noqa: E731
    off = getattr(s, "x_off", None) or {}
    return {"us": [r(s.x), r(s.y), s.place, int(s.facing)] if s.seen else None,
            "x_cast": r(getattr(s, "x_cast", None)),        # where the brain expects the next cast's key to find us
            "x_off": [r(off.get(-1)), r(off.get(1))] if off else None,
            "x_turn": r(getattr(s, "x_turn", None)),
            "mobs": [[int(m.id), int(m.kind), r(m.x), r(m.y), r(half(m.kind)), m.state, bool(m.seen)]
                     for m in records or () if m.confirmed]}


def keys_of(prof, use: str) -> set:
    """The keys of the profile's items (hp, mp) or skills (buff) of that use."""
    return {x.key for x in (*prof.items, *prof.skills) if x.use == use and x.key}


def brain_line(ms) -> str:
    """'brain: ms p50 / p90' over the hunt's ticks: the Situation + both tiers (PLAN-utility B1's cost target)."""
    if not ms:
        return "brain: no ticks"
    v = sorted(ms)
    return (f"brain: the Situation + both tiers p50 {v[len(v) // 2]:.3f} ms, p90 {v[int(0.9 * (len(v) - 1))]:.3f} ms, "
            f"max {v[-1]:.3f} ms over {len(v)} ticks (the target: p50 <= 0.5, p90 <= 1.5)")


def exp_now(exp: ExpMeter) -> dict:
    return {"total": exp.total, "hour": round(exp.per_hour()), "last5": round(exp.recent_per_hour()),
            "level_ups": exp.level_ups}


def hunt_utility(rig, rec, t0: float, until, area=None) -> str:
    """`area`: the graph nodes to hunt on (serve's F9 marks, `--area`); None: the whole map."""
    from .runner import _on_lie, alarm, refuse
    cfg, kb, screen, hz = rig.cfg, rig.kb, rig.screen, rig.hz
    link = getattr(rig, "link", None) or Link()

    def say(msg):
        rec.say(f"{time.perf_counter() - t0:7.2f}s {msg}")

    def no(why):
        say(f"NOT STARTED: {why}")
        return "not started: " + why.split(":")[0]

    why = refuse(rig)
    if why is not None:
        return no(why)
    try:
        style = styles.load(cfg.utility.style)
    except styles.StyleError as e:
        return no(f"the style file: {e}")
    graph = getattr(rig.kit, "graph", None)
    area = frozenset(area or cfg.utility.area or ()) or None
    if area is not None:
        bad = sorted(n for n in area if graph is None or n not in graph.index)
        if bad:
            return no(f"the area: {', '.join(map(str, bad))} are no nodes of map {rig.kit.map_id}'s graph")
    rig.locator.origin = None
    perceiver = Perceiver(cfg, rig.self_tag, rig.kit, lie_detector=rig.lie, locator=rig.locator)
    if getattr(perceiver, "mob_tracker", None) is None:
        return no("the tracker: it does not run (config Track.shadow, the map's graph) and the utility brain reads it")
    prof = perceiver.profile_watch.profile
    if style.combat is None:
        return no(f"the style file: {style.path} has no `combat` part (tools/brain/replay_combat.py fit writes it)")
    hands = Path(styles.STYLES) / f"{cfg.motor.style or cfg.utility.hands}.json"
    if not hands.exists():
        return no(f"the hands' style file: no {hands} (tools/brain/style_fit.py builds it)")
    lib = Library.load(hands, seed=cfg.humanize.seed, smooth=cfg.motor.smooth)
    brain = Utility(cfg, perceiver.registry, prof, style, hz, rig.kit.map_id, graph, area=area, hands=lib)
    say(brain.describe())
    say(f"the hands: style {hands.name}; the bot looks {cfg.perception.bot_fps} times a second")
    say(f"character {prof.name}: the keys of its potions " + json.dumps(brain.look.item_keys)
        + (f"; the area: nodes {', '.join(map(str, sorted(area)))}" if area else "; the area: the whole map"))
    cfg.motor.use = "new"                        # the tracker needs our keys as sent: always the Motor
    holds = bool(next((s.hold for s in prof.skills if s.key and s.key == prof.roles().get("attack")), False))
    motor = Motor(kb.send, kb.focused, hz, cfg.humanize, link=keyboard.sender(), mcfg=cfg.motor, t0=t0,
                  log_path=rec.out / "keys.jsonl", style=lib, roles=G.roles_of(prof), facts=perceiver.registry,
                  period=1.0 / cfg.perception.bot_fps, attack_holds=holds).start()
    door = Door(motor, style, hz, cfg.utility, graph)
    expected = Expected(motor)
    exp = ExpMeter()
    news = profile.News(perceiver.profile_watch)
    hits, hp_keys, buff_keys = HitWatch(), keys_of(prof, "hp"), keys_of(prof, "buff")
    goal, tg0, owed = None, None, []             # the active goal as last said; the last frame's time; the keys no
    sent0 = sender_mark()                        # record holds yet
    status, start, frames_n = "ok", time.perf_counter(), 0
    speed = []                                   # (tick ms, perceiver parts) per tick
    lost_t, lost_n, n_lost = 0.0, 0, 0           # the scene camera: lost since (s), ticks so far, pauses
    pacer = Pacer(checked_grab(screen, kb), cfg.perception.bot_fps, tap=getattr(rig, "tap", None))
    say(f"rate: the bot looks {pacer.bot_fps} times a second (1 of every {pacer.every} frames of the capture's 60; a "
        "recording gets every frame)")
    try:
        while (reason := until()) is None:
            try:
                tick0 = time.perf_counter()
                frame, tg = pacer.next()         # every frame on the way went to serve's F5 / F6 recording
                frames_n += 1
                t = tg - t0
                keys = motor.tick(t)             # the heartbeat; our keys sent up to this frame -> the tracker
                owed += [[k["t"], k["key"], k["down"]] for k in keys]
                obs = perceiver.observe(frame, t, screen.cursor(), keys=keys)
                tp = time.perf_counter()
                if line := exp.update(t, obs.exp_points):
                    say(line)
                downs = [(k["t"], k["key"]) for k in keys if k["down"]]
                for h in hits.update(t, obs.hp_now, [d for d, k in downs if k in hp_keys],
                                     [d for d, k in downs if k in buff_keys]):
                    say(f"hit on us at {h['t']:.2f} s: HP {h['before']} -> {h['after']}")
                for line in news.lines(perceiver.profile_watch):
                    say(line)
                    link.character(perceiver.profile_watch)
                if obs.lie_detector:
                    motor.release_all()
                    _on_lie(rig, say, "LIE DETECTOR on screen -> keys released")
                    status = "STOPPED: lie detector"
                    break
                if perceiver.mob_tracker is None:
                    motor.release_all()
                    status = f"STOPPED: the tracker stopped ({perceiver.shadow_error})"
                    link.phase("siren", True)
                    alarm()
                    break
                stop = None
                if obs.scene_cam is None:        # no camera: no presses until it is found again
                    if lost_n == 0:
                        motor.release_all()
                        lost_t, n_lost = t, n_lost + 1
                        say("PAUSED: scene camera " + ("not found yet" if frames_n == 1 else "lost")
                            + " -> keys released, no presses until it is found")
                    lost_n += 1
                else:
                    if lost_n:
                        say(f"scene camera found again after {t - lost_t:.2f} s ({lost_n} ticks) -> resumed")
                        brain.reset()
                        lost_n = 0
                    if perceiver.profile_watch.profile is not prof:     # the character's file was edited
                        prof = perceiver.profile_watch.profile
                        brain.set_profile(prof)
                        hp_keys, buff_keys = keys_of(prof, "hp"), keys_of(prof, "buff")
                        motor.roles = G.roles_of(prof)
                        motor.fam = {k: G.family(r) for r, k in motor.roles.items()}
                        say(f"profile read again: the keys of its potions {json.dumps(brain.look.item_keys)}")
                    buffs = perceiver.buffs
                    acts, stop = brain.step(t, perceiver.us.state(), perceiver.mob_tracker.records, keys,
                                            perceiver.our_events, None if buffs is None else buffs.until, expected)
                    door.see(brain.situation)
                    door.do(acts, brain.situation)
                    for a in acts:
                        if isinstance(a, Tap):
                            g = brain.log["goals"][a.goal]["terms"]
                            say(f"{a.role.upper()} {g['share']:.0%} under " + ("the critical line" if a.urgent else
                                f"its line {g['line']:.0%}") + f" -> {a.role.upper()} potion {a.n + 1}")
                    for line in brain.lines() + door.lines + brain.events():
                        say(line)
                    door.lines.clear()
                    if brain.log["fg"] != goal:
                        say(f"goal: {goal or 'none'} -> {brain.log['fg'] or 'none'}")
                        goal = brain.log["fg"]
                tb = time.perf_counter()
                timings = {"grab_ms": round(1000 * (tg - tick0)), "perceive_ms": round(1000 * (tp - tg)),
                           "brain_ms": round(1000 * (tb - tp), 3), "total_ms": round(1000 * (tb - tick0)),
                           "gap_ms": None if tg0 is None else round(1000 * (tg - tg0), 2),
                           "held": sorted(motor.want), "down": sorted(motor.held()),
                           "u": brain.log if not lost_n else None,
                           "track": None if lost_n else track_log(brain.situation, perceiver.mob_tracker.records,
                                                                  brain.look._half),
                           "paused": "scene camera" if lost_n else None,
                           "keys": owed, "exp": exp_now(exp), "serve": link.state()}
                tg0, owed = tg, []
                if getattr(perceiver, "parts", None) or link.on:
                    timings["parts"] = {**perceiver.parts, "publish": link.spent()} if link.on else perceiver.parts
                speed.append((1000 * (tb - tg), dict(getattr(perceiver, "parts", None) or {})))
                mode = "PAUSED" if lost_n else brain.mode
                link.tick(rec.n + 1, frame, obs, mode, timings, rec.flags)
                rec.tick(frame, obs, [], mode, timings, facts=getattr(perceiver, "facts", None))
                if stop:
                    motor.release_all()
                    status = f"STOPPED: {stop}"
                    link.phase("siren", True)
                    alarm()
                    break
            except FocusLost as e:
                motor.release_all()
                link.phase("paused", True)
                say(window.pause_line(e, foreground_title))
                paused = time.perf_counter()
                back = window.wait_back(screen, kb.focused, hz, say, lambda: until() is None, e)
                exp.pause(time.perf_counter() - paused)
                pacer.reset()                    # no gap counted across the pause; the next frame is perceived
                tg0 = None
                if back:
                    link.phase("hunting", False)
                    say("resumed")
                    brain.reset()
                    time.sleep(hz.vary(1.0))
        else:
            if reason != "time":
                status = reason
    except Exception as e:                       # noqa: BLE001 - report anything, keys are released below
        status = f"aborted: {type(e).__name__}: {e}"
        rec.log.write(traceback.format_exc())
    finally:
        motor.release_all()
        motor.stop()
        rig.kb.release_all()
        link.phase("hunt ending", True)
        if link.on:                              # (the block holds one snapshot: the last tick's is left a tick's time)
            time.sleep(1.0 / cfg.perception.bot_fps)
        link.last(rec.n + 1, time.perf_counter() - t0,
                  owed + [[k["t"], k["key"], k["down"]] for k in motor.sent_events], exp_now(exp))
        for line in brain.finish("the hunt ended"):
            say(line)
        for h in hits.finish():
            say(f"hit on us at {h['t']:.2f} s: HP {h['before']} -> {h['after']}")
        if getattr(rig, "watch", None) is not None and isinstance(perceiver.profile_watch, profile.Watcher):
            rig.watch.adopt(perceiver.profile_watch)     # serve goes on from this hunt's last look at the file
        say(f"keys: {motor.sent} key events sent")
        say(motor.late_line())
        if sender_stats(sent0):
            say(sender_stats(sent0))
    elapsed = time.perf_counter() - start
    say(status)
    say(exp.summary())
    pots = {use: {"asked": p.asked, "presses": p.presses, "steps": p.steps} for use, p in brain.potions.items()}
    say(f"potions {json.dumps(pots)}; taps the hand refused {door.refused}; rho at the end {brain.rho.value:.2f} EXP a "
        f"second")
    if brain.combat is not None:
        say("combat " + json.dumps(dict(brain.combat.stats)) + f"; the Motor's expectations seen: {door.confirmed['takeoff']} "
            f"take-offs, {door.confirmed['cast']} casts; not seen in their window: {door.missed}; gestures taken back "
            f"(still in the air at the landing expected): {door.late_landings}")
    say(f"scene camera: paused {n_lost} time(s)" + (f", still lost at the end ({lost_n} ticks)" if lost_n else ""))
    say("stats " + json.dumps(dict(brain.stats, frames=frames_n, fps=round(frames_n / max(elapsed, 1e-6), 1))))
    say(brain_line(brain.ms))
    say(speed_line(speed))
    say(pacer.line())
    return status
