"""PLAN-motor.md step M3, THE GATE: one run of `python -m neuro motor-check` (neuro/runtime/motor_check.py) held
against the facts of the character it ran on.

    python tools/brain/m3_grade.py RUN_FOLDER [--like]      # -> RUN_FOLDER\\m3.json, m3.md (printed)

It reads only the run's own files: check.json (the facts of the profile in use, the list as played), keys.jsonl
(the Motor's keys at their "sent" times), hook.jsonl (what this PC's key hook saw), ticks.jsonl (a frame a line:
its time, the tracker's place of us, the HUD's MP). No number of the gate is written here: each comes from
check.json's facts (track/facts.py) or its style gaps (the style file's medians for this character's tier).

THE ROWS ("works on any character", pass / fail):
  take-off   a JUMP PRESS MADE STANDING WITH NO SWING RUNNING = a jump key-down whose last frame before it shows us
             standing, outside every swing of the cast model below. Its take-off = the first frame after it that
             shows us in the air (within TAKEOFF_S); its lag = that frame's time - the key-down. Passed: the lag
             within the run's own median lag +- (a frame period + 0.02 s). Gate: >= 95 % pass, the median <= 0.12 s.
  cast       an ATTACK PRESS MADE WITH MP FOR A CAST AND NO SWING RUNNING (the HUD's MP on the last frame before
             it >= the cost). Passed: an MP step of exactly the skill's cost on a frame within 0.35 s + a period
             after the key-down (a step answers one press). Gate: >= 95 %.
  held       the held shot's press: its MP steps (the cost each) from the key-down to 0.35 s + a period after its
             last modelled cast; as many as the model's casts, and every gap between two of them within
             `us.swing_s` +- 0.05 s. (A step is seen on a frame: a gap is known to a frame period.)
  the run    the run of jump-shots: no shot's own jump key-down before the swing's end of the shot before it (its
             attack key-down + `us.swing_s`); the median attack key-down -> attack key-down gap within 0.04 s of
             `us.swing_s` + the style's two gaps. The jump presses a drawn instance adds in mid-flight (`xj`,
             PLAN-motor "Step M2" decision 3: the user's presses that do nothing) and a chord whose attack key
             goes down first (decision 4) are counted beside, not against.
  walk       our speed against `us.walk_speed`, within 3 %: track/measure.py's way - |dx| / dt over 0.25 s windows
             standing with exactly one walk key down, the top plateau (the median of those >= 0.9 x their p90);
             on level ground only (a window in which our height changes by over LEVEL_WALK_PX is a slope's).
  air        a level jump's air time against `us.air_s`, within 0.02 s: PLAN-motor part 7's way - a parabola
             fitted to our feet's height on the air frames, the time between its two crossings of the take-off
             height; the median. Beside it the tracker's own (the first air frame to the landing frame, by
             midpoints: it reads long while the tracker sees a landing a frame late - HANDOFF's open item).
  hop        a walking jump's distance against `us.hop_px`, within 8 %: the walk key down from WALK_LEAD_S before
             the jump key to the last air frame; the sideways speed fitted on the air frames x the fitted air time,
             counted the way the walk key points (a jump a hit turned round is negative); the median.
  facing     by the user's eye: the shots with the side believed are listed.
  tick       the phase of each of the Motor's key events inside the tick it follows: R <= sqrt(3 / n) (E5 b); the
             same as n x R^2 <= 3. Beside it E5 (e)'s bound for a stretch's seeds together (4.6), and the hook's.
  board      the board's line: 0 refused, dead-man 0; `late` p99 <= 1.0 ms; nothing down at the end (the script's
             own look, the run's exit, and no key the hook had to close).
THE PART `back` (PLAN-utility step 2a: the backward jump-shot, gestures.BackShot; the user's OK 2026-12-12), its own
rows and its own verdict (`back_passes`) beside the gate's; each BackShot of the part's last try:
  back_hop        every hop BACKWARD: our feet's x from the take-off to the landing, counted away from the side
                  shot - the sideways speed fitted on the air frames x the fitted air time (the hop row's way; our
                  feet's x at the landing frame less the last standing frame's when no parabola fits) - at least a
                  quarter of `us.hop_px`; "in place" / "forward" otherwise. Every one of the `back_shots` asked.
  back_floor      none off the floor: the landing frame on the take-off frame's floor (the graph's node) and within
                  LEVEL_PX of its height (as a level jump is judged).
  back_a_after    on the KEY HOOK's log (hook.jsonl: the keys as Windows saw them; none: not met), A's key-down - the
                  walk key of the side shot - `back_after_s` (check.json, config Motor.back_after_s: one game frame,
                  docs/game_rules.md A4) or more after the jump key-down. Every one.
  back_confirmed  its jump press's take-off passed the take-off row, its attack press's MP step the cast row (a
                  press made without MP for a cast is not judged, as there). Every one.
  back_side       the star to the side believed, by the user's eye: each shot listed with the side asked and believed,
                  fresh or walking away, and its hop. A mob's reaction is not read (no row here reads a mob).
NOT PLAYED: a row whose part was not in the list asked (check.json `list`; `--only back`) is not judged (None) and
does not count in the verdict: held (`held`), the run's two (`shots`), walk (`walk`), hop (`walk_jumps`), the part
`back`'s (`back`). A run older than the part had M3's list.
A CARD RUN (PLAN-motor step M5; `motor-check --card`, check.json `card`): the rows as M5 states them. Every frame's
time = its arrival - the run's L (the part `late`'s looks too: one clock); the keys' "sent" times as they are; no
hook. Changed rows (`md_card` prints them):
  take-off   the presses after the part `late` (its 12 measured L), judged strictly (the user, 2026-12-20): the look
             before the key (on the moved clock) seen and `stand`, under 0.1 s old; no swing running; up / down not
             held; us seen on every look to the take-off (else: left out for a lost tag, <= 10 %, stop rule 9); a
             flight that rises under 30 px in 0.5 s is a knock-back, left out. >= 95 % within the median +- (a period
             + 0.02 s); the median within 0.030 s of the host's lag (the part `late`'s median - its L: L + 0.038 on
             the arrival clock).
  cast       the window 0.35 s + a period on the moved clock = + L from the key to the look's arrival.
  held       4 or 5 MP steps for the 4 casts (a fifth: a cast begun at the key-up, counted to the key-up + the window,
             listed with its time), the MEAN gap within 0.05 s of `us.swing_s`.
  run gap    the median inside one run's p5-p95 at the tier (RUN_BAND: M3's table of 100 runs, decision D4).
  tick       on the looks' arrivals; n x R^2 <= 4.6; the key-downs' and key-ups' own beside it.
  arrival    (new; stop rule 11) `arrival_row`: the run's first key and the first after its longest pause have their
             effect, no two judged presses in a row without.
  nothing down  also: every key's last event in the Motor's log an up; no movement on the last 2 s of looks.
  back       PLAN-utility 2a's rows, not M5's gate (A after the jump key on the Motor's own log).
Reported: key sent -> first air look on the arrival clock, the frame's age, the tick, the looks a second.
THE CAST MODEL (the game's rule, PLAN-motor E4): an attack key-down with no swing running begins a cast; while
the key stays down (the profile's `hold`) another begins at each swing's end; a swing lasts `us.swing_s`.

LIKE THE USER (reported, never gated): the chord's offset and the holds as the hook saw them beside the style's;
the device as seen (likeness.device); `--like`: the hook's stream through likeness.py's hand table against
JenkinsJob2's reference stretches (needs the bank).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

TAKEOFF_S = 0.30            # a take-off is looked for this long after a jump key-down
STAND_AGE_S = 0.2           # "the last frame before it": not older than this
WINDOW_S = 0.25             # track/measure.py's speed window
PLATEAU = 0.9
LEVEL_PX = 3.0              # a level jump lands this near its take-off height (track/measure.py LEVEL_HOP)
LEVEL_WALK_PX = 2.0         # a walk window stays this near its first frame's height
AIR_MIN_FRAMES = 6          # a parabola needs this many air frames
OFF_GROUND_PX = 3.0         # ... each this far above the take-off height
WALK_LEAD_S = 0.4           # a hop: the walk key is down this long before the jump key
MATCH_S = 0.03              # a planned press is the sent press of its key this near its due time (+ the link)
GATE = {"takeoff_share": 0.95, "takeoff_median_s": 0.12, "takeoff_band_s": 0.02, "cast_share": 0.95,
        "cast_window_s": 0.35, "held_s": 0.05, "run_s": 0.04, "walk": 0.03, "air_s": 0.02, "hop": 0.08,
        "tick_nr2": 3.0, "tick_nr2_e5e": 4.6, "late_p99_ms": 1.0,         # PLAN-motor, the steps' table, row M3
        "back_hop": 0.25}                                                   # PLAN-utility 2a: a quarter hop away
OTHER = {"left": "right", "right": "left"}
M3_LIST = ("settle", "place", "walk", "turns", "jumps", "walk_jumps", "shots", "ground", "held", "end")
ROW_PART = {"held": "held", "run_order": "shots", "run_gap": "shots", "walk": "walk", "hop": "walk_jumps",
            "back_hop": "back", "back_floor": "back", "back_a_after": "back", "back_confirmed": "back",
            "back_side": "back"}                                            # a row -> the part it is judged on
BACK_ROWS = ("back_hop", "back_floor", "back_a_after", "back_confirmed", "back_side")
CAST_PARTS = ("shots", "ground", "held", "back")            # the parts that press the attack key
# ---- a card run (PLAN-motor step M5; check.json `card`): the rows as M5 states them
CARD = {"stand_age_s": 0.1,         # "standing": the look before the key under this old (m5_lag_check.py's strict judge)
        "hop_px": 30.0, "peak_s": 0.5,  # a take-off whose flight rises less than this in this long: a knock-back, not a hop
        "median_s": 0.030,          # the take-off median within this of L + the host's lag (the user, 2026-12-20)
        "lost_share": 0.10,         # the presses left out for a lost tag (stop rule 9)
        "tick_nr2": 4.6,            # the live rows' tick-phase bound (the user, 2026-12-13)
        "still_s": 2.0, "still_px": 1.0,    # nothing down: no movement (a read step under 1 px is none) on the last 2 s
        "still_looks": 30,
        "effect_px": 2.0,           # a walk key's effect: our x moved this far
        "walk_effect_s": 0.2}       # ... by its key-up (at least this long after its key-down) + a look
# the run's median cast -> cast gap: one run's own p5-p95 at a tier, M3's table of 100 simulated runs (PLAN-motor "Step
# M3", decision D4) - keyed by the swing, for the style target it was drawn at (swing + the style's two gaps)
RUN_BAND = {0.75: {"want": 0.9076, "band": (0.886, 0.962)}}


# ============================================================================================================ read
def jsonl(path: Path) -> list:
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]


def card_L(ck: dict):
    """A card run's lateness L (check.json `card`), None for a run on the host."""
    return (ck.get("card") or {}).get("lateness")


