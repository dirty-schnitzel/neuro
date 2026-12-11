"""The live loop of a hunt with the utility brain (`run` / `serve --brain utility`; PLAN-utility.md B1):

    capture -> the Perceiver + the tracker (us, mobs, players, spawn points, slots, meters; our sent keys handed in)
            -> brain/utility: the Situation, tier 1, tier 2 -> intents
            -> the Door: each intent to the Motor (neuro/motor/), by the profile's key for its role
            -> ticks.jsonl: the tick with the decision log (timings.u) and what the brain cost (timings.brain_ms)

It reads THE TRACKER'S STATE directly (the Perceiver's `us`, `mob_tracker.records`, `registry`, `our_events`: until
PLAN-utility's switch they run in the Perceiver's shadow beside world.py) and always runs on the Motor - the tracker
needs our keys as they were sent. It does not start without them: no tracker (config Track.shadow off, no graph),
no style file, an `--area` node the map does not have.

OUTSIDE THE BRAIN, as in every hunt (runtime/hunt_v2.py): the Lie Detector -> keys up, siren, stop; the game not
focused, its window moved or not 1366x768 -> keys up, pause; the scene camera not found -> every key released and no
brain step until it is found again (so no potion is pressed meanwhile either: PLAN-utility B1, "as today"); the
tracker stopped by an error -> stop. THE BRAIN'S STOPS (B12): its own reason -> keys up, the alarm.

THE DOOR. The brain names roles, never keys: a Tap(role, n) is the profile's n-th item of that use, its key read off
the Situation. Step 1 has the Motor's shell (PLAN-motor M1): the tap is `motor.tap(key, hold)` with the hold drawn
from the style's range for a potion key; `urgent` changes nothing yet - the hand's rules it skips are M2's
(`motor.play`, PLAN-motor E4), and the Door is where the brain moves onto them.

THE RATE (runtime/pace.py, as runtime/hunt_v2.py): the loop looks cfg.perception.bot_fps times a second (30;
`--bot-fps`). The Pacer takes the capture's 60 frames one at a time, hands every one to serve's recording (`rig.tap`)
and gives the loop every Nth; a pause resets it. The log's `rate:` line at the end: the rate asked and reached, the gap
between perceived frames, the late ticks; the `speed:` line is a tick's WORK, without the wait for its frame. Nothing
here or in the brain counts ticks - every wait is in seconds and the tick period is measured (Situation.period).
"""
import json
import time
import traceback

from ..brain.utility import Utility
from ..brain.utility import style as styles
from ..brain.utility.tiers import Tap
from ..keyboard import FocusLost, foreground_title, sender_mark, sender_stats
from ..motor import make_driver
from ..perception.perceiver import Perceiver
from . import window
from .exp_meter import ExpMeter
from .hunt_v2 import speed_line
from .pace import Pacer, checked_grab


class Door:
    """The brain's intents -> the Motor's verbs."""

    def __init__(self, motor, style, hz):
        self.motor, self.style, self.hz = motor, style, hz
        self.refused = 0

    def do(self, acts, s) -> None:
        for a in acts:
            if isinstance(a, Tap):
                key = s.items[a.role][a.n][0]
                if not self.motor.tap(key, self.hz.between(*self.style.potion["hold_s"])):
                    self.refused += 1


def brain_line(ms) -> str:
    """'brain: ms p50 / p90' over the hunt's ticks: the Situation + both tiers (PLAN-utility B1's cost target)."""
    if not ms:
        return "brain: no ticks"
    v = sorted(ms)
    return (f"brain: the Situation + both tiers p50 {v[len(v) // 2]:.3f} ms, p90 {v[int(0.9 * (len(v) - 1))]:.3f} ms, "
            f"max {v[-1]:.3f} ms over {len(v)} ticks (the target: p50 <= 0.5, p90 <= 1.5)")


def hunt_utility(rig, rec, t0: float, until, area=None) -> str:
    """`area`: the graph nodes to hunt on (serve's F9 marks, `--area`); None: the whole map."""
    from .runner import _on_lie, alarm, refuse
    cfg, kb, screen, hz = rig.cfg, rig.kb, rig.screen, rig.hz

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
    brain = Utility(cfg, perceiver.registry, prof, style, hz, rig.kit.map_id, graph, area=area)
    say(brain.describe())
    say(f"character {prof.name}: the keys of its potions " + json.dumps(brain.look.item_keys)
        + (f"; the area: nodes {', '.join(map(str, sorted(area)))}" if area else "; the area: the whole map"))
    cfg.motor.use = "new"                        # the tracker needs our keys as sent: always the Motor
    motor = make_driver(cfg, kb, hz, t0, rec.out)
    door = Door(motor, style, hz)
    exp = ExpMeter()
    sent0 = sender_mark()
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
                obs = perceiver.observe(frame, t, screen.cursor(), keys=keys)
                tp = time.perf_counter()
                if line := exp.update(t, obs.exp_points):
                    say(line)
                if obs.lie_detector:
                    motor.release_all()
                    _on_lie(rig, say, "LIE DETECTOR on screen -> keys released")
                    status = "STOPPED: lie detector"
                    break
                if perceiver.mob_tracker is None:
                    motor.release_all()
                    status = f"STOPPED: the tracker stopped ({perceiver.shadow_error})"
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
                        say(f"profile read again: the keys of its potions {json.dumps(brain.look.item_keys)}")
                    buffs = perceiver.buffs
                    acts, stop = brain.step(t, perceiver.us.state(), perceiver.mob_tracker.records, keys,
                                            perceiver.our_events, None if buffs is None else buffs.until,
                                            getattr(motor, "expect", None))
                    door.do(acts, brain.situation)
                    for a in acts:
                        g = brain.log["goals"][a.goal]["terms"]
                        say(f"{a.role.upper()} {g['share']:.0%} under " + ("the critical line" if a.urgent else
                            f"its line {g['line']:.0%}") + f" -> {a.role.upper()} potion {a.n + 1}")
                tb = time.perf_counter()
                timings = {"grab_ms": round(1000 * (tg - tick0)), "perceive_ms": round(1000 * (tp - tg)),
                           "brain_ms": round(1000 * (tb - tp), 3), "total_ms": round(1000 * (tb - tick0)),
                           "held": sorted(motor.want), "u": brain.log if not lost_n else None,
                           "paused": "scene camera" if lost_n else None}
                if getattr(perceiver, "parts", None):
                    timings["parts"] = perceiver.parts
                speed.append((1000 * (tb - tg), dict(getattr(perceiver, "parts", None) or {})))
                rec.tick(frame, obs, [], "PAUSED" if lost_n else brain.mode, timings,
                         facts=getattr(perceiver, "facts", None))
                if stop:
                    motor.release_all()
                    status = f"STOPPED: {stop}"
                    alarm()
                    break
            except FocusLost as e:
                motor.release_all()
                say(window.pause_line(e, foreground_title))
                paused = time.perf_counter()
                back = window.wait_back(screen, kb.focused, hz, say, lambda: until() is None, e)
                exp.pause(time.perf_counter() - paused)
                pacer.reset()                    # no gap counted across the pause; the next frame is perceived
                if back:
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
    say(f"scene camera: paused {n_lost} time(s)" + (f", still lost at the end ({lost_n} ticks)" if lost_n else ""))
    say("stats " + json.dumps(dict(brain.stats, frames=frames_n, fps=round(frames_n / max(elapsed, 1e-6), 1))))
    say(brain_line(brain.ms))
    say(speed_line(speed))
    say(pacer.line())
    return status
