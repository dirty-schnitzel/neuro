"""The live loop of a hunt (`run` / `serve`): capture -> perceive (the scene camera, the fit's mobs + the tracker,
our exact position) -> BrainV2 -> KeyDriver (`--motor new`: the Motor, neuro/motor/). Same safety as every hunt: Lie Detector -> keys up + siren + stop, HP
stop, game not focused / game window moved or not 1366x768 (runtime/window.py) -> keys up, pause. Starts only where
the scene camera can work (runner.refuse: a clean map, the native window). The scene camera not found on a tick
(lost mid-hunt, or not found yet at the start) -> every key released, no brain step, until it is found again (logged
both ways; HANDOFF TODO: handle it properly as cases come up live). ticks.jsonl as usual, with timings.self (our
state), timings.v2 (mode, target, travel) and timings.held.

THE RATE (the user, 2026-12-10; runtime/pace.py): the loop looks cfg.perception.bot_fps times a second (30; --bot-fps),
not as fast as it can. The Pacer takes the capture's 60 frames one at a time, hands every one to serve's recording
(`rig.tap`: a recording stays at 60) and gives the loop every Nth; a tick whose work ran past its slot is counted
late, never hidden. The hunt's own saved frames (--frames-png, --video, --frames-every) are of the ticks: at the
bot's rate. The log's `rate:` line at the end: the rate asked and reached, the gap between perceived frames, the
late ticks; the `speed:` line is the tick's WORK (perceive + brain), without the wait for its frame.
"""
import json
import time
import traceback

from ..brain.brain_v2 import BrainV2
from ..keyboard import FocusLost, foreground_title, sender_mark, sender_stats
from . import window
from .pace import Pacer, checked_grab
from ..nav.selfstate import SelfTracker
from ..perception.perceiver import Perceiver
from .exp_meter import ExpMeter
from ..motor import make_driver