def read(run: Path) -> dict:
    """A card run (check.json `card` with its L): every frame's time = its arrival - the run's L (the part `late`'s and
    `settle`'s looks too, whose `obs.t` is their arrival: one clock for the whole run); `arrival` kept beside it."""
    run = Path(run)
    ck = json.loads((run / "check.json").read_text(encoding="utf-8"))
    L = card_L(ck)
    frames = []
    for r in jsonl(run / "ticks.jsonl"):
        tm = r["timings"]
        u, c = tm.get("us") or {}, tm.get("check") or {}
        arr = tm.get("arrival")
        frames.append({"t": r["obs"]["t"] if L is None or arr is None else arr - L, "arrival": arr,
                       "seen": bool(u.get("seen")), "place": u.get("place"), "x": u.get("x"),
                       "y": u.get("y"), "node": u.get("node"), "mp": (u.get("mp") or [None])[0],
                       "phase": c.get("phase"), "attempt": c.get("attempt"), "mode": r.get("mode"),
                       "age_ms": tm.get("age_ms"), "tick_ms": tm.get("tick_ms")})
    hook = run / "hook.jsonl"
    return {"check": ck, "keys": jsonl(run / "keys.jsonl"),
            "hook": jsonl(hook) if hook.exists() else None, "frames": frames}


def presses(events: list) -> dict:
    """key -> [(down t, up t | None)] in time order."""
    out, down = {}, {}
    for e in sorted(events, key=lambda e: e["t"]):
        if e["down"]:
            down.setdefault(e["key"], e["t"])
        elif e["key"] in down:
            out.setdefault(e["key"], []).append((down.pop(e["key"]), e["t"]))
    for k, t in down.items():
        out.setdefault(k, []).append((t, None))
    return {k: sorted(v) for k, v in out.items()}


def cast_model(att: list, swing: float, holds: bool, end: float | None = None) -> tuple:
    """The attack presses [(d, u)] -> (casts [(t, press index, begun by the key-down)], the presses inside a swing).
    A press never let go in the log (u None) is held to `end` (the run's last look; none given: its own key-down) -
    held to infinity it cast forever (2026-12-20: a test that took a key-up out grew to 87 GB)."""
    casts, inside, until = [], [], -math.inf
    for i, (d, u) in enumerate(att):
        u = max(d, d if end is None else end) if u is None else u
        if d >= until - 1e-9:
            t, by = d, True
        elif holds and u > until:
            t, by = until, False
        else:
            inside.append(i)
            continue
        while True:
            casts.append((t, i, by))
            until = t + swing
            by = False
            if not (holds and u > until):
                break
            t = until
    return casts, inside


def match(due: float, key_presses: list, link: float):
    """The sent press nearest a planned key-down (its due time + the link's delay), or None."""
    best = min(key_presses, key=lambda p: abs(p[0] - due - link), default=None)
    return best if best is not None and abs(best[0] - due - link) <= MATCH_S else None


def med(v):
    return None if len(v) == 0 else float(np.median(np.asarray(v, float)))


def r4(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


def spread(v) -> dict:
    v = np.asarray(v, float)
    if not len(v):
        return {"n": 0}
    return {"n": int(len(v)), "min": r4(v.min()), "median": r4(np.median(v)), "max": r4(v.max())}


# ============================================================================================================ rows
class Frames:
    def __init__(self, frames: list):
        self.f = frames
        self.t = np.array([f["t"] for f in frames], float)
        self.seen = np.array([f["seen"] for f in frames], bool)
        self.stand = self.seen & np.array([f["place"] == "stand" for f in frames], bool)
        self.air = self.seen & np.array([f["place"] == "air" for f in frames], bool)
        nan = float("nan")
        self.x = np.array([nan if f["x"] is None else f["x"] for f in frames], float)
        self.y = np.array([nan if f["y"] is None else f["y"] for f in frames], float)
        self.mp = [f["mp"] for f in frames]
        self.arrival = np.array([nan if f.get("arrival") is None else f["arrival"] for f in frames], float)

    def before(self, t: float):
        """The last frame at or before t, None when there is none."""
        i = int(np.searchsorted(self.t, t, "right")) - 1
        return i if i >= 0 else None

    def phase(self, t: float):
        i = self.before(t)
        return None if i is None else self.f[i]["phase"]

    def mp_steps(self) -> list:
        """[(frame time, the step, the frame before's time)] of the HUD's MP."""
        out, was, wt = [], None, None
        for f in self.f:
            if f["mp"] is None:
                continue
            if was is not None and f["mp"] != was:
                out.append((f["t"], f["mp"] - was, wt))
            was, wt = f["mp"], f["t"]
        return out

    def mp_at(self, t: float):
        i = self.before(t)
        while i is not None and i >= 0 and self.mp[i] is None:
            i -= 1
        return None if i is None or i < 0 else self.mp[i]


def flight(F: Frames, d: float):
    """The jump after the key-down at d: the first air frame within TAKEOFF_S and what follows -> None (no take-off
    seen) or {"lag", "i0" (the last standing frame), "j" (the first air frame), "air": [frame indexes], "land"
    (the first standing frame after, None: not seen)}."""
    j = int(np.searchsorted(F.t, d, "right"))
    while j < len(F.t) and F.t[j] - d <= TAKEOFF_S and not F.air[j]:
        j += 1
    if j >= len(F.t) or F.t[j] - d > TAKEOFF_S or not F.air[j]:
        return None
    i0 = j - 1
    while i0 >= 0 and not F.stand[i0]:
        i0 -= 1
    air, k = [], j
    while k < len(F.t) and not F.stand[k] and F.t[k] - F.t[j] < 1.5:
        if F.air[k]:
            air.append(k)
        k += 1
    land = k if k < len(F.t) and F.stand[k] else None
    return {"lag": float(F.t[j] - d), "i0": i0 if i0 >= 0 else None, "j": j, "air": air, "land": land}


def fit_jump(F: Frames, fl: dict):
    """PLAN-motor part 7's way: a parabola through our feet's height on the air frames -> {"air_s", "vx", "rms_px",
    "n", "by_frames_s", "dx_frames"} or None (not a level jump, too few frames)."""
    if fl is None or fl["i0"] is None or fl["land"] is None:
        return None
    y0, yl = F.y[fl["i0"]], F.y[fl["land"]]
    if not (abs(yl - y0) <= LEVEL_PX):
        return None
    idx = [k for k in fl["air"] if F.y[k] < (y0 + yl) / 2 - OFF_GROUND_PX]
    if len(idx) < AIR_MIN_FRAMES:
        return None
    t = F.t[idx] - F.t[idx[0]]
    a, b, c = np.polyfit(t, F.y[idx], 2)
    disc = b * b - 4 * a * (c - (y0 + yl) / 2)
    if a <= 0 or disc <= 0:
        return None
    vx = float(np.polyfit(t, F.x[idx], 1)[0])
    last = fl["air"][-1]
    return {"air_s": float(math.sqrt(disc) / a), "vx": vx, "n": len(idx),
            "rms_px": float(np.sqrt(np.mean((np.polyval([a, b, c], t) - F.y[idx]) ** 2))),
            "by_frames_s": float((F.t[last] + F.t[fl["land"]]) / 2 - (F.t[fl["i0"]] + F.t[fl["j"]]) / 2),
            "dx_frames": float(abs(F.x[fl["land"]] - F.x[fl["i0"]]))}


def one_walk_key(P: dict) -> list:
    """[(a, b, key)]: the spans with exactly one walk key down."""
    ev = sorted([(d, k, 1) for k in ("left", "right") for d, u in P.get(k, ())]
                + [(u, k, 0) for k in ("left", "right") for d, u in P.get(k, ()) if u is not None])
    out, down, since = [], set(), None
    for t, k, dn in ev:
        if len(down) == 1 and since is not None and t > since:
            out.append((since, t, next(iter(down))))
        (down.add if dn else down.discard)(k)
        since = t
    if len(down) == 1:
        out.append((since, math.inf, next(iter(down))))
    return out


def walk_speed(F: Frames, P: dict) -> dict:
    samples, slopes = [], 0
    for a, b, _ in one_walk_key(P):
        run = run_was = None
        for i in np.nonzero((F.t >= a) & (F.t < b))[0]:
            if not F.stand[i] or (run is not None and (F.f[i]["node"] != run[2] or abs(F.y[i] - run[3]) > LEVEL_WALK_PX)):
                run = None
                slopes += run_was is not None and F.stand[i]
                run_was = None
                continue
            if run is None:
                run = (F.t[i], F.x[i], F.f[i]["node"], F.y[i])
            elif F.t[i] - run[0] >= WINDOW_S:
                samples.append(abs(F.x[i] - run[1]) / (F.t[i] - run[0]))
                run = (F.t[i], F.x[i], F.f[i]["node"], F.y[i])
            run_was = run
    if not samples:
        return {"n": 0, "value": None, "windows_cut_by_a_slope": slopes}
    s = np.asarray(samples, float)
    top = s[s >= PLATEAU * np.percentile(s, 90)]
    return {"n": int(len(s)), "plateau_n": int(len(top)), "value": float(np.median(top)),
            "windows_cut_by_a_slope": slopes, **{
        k: v for k, v in spread(s).items() if k != "n"}}


def tick_phase(events: list, ticks) -> dict:
    """likeness.tick_phase: the phase of each key event inside the tick it follows."""
    ticks = np.asarray(ticks, float)
    t = np.array([e["t"] for e in events], float)
    i = np.searchsorted(ticks, t, "right") - 1
    ok = (i >= 0) & (i + 1 < len(ticks))
    n = int(ok.sum())
    if not n:
        return {"n": 0, "R": None, "bound": None, "nR2": None}
    ph = 2 * np.pi * (t[ok] - ticks[i[ok]]) / (ticks[i[ok] + 1] - ticks[i[ok]])
    R = float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean()))
    return {"n": n, "R": round(R, 4), "bound": round(math.sqrt(3 / n), 4), "nR2": round(n * R * R, 3)}


# ============================================================================================================ a card run
def held_at(P: dict, key, t: float) -> bool:
    return any(dd <= t < (math.inf if u is None else u) for dd, u in P.get(key, ()))


def takeoff_card(F: Frames, ck: dict, jumps: list, P: dict, roles: dict, swinging, period: float):
    """M5's take-off row (the module's text, "A CARD RUN") -> (the row, met, the judged cases as the host's)."""
    card, late = ck["card"], ck["card"].get("late") or {}
    L = card["lateness"]
    host = None if late.get("median_s") is None or late.get("L") is None else late["median_s"] - late["L"]
    late_keys = [j["key"] for j in late.get("jumps", []) if j.get("key") is not None]
    skipped = {"the part `late`'s own (L's)": 0, "not seen standing on the look before": 0, "a swing running": 0,
               "up / down held": 0, "us not seen on a look before the take-off (a lost tag)": 0,
               "a knock-back, not a hop": 0}
    lost, knocks, cases = [], [], []
    for dn, up in jumps:
        if any(abs(dn - k) < 0.002 for k in late_keys):
            skipped["the part `late`'s own (L's)"] += 1
            continue
        i = F.before(dn)
        if not (i is not None and F.stand[i] and dn - F.t[i] <= CARD["stand_age_s"]):
            skipped["not seen standing on the look before"] += 1
            continue
        if swinging(dn):
            skipped["a swing running"] += 1
            continue
        if held_at(P, roles.get("up"), dn) or held_at(P, roles.get("down"), dn):
            skipped["up / down held"] += 1
            continue
        fl = flight(F, dn)
        end = F.t[fl["j"]] if fl is not None else dn + TAKEOFF_S
        span = (F.t > dn) & (F.t <= end)
        if not F.seen[span].all():
            skipped["us not seen on a look before the take-off (a lost tag)"] += 1
            lost.append(r4(dn))
            continue
        if fl is not None:
            k = np.nonzero((F.t >= F.t[fl["j"]]) & (F.t <= F.t[fl["j"]] + CARD["peak_s"]) & F.seen)[0]
            rise = float(F.y[i] - np.nanmin(F.y[k])) if len(k) else 0.0
            if rise < CARD["hop_px"]:
                skipped["a knock-back, not a hop"] += 1
                knocks.append({"t": r4(dn), "rise_px": r4(rise)})
                continue
        cases.append({"t": r4(dn), "phase": F.phase(dn), "lag": None if fl is None else r4(fl["lag"]), "fl": fl})
    lags = [c["lag"] for c in cases if c["lag"] is not None]
    m = med(lags)
    band = period + GATE["takeoff_band_s"]
    for c in cases:
        c["ok"] = c["lag"] is not None and m is not None and abs(c["lag"] - m) <= band
    share = sum(c["ok"] for c in cases) / len(cases) if cases else None
    lost_share = len(lost) / (len(cases) + len(lost)) if cases or lost else None
    off = None if m is None or host is None else m - host
    row = {"presses": len(jumps), "judged": len(cases), "skipped": skipped, "passed": sum(c["ok"] for c in cases),
           "share": r4(share), "median_lag_s": r4(m), "band_s": r4(band), "lags": spread(lags),
           "host_lag_s": r4(host), "L_s": r4(L), "median_off_s": r4(off), "median_bound_s": CARD["median_s"],
           "median_lag_arrival_s": None if m is None else r4(m + L),
           "lost_tag": lost, "lost_share": r4(lost_share), "lost_bound": CARD["lost_share"], "knock_backs": knocks,
           "failed": [{k: c[k] for k in ("t", "phase", "lag")} for c in cases if not c["ok"]]}
    ok = bool(cases) and share >= GATE["takeoff_share"] and off is not None and abs(off) <= CARD["median_s"] \
        and lost_share <= CARD["lost_share"]
    return row, ok, cases


def still_at_end(F: Frames, keys: list) -> tuple:
    """Nothing down at the end: (the Motor's log - each key's last event an up -, no movement on the last
    CARD["still_s"] of looks)."""
    last = {}
    for e in sorted(keys, key=lambda e: e["t"]):
        last[e["key"]] = e["down"]
    log = {"down_at_its_end": sorted(k for k, dn in last.items() if dn)}
    if not len(F.t):
        return log, {"ok": False, "why": "no looks"}
    k = np.nonzero((F.t >= F.t[-1] - CARD["still_s"]) & F.seen)[0]
    moved = float(max(np.ptp(F.x[k]), np.ptp(F.y[k]))) if len(k) else None
    ok = len(k) >= CARD["still_looks"] and moved is not None and moved < CARD["still_px"]
    return log, {"looks_seen": int(len(k)), "moved_px": r4(moved), "bound_px": CARD["still_px"],
                 "modes": sorted({str(F.f[i]["mode"]) for i in k}), "ok": ok}


def arrival_row(F: Frames, keys: list, roles: dict, casts: list, swinging, cost: int, win: float) -> dict:
    """Arrival, from the picture (stop rule 11): each key-down whose effect the picture must show - a jump key made
    standing (a take-off), a walk key made standing with no swing running and no other walk key down (our x moves
    CARD["effect_px"]), an attack key that begins a cast with MP for it (its MP step) - judged; the run's first key and
    the first key after its longest pause (the first such judged press from there), and no two judged presses in a
    row without their effect."""
    key_role = {k: r for r, k in roles.items()}
    P = presses(keys)
    starts = {round(t, 6) for t, _, by in casts if by}
    out = []
    for key, prs in P.items():
        for dn, up in prs:
            out.append({"t": dn, "up": up, "key": key, "role": key_role.get(key, key)})
    out.sort(key=lambda p: p["t"])
    reasons = {}
    for p in out:
        dn, up, role = p["t"], p["up"], p["role"]
        i = F.before(dn)
        standing = i is not None and F.stand[i] and dn - F.t[i] <= STAND_AGE_S
        eff, why = None, None
        if role == "jump":                                  # (in a swing the game takes no jump: E4, the take-off row)
            eff, why = (flight(F, dn) is not None, None) if standing and not swinging(dn) else \
                (None, "a jump key not made standing, or in a swing")
        elif role in ("left", "right"):
            other = roles.get(OTHER[role])
            if not standing or swinging(dn) or held_at(P, other, dn):
                why = "a walk key not made standing, in a swing, or with the other walk key down"
            else:
                end = max(dn + CARD["walk_effect_s"], dn if up is None else up) + 0.1
                k = np.nonzero((F.t > dn) & (F.t <= end) & F.seen)[0]
                eff = bool(len(k)) and bool(np.nanmax(np.abs(F.x[k] - F.x[i])) >= CARD["effect_px"])
        elif role == "attack":
            have = F.mp_at(dn)
            if round(dn, 6) not in starts or have is None or have < cost:
                why = "an attack key in a swing or without MP for a cast"
            else:
                eff = any(s[1] == -cost and dn < s[0] <= dn + win for s in F.mp_steps())
        else:
            why = f"a key whose effect this grader does not read ({role})"
        p.update(effect=eff, t=r4(dn), up=r4(up))
        if why:
            reasons[why] = reasons.get(why, 0) + 1
    judged = [p for p in out if p["effect"] is not None]
    ev = sorted(e["t"] for e in keys)
    gaps = [(b - a, b) for a, b in zip(ev, ev[1:])]
    pause, after = max(gaps) if gaps else (0.0, ev[0] if ev else 0.0)
    first = judged[0] if judged else None
    after_pause = next((p for p in judged if p["t"] >= r4(after) - 1e-9), None)
    pairs = [[a, b] for a, b in zip(judged, judged[1:]) if not a["effect"] and not b["effect"]]
    ok = first is not None and first["effect"] and after_pause is not None and after_pause["effect"] and not pairs
    return {"presses": len(out), "judged": len(judged), "with_effect": sum(1 for p in judged if p["effect"]),
            "not_judged": reasons, "first": first, "the_runs_first_key": out[0] if out else None,
            "longest_pause_s": r4(pause), "after_the_longest_pause": after_pause,
            "without_effect": [p for p in judged if not p["effect"]], "two_in_a_row": pairs, "ok": bool(ok)}