def hunt_v2(rig, rec, t0: float, until, area=None) -> str:
    """`area`: platform mode's marked platform ids (serve, F9): the brain hunts only on them (goal HuntArea)."""
    from .runner import _on_lie, alarm, refuse
    cfg, kb, screen, hz = rig.cfg, rig.kb, rig.screen, rig.hz

    def say(msg):
        rec.say(f"{time.perf_counter() - t0:7.2f}s {msg}")

    why = refuse(rig)
    if why is not None:
        say(f"NOT STARTED: {why}")
        return "not started: " + why.split(":")[0]
    nav = rig.locator.navmap
    rig.locator.origin = None
    perceiver = Perceiver(cfg, rig.self_tag, rig.kit, lie_detector=rig.lie, locator=rig.locator)
    me = SelfTracker(nav, cfg.nav)
    brain = BrainV2(cfg, nav, hz, log=say, area=area)
    if area:
        say("platform mode: hunting only on the marked platforms " + ", ".join(
            describe_platform(nav, p) for p in sorted(area) if p in nav.platforms))
    exp = ExpMeter()
    first_mob = next(iter(sorted(rig.kit.mobs)), None)
    s0, m0 = brain.reach.vs(first_mob)
    say(f"brain v2 (combat): weapon {brain.reach.weapon} (attack speed {brain.reach.attack_speed}, swing "
        f"{brain.reach.swing_s:.2f} s), sure reach {s0.lo:.0f}..{s0.hi:.0f} px in front "
        f"(maybe {m0.lo:.0f}..{m0.hi:.0f}), attack {cfg.keys.attack} / plain {cfg.keys.basic_attack}")
    driver = make_driver(cfg, kb, hz, t0, rec.out)
    motor = driver if cfg.motor.use == "new" else None      # (--motor new: neuro/motor/motor.py)
    sent0 = sender_mark()                        # --arduino: the board's counters at this hunt's start
    status, start, frames_n = "ok", time.perf_counter(), 0
    speed = []                                   # (tick ms, perceiver parts) per tick: the speed line at the end
    lost_t, lost_n, n_lost = 0.0, 0, 0           # the scene camera: lost since (s), ticks so far, pauses
    pacer = Pacer(checked_grab(screen, kb), cfg.perception.bot_fps, tap=getattr(rig, "tap", None))
    say(f"rate: the bot looks {pacer.bot_fps} times a second (1 of every {pacer.every} frames of the capture's 60; a "
        "recording gets every frame)")
    try:
        while (reason := until()) is None:
            try:
                tick0 = time.perf_counter()
                frame, tg = pacer.next()             # every frame on the way went to serve's F5 / F6 recording
                frames_n += 1
                t = tg - t0
                if motor is not None:                # the heartbeat; our keys sent up to this frame -> the tracker
                    obs = perceiver.observe(frame, t, screen.cursor(), keys=motor.tick(t))
                else:
                    obs = perceiver.observe(frame, t, screen.cursor())
                tp = time.perf_counter()
                if line := exp.update(t, obs.exp_points):
                    say(line)
                s = me.update(t, obs.me_map, obs.map_pos, driver.want)
                if obs.lie_detector:
                    driver.release_all()
                    _on_lie(rig, say, "LIE DETECTOR on screen -> keys released")      # (serve: recorded too)
                    status = "STOPPED: lie detector"
                    break
                stop = None
                if obs.scene_cam is None:            # no camera, no mobs: no presses until it is found again
                    if lost_n == 0:
                        driver.release_all()
                        lost_t, n_lost = t, n_lost + 1
                        say("PAUSED: scene camera " + ("not found yet" if frames_n == 1 else "lost")
                            + " -> keys released, no presses until it is found")
                    lost_n += 1
                else:
                    if lost_n:
                        say(f"scene camera found again after {t - lost_t:.2f} s ({lost_n} ticks) -> resumed")
                        brain.reset(driver)
                        lost_n = 0
                    stop = brain.step(t, obs, s, driver)
                tb = time.perf_counter()
                timings = {"grab_ms": round(1000 * (tg - tick0)), "perceive_ms": round(1000 * (tp - tg)),
                           "brain_ms": round(1000 * (tb - tp), 1), "total_ms": round(1000 * (tb - tick0)),
                           "self": s.as_dict() if s is not None else None, "held": sorted(driver.want),
                           "v2": brain.snapshot(), "paused": "scene camera" if lost_n else None}
                if getattr(perceiver, "parts", None):
                    timings["parts"] = perceiver.parts
                speed.append((1000 * (tb - tg), dict(getattr(perceiver, "parts", None) or {})))
                rec.tick(frame, obs, [], brain.mode, timings, facts=getattr(perceiver, "facts", None))
                if stop:
                    driver.release_all()
                    status = f"STOPPED: {stop}"
                    alarm()
                    break
            except FocusLost as e:
                driver.release_all()
                say(window.pause_line(e, foreground_title))
                paused = time.perf_counter()
                back = window.wait_back(screen, kb.focused, hz, say, lambda: until() is None, e)
                exp.pause(time.perf_counter() - paused)
                pacer.reset()                        # no gap counted across the pause; the next frame is perceived
                if back:
                    say("resumed")
                    brain.reset(driver)
                    time.sleep(hz.vary(1.0))
        else:
            if reason != "time":
                status = reason
    except Exception as e:                       # noqa: BLE001 - report anything, keys are released below
        status = f"aborted: {type(e).__name__}: {e}"
        rec.log.write(traceback.format_exc())
    finally:
        driver.release_all()
        driver.stop()
        rig.kb.release_all()
        say(f"keys: {driver.sent} key events sent")
        if motor is not None:
            say(motor.late_line())
        if sender_stats(sent0):
            say(sender_stats(sent0))
    elapsed = time.perf_counter() - start
    st = brain.stats
    say(status)
    say(exp.summary())
    say(f"kills (last hit) {st['kills']} = {60 * st['kills'] / max(elapsed, 1):.1f}/min; swings {st['swings']} "
        f"({st['swings'] / max(st['kills'], 1):.1f} per kill); targets {st['targets']}, trips {st['trips']}, "
        f"turns {st['turns']}")
    say(f"scene camera: paused {n_lost} time(s)" + (f", still lost at the end ({lost_n} ticks)" if lost_n else ""))
    say(brain.reach.check(first_mob))
    say("reach learned (dx band: hits/n) " + json.dumps({k: list(v) for k, v in brain.reach.learned().items()}))
    say("stats " + json.dumps(dict(st, frames=frames_n, fps=round(frames_n / max(elapsed, 1e-6), 1))))
    say(speed_line(speed))
    say(pacer.line())
    return status


def describe_platform(nav, pid) -> str:
    """'273 (y 198, x -305..3185)' - how logs name a platform for the user."""
    p = nav.platforms[pid]
    return f"{pid} (y {p.segs[0].y1:.0f}, x {p.left:.0f}..{p.right:.0f})"


def speed_line(speed) -> str:
    """'speed: tick p50 / p90 ms, parts p50' over the hunt's ticks - a tick's WORK (perceive + brain), without the
    wait for its frame (the rate: Pacer.line); compare with tools/perf/bench.py (the replay regression test's
    numbers; live adds the game's own GPU load)."""
    if not speed:
        return "speed: no ticks"
    ticks = sorted(t for t, _ in speed)
    names = {k for _, p in speed for k in p}
    med = {k: sorted(p.get(k, 0.0) for _, p in speed)[len(speed) // 2] for k in names}
    parts = ", ".join(f"{k} {v:.1f}" for k, v in sorted(med.items(), key=lambda kv: -kv[1]) if v >= 0.05)
    p50, p90 = ticks[len(ticks) // 2], ticks[int(0.9 * (len(ticks) - 1))]
    return f"speed: tick work p50 {p50:.1f} ms, p90 {p90:.1f} ms; perceive parts p50 [{parts}]"