def card_numbers(F: Frames, ck: dict, cases: list, L: float) -> dict:
    """Reported, not gated: key -> first air look on the arrival clock, the frame's age, the tick, the looks."""
    late = ck["card"].get("late") or {}
    late_lags = [j["lag"] for j in late.get("jumps", []) if j.get("lag") is not None]
    later = [c["lag"] + L for c in cases if c["lag"] is not None]
    allx = np.asarray(late_lags + later, float)
    pct = (lambda v: {"n": int(len(v)), "p10": r4(np.percentile(v, 10)), "p50": r4(np.percentile(v, 50)),
                      "p90": r4(np.percentile(v, 90)), "max": r4(v.max())} if len(v) else {"n": 0})
    run = [f for f in F.f if f.get("mode") != "after" and f.get("arrival") is not None]
    arr = np.array([f["arrival"] for f in run], float)
    period = ck["period"]
    gaps = np.diff(arr) if len(arr) > 1 else np.array([])
    q = (lambda name: (lambda v: {"p50": r4(np.percentile(v, 50)), "p99": r4(np.percentile(v, 99)), "n": int(len(v))}
                       if len(v) else {"n": 0})(np.asarray([f[name] for f in run if f.get(name) is not None], float)))
    return {"L_s": r4(L), "rate": r4(ck["card"].get("rate")), "late": {k: late.get(k) for k in ("n", "took_off", "median_s",
            "min_s", "max_s", "L")}, "key_to_first_air_look_s": pct(allx), "part_late_s": pct(np.asarray(late_lags, float)),
            "later_presses_s": pct(np.asarray(later, float)), "age_ms": q("age_ms"), "tick_ms": q("tick_ms"),
            "looks_a_second": r4((len(arr) - 1) / (arr[-1] - arr[0])) if len(arr) > 1 else None,
            "late_ticks": int((gaps > 1.5 * period).sum()), "looks": int(len(arr)),
            "numbers": ck["card"].get("numbers"), "guard": ck["card"].get("guard")}


def grade(d: dict) -> dict:
    ck, F = d["check"], Frames(d["frames"])
    facts, roles, period, cost, link = ck["facts"], ck["roles"], ck["period"], ck["cost"], ck["link_ms"] / 1000.0
    swing, jk, ak = facts["us.swing_s"], roles["jump"], roles["attack"]
    P = presses(d["keys"])
    att, jumps = P.get(ak, []), P.get(jk, [])
    last_t = [float(F.t[-1])] if len(F.t) else []
    casts, inside = cast_model(att, swing, ck["attack_holds"],
                               end=max(last_t + [e["t"] for e in d["keys"]] + [0.0]))
    rows, met = {}, {}

    def swinging(t):
        return any(c <= t < c + swing - 1e-9 for c, _, _ in casts)

    L = card_L(ck)
    card = L is not None

    # ---- take-off
    cases, skipped = [], {"in the air or not seen standing": 0, "a swing running": 0}
    if card:
        rows["takeoff"], met["takeoff"], cases = takeoff_card(F, ck, jumps, P, roles, swinging, period)
    for dn, up in ([] if card else jumps):
        i = F.before(dn)
        standing = i is not None and F.stand[i] and dn - F.t[i] <= STAND_AGE_S
        if not standing:
            skipped["in the air or not seen standing"] += 1
        elif swinging(dn):
            skipped["a swing running"] += 1
        else:
            fl = flight(F, dn)
            cases.append({"t": r4(dn), "phase": F.phase(dn), "lag": None if fl is None else r4(fl["lag"]), "fl": fl})
    if not card:
        lags = [c["lag"] for c in cases if c["lag"] is not None]
        m = med(lags)
        band = period + GATE["takeoff_band_s"]
        for c in cases:
            c["ok"] = c["lag"] is not None and abs(c["lag"] - m) <= band
        share = sum(c["ok"] for c in cases) / len(cases) if cases else None
        rows["takeoff"] = {"presses": len(jumps), "judged": len(cases), "skipped": skipped,
                           "passed": sum(c["ok"] for c in cases), "share": r4(share), "median_lag_s": r4(m),
                           "band_s": r4(band), "lags": spread(lags),
                           "failed": [{k: c[k] for k in ("t", "phase", "lag")} for c in cases if not c["ok"]]}
        met["takeoff"] = bool(cases) and share >= GATE["takeoff_share"] and m is not None \
            and m <= GATE["takeoff_median_s"]

    # ---- cast: an MP step after the attack presses that begin a cast
    steps = F.mp_steps()
    used, ccases, no_mp = set(), [], 0
    win = GATE["cast_window_s"] + period
    for t, i, by in casts:
        if not by:
            continue
        have = F.mp_at(t)
        if have is None or have < cost:
            no_mp += 1
            continue
        hit = next((k for k, s in enumerate(steps) if k not in used and s[1] == -cost and t < s[0] <= t + win), None)
        if hit is not None:
            used.add(hit)
        ccases.append({"t": r4(t), "phase": F.phase(t), "mp": have, "lag": None if hit is None else r4(steps[hit][0] - t),
                       "other_steps": [(r4(s[0] - t), s[1]) for s in steps if t < s[0] <= t + win and s[1] != -cost]})
    okc = [c for c in ccases if c["lag"] is not None]
    cshare = len(okc) / len(ccases) if ccases else None
    rows["cast"] = {"attack_presses": len(att), "inside_a_swing": len(inside), "without_mp": no_mp, "judged": len(ccases),
                    "passed": len(okc), "share": r4(cshare), "window_s": r4(win), "cost": cost,
                    "lags": spread([c["lag"] for c in okc]), "failed": [c for c in ccases if c["lag"] is None]}
    met["cast"] = bool(ccases) and cshare >= GATE["cast_share"]
    if card:                                                # the frames are moved by L: the row's 0.35 + a period + L
        rows["cast"]["window_on_the_arrival_clock_s"] = r4(win + L)

    # ---- the list as played: the last try of each part
    last = {}
    for g in ck["gestures"]:
        last[g["phase"]] = max(last.get(g["phase"], 0), g["attempt"])
    G = [g for g in ck["gestures"] if g["attempt"] == last[g["phase"]]]

    def sent(g, key):
        """The gesture's planned presses of `key`, as sent: [(d, u)] (a press not found is left out)."""
        out = [match(p[1], P.get(key, []), link) for p in g["presses"] if p[0] == key and p[1] is not None]
        return sorted(p for p in out if p is not None)

    # ---- held
    held = [g for g in G if g["kind"] == "HeldShot" and not g["refused"]]
    hrow = {"asked": [len(g["casts"]) for g in held], "cases": []}
    hok = bool(held)
    for g in held:
        pr = sent(g, ak)
        if not pr:
            hrow["cases"].append({"t": g["t"], "why": "its attack press was not sent"})
            hok = False
            continue
        i = att.index(pr[0])
        mine = [t for t, pi, _ in casts if pi == i]
        last = mine[-1] if mine else pr[0][0]
        if card and pr[0][1] is not None:                   # a cast begun at the key-up (the race: "Step M4a")
            last = max(last, pr[0][1])
        got = [s[0] for s in steps if s[1] == -cost and pr[0][0] < s[0] <= last + win]
        gaps = [b - a for a, b in zip(got, got[1:])]
        asked = len(g["casts"])
        if card:                                            # 4 or 5 steps for 4 casts, the mean gap (the user, 2026-12-20)
            ok = len(mine) == asked and len(got) in (asked, asked + 1) and bool(gaps) \
                and abs(float(np.mean(gaps)) - swing) <= GATE["held_s"]
        else:
            ok = len(got) == len(mine) == asked and all(abs(x - swing) <= GATE["held_s"] for x in gaps)
        hok &= ok
        hrow["cases"].append({"key_down": r4(pr[0][0]), "key_up": r4(pr[0][1]), "casts_modelled": len(mine),
                              "mp_steps": len(got), "gaps_s": [r4(x) for x in gaps], "mean_gap_s": r4(np.mean(gaps)) if gaps else None,
                              "first_step_lag_s": r4(got[0] - pr[0][0]) if got else None, "ok": ok,
                              **({"fifth_step_s": r4(got[-1]), "fifth_step_arrival_s": r4(got[-1] + L)}
                                 if card and len(got) == asked + 1 else {})})
    hrow["want_s"] = swing
    hrow["rule"] = ("4 or 5 MP steps for the 4 casts, the mean gap within 0.05 s of the swing" if card
                    else "as many steps as casts, every gap within 0.05 s of the swing")
    rows["held"] = hrow
    met["held"] = hok

    # ---- the run of jump-shots
    shots = [g for g in G if g["phase"] == "shots" and g["kind"] == "JumpShot" and not g["refused"]]
    seq, early, extra, attack_first, unsent = [], [], 0, 0, 0
    for g in shots:
        j, a = sent(g, jk), sent(g, ak)
        if not j or not a:
            unsent += 1
            seq.append(None)
            continue
        extra += len(j) - 1
        attack_first += a[0][0] < j[0][0]
        seq.append((j[0][0], a[0][0]))
    gaps = []
    for p, q in zip(seq, seq[1:]):
        if p is None or q is None:
            continue
        gaps.append(q[1] - p[1])
        if q[0] < p[1] + swing - 1e-6:
            early.append({"jump_down": r4(q[0]), "swing_end": r4(p[1] + swing), "by_s": r4(p[1] + swing - q[0])})
    sg = ck["style_gaps"]
    want = None if sg.get("gap") is None else swing + sg["gap"] + sg["off"]
    margin = [q[0] - p[1] - swing for p, q in zip(seq, seq[1:]) if p is not None and q is not None]
    rows["run"] = {"shots": len(shots), "not_sent": unsent, "jump_down_before_the_swings_end": early,
                   "jump_down_after_the_swings_end_s": spread(margin), "gaps_s": [r4(x) for x in gaps],
                   "gap": spread(gaps), "want_s": r4(want), "style_gap_s": sg.get("gap"), "style_off_s": sg.get("off"),
                   "style_n": sg.get("n"), "mid_flight_jump_presses": extra, "attack_key_first": int(attack_first)}
    met["run_order"] = len(gaps) >= 3 and not early
    met["run_gap"] = len(gaps) >= 3 and want is not None and abs(med(gaps) - want) <= GATE["run_s"]
    if card:                                                # one run's own p5-p95 at this tier (decision D4)
        tb = RUN_BAND.get(round(swing, 3))
        if tb is None or want is None or abs(want - tb["want"]) > 0.002:
            rows["run"]["band_s"] = None
            rows["run"]["band_why"] = f"no table of 100 runs for the swing {swing} and the style's target {r4(want)}"
            met["run_gap"] = False
        else:
            rows["run"]["band_s"] = list(tb["band"])
            met["run_gap"] = len(gaps) >= 3 and tb["band"][0] <= med(gaps) <= tb["band"][1]

    # ---- measured against calculated (stop rule 10)
    w = walk_speed(F, P)
    calc = facts["us.walk_speed"]
    w.update({"calculated": calc, "off": None if w["value"] is None else r4(w["value"] / calc - 1)})
    rows["walk"] = w
    met["walk"] = w["value"] is not None and abs(w["value"] / calc - 1) <= GATE["walk"]

    one = one_walk_key(P)
    fits, hops = [], []
    for dn, up in jumps:
        c = next((c for c in cases if c["t"] == r4(dn)), None)
        fl = c["fl"] if c is not None else None
        f = fit_jump(F, fl)
        if f is None:
            continue
        f.update({"t": r4(dn), "phase": F.phase(dn)})
        fits.append(f)
        last_air = F.t[fl["air"][-1]]                       # (the landing FRAME comes up to a period after the landing)
        side = next((k for a, b, k in one if a <= dn - WALK_LEAD_S and b >= last_air), None)
        if f["phase"] == "walk_jumps" and side is not None:
            hops.append({**f, "side": side, "hop_px": f["vx"] * (1.0 if side == "right" else -1.0) * f["air_s"]})
    air = med([f["air_s"] for f in fits])
    rows["air"] = {"calculated": facts["us.air_s"], "value": r4(air), "jumps": spread([f["air_s"] for f in fits]),
                   "fit_rms_px": spread([f["rms_px"] for f in fits]),
                   "by_the_trackers_frames_s": spread([f["by_frames_s"] for f in fits]),
                   "off_s": None if air is None else r4(air - facts["us.air_s"])}
    met["air"] = air is not None and abs(air - facts["us.air_s"]) <= GATE["air_s"]
    hop = med([h["hop_px"] for h in hops])
    rows["hop"] = {"calculated": facts["us.hop_px"], "value": r4(hop), "hops": [r4(h["hop_px"]) for h in hops],
                   "vx": spread([abs(h["vx"]) for h in hops]), "by_frames_px": spread([h["dx_frames"] for h in hops]),
                   "off": None if hop is None else r4(hop / facts["us.hop_px"] - 1)}
    met["hop"] = hop is not None and abs(hop / facts["us.hop_px"] - 1) <= GATE["hop"]

    # ---- facing: for the user's eye
    rows["facing"] = [{"n": n + 1, "part": g["phase"], "kind": g["kind"], "at_s": (g["casts"] or [g["t"]])[0],
                       "asked": g["side"], "believed": g["facing"]}
                      for n, g in enumerate(g for g in G if g["kind"] in ("JumpShot", "GroundShot", "HeldShot") and not g["refused"])]
    met["facing"] = None                                    # the user's eye

    # ---- the part `back`: the backward jump-shots (the module's text)
    backs = [g for g in G if g["phase"] == "back" and g["kind"] == "BackShot" and not g["refused"]]
    want = ck.get("back_shots") or 0
    quarter, after_s = GATE["back_hop"] * facts["us.hop_px"], ck.get("back_after_s")
    hook_p = presses([e for e in d["hook"] if not e.get("end")]) if d["hook"] else P if card else None
    # (a card run has no hook - the board's keys go to the other PC: the Motor's own log, named in the row)
    case_at, cast_at = {c["t"]: c for c in cases}, {c["t"]: c for c in ccases}
    hops, lands, turns, conf, eye = [], [], [], [], []
    for n, g in enumerate(backs, 1):
        side, akey = g["side"], roles.get(g["side"], g["side"])
        away, walking = OTHER[side], OTHER[side] in (g.get("held") or [])
        j, a = sent(g, jk), sent(g, ak)
        dn = j[0][0] if j else None
        fl = None if dn is None else flight(F, dn)
        seen = fl is not None and fl["i0"] is not None and fl["land"] is not None
        h = {"n": n, "t": r4(dn), "side": side, "walking": walking, "way": "not seen", "back_px": None}
        if seen:                                            # (1) the hop's way: away from the side shot
            f = fit_jump(F, fl)
            dxf = float(F.x[fl["land"]] - F.x[fl["i0"]])
            dx, h["by"] = (f["vx"] * f["air_s"], "fit") if f else (dxf, "frames")
            px = dx if away == "right" else -dx
            h.update(back_px=r4(px), frames_px=r4(dxf if away == "right" else -dxf),
                     way="backward" if px >= quarter else "forward" if px <= -quarter else "in place")
        hops.append(h)
        if seen:                                            # (2) the landing: the same floor, its height
            f0, f1 = F.f[fl["i0"]], F.f[fl["land"]]
            dy = float(F.y[fl["land"]] - F.y[fl["i0"]])
            lands.append({"n": n, "t": r4(dn), "node": [f0["node"], f1["node"]], "dy_px": r4(dy),
                          "ok": f0["node"] == f1["node"] and abs(dy) <= LEVEL_PX})
        else:
            lands.append({"n": n, "t": r4(dn), "ok": False, "why": "no take-off or no landing seen"})
        tw = {"n": n, "ok": False}                          # (3) A after the jump key, as the hook saw them
        pj = [p[1] for p in g["presses"] if p[0] == jk]
        pa = [p[1] for p in g["presses"] if p[0] == akey]
        if hook_p is None or not pj or not pa:
            tw["why"] = "no hook log" if hook_p is None else "no jump or A press planned"
        else:
            hj = match(min(pj), hook_p.get(jk, []), link)
            near = [p for p in hook_p.get(akey, []) if hj is not None and hj[0] - MATCH_S <= p[0] <= min(pa) + link + MATCH_S]
            ha = min(near, key=lambda p: abs(p[0] - min(pa) - link), default=None)
            if hj is None or ha is None:
                tw["why"] = "the jump key or A not seen by the hook"
            else:
                tw.update(a_after_s=r4(ha[0] - hj[0]), ok=ha[0] - hj[0] >= after_s - 1e-9)
        turns.append(tw)
        c = {"n": n, "takeoff": "not sent" if dn is None else "ok" if case_at.get(r4(dn), {}).get("ok") else
             "not judged (not seen standing, or a swing running)" if r4(dn) not in case_at else "no take-off in its band"}
        if not a:                                           # (4) its cast: the MP step (a press with MP)
            c["cast"] = "not sent"
        elif r4(a[0][0]) in cast_at:
            c["cast"] = "ok" if cast_at[r4(a[0][0])]["lag"] is not None else "no MP step"
        else:
            have = F.mp_at(a[0][0])
            c["cast"] = "without MP" if have is None or have < cost else "no cast (inside a swing)"
        conf.append(c)
        eye.append({"n": n, "at_s": (g["casts"] or [g["t"]])[0], "asked": side, "believed": g["facing"],
                    "walking": walking, "hop": h["way"], "back_px": h["back_px"]})
    full = bool(backs) and len(backs) == want
    rows["back_hop"] = {"asked": want, "judged": len(backs), "quarter_px": r4(quarter),
                        **{k: sum(1 for h in hops if h["way"] == w) for k, w in (("backward", "backward"),
                           ("in_place", "in place"), ("forward", "forward"), ("not_seen", "not seen"))},
                        "back_px": spread([h["back_px"] for h in hops if h["back_px"] is not None]), "cases": hops}
    met["back_hop"] = full and all(h["way"] == "backward" for h in hops)
    rows["back_floor"] = {"judged": len(lands), "on_floor": sum(x["ok"] for x in lands), "level_px": LEVEL_PX,
                          "failed": [x for x in lands if not x["ok"]]}
    met["back_floor"] = full and all(x["ok"] for x in lands)
    rows["back_a_after"] = {"stream": "the hook's" if d["hook"] else "the Motor's own (a card run: no hook)" if card
                            else "none (no hook log)", "min_s": after_s,
                            "judged": len(turns), "passed": sum(x["ok"] for x in turns),
                            "a_after_s": spread([x["a_after_s"] for x in turns if "a_after_s" in x]),
                            "failed": [x for x in turns if not x["ok"]]}
    met["back_a_after"] = full and after_s is not None and all(x["ok"] for x in turns)
    judged_c = [x for x in conf if x["cast"] != "without MP"]
    rows["back_confirmed"] = {"takeoffs": [sum(x["takeoff"] == "ok" for x in conf), len(conf)],
                              "casts": [sum(x["cast"] == "ok" for x in judged_c), len(judged_c)],
                              "without_mp": len(conf) - len(judged_c),
                              "script_missed": [m for m in ck["missed"] if m.get("phase") == "back"],
                              "failed": [x for x in conf if x["takeoff"] != "ok" or x["cast"] not in ("ok", "without MP")]}
    met["back_confirmed"] = full and bool(judged_c) and not rows["back_confirmed"]["failed"]
    rows["back_side"] = eye
    met["back_side"] = None                                 # the user's eye

    # ---- the tick phase
    if card:                                                # the loop's ticks are the looks' ARRIVALS (the real clock)
        ticks = F.arrival[~np.isnan(F.arrival)]
        tp = tick_phase(d["keys"], ticks)
        rows["tick"] = {**tp, "hook": None, "bound_nR2": CARD["tick_nr2"],
                        "downs": tick_phase([e for e in d["keys"] if e["down"]], ticks),
                        "ups": tick_phase([e for e in d["keys"] if not e["down"]], ticks)}
        met["tick"] = tp["n"] > 0 and tp["nR2"] <= CARD["tick_nr2"]
    else:
        tp = tick_phase(d["keys"], F.t)
        rows["tick"] = {**tp, "hook": tick_phase(d["hook"], F.t) if d["hook"] else None}
        met["tick"] = tp["n"] > 0 and tp["nR2"] <= GATE["tick_nr2"]

    # ---- the board, the lateness, nothing down
    bl = ck.get("board_line") or ""
    ref, dead = re.search(r"(\d+) refused", bl), re.search(r"dead-man (\d+)", bl)
    hook = d["hook"] or []
    closed = [e["key"] for e in hook if e.get("end")]
    counts = {}
    for name, ev in (("sent", d["keys"]), ("seen", [e for e in hook if not e.get("end")])):
        for e in ev:
            c = counts.setdefault(e["key"], {"sent": [0, 0], "seen": [0, 0]})
            c[name][0 if e["down"] else 1] += 1
    ours = set(roles.values())
    rows["board"] = {"line": bl, "refused": int(ref.group(1)) if ref else None, "dead_man": int(dead.group(1)) if dead else None,
                     "late_ms": ck.get("late_ms"), "held_at_end": ck.get("held_at_end"), "held_at_exit": ck.get("held_at_exit"),
                     "closed_by_the_hook": closed, "hook": ck.get("hook"),
                     "keys_sent_not_seen_alike": {k: v for k, v in counts.items() if k in ours and v["sent"] != v["seen"]}
                     if d["hook"] else None,
                     "other_keys_seen": sorted({e["key"] for e in hook if e["key"] not in ours}),
                     "flagged_injected": sum(1 for e in hook if e.get("inj"))}
    met["board"] = bool(ck.get("board")) and ref is not None and dead is not None and int(ref.group(1)) == 0 \
        and int(dead.group(1)) == 0
    late = (ck.get("late_ms") or {}).get("p99")
    met["late"] = late is not None and late <= GATE["late_p99_ms"]
    met["nothing_down"] = ck.get("held_at_end") == [] and not ck.get("held_at_exit") and not closed
    if card:
        rows["board"]["motors_log"], rows["board"]["still"] = still_at_end(F, d["keys"])
        # M5's row: the Motor's log and the last looks; the script's own look at the list's `end` only when it got
        # there (a run stopped in a part never does: held_at_end None)
        met["nothing_down"] = ck.get("held_at_end") in ([], None) and not ck.get("held_at_exit") \
            and not rows["board"]["motors_log"]["down_at_its_end"] and rows["board"]["still"]["ok"]
        rows["arrival"] = arrival_row(F, d["keys"], roles, casts, swinging, cost, win)
        met["arrival"] = rows["arrival"]["ok"]
        rows["card"] = card_numbers(F, ck, cases, L)

    # ---- the list, and like the user (reported)
    want_list = {}
    for g in G:
        want_list[f"{g['phase']}:{g['kind']}"] = want_list.get(f"{g['phase']}:{g['kind']}", 0) + 1
    seen_p = presses([e for e in hook if not e.get("end")]) if hook else P
    offs = []
    for g in shots:
        j, a = [match(p[1], seen_p.get(jk, []), link) for p in g["presses"] if p[0] == jk][:1], \
               [match(p[1], seen_p.get(ak, []), link) for p in g["presses"] if p[0] == ak][:1]
        if j and a and j[0] and a[0]:
            offs.append(a[0][0] - j[0][0])
    fam = {"jump": [jk], "attack": [ak], "walk": ["left", "right"]}
    rows["list"] = {"status": ck["status"], "played": want_list, "tries": last,
                    "refused": sum(1 for g in ck["gestures"] if g["refused"]), "confirmed": ck["confirmed"],
                    "expected_not_seen": ck["missed"], "fact_lines": [x["line"] for x in ck.get("fact_lines", [])],
                    "facts_moved": {k: (ck["facts_start"].get(k), v) for k, v in facts.items()
                                    if ck["facts_start"].get(k) != v}}
    rows["like"] = {"stream": "the hook's" if hook else "the Motor's own (no hook log)",
                    "chord_offset_s": spread(offs), "style_off_s": sg.get("off"),
                    "holds_s": {f: spread([u - dd for k in ks for dd, u in seen_p.get(k, []) if u is not None])
                                for f, ks in fam.items()},
                    "seen_minus_sent_ms": seen_minus_sent(P, seen_p) if hook else None}
    for c in cases:
        c.pop("fl", None)
    asked = ck.get("list") or M3_LIST                       # (a run older than the part `back`: M3's list)
    not_played = [k for k, part in ROW_PART.items() if part not in asked]
    if not set(CAST_PARTS) & set(asked):                    # (no part of the list casts: M4b's `--only walk ... `)
        not_played.append("cast")
    for k in not_played:
        met[k] = None
    back = [met[k] for k in BACK_ROWS if met[k] is not None]
    gated = {k: v for k, v in met.items() if v is not None and not (card and k in BACK_ROWS)}   # M5's: not `back`'s
    return {"run": {k: ck.get(k) for k in ("character", "profile", "map", "style", "bot_fps", "board", "link_ms", "skill",
                                           "cost", "status")},
            "card": card, "L": L, "facts": facts, "rows": rows, "met": met, "not_played": not_played,
            "passes": all(gated.values()),
            "back_passes": None if "back" not in asked else all(back)}


def seen_minus_sent(P: dict, S: dict) -> dict:
    """Per key with as many presses seen as sent: the hook's time less the "sent" time, ms (the link's median is in
    "sent": about 0 +- half the board's poll)."""
    v = []
    for k, sent in P.items():
        seen = S.get(k, [])
        if len(seen) != len(sent):
            continue
        for a, b in zip(sent, seen):
            v.append(1000 * (b[0] - a[0]))
            if a[1] is not None and b[1] is not None:
                v.append(1000 * (b[1] - a[1]))
    return spread(v)


# ============================================================================================================ report
def md_card(res: dict) -> str:
    """PLAN-motor step M5's table: a card run's rows as M5 states them."""
    R, M, f, NP = res["rows"], res["met"], res["facts"], res.get("not_played", [])
    ok = lambda k: "not played" if k in NP else "by the user's eye" if M[k] is None else ("met" if M[k] else "**MISSED**")     # noqa: E731
    t, c, h, r, w, a, hp, tk, b, ar, cd = (R[k] for k in ("takeoff", "cast", "held", "run", "walk", "air", "hop", "tick",
                                                          "board", "arrival", "card"))
    pc = lambda x: "-" if x is None else f"{100 * x:.1f} %"         # noqa: E731
    s = lambda d: "n 0" if not d or not d.get("n") else f"{d['median']} ({d['min']}..{d['max']}, n {d['n']})"   # noqa: E731
    p = lambda d: "n 0" if not d or not d.get("n") else f"{d['p10']} / {d['p50']} / {d['p90']} / {d['max']} (n {d['n']})"  # noqa: E731
    hc = "; ".join(f"{x.get('mp_steps')} steps of {x.get('casts_modelled')} casts, gaps {x.get('gaps_s')}, mean "
                   f"{x.get('mean_gap_s')}" + (f" - a fifth at {x['fifth_step_s']} s (its frames: arrival "
                                               f"{x['fifth_step_arrival_s']} s)" if "fifth_step_s" in x else "")
                   if "gaps_s" in x else x["why"] for x in h["cases"]) or "no held shot played"
    run, L = res["run"], res["L"]
    fe = lambda x: "none" if x is None else f"{x['role']} at {x['t']} s: " + ("its effect seen" if x["effect"] else "NO EFFECT")  # noqa: E731
    out = [f"## Step M5's run: {run['character']} on map {run['map']} through the card, L = {r4(L)} s (the part `late`), "
           f"style {run['style']}, {run['bot_fps']} looks a second - status `{run['status']}`", "",
           "Every frame's time is its arrival less L (the part `late`'s looks too); the keys' times are their \"sent\" "
           "times.", "",
           "| Row | Gate (from this character's facts and this run's L) | The run | |", "|---|---|---|---|",
           f"| a take-off after a jump press made standing, no swing running, us seen on every look to it (after the "
           f"part `late`) | >= 95 % within the run's median lag +- {t['band_s']} s; the median within "
           f"{t['median_bound_s']} s of the host's {t['host_lag_s']} (= L + {t['host_lag_s']} on the arrival clock); "
           f"left out for a lost tag <= {pc(t['lost_bound'])} | {t['passed']} of {t['judged']} = {pc(t['share'])}; lag "
           f"{s(t['lags'])} s, the median off by {t['median_off_s']} s; lost tag {len(t['lost_tag'])} = "
           f"{pc(t['lost_share'])}; not judged: {t['skipped']} | {ok('takeoff')} |",
           f"| an MP step of {c['cost']} after an attack press made with MP, no swing running | >= 95 % within "
           f"{c['window_s']} s (+ L = {c.get('window_on_the_arrival_clock_s')} s from the key to the look's arrival) | "
           f"{c['passed']} of {c['judged']} = {pc(c['share'])}; lag {s(c['lags'])} s; presses inside a swing "
           f"{c['inside_a_swing']}, without MP {c['without_mp']} | {ok('cast')} |",
           f"| the held key | {h['rule']} ({h['want_s']} s), {h['asked']} casts asked | {hc} | {ok('held')} |",
           f"| the run of {r['shots']}: no jump key-down before the swing's end | 0 | "
           f"{len(r['jump_down_before_the_swings_end'])}; the jump key goes down {s(r['jump_down_after_the_swings_end_s'])}"
           f" s after it | {ok('run_order')} |",
           f"| ... its median cast -> cast gap | inside {r.get('band_s') or r.get('band_why')} (one run's p5-p95 at "
           f"this tier; the style's target {r['want_s']}) | {s(r['gap'])} s | {ok('run_gap')} |",
           f"| the walk | {w['calculated']} px/s +- 3 % | {r4(w['value'])} px/s ({pc(w.get('off'))}; {w['n']} windows) "
           f"| {ok('walk')} |",
           f"| the air time | {a['calculated']} +- {GATE['air_s']} s | {a['value']} s by the parabola ({s(a['jumps'])}); "
           f"by the tracker's frames {s(a['by_the_trackers_frames_s'])} | {ok('air')} |",
           f"| a walking jump's distance | {hp['calculated']} px +- 8 % | {hp['value']} px ({pc(hp.get('off'))}; each "
           f"{hp['hops']}) | {ok('hop')} |",
           f"| the facing belief on every shot | the user's eye | {len(R['facing'])} shots listed below | {ok('facing')} |",
           f"| the tick phase (on the looks' arrivals) | n x R^2 <= {tk['bound_nR2']} | n x R^2 {tk['nR2']} (R {tk['R']}, "
           f"n {tk['n']}); the key-downs' {tk['downs']['nR2']}, the key-ups' {tk['ups']['nR2']} | {ok('tick')} |",
           f"| arrival, from the picture | the run's first key and the first key after its longest pause have their "
           f"effect; no two in a row without | first: {fe(ar['first'])}; after the longest pause ({ar['longest_pause_s']}"
           f" s): {fe(ar['after_the_longest_pause'])}; {ar['with_effect']} of {ar['judged']} judged presses with their "
           f"effect, two in a row without: {len(ar['two_in_a_row'])} | {ok('arrival')} |",
           f"| the board's line (no proof of arrival) | 0 refused, dead-man 0 | {b['line'] or 'no board'} | {ok('board')} |",
           f"| `late` p99 | <= {GATE['late_p99_ms']} ms | {b['late_ms']} | {ok('late')} |",
           f"| nothing down at the end | none in the Motor's log; no movement on the last {CARD['still_s']} s of looks | "
           f"at the list's end {b['held_at_end']}, at the exit {b['held_at_exit']}, down at the log's end "
           f"{b['motors_log']['down_at_its_end']}; moved {b['still']['moved_px']} px on {b['still']['looks_seen']} "
           f"looks ({b['still']['modes']}) | {ok('nothing_down')} |", ""]
    L_ = R["list"]
    out += [f"The list as played (the last try of each part): {L_['played']}; tries {L_['tries']}; refused {L_['refused']}; "
            f"confirmed by the script {L_['confirmed']}; expected and not seen {L_['expected_not_seen'] or 'none'}; the 3 % "
            f"lines {L_['fact_lines'] or 'none'}; facts that moved in the run {L_['facts_moved'] or 'none'}.", "",
            f"**Reported, not gated:** key sent -> first air look (arrival) p10 / p50 / p90 / max: all judged "
            f"{p(cd['key_to_first_air_look_s'])} s (the part `late` {p(cd['part_late_s'])}; later "
            f"{p(cd['later_presses_s'])}) - the forwarded recording's 0.083 / 0.101 / 0.120 / 0.144; the frame's age "
            f"{cd['age_ms']} ms; the tick {cd['tick_ms']} ms; {cd['looks_a_second']} looks a second, {cd['late_ticks']} "
            f"late of {cd['looks']}; the card's rate {cd['rate']}; take-offs left out as knock-backs {t['knock_backs']}.", "",
            "The shots, for the user's eye (asked = believed on every one: "
            + ("yes" if all(x["asked"] == x["believed"] for x in R["facing"]) else "NO") + "): "
            + ", ".join(f"{x['n']} {x['kind']} {x['at_s']} s {str(x['believed']).upper()}" for x in R["facing"]), "",
            "**" + ("Every gated row of M5 is met (the facing row is the user's)." if res["passes"]
                    else "MISSED: " + ", ".join(k for k, v in M.items() if v is False and k not in BACK_ROWS)) + "**"]
    if NP:
        out.append(f"\nNot played (their parts were not in the list asked), not judged: {', '.join(NP)}.")
    for name, key in (("take-offs", "takeoff"), ("casts", "cast")):
        if R[key]["failed"]:
            out.append(f"\nThe {name} not passed: {R[key]['failed']}")
    if ar["without_effect"]:
        out.append(f"\nPresses without their effect: {ar['without_effect']}")
    if r["jump_down_before_the_swings_end"]:
        out.append(f"\nJump key-downs before the swing's end: {r['jump_down_before_the_swings_end']}")
    if "back_hop" not in NP:
        out += ["", "(The part `back` is PLAN-utility step 2a's, not M5's gate; A after the jump key on the Motor's own "
                "log.)"] + md_back(res, ok, s)
    return "\n".join(out)


def md(res: dict) -> str:
    if res.get("card"):
        return md_card(res)
    R, M, f, NP = res["rows"], res["met"], res["facts"], res.get("not_played", [])
    ok = lambda k: "not played" if k in NP else "by the user's eye" if M[k] is None else ("met" if M[k] else "**MISSED**")     # noqa: E731
    t, c, h, r, w, a, hp, tk, b = (R[k] for k in ("takeoff", "cast", "held", "run", "walk", "air", "hop", "tick", "board"))
    pc = lambda x: "-" if x is None else f"{100 * x:.1f} %"         # noqa: E731
    s = lambda d: "n 0" if not d or not d.get("n") else f"{d['median']} ({d['min']}..{d['max']}, n {d['n']})"   # noqa: E731
    hc = "; ".join(f"{x.get('mp_steps')} steps of {x.get('casts_modelled')} casts, gaps {x.get('gaps_s')}" if "gaps_s" in x
                   else x["why"] for x in h["cases"]) or "no held shot played"
    run = res["run"]
    out = [f"## Step M3's run: {run['character']} on map {run['map']}, style {run['style']}, {run['bot_fps']} looks a second, "
           + ("through the board" if run["board"] else "SendInput (NO BOARD)") + f" - status `{run['status']}`", "",
           "| Row | Gate (from this character's facts) | The run | |", "|---|---|---|---|",
           f"| a take-off after a jump press made standing, no swing running | >= 95 % within the run's median lag +- {t['band_s']} s; "
           f"the median <= {GATE['takeoff_median_s']} s | {t['passed']} of {t['judged']} = {pc(t['share'])}; lag {s(t['lags'])} s; "
           f"not judged: {t['skipped']} | {ok('takeoff')} |",
           f"| an MP step of {c['cost']} after an attack press made with MP, no swing running | >= 95 % within {c['window_s']} s | "
           f"{c['passed']} of {c['judged']} = {pc(c['share'])}; lag {s(c['lags'])} s; presses inside a swing {c['inside_a_swing']}, "
           f"without MP {c['without_mp']} | {ok('cast')} |",
           f"| the held key casts every swing | {h['want_s']} +- {GATE['held_s']} s, {h['asked']} casts asked | {hc} | {ok('held')} |",
           f"| the run of {r['shots']}: no jump key-down before the swing's end | 0 | {len(r['jump_down_before_the_swings_end'])}; "
           f"the jump key goes down {s(r['jump_down_after_the_swings_end_s'])} s after it; beside: {r['mid_flight_jump_presses']} "
           f"mid-flight presses of the drawn instances, {r['attack_key_first']} chords with the attack key first | {ok('run_order')} |",
           f"| ... its median cast -> cast gap | {r['want_s']} +- {GATE['run_s']} s (= {f['us.swing_s']} + {r['style_gap_s']} + "
           f"{r['style_off_s']}, the style's n {r['style_n']}) | {s(r['gap'])} s | {ok('run_gap')} |",
           f"| the walk | {w['calculated']} px/s +- 3 % | {r4(w['value'])} px/s ({pc(w.get('off'))}; {w['n']} windows, "
           f"{w.get('plateau_n')} on the plateau) | {ok('walk')} |",
           f"| the air time | {a['calculated']} +- {GATE['air_s']} s | {a['value']} s by the parabola ({s(a['jumps'])}; fit rms "
           f"{s(a['fit_rms_px'])} px); by the tracker's frames {s(a['by_the_trackers_frames_s'])} | {ok('air')} |",
           f"| a walking jump's distance | {hp['calculated']} px +- 8 % | {hp['value']} px ({pc(hp.get('off'))}; each "
           f"{hp['hops']}; by the frames {s(hp['by_frames_px'])}) | {ok('hop')} |",
           f"| the facing belief on every shot | the user's eye | {len(R['facing'])} shots listed below | {ok('facing')} |",
           f"| the tick-phase R | <= sqrt(3 / n) = {tk['bound']} (n x R^2 <= 3) | R {tk['R']}, n {tk['n']}, n x R^2 {tk['nR2']} "
           f"(E5 e's bound for seeds together: {GATE['tick_nr2_e5e']}); the hook's stream: {tk['hook']} | {ok('tick')} |",
           f"| the board's line | 0 refused, dead-man 0 | {b['line'] or 'no board'} | {ok('board')} |",
           f"| `late` p99 | <= {GATE['late_p99_ms']} ms | {b['late_ms']} | {ok('late')} |",
           f"| nothing down at the end | none | at the list's end {b['held_at_end']}, at the exit {b['held_at_exit']}, closed by "
           f"the hook {b['closed_by_the_hook']} | {ok('nothing_down')} |", ""]
    L, K = R["list"], R["like"]
    out += [f"The list as played (the last try of each part): {L['played']}; tries {L['tries']}; refused {L['refused']}; "
            f"confirmed by the script {L['confirmed']}; expected and not seen {L['expected_not_seen'] or 'none'}; the 3 % "
            f"lines {L['fact_lines'] or 'none'}; facts that moved in the run {L['facts_moved'] or 'none'}.",
            f"The hook: {b['hook']}; keys not seen as often as sent {b['keys_sent_not_seen_alike']}; other keys in its log "
            f"{b['other_keys_seen']}; flagged injected {b['flagged_injected']}.", "",
            f"**Like the user (reported, not gated; {K['stream']} stream):** the chord's offset {s(K['chord_offset_s'])} s "
            f"(the style's median {K['style_off_s']}); holds - jump {s(K['holds_s']['jump'])}, attack {s(K['holds_s']['attack'])}, "
            f"walk {s(K['holds_s']['walk'])} s; seen less sent {K['seen_minus_sent_ms']} ms.", "",
            "The shots, for the user's eye (asked = believed on every one: "
            + ("yes" if all(x["asked"] == x["believed"] for x in R["facing"]) else "NO") + "): "
            + ", ".join(f"{x['n']} {x['kind']} {x['at_s']} s {str(x['believed']).upper()}" for x in R["facing"]), "",
            "**" + ("Every gated row is met (the facing row is the user's)." if res["passes"]
                    else "MISSED: " + ", ".join(k for k, v in M.items() if v is False)) + "**"]
    if NP:
        out.append(f"\nNot played (their parts were not in the list asked), not judged: {', '.join(NP)}.")
    for name, key in (("take-offs", "takeoff"), ("casts", "cast")):
        if R[key]["failed"]:
            out.append(f"\nThe {name} not passed: {R[key]['failed']}")
    if r["jump_down_before_the_swings_end"]:
        out.append(f"\nJump key-downs before the swing's end: {r['jump_down_before_the_swings_end']}")
    if "back_hop" not in NP:
        out += [""] + md_back(res, ok, s)
    return "\n".join(out)


def md_back(res: dict, ok, s) -> list:
    """The part `back`'s table, its shots for the user's eye, its verdict."""
    R = res["rows"]
    bh, bf, ba, bc, eye = (R[k] for k in BACK_ROWS)
    out = [f"### The part `back`: {bh['asked']} backward jump-shots (PLAN-utility step 2a)", "",
           "| Row | Gate | The run | |", "|---|---|---|---|",
           f"| every hop BACKWARD (our feet's x, take-off to landing, away from the side shot) | >= a quarter hop "
           f"({bh['quarter_px']} px), {bh['asked']} of {bh['asked']} | {bh['backward']} of {bh['judged']} backward "
           f"({s(bh['back_px'])} px); in place {bh['in_place']}, forward {bh['forward']}, no flight seen "
           f"{bh['not_seen']} | {ok('back_hop')} |",
           f"| none off the floor | lands on its take-off floor within {bf['level_px']} px of its height | "
           f"{bf['on_floor']} of {bf['judged']} | {ok('back_floor')} |",
           f"| A one game frame or more after the jump key ({ba['stream']} log) | >= {r4(ba['min_s'])} s, every one | "
           f"{ba['passed']} of {ba['judged']}; A after the jump key {s(ba['a_after_s'])} s | {ok('back_a_after')} |",
           f"| every take-off and cast confirmed | every one | take-offs {bc['takeoffs'][0]} of {bc['takeoffs'][1]}, "
           f"casts {bc['casts'][0]} of {bc['casts'][1]} (made without MP, not judged: {bc['without_mp']}); the "
           f"script's own \"not seen\": {len(bc['script_missed'])} | {ok('back_confirmed')} |",
           f"| the star to the side believed | the user's eye | {len(eye)} shots listed below | {ok('back_side')} |", "",
           "The backward shots, for the user's eye (asked = believed on every one: "
           + ("yes" if all(x["asked"] == x["believed"] for x in eye) else "NO") + "): "
           + ", ".join(f"{x['n']} {x['at_s']} s {str(x['believed']).upper()} ({'walking away' if x['walking'] else 'fresh'};"
                       f" the hop {x['hop']} {x['back_px']} px)" for x in eye),
           "A mob's reaction to a star is not read by this grader (it reads no mob): the stars by the eye.", "",
           "**The part `back`: " + ("every gated row is met (the star's side is the user's eye)." if res["back_passes"]
                                     else "MISSED: " + ", ".join(k for k in BACK_ROWS if res["met"][k] is False)) + "**"]
    for name, key in (("hops", "back_hop"), ("landings", "back_floor"), ("A presses", "back_a_after"),
                      ("confirmations", "back_confirmed")):
        bad = [x for x in R[key]["cases"] if x["way"] != "backward"] if key == "back_hop" else R[key]["failed"]
        if bad:
            out.append(f"\nThe part `back`'s {name} not passed: {bad}")
    return out


def like_table(run: Path, d: dict) -> str:
    """The hook's stream through likeness.py's hand table against JenkinsJob2's reference: JJ2-2 as the user's
    stretch, JJ2-1 and JJ2-3 as the floor (needs the bank; reported, never gated - a scripted list is not play)."""
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here.parents[1]))
    sys.path.append(str(here))
    import likeness as L
    import resynth as RS
    ck = d["check"]
    key_role = {k: r for r, k in ck["roles"].items()}
    ev = [e for e in (d["hook"] or d["keys"]) if e["key"] in key_role and not e.get("end")]
    iv = [(min(e["t"] for e in ev), max(e["t"] for e in ev) + 1e-6)]
    bot = L.stats(ev, iv, key_role, L.BOARD_GRID if ck["board"] else L.BANK_GRID)
    u = RS.stretch("JJ2-2")
    user = L.stats(u["keys"], u["iv"], u["key_role"], L.BANK_GRID)
    floor = None
    for name in ("JJ2-1", "JJ2-3"):
        s = RS.stretch(name)
        st = L.stats(s["keys"], s["iv"], s["key_role"], L.BANK_GRID)
        floor = st if floor is None else L.merge(floor, st)
    return (L.table_md(L.hand_table(bot, user, floor)) + f"\n\nThe device as the hook saw it: {L.device(ev)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--like", action="store_true", help="add likeness.py's hand table against JenkinsJob2's reference")
    a = ap.parse_args()
    d = read(a.run)
    res = grade(d)
    text = md(res)
    if a.like:
        text += "\n\n### The hand's statistics beside JenkinsJob2's reference (reported)\n" + like_table(a.run, d)
    (a.run / "m3.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    (a.run / "m3.md").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if res["passes"] else 2


if __name__ == "__main__":
    sys.exit(main())
