"""The Combat goal in OPEN LOOP (PLAN-utility.md step 2, B13): the real brain (neuro/brain/utility, its Combat goal)
over a capture's kept replay with THE USER'S KEYS AS OURS, at the bot's rate; at each of the user's casts the options
Combat offered at THE USER'S OWN DECISION MOMENT and its choice are held against what the user did. It also FITS the
`combat` part of the brain's style file. Nothing is decoded and nothing pressed: no video, no GPU, no game.

    python tools/brain/replay_combat.py fit   [--style user] [--dry] [--decide TAU_S TOUCH_S --why TEXT]
                                                   -> styles/<style>.brain.json gets `combat`, `choice.combat` (--dry: printed only)
    python tools/brain/replay_combat.py grade [--style user]     -> the gate's four rows, step2/grade.json, the sheets
    python tools/brain/replay_combat.py step  [--style user]     -> the step away's habit alone, refitted in the file
    python tools/brain/replay_combat.py approach [--style user] [--dry]  -> the pool approach_R alone, refitted in it
    python tools/brain/replay_combat.py cases SPEC [--n 40]      -> a stretch's misses, one line a cast

STOP RULE 6: fitted on M1, M3, JJ2's first and last thirds and REF's parts 1, 2, 4, 5, 7, 8; graded on M2, JJ2's
middle third and REF's parts 3 and 6 (replay_brain.py cuts them). Outputs: F:/dev/maple-corpus/work/utility-plan/step2/.

THE USER'S CASTS are measurement 7's (tools/brain/amend_shot.py; its per-cast rows are read from
.../amend/shot/<NAME>.json, never written): a cast = an attack press with its MP step, or the held key's cast; its KIND
= moving jump / jump in place / ground / held (a turn in the chord, a start, a cast in a flight or on a rope are their
own kinds: no row of the habit table, left out of the kind's row and counted beside it); its side = the last walk
key-down before it; "a mob in the box" = a live mob with 0 < dx <= R and its feet inside that capture's measured band
from the floor we left (amend_shot's `band`), at the cast.
THE BACKWARD JUMP-SHOT (PLAN-utility step 2a; the user's answer 2: THE KEYS RULE, as style_fit.cut's): a chord cast
whose walk key AWAY from the side shot (B) is down at its jump key-down and whose own side's (A: the last walk key-down
before the attack key) went down one game frame or more after the jump key (config Motor.back_after_s) and before the
attack -> the kind "back" (row single.jump.back), whatever measurement 7 called it (`kind7` keeps that). The other
backward flights (our feet's x from the take-off to the landing away from the side shot by a quarter hop or more:
step 2a part 1's `backshot.json`, `motion` "back") keep their kinds and are counted beside the table per stretch.
THE DECISION MOMENT of a cast: BACK_S (0.3 s) before its gesture's first action key - the jump key of a chord, the
attack key of a ground shot - and LEAD_S (0.2 s) before a held cast: where the bot itself decides (`lead_s` before the
body is free, the gesture a gap later). So the user's own turn tap and walk key for that cast are not seen yet.
The first tick at or after it gives the Situation; Combat's options there are what "offered" means, and its CHOICE is
tier 2's rule with humanizing off - the highest u.

fit   (one pass over the fitted stretches with an empty habit table - what is OFFERED does not depend on it - and the
      casts a kill already fitted: what SURVIVES a cast, so what a touch is, does):
      habit.table   the user's casts by the row and the situation of the option that IS their cast (combat.py names
                    both); keep = their share of casts to the side faced at the decision moment, of the casts with
                    a mob in the box on both sides; approach_R = the target's distance in units of R at the first
                    cast after an approach (amend_shot_more.py's opening cast, "a: we approached" - no cast in the
                    1.5 s before, we moved 40 px or more toward the target in them) WHOSE WALK BEGAN WITH THE
                    TARGET'S BODY BEYOND THE REACH (`from_beyond`; 2b-2's item `approach`: the brain approaches only
                    such a mob, and the walks begun inside the reach, 142 of 401, drew the distance down to 0.26 R
                    at p10); casts_a_kill = per recorded
                    character and mob kind the median casts from a target's first cast to its death; air_share =
                    the share of casts with no mob in the box in front
      tau_s, kappa, touch_s   by maximum likelihood on the user's choice among the shots offered (B5: the
                    multinomial choice model), in the terms that rule reads: tau_s, kappa and THE PRICE of a touch =
                    touch_s / tau_s. A WIDE GRID (`GRID`), then finer between the best point's own neighbours - and A
                    BEST POINT ON THE GRID'S EDGE IS REFUSED (`OnTheEdge`): it would say how far the search went,
                    not what the user does (PLAN-damage.md 3: touch_s 0.64, 1.28, 2.56 at three refits). alpha and
                    the margins are first values
      THE DECIDED NUMBERS  tau_s and touch_s the user decided on a check the likelihood does not make (PLAN-damage.md
                    3: 4 and 4.8, the hop onto a surviving mob - `grade`'s row 5) stand in the file's
                    `fitted.combat.decided` with why, and every later fit keeps them and writes its own best beside
                    them (`fitted.combat.best`); `--decide` sets them
      step_habit, step_px   (PLAN-damage D4) THE STEP AWAY, last, with every number above as it is in use: its habit beside the
                    most usual shot's 1, one number, by maximum likelihood on the user's choices between the shots and a
                    step (`step_fit`; a best point on the grid's edge is refused). A choice = a cast whose own shot was
                    offered, or one of their steps away (STEPS: damage_spacing_q3.py's rows) at which that step was
                    offered, STEP_S before its walk key-down; at a cast that ends a step the step is no option (one step,
                    then a cast). step_px = those steps' px walked. It rests on nothing of the shots' table and the table on
                    nothing of it: the shots' pass reads the shots alone
grade the four rows of step 2's open-loop gate, on each graded stretch and on all together:
      1. the side = the user's on >= 83 % of casts with a mob in the box (some side)
      2. a shot is offered on the user's side at >= 90 % of their casts with a mob in the box in front
      3. the kind = the user's at least as often as the best single answer, and >= 10 points above it where that
         answer is under 50 %
      4. the drawn approach distance's p10 / p50 / p90 within 0.08 R of the user's first casts after an approach
         begun beyond the reach (10,000 draws of Combat.shoot_R at likeness 1; the graded stretches together, each
         beside it; the openings begun inside the reach reported beside it, not gated)
      5. (PLAN-damage D-1) THE HOP ONTO A SURVIVING MOB, at the user's casts where their own shot was on offer: how
         often a moving jump-shot that ends on a surviving mob was on offer, how often they took one, how often the
         choice rule expects one with the style's numbers (`hops_onto`); gated on JenkinsJob2's middle third: <= 1.3
         x theirs
      6. (PLAN-damage D-3) THE STEP AWAY: the steps the choice rule expects in all against the user's own; gated on
         JenkinsJob2's middle third: 0.5 .. 2 x theirs. And row 2 again with the step: a shot on the user's side, or a step
         away from a mob on it, at their casts with a mob in the box in front (reported). A step chosen is no shot: it
         never counts as the user's side or kind in rows 1 and 3
"""
import argparse
import bisect
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from capload import LIVE  # noqa: E402
from replay_brain import FIT, GRADE, cap_of, inside, intervals, registry_of, slot_counts  # noqa: E402

from neuro.brain.utility import Utility  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402
from neuro.brain.utility.tiers import choose  # noqa: E402
from neuro.config import Config, corpus_root  # noqa: E402
from neuro.humanize import Humanizer  # noqa: E402
from neuro.motor.library import Library  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step2"
SHOT = corpus_root() / "work" / "utility-plan" / "amend" / "shot"
STEPS = corpus_root() / "work" / "utility-plan" / "damage" / "spacing" / "v3" / "q3d.json"
FLIGHTS = corpus_root() / "work" / "utility-plan" / "step2a" / "backshot.json"
BACK_S, LEAD_S, STEP_S = 0.3, 0.2, 0.05
STEP_PX = (8.0, Config().utility.step_max_px)   # a step's px (two of the 73 fitted ones are longer walks)
BACK_AFTER_S = Config().motor.back_after_s
ROWS = {"moving jump": "single.jump.moving", "jump in place": "single.jump.place", "back": "single.jump.back",
        "ground": "single.ground", "held": "single.hold"}
NAMES = {v: k for k, v in ROWS.items()}
STEP2 = ("moving jump", "jump in place", "ground", "held")     # the kinds step 2's row 3 held (measurement 7's)
FIRST = {"alpha": 4.0, "touch_px": 20.0, "turn_s": 0.1, "far_R": 0.1, "band_px": 15.0, "punch_px": 15.0,
         "edge_px": 30.0, "again_s": [0.2, 0.3], "gap_s": 0.12, "off_s": 0.06, "step_habit": 1.0, "step_px": [32.0]}      # first values: nothing fitted
_json = {}


def rows_of(name) -> dict:
    if name not in _json:
        _json[name] = json.loads((SHOT / f"{name}.json").read_text(encoding="utf-8"))
    return _json[name]


def user_steps(specs) -> list:
    """The user's recorded steps away on these stretches (damage_spacing_q3.py), by their walk key's down."""
    rows = json.loads(STEPS.read_text(encoding="utf-8"))
    return sorted((r for r in rows if r["cls"] == "step away" and r["spec"] in specs), key=lambda r: r["press"][0])


def keys_rule(W, wd, tj, ta) -> bool:
    """The backward jump-shot by its keys (the module's text): W = the walk presses (down, up, key) by their down,
    wd = their downs, tj = the jump key-down, ta = the attack key-down."""
    na = bisect.bisect_right(wd, ta) - 1
    if na < 0 or not tj + BACK_AFTER_S <= W[na][0] < ta:
        return False
    return any(W[n][2] != W[na][2] and W[n][0] < tj < W[n][1] for n in range(na - 1, -1, -1))


def walk_began(W, key, fk, back=1.5, chain=0.35):
    """When the walk toward a cast's target BEGAN: the press of `key` down at the cast's first key `fk` or let go in
    the `back` s before it, and the presses of that key before it with gaps under `chain` s - their first key-down;
    None with no such press. W = the walk presses (down, up, key)."""
    mine = [w for w in W if w[2] == key and w[0] <= fk and (w[1] is None or w[1] >= fk - back)]
    if not mine:
        return None
    start = mine[-1][0]
    for p in reversed([p for p in W if p[2] == key and p[0] < start]):
        if p[1] is not None and start - p[1] < chain:
            start = p[0]
        else:
            break
    return start


def from_beyond(casts) -> list:
    """The pool `approach_R`: the openings (the first casts after an approach, in R) whose walk BEGAN with the target's
    body beyond the reach (`opening_from` > 1: the brain's own approach, `_beyond`) - not the walks begun inside it,
    which the brain never makes an approach of (the case of 2b-2's item `approach`)."""
    return sorted(r["opening"] for r in casts if r.get("opening") is not None and (r.get("opening_from") or 0.0) > 1.0)


def flights() -> dict:
    """(capture, the cast's time) -> our flight's class (step 2a part 1: "back", "fwd", "place", ...)."""
    if "_flights" not in _json:
        d = json.loads(FLIGHTS.read_text(encoding="utf-8")) if FLIGHTS.exists() else {"casts": []}
        _json["_flights"] = {(r["cap"], round(r["t"], 3)): r.get("motion") for r in d["casts"]}
    return _json["_flights"]


def began_from(cp, W, r, side, R):
    """An opening's target's body's near edge at the start of the walk toward it (`walk_began`), in R; None with no
    walk key toward it (the body's half: the registry's `mob.<kind>.body_box`, as the Situation's)."""
    start = walk_began(W, "right" if side > 0 else "left", r["tj"] if r["tj"] is not None else r["t"])
    if start is None:
        return None
    key = ("_halves", cp.cap)
    if key not in _json:
        _json[key] = registry_of(cp)
    b = _json[key].get(f"mob.{int(r['tkind'])}.body_box")
    half = 0.0 if not b else float(max(-b[0], b[2], 0))
    i = cp.at(start)
    while i < cp.n - 1 and cp.T[i] <= r["t"]:
        m = next((m for m in cp.mobs[i] if m[0] == r["tid"]), None)
        if m is not None and not np.isnan(cp.me[i, 0]):
            return (abs(m[2] - cp.me[i, 0]) - half) / R
        i += 1
    return None


def user_casts(spec) -> list:
    """Measurement 7's casts inside the stretch, each with what the grade needs: f (the side), tj (its jump press),
    t_dec, front / back (a live mob in the box there, at the cast), tid + tdx (its target: the mob that reacted,
    else the nearest in the box in front), opening (the first cast after an approach: its distance in R, or None),
    opening_from (where that approach's walk began: the target's body's near edge, in R - `began_from`)."""
    name = spec.partition(":")[0]
    cp, d = cap_of(name), rows_of(name)
    R, band, iv = d["R"], d["band"], intervals(spec)
    T, me, place, node = cp.T, cp.me, cp.place, cp.node
    W = cp.walk_presses()
    wt = [w[0] for w in W]
    jt = sorted(x[0] for x in cp.pr.get(cp.profile.roles()["jump"], []))

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][2] == "right" else -1) if j >= 0 else 0

    def floor_y(i):
        k = i
        while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
            k -= 1
        return me[k, 1] if place[k] == cp.STAND and not np.isnan(me[k, 1]) else me[i, 1]

    def box(i, f, gy):
        out = [((m[2] - me[i, 0]) * f, m) for m in cp.mobs[i] if m[5] in LIVE
               and 0 < (m[2] - me[i, 0]) * f <= R and band[0] <= m[3] - gy <= band[1]]
        return sorted(out, key=lambda z: z[0])

    out, allc = [], d["_casts"]
    fl = flights()
    for k, c in enumerate(allc):
        if not inside(iv, c["t"]):
            continue
        r = dict(c)
        r["f"] = facing(c["t"])
        j = bisect.bisect_right(jt, c["t"] + 0.25) - 1
        r["tj"] = jt[j] if c["how"] == "press" and j >= 0 and abs(c["t"] - jt[j]) <= 0.25 else None
        r["kind7"], r["flight"] = c["kind"], fl.get((cp.cap, round(c["t"], 3)))
        if r["tj"] is not None and keys_rule(W, wt, r["tj"], c["t"]):
            r["kind"] = "back"
        r["t_dec"] = c["t"] - LEAD_S if c["how"] == "held" else (r["tj"] if r["tj"] is not None else c["t"]) - BACK_S
        r["f_dec"] = facing(r["t_dec"])
        r["front"] = r["back"] = False
        r["tid"] = r["tdx"] = r["opening"] = r["opening_from"] = None
        # the cast's SCOPE: "platform" = decided standing or in a jump on one floor, and its own jump landed on the
        # floor it left; "move" = decided on a rope, or its jump ended on another floor or on a rope (a hop: step 3's)
        i_d = cp.at(r["t_dec"])
        r["scope"] = "unseen" if place[i_d] < 0 or np.isnan(me[i_d, 0]) else "move" if place[i_d] == cp.ROPE else "platform"
        if r["scope"] == "platform" and r["tj"] is not None:
            a = cp.at(r["tj"])
            while a > 0 and place[a] != cp.STAND and T[cp.at(r["tj"])] - T[a] < 1.0:
                a -= 1
            b = cp.at(r["tj"] + 0.25)
            while b < cp.n - 1 and place[b] not in (cp.STAND, cp.ROPE) and T[b] - r["tj"] < 2.5:
                b += 1
            if place[a] != cp.STAND or place[b] != cp.STAND or int(node[a]) != int(node[b]):
                r["scope"] = "move"
        if c["ok"]:
            i = cp.at(c["t"])
            gy = floor_y(i)
            fb, bb = box(i, r["f"], gy), box(i, -r["f"], gy)
            r["front"], r["back"] = bool(fb), bool(bb)
            if c["tg"]:
                r["tid"], r["tdx"], r["tkind"] = c["tg"]["id"], c["tg"]["dx"], c["tg"]["kind"]
            elif fb:
                r["tid"], r["tdx"], r["tkind"] = fb[0][1][0], fb[0][0], fb[0][1][1]
            if r["tid"] is not None and not (k > 0 and c["t"] - allc[k - 1]["t"] < 1.5):       # an opening cast
                i0 = cp.at(c["t"] - 1.5)
                m1 = next((m for m in cp.mobs[i] if m[0] == r["tid"]), None)
                if m1 is not None and not np.isnan(me[i0, 0]):
                    side = 1 if m1[2] > me[i, 0] else -1
                    if (me[i, 0] - me[i0, 0]) * side >= 40:
                        r["opening"] = r["tdx"] / R
                        r["opening_from"] = began_from(cp, W, r, side, R)
        out.append(r)
    return out


def replay(spec, style, hands, on_tick, likeness=1.0, fps=30, seed=1):
    """The brain over the stretch, the user's keys as ours (replay_brain.replay with the Combat goal: the hands'
    library, the graph, our sideways speed). `on_tick(t, brain)` after every tick. -> the brain."""
    name = spec.partition(":")[0]
    cp = cap_of(name)
    cfg = Config()
    brain = Utility(cfg, registry_of(cp), cp.profile, style, Humanizer(0.0, seed), cp.stay["map"], cp.g, likeness,
                    hands=hands)
    if brain.combat is not None:
        brain.combat.live = False
        brain.combat.trust = not os.environ.get("BRAIN_NO_TRUST")       # (a comparison run: casts in flight not counted)
    slots = slot_counts(cp)
    evs = cp.keys
    et = [e["t"] for e in evs]
    step = max(1, round(60 / fps))
    for a, b in intervals(spec):
        i0, i1 = int(np.searchsorted(cp.T, a)), int(np.searchsorted(cp.T, b))
        k = bisect.bisect_right(et, cp.T[max(i0 - 1, 0)]) if i0 else 0
        facing, from_node = 0, 0
        j = bisect.bisect_right(cp.walk_t, cp.T[i0]) - 1 if i0 else -1
        if j >= 0:
            facing = cp.walk_side[j]
        for i in range(i0, i1, step):
            t = float(cp.T[i])
            k1 = bisect.bisect_right(et, t)
            keys = [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in evs[k:k1]]
            k = k1
            for e in keys:
                if e["down"] and e["key"] in ("left", "right"):
                    facing = -1 if e["key"] == "left" else 1
            pl = int(cp.place[i])
            seen = pl >= 0 and not np.isnan(cp.me[i, 0])
            if seen and pl in (cp.STAND, cp.ROPE):
                from_node = int(cp.node[i])
            sl = {}
            for key, (ts, vs) in slots.items():
                kind, cid, amount = vs[bisect.bisect_right(ts, t) - 1]
                sl[key] = {"kind": kind, "id": cid, "amount": amount}
            us = {"seen": seen, "x": float(cp.me[i, 0]) if seen else None, "y": float(cp.me[i, 1]) if seen else None,
                  "place": cp.PLACES[pl] if pl >= 0 else None, "node": int(cp.node[i]), "from_node": from_node,
                  "facing": facing, "act": "unknown", "exp": cp.exp[i], "slots": sl, "vx": float(cp.vx[i]),
                  "hp": None if cp.hp[i] is None else [cp.hp[i], cp.hp_max[i]],
                  "mp": None if cp.mp[i] is None else [cp.mp[i], cp.mp_max[i]]}
            mobs = [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=m[4], state=m[5], hp=m[6],
                                    confirmed=m[5] != "tentative", seen=m[5] in ("live", "hit")) for m in cp.mobs[i]]
            brain.step(t, us, mobs, keys, [])
            on_tick(t, brain)
        brain.reset()
    return brain


def decisions(spec, style, hands, likeness=1.0) -> list:
    """Every user cast of the stretch with what Combat offered at its decision moment: r["opts"] = [the option's
    numbers], r["rho"], r["choice"] = the name tier 2 chose there (humanizing off), r["ms"] left to the caller."""
    name = spec.partition(":")[0]
    cp = cap_of(name)
    if not hasattr(cp, "walk_t"):
        W = cp.walk_presses()
        cp.walk_t, cp.walk_side = [w[0] for w in W], [1 if w[2] == "right" else -1 for w in W]
    casts = user_casts(spec)
    order = sorted(range(len(casts)), key=lambda k: casts[k]["t_dec"])
    nxt = [0]
    off = Humanizer(0.0, 1)
    steps = [{"t": r["t"], "t_dec": r["press"][0] - STEP_S, "f": r["f"], "walked": r["walked"]} for r in user_steps([spec])]

    def offered(c):
        return [{"name": o.name, "do": o.data["do"], "side": o.data.get("side"), "secs": o.secs, "gain": o.gain,
                 "habit": o.habit, "V": o.V,
                 **({"gain0": o.data["gain0"], "touch": o.data["touch"]} if o.data["do"] in ("shot", "step", "cross") else {}),
                 **({"row": o.data["shot"].row, "turn": o.data["turn"], "ctx": o.data["ctx"], "kh": o.data["kind_habit"],
                     "sh": o.data["side_habit"]} if o.data["do"] == "shot" else {})} for o in c.opts]

    def on_tick(t, brain):
        c = brain.combat
        for r in steps:
            if r["t_dec"] <= t < r["t_dec"] + 0.2 and "opts" not in r:
                r["rho"], r["facing"], r["opts"] = brain.situation.rho, brain.situation.facing, offered(c)
        while nxt[0] < len(order) and casts[order[nxt[0]]]["t_dec"] <= t:
            r = casts[order[nxt[0]]]
            nxt[0] += 1
            s = brain.situation
            if t - r["t_dec"] > 0.2:            # a cut between two intervals: no tick near its moment
                continue
            r["rho"], r["facing"], r["seen"] = s.rho, s.facing, s.seen
            r["opts"] = offered(c)
            r["choice"] = None
            if c.opts:
                best = choose(c.opts, style.tau("combat", s.rho), style.kappa("combat"), likeness, off)
                r["choice"] = {"name": best.name, "do": best.data["do"], "side": None if best.data["do"] in ("step", "cross") else best.data.get("side"),
                               "row": best.data["shot"].row if best.data["do"] == "shot" else None}

    t0 = time.perf_counter()
    brain = replay(spec, style, hands, on_tick, likeness)
    ms = sorted(brain.ms)
    info = {"ticks": len(ms), "p50_ms": round(ms[len(ms) // 2], 4), "p90_ms": round(ms[int(0.9 * (len(ms) - 1))], 4),
            "max_ms": round(ms[-1], 3), "took_s": round(time.perf_counter() - t0, 1),
            "stats": dict(brain.combat.stats), "lines": len(brain.combat.lines), "steps": steps}
    return casts, info


def user_option(r):
    """The option that IS the user's cast (their kind's row to their side), if Combat offered it."""
    row = ROWS.get(r["kind"])
    return next((o for o in r.get("opts") or () if o["do"] == "shot" and o["row"] == row and o["side"] == r["f"]), None)


def hands_lib(cfg=None):
    cfg = cfg or Config()
    p = styles.STYLES / f"{cfg.motor.style or cfg.utility.hands}.json"
    return Library.load(p, seed=1, humanize=False)


def base_style(name, combat, choice):
    """The style file's dict with this `combat` part and `choice.combat` (the rest as it is on disk)."""
    p = styles.path_of(name)
    d = json.loads(p.read_text(encoding="utf-8"))
    d["combat"] = combat
    d.setdefault("choice", {})["combat"] = choice
    return d, p


def q3(v) -> list:
    return [round(float(x), 3) for x in np.percentile(v, [10, 50, 90])] if len(v) else [None] * 3


# ---------------------------------------------------------------------- fit
GRID = {"tau_s": [0.25, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 40.0, 80.0],
        "kappa": [0.0, 0.25, 0.5, 0.7, 0.85, 1.0, 1.15, 1.3, 1.6, 2.0, 3.0],
        "price": [0.0, 0.1, 0.2, 0.33, 0.5, 0.7, 0.9, 1.2, 1.6, 2.0, 3.0, 5.0]}


class OnTheEdge(ValueError):
    """The best point lies on the grid's edge: the search's limit, not the user's number."""


def arrays(recs, table_habit, keep) -> tuple:
    """The user's choices as arrays, a row a choice, a column an offered shot (none: value -inf): the value part
    gain0 / rho - secs (s), the touches, log(habit / the best shot's), which one is the user's."""
    n = max(sum(1 for o in r["opts"] if o["do"] == "shot") for r, _ in recs)
    V, T, H, K = np.full((len(recs), n), -np.inf), np.zeros((len(recs), n)), np.zeros((len(recs), n)), np.zeros(len(recs), int)
    for m, (r, mine) in enumerate(recs):
        shots = [o for o in r["opts"] if o["do"] == "shot"]
        kh = [table_habit(o) for o in shots]
        tops = {sd: max(k for o, k in zip(shots, kh) if o["side"] == sd) for sd in {o["side"] for o in shots}}
        hs = np.array([(1.0 if not r["facing"] else (1.0 - keep if o["turn"] else keep)) * k / tops[o["side"]]
                       for o, k in zip(shots, kh)])     # the side first, then the kind (combat.py)
        rho, j = max(r["rho"], 1e-9), len(shots)
        V[m, :j] = [o["gain0"] / rho - o["secs"] for o in shots]
        T[m, :j] = [o["touch"] for o in shots]
        H[m, :j] = np.log(np.maximum(hs / hs.max(), 1e-9))
        K[m] = next(i for i, o in enumerate(shots) if o is mine)
    return V, T, H, K


def loglik(arr, tau_s, kappa, price) -> float:
    """The log likelihood of the user's choices among the shots offered: u = value / tau_s - price x touches + kappa x
    log habit (combat.py's gain with touch_s = price x tau_s)."""
    V, T, H, K = arr
    u = V / tau_s - price * T + kappa * H
    top = u.max(axis=1)
    return float((u[np.arange(len(K)), K] - top - np.log(np.exp(u - top[:, None]).sum(axis=1))).sum())


def search(arr) -> tuple:
    """(the best log likelihood, tau_s, kappa, price) over GRID, then twice finer between the best point's
    neighbours; OnTheEdge names the numbers whose best value is the grid's first or last."""
    ax = [GRID["tau_s"], GRID["kappa"], GRID["price"]]
    for fine in range(3):
        best = max((loglik(arr, t, k, p), t, k, p) for t in ax[0] for k in ax[1] for p in ax[2])
        at = [a.index(x) for a, x in zip(ax, best[1:])]
        if not fine:
            edge = [f"{n} {x:g} (the grid: {a[0]:g} .. {a[-1]:g})" for n, a, x, i in zip(("tau_s", "kappa", "price"), ax, best[1:], at)
                    if i in (0, len(a) - 1)]
            if edge:
                raise OnTheEdge(f"the fit's best point is on the grid's edge: {', '.join(edge)}; log likelihood {best[0]:.1f}")
        ax = [sorted({*np.linspace(a[max(i - 1, 0)], a[i], 4).tolist(), *np.linspace(a[i], a[min(i + 1, len(a) - 1)], 4).tolist()})
              for a, i in zip(ax, at)]
    return best


def hops_onto(casts, tau_s, kappa, touch_s) -> tuple:
    """THE HOP ONTO A SURVIVING MOB at a stretch's casts (the module's text, row 5): (on offer, taken by the user,
    expected by the choice rule in the terms the fit reads - a touch costs touch_s / tau_s at any rho -, expected with
    the options' own gains: the same since PLAN-damage D-2 - before it, rho was 0 after 120 s with no EXP, and the
    brain's gain then held no price and its seconds cost nothing)."""
    n, took, expected, own = 0, 0, 0.0, 0.0
    for r in casts:
        mine = user_option(r) if r["ok"] and r["kind"] in ROWS else None
        shots = [o for o in r["opts"] if o["do"] == "shot"] if mine is not None else []
        onto = [o["row"] == ROWS["moving jump"] and o["touch"] >= 1 for o in shots]
        if not any(onto):
            continue
        rho = max(r["rho"], 1e-9)
        habit = np.array([kappa * math.log(max(o["habit"], 1e-9)) for o in shots])
        share = []
        for v in ([o["gain0"] / rho - o["secs"] - touch_s * o["touch"] for o in shots], [o["gain"] / rho - o["secs"] for o in shots]):
            u = np.array(v) / tau_s + habit
            e = np.exp(u - u.max())
            share.append(float(e[onto].sum() / e.sum()))
        n += 1
        took += any(o is mine for o, x in zip(shots, onto) if x)
        expected, own = expected + share[0], own + share[1]
    return n, took, expected, own


# ---- the step away (the module's text, step_habit)
STEP_GRID = [0.005, 0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5, 0.7, 1.0, 2.0]


def step_recs(casts, steps, log_habits) -> tuple:
    """The user's choices between the shots and a step: ([(the value part of each option, s, its touches, its log habit -
    0 for a step -, which are steps, which one is theirs)], how many of their steps were not on offer). `log_habits(r)`: of
    the shots offered at r, in order."""
    out, missed, ends = [], 0, [r["t"] for r in steps]

    def rec(r, opts, mine):
        rho = max(r["rho"], 1e-9)
        lh = iter(log_habits(r))
        step = np.array([o["do"] == "step" for o in opts])
        out.append((np.array([o["gain0"] / rho - o["secs"] for o in opts]), np.array([float(o["touch"]) for o in opts]),
                    np.array([0.0 if o["do"] == "step" else next(lh) for o in opts]), step,
                    next(i for i, o in enumerate(opts) if o is mine)))
    for r in casts:
        mine = user_option(r) if r["ok"] and r["kind"] in ROWS else None
        if mine is not None:
            ended = any(abs(r["t"] - e) < 0.05 for e in ends)
            rec(r, [o for o in r["opts"] if o["do"] == "shot" or (o["do"] == "step" and not ended)], mine)
    for r in steps:
        opts = [o for o in r.get("opts") or () if o["do"] in ("shot", "step")]
        mine = next((o for o in opts if o["do"] == "step" and o["side"] == -r["f"]), None)
        if mine is None:
            missed += 1
        else:
            rec(r, opts, mine)
    return out, missed


def _step_p(rec, tau_s, kappa, price, habit) -> np.ndarray:
    v, t, h, step, _ = rec
    u = v / tau_s - price * t + kappa * np.where(step, math.log(max(habit, 1e-9)), h)
    e = np.exp(u - u.max())
    return e / e.sum()


def step_fit(recs, tau_s, kappa, price) -> tuple:
    """(the best log likelihood, the step's habit) over STEP_GRID, then twice finer; OnTheEdge at its first or last."""
    recs = [r for r in recs if r[3].any()]
    ax = STEP_GRID
    for fine in range(3):
        at = [sum(math.log(max(_step_p(r, tau_s, kappa, price, h)[r[4]], 1e-12)) for r in recs) for h in ax]
        i = int(np.argmax(at))
        if not fine and i in (0, len(ax) - 1):
            raise OnTheEdge(f"the fit's best point is on the grid's edge: step_habit {ax[i]:g} (the grid: {ax[0]:g} .. {ax[-1]:g})")
        best = (at[i], ax[i])
        ax = sorted({*np.geomspace(ax[max(i - 1, 0)], ax[i], 5).tolist(), *np.geomspace(ax[i], ax[min(i + 1, len(ax) - 1)], 5).tolist()})
    return best


def steps_expected(recs, tau_s, kappa, price, habit) -> tuple:
    """(the steps the user took among these choices, the steps the choice rule expects)."""
    return (sum(bool(r[3][r[4]]) for r in recs),
            float(sum(_step_p(r, tau_s, kappa, price, habit)[r[3]].sum() for r in recs)))


def shot_habits(style):
    """The log habits of the shots offered at a record, as the brain weighs them (the options' own `habit`: combat.py)."""
    return lambda r: [math.log(max(o["habit"], 1e-9)) for o in r["opts"] if o["do"] == "shot"]


def fit_step(d: dict, path, hands) -> dict:
    """The step away's two numbers into the style dict `d`, whose other numbers stand (the module's text)."""
    steps = [r for r in user_steps(FIT) if STEP_PX[0] <= r["walked"] <= STEP_PX[1]]
    d["combat"]["step_px"] = sorted(float(r["walked"]) for r in steps)
    style = styles.parse(d, path)
    c = style.choice["combat"]
    tau_s, kappa, price = c["tau_s"], c["kappa"], style.combat["touch_s"] / c["tau_s"]
    recs, rows, missed = [], {}, 0
    for spec in FIT:
        casts, info = decisions(spec, style, hands)
        rows[spec], lost = step_recs(casts, info["steps"], shot_habits(style))
        recs += rows[spec]
        missed += lost
    ll, habit = step_fit(recs, tau_s, kappa, price)
    d["combat"]["step_habit"] = round(habit, 4)
    d.setdefault("fitted", {})["step"] = {
        "by": "tools/brain/replay_combat.py", "date": date.today().isoformat(), "on": list(FIT),
        "n": {"choices": len(recs), "with_a_step": sum(1 for r in recs if r[3].any()),
              "steps": sum(bool(r[3][r[4]]) for r in recs), "steps_not_offered": missed, "step_px": len(steps)}, "loglik": round(ll, 1)}
    few = [r for r in recs if r[3].any()]
    print(f"  THE STEP AWAY: habit {habit:.3f} beside the most usual shot's 1 (log likelihood {ll:.1f} on the {len(few)} choices with a "
          f"step on offer); {d['fitted']['step']['n']}; px walked p10 / p50 / p90 {q3(d['combat']['step_px'])}")
    print("  its profile: " + " ".join(f"{h:g}:{sum(math.log(max(_step_p(r, tau_s, kappa, price, h)[r[4]], 1e-12)) for r in few) - ll:+.1f}"
                                       for h in STEP_GRID))
    print("  steps a stretch, the user's on offer against the expected: " + "; ".join(
        "{} {} / {:.1f}".format(s, *steps_expected(r, tau_s, kappa, price, habit)) for s, r in rows.items()))
    return d


def step_only(a):
    """`step`: the step away's numbers refitted in the style file, nothing else of it touched."""
    path = styles.path_of(a.style)
    d = json.loads(path.read_text(encoding="utf-8"))
    for k in ("step_habit", "step_px"):
        d["combat"].setdefault(k, FIRST[k])
    d = fit_step(d, path, hands_lib())
    if not a.dry:
        path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(f"{path}: the step" + (" - NOT WRITTEN (--dry)" if a.dry else ""))


def approach_only(a):
    """`approach`: the pool `approach_R` refitted in the style file (the openings of the fitted stretches whose walk
    began beyond the reach: `from_beyond`), nothing else of it touched."""
    path = styles.path_of(a.style)
    d = json.loads(path.read_text(encoding="utf-8"))
    rows = [r for spec in FIT for r in user_casts(spec) if r["ok"] and r["opening"] is not None]
    pool = from_beyond(rows)
    old = d["combat"]["approach_R"]
    d["combat"]["approach_R"] = sorted(round(x, 4) for x in pool)
    d.setdefault("fitted", {})["approach"] = {
        "by": "tools/brain/replay_combat.py approach", "date": date.today().isoformat(), "on": list(FIT),
        "n": {"openings": len(pool), "begun_inside": len(rows) - len(pool)},
        "rule": "the first casts after an approach whose walk began with the target's body beyond the reach"}
    styles.parse(d, path)
    if not a.dry:
        path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(f"{path}: approach_R {q3(old)} (n {len(old)}) -> {q3(pool)} (n {len(pool)}; {len(rows) - len(pool)} begun inside the "
          f"reach left out)" + (" - NOT WRITTEN (--dry)" if a.dry else ""))


def kills_of(specs) -> list:
    """The style's `casts_a_kill` on these stretches: a recorded character's and mob kind's median casts from a
    target's first cast to its death."""
    kills = defaultdict(list)
    for spec in specs:
        name, seen = cap_of(spec.partition(":")[0]).profile.name, set()
        for r in user_casts(spec):
            if r["ok"]:
                if r["tg"] and r["need"] is not None and r["tid"] not in seen:
                    kills[(name, int(r["tg"]["kind"]))].append(r["need"])
                seen.add(r["tid"])
    return [{"character": c, "kind": k, "casts": float(np.median(v)), "n": len(v)} for (c, k), v in sorted(kills.items())]


def fit(a):
    hands = hands_lib()
    kills = kills_of(FIT)                       # first: which mob survives a cast (the touches) rests on them
    combat0 = {**FIRST, "habit": {"alpha": FIRST["alpha"], "rows": list(ROWS.values()), "table": {}}, "keep": 0.5,
               "approach_R": [1.0], "touch_s": 0.0, "air_share": 0.0, "casts_a_kill": kills}
    d0, path = base_style(a.style, combat0, {"tau_s": 1.0, "kappa": 1.0})
    style0 = styles.parse(d0, path)
    table = defaultdict(Counter)
    recs, both, keep_n, opening, air, okn = [], 0, 0, [], 0, 0
    offered, offered_back = Counter(), Counter()
    for spec in FIT:
        casts, info = decisions(spec, style0, hands)
        for r in casts:
            if not r["ok"]:
                continue
            okn += 1
            air += not r["front"]
            if r["opening"] is not None:
                opening.append(r)
            if r["front"] and r["back"] and r["f_dec"]:
                both += 1
                keep_n += r["f"] == r["f_dec"]
            if r["kind"] not in ROWS or "opts" not in r:
                continue
            mine = user_option(r)
            offered[(spec, mine is not None)] += 1
            if r["kind"] == "back":
                offered_back[(spec, mine is not None)] += 1
            if mine is None:
                continue
            table[mine["ctx"]][mine["row"]] += 1
            recs.append((r, mine))
        print(f"  {spec:6} {info['ticks']:6} ticks in {info['took_s']:5.1f} s; casts {len(casts)}; the user's cast "
              f"offered {offered[(spec, True)]} of {offered[(spec, True)] + offered[(spec, False)]}; backward by the "
              f"keys rule {sum(1 for r in casts if r['ok'] and r['kind'] == 'back')} (offered "
              f"{offered_back[(spec, True)]} of {offered_back[(spec, True)] + offered_back[(spec, False)]}); other "
              f"backward flights {dict(Counter(r['kind'] for r in casts if r['ok'] and r.get('flight') == 'back' and r['kind'] != 'back'))}")
    # the table with its back-off levels (the wider situations are sums of the narrower ones)
    full = defaultdict(Counter)
    for ctx, c in table.items():
        parts = ctx.split("|")
        for n in range(1, 5):
            full["|".join(parts[:n])].update(c)
    keep = keep_n / max(both, 1)
    near = len(opening) - len(from_beyond(opening))
    opening = from_beyond(opening)
    combat = {**FIRST, "habit": {"alpha": FIRST["alpha"], "rows": list(ROWS.values()),
                                 "table": {k: dict(v) for k, v in sorted(full.items())}},
              "keep": round(keep, 4), "approach_R": sorted(round(x, 4) for x in opening), "touch_s": 0.0,
              "air_share": round(air / max(okn, 1), 4),
              "casts_a_kill": kills}
    d1, _ = base_style(a.style, combat, {"tau_s": 1.0, "kappa": 1.0})
    st1 = styles.parse(d1, path)

    def th(o):
        prev, mov, first, band = o["ctx"].split("|")
        return st1.habit(o["row"], prev, mov, first, int(band))

    arr = arrays(recs, th, keep)
    ll, ts, ka, pr = search(arr)
    null = loglik(arrays(recs, lambda o: 1.0, 0.5), 1e9, 0.0, 0.0)
    old = json.loads(path.read_text(encoding="utf-8")).get("fitted", {}).get("combat", {}).get("decided")
    decided = old if a.decide is None else {"tau_s": a.decide[0], "touch_s": a.decide[1], "why": a.why,
                                            "date": date.today().isoformat()}
    best = {"tau_s": round(ts, 4), "touch_s": round(pr * ts, 4), "price": round(pr, 4), "loglik": round(ll, 1)}
    use = decided or best
    combat["touch_s"] = use["touch_s"]
    d, _ = base_style(a.style, combat, {"tau_s": use["tau_s"], "kappa": round(ka, 4)})
    at = loglik(arr, use["tau_s"], ka, use["touch_s"] / use["tau_s"])
    d.setdefault("fitted", {})["combat"] = {
        "by": "tools/brain/replay_combat.py fit", "date": date.today().isoformat(), "on": list(FIT),
        "n": {"casts": okn, "choices": len(recs), "both_sides": both, "openings": len(opening), "openings_begun_inside": near},
        "loglik": round(at, 1), "loglik_even_choice": round(null, 1), "best": best, **({"decided": decided} if decided else {}),
        "first_values": "alpha, touch_px, turn_s, far_R, band_px, punch_px, edge_px, again_s, gap_s, off_s: nothing "
                        "was fitted to them (gap_s and off_s stand only where no hands' style is given)"}
    styles.parse(d, path)
    fit_step(d, path, hands)
    if not a.dry:
        path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(f"{path}: combat fitted on {', '.join(FIT)}" + (" - NOT WRITTEN (--dry)" if a.dry else ""))
    print(f"  the user's choices {len(recs)} (casts {okn}): the best point tau_s {ts:.3f} s of rho, kappa {ka:.3f}, price "
          f"{pr:.3f} a touch (touch_s {pr * ts:.2f} s), inside the grid; log likelihood {ll:.1f} (an even choice among the "
          f"offered shots: {null:.1f})")
    if decided:
        print(f"  IN USE, decided: tau_s {use['tau_s']:g}, touch_s {use['touch_s']:g} (price {use['touch_s'] / use['tau_s']:.3f}): log "
              f"likelihood {at:.1f}, {at - ll:+.1f} beside the best - {use['why']}")
    print("  the price's profile (the best tau_s and kappa at each): " + " ".join(
        f"{q:g}:{max(loglik(arr, t, k, q) for t in GRID['tau_s'] for k in GRID['kappa']) - ll:+.1f}" for q in GRID["price"]))
    print(f"  keep the side {keep:.3f} (n {both} with a mob on both sides); the first cast after an approach begun beyond "
          f"the reach, in R: {q3(opening)} (n {len(opening)}; {near} begun inside it left out); casts with no mob in the "
          f"box in front {combat['air_share']:.3f}")
    print("  casts a kill: " + ", ".join(f"{r['character']} kind {r['kind']}: {r['casts']:g} (n {r['n']})"
                                         for r in combat["casts_a_kill"]))
    for ctx in sorted(k for k in full if k.count("|") == 2):
        c = full[ctx]
        n = sum(c.values())
        print(f"  {ctx:8} n {n:4}  " + "  ".join(f"{NAMES[row]} {c[row] / n:.2f}" for row in ROWS.values() if c[row]))


# ---------------------------------------------------------------------- grade
def grade(a):
    global OUT
    OUT = Path(a.out) if a.out else OUT
    style = styles.load(a.style)
    hands = hands_lib()
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"style": str(style.path), "stretches": {}, "rows": {}}
    pooled = defaultdict(list)
    ms_all = []
    print(f"step 2, open loop (like the user). Style {style.name!r}: tau_s {style.choice['combat']['tau_s']}, kappa "
          f"{style.choice['combat']['kappa']}, touch_s {style.combat['touch_s']}; graded on {', '.join(GRADE)}\n")
    for spec in GRADE:
        casts, info = decisions(spec, style, hands)
        ok = [r for r in casts if r["ok"] and "opts" in r]
        inbox = [r for r in ok if r["front"] or r["back"]]
        side = [r["choice"] is not None and r["choice"]["side"] == r["f"] for r in inbox]
        front = [r for r in ok if r["front"]]
        off = [any(o["do"] == "shot" and o["side"] == r["f"] for o in r["opts"]) for r in front]
        # row 3 on the casts step 2's row held (the user, 2026-12-12: compared by matches there); the user's backward
        # casts by the keys rule are their own line (`back`), never inside this row's share
        four = [r for r in ok if r["kind7"] in STEP2 and r["kind"] != "back"]
        kind = [r["choice"] is not None and r["choice"]["row"] == ROWS[r["kind"]] for r in four]
        shares = Counter(r["kind"] for r in four)
        single, single_n = shares.most_common(1)[0] if shares else (None, 0)
        ours = Counter(NAMES.get(r["choice"]["row"], r["choice"]["do"]) if r["choice"] else "nothing" for r in four)
        opening = from_beyond(ok)               # row 4: the approaches begun beyond the reach (the brain's own)
        near = [r["opening"] for r in ok if r["opening"] is not None and not (r["opening_from"] or 0.0) > 1.0]
        other =Counter(r["kind"] for r in ok if r["kind"] not in ROWS)
        back_keys = [r for r in ok if r["kind"] == "back"]
        back_other = Counter(r["kind"] for r in ok if r.get("flight") == "back" and r["kind"] != "back")
        def on(rows, flags):
            """[right, of] among the casts decided and made on one platform."""
            v = [f for r, f in zip(rows, flags) if r["scope"] == "platform"]
            return [sum(v), len(v)]
        four_p = Counter(r["kind"] for r in four if r["scope"] == "platform")
        row = {"casts": len(casts), "ok": len(ok),
               "side": [sum(side), len(side)], "offered": [sum(off), len(off)], "kind": [sum(kind), len(kind)],
               "single": [single, single_n], "user_kinds": dict(shares), "our_kinds": dict(ours),
               "other_kinds": dict(other), "opening": q3(opening), "opening_n": len(opening),
               "opening_near": q3(near), "opening_near_n": len(near), "cost": info,
               "back": {"by_keys": len(back_keys), "chosen_back": sum(1 for r in back_keys if r["choice"] and
                                                                       r["choice"]["row"] == ROWS["back"]),
                        "offered": sum(1 for r in back_keys if user_option(r) is not None),
                        "in_step2_row": sum(1 for r in back_keys if r["kind7"] in STEP2),
                        "their_flight": dict(Counter(r.get("flight") for r in back_keys)),
                        "measurement7_kind": dict(Counter(r["kind7"] for r in back_keys)),
                        "other_backward_flights": dict(back_other),
                        "ours_back": sum(1 for r in four if r["choice"] and r["choice"]["row"] == ROWS["back"])},
               "scope": dict(Counter(r["scope"] for r in ok)),
               "platform": {"side": on(inbox, side), "offered": on(front, off), "kind": on(four, kind),
                            "single": list(four_p.most_common(1)[0]) if four_p else [None, 0]}}
        c = style.choice["combat"]
        n5, took5, exp5, own5 = hops_onto(ok, c["tau_s"], c["kappa"], style.combat["touch_s"])
        row["onto"] = {"offered": n5, "user": took5, "expected": round(exp5, 2), "expected_own_gains": round(own5, 2)}
        away = [x or any(o["do"] == "step" and o["side"] == -r["f"] for o in r["opts"]) for r, x in zip(front, off)]
        srecs, missed = step_recs(casts, info["steps"], shot_habits(style))
        took6, exp6 = steps_expected(srecs, c["tau_s"], c["kappa"], style.combat["touch_s"] / c["tau_s"], style.combat["step_habit"])
        row["step"] = {"offered_or_step": [sum(away), len(away)], "user": took6, "expected": round(exp6, 2), "not_offered": missed,
                       "chosen_at_casts": sum(1 for r in ok if r["choice"] and r["choice"]["do"] == "step"),
                       "on_offer_at_casts": sum(1 for r in ok if any(o["do"] == "step" for o in r["opts"])),
                       "crossings_on_offer_at_casts": sum(1 for r in ok if any(o["do"] == "cross" for o in r["opts"]))}
        info["steps"] = len(info["steps"])
        pooled["away"] += away
        res["stretches"][spec] = row
        for k, v in (("side", side), ("off", off), ("kind", kind), ("opening", opening), ("near", near),
                     ("four", [r["kind"] for r in four])):
            pooled[k] += v
        ms_all.append(info)
        pct = lambda x: f"{100 * x[0] / max(x[1], 1):.1f} % ({x[0]} of {x[1]})"      # noqa: E731
        print(f"[{spec}] casts {len(casts)} ({len(ok)} with us seen and a side)")
        print(f"   1 the side = the user's, casts with a mob in the box: {pct(row['side'])}")
        print(f"   2 a shot offered on the user's side, casts with a mob in the box in front: {pct(row['offered'])}")
        print(f"   3 the kind = the user's: {pct(row['kind'])}; the best single answer: {single} "
              f"{100 * single_n / max(len(four), 1):.1f} %; the user's kinds {dict(shares)}; ours {dict(ours)}; the "
              f"user's casts of another kind (not in the row): {dict(other)}")
        pf = row["platform"]
        print(f"   - of them decided and made ON ONE PLATFORM (scope {row['scope']}): 1 the side {pct(pf['side'])}; "
              f"2 offered {pct(pf['offered'])}; 3 the kind {pct(pf['kind'])}, the best single answer {pf['single'][0]} "
              f"{100 * pf['single'][1] / max(pf['kind'][1], 1):.1f} %")
        bk = row["back"]
        print(f"   3b the user's backward jump-shots by the keys rule (their own line): matched {bk['chosen_back']} of "
              f"{bk['by_keys']} (offered {bk['offered']}; of them in step 2's row before {bk['in_step2_row']}; their "
              f"flight {bk['their_flight']}; measurement 7 called them {bk['measurement7_kind']})")
        print(f"   - beside (step 2a): our backward choices at the casts of row 3 {bk['ours_back']}; the user's OTHER "
              f"backward flights, by their kind (not gated): {bk['other_backward_flights']}")
        print(f"   4 the user's first casts after an approach begun beyond the reach, in R: {row['opening']} (n {len(opening)}); "
              f"begun inside it (no approach of the brain's, not gated): {row['opening_near']} (n {len(near)})")
        print(f"   5 a hop onto a surviving mob on offer at {n5} of their casts: taken {took5}, expected {exp5:.2f} "
              f"({own5:.2f} by the brain's own gains)")
        st = row["step"]
        print(f"   6 a shot on the user's side, or a step away from a mob on it: {pct(st['offered_or_step'])}; steps: the user's "
              f"{st['user']} (+ {st['not_offered']} not on offer), expected {st['expected']:.2f}; at their casts a step on offer at "
              f"{st['on_offer_at_casts']}, chosen at {st['chosen_at_casts']}, a crossing on offer at {st['crossings_on_offer_at_casts']}")
        print(f"     the brain: {info['ticks']} ticks, p50 {info['p50_ms']} ms, p90 {info['p90_ms']} ms, max "
              f"{info['max_ms']} ms; the replay {info['took_s']} s")
        (OUT / f"{spec.replace(':', '_P')}_casts.json").write_text(json.dumps(
            [{k: v for k, v in r.items() if k not in ("mobs",)} for r in casts], default=str), encoding="utf-8")
    # ---- the rows
    from neuro.brain.utility.combat import Combat
    cp = cap_of(GRADE[0].partition(":")[0])
    c = Combat(style, Config(), Humanizer(0.25, 1), registry_of(cp), cp.profile, 1.0, hands)
    drawn = [c.shoot_R() for _ in range(a.draws)]
    dq, uq, nq = q3(drawn), q3(pooled["opening"]), q3(pooled["near"])
    apart = [round(abs(x - y), 3) for x, y in zip(dq, uq)]
    apart_near = None if nq[0] is None else [round(abs(x - y), 3) for x, y in zip(dq, nq)]
    each_apart = {s: [None if y is None else round(abs(x - y), 3) for x, y in zip(dq, r["opening"])]
                  for s, r in res["stretches"].items()}
    ok1 = all(r["side"][0] / max(r["side"][1], 1) >= 0.83 for r in res["stretches"].values())
    ok2 = all(r["offered"][0] / max(r["offered"][1], 1) >= 0.90 for r in res["stretches"].values())
    ok3 = True
    for s, r in res["stretches"].items():
        n = max(r["kind"][1], 1)
        ours, single = r["kind"][0] / n, r["single"][1] / n
        r["kind_gate"] = bool(ours >= single and (single >= 0.5 or ours >= single + 0.10))
        ok3 &= r["kind_gate"]
    ok4 = max(apart) <= 0.08
    tot = lambda k: [sum(pooled[k]), len(pooled[k])]      # noqa: E731
    best_all = Counter(pooled["four"]).most_common(1)[0]
    res["rows"] = {"side": {"each_ok": ok1, "together": tot("side")}, "offered": {"each_ok": ok2, "together": tot("off")},
                   "kind": {"each_ok": ok3, "together": tot("kind"), "single_together": list(best_all)},
                   "approach": {"drawn": dq, "user_together": uq, "n": len(pooled["opening"]), "apart": apart,
                                "each_apart": each_apart, "ok": ok4,
                                "begun_inside": {"user_together": nq, "n": len(pooled["near"]), "apart": apart_near}}}
    o5 = res["stretches"]["JJ2:2"]["onto"]
    ok5 = o5["expected"] <= 1.3 * o5["user"]
    res["rows"]["onto"] = {**o5, "ok": ok5}
    o6 = res["stretches"]["JJ2:2"]["step"]
    ok6 = 0.5 * o6["user"] <= o6["expected"] <= 2 * o6["user"]
    res["rows"]["step"] = {**o6, "offered_or_step": tot("away"), "ok": ok6}
    res["gate_met"] = bool(ok1 and ok2 and ok3 and ok4 and ok5 and ok6)
    ms = sorted(x["p50_ms"] for x in ms_all)
    print(f"\nTOGETHER: 1 the side {tot('side')}  {'MET' if ok1 else 'MISSED'} (>= 83 % on every graded stretch); "
          f"2 offered {tot('off')}  {'MET' if ok2 else 'MISSED'} (>= 90 %); 3 the kind {tot('kind')}, the best single "
          f"answer {best_all}  {'MET' if ok3 else 'MISSED'} (every stretch)")
    print(f"4 the drawn approach distance p10 / p50 / p90 {dq} against the user's first casts after an approach begun "
          f"beyond the reach, the graded stretches together {uq} (n {len(pooled['opening'])}): apart {apart}  "
          f"{'MET' if ok4 else 'MISSED'} (within 0.08 R); each stretch apart: {each_apart}; beside it (not gated), the "
          f"walks begun inside the reach {nq} (n {len(pooled['near'])}): apart {apart_near}")
    print(f"5 a hop onto a surviving mob, JenkinsJob2's middle third: expected {o5['expected']} against the user's {o5['user']} of "
          f"{o5['offered']}  {'MET' if ok5 else 'MISSED'} (<= 1.3 x theirs)")
    print(f"6 a shot on the user's side, or a step away from a mob on it: {tot('away')}; steps, JenkinsJob2's middle third: expected "
          f"{o6['expected']} against the user's {o6['user']}  {'MET' if ok6 else 'MISSED'} (0.5 .. 2 x theirs)")
    print(f"the brain's cost per stretch, p50 ms: {ms}")
    print(f"OPEN LOOP: {'every row MET' if res['gate_met'] else 'a row MISSED'} -> {OUT / 'grade.json'}")
    (OUT / "grade.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0 if res["gate_met"] else 1


def cases(a):
    rows = json.loads((OUT / f"{a.spec.replace(':', '_P')}_casts.json").read_text(encoding="utf-8"))
    n = 0
    for r in rows:
        if not r.get("ok") or "opts" not in r or r["kind"] not in ROWS:
            continue
        ch = r["choice"]
        if ch is not None and ch["row"] == ROWS[r["kind"]] and ch["side"] == r["f"]:
            continue
        n += 1
        if n > a.n:
            break
        print(f"t {r['t']:8.2f} the user: {r['kind']:14} {r['f']:+d} (front {r['front']}, back {r['back']}, near "
              f"{r['near']}) ours: {ch and ch['name']}; rho {r['rho']:.2f}")
        for o in r["opts"]:
            print(f"      {o['name']:26} gain {o['gain']:7.2f} secs {o['secs']:.2f} V {o['V']:7.2f} habit {o['habit']:.3f}"
                  + (f" ctx {o['ctx']} touch {o['touch']}" if o["do"] == "shot" else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--style", default="user")
    f.add_argument("--dry", action="store_true", help="print the fit, write nothing")
    f.add_argument("--decide", type=float, nargs=2, metavar=("TAU_S", "TOUCH_S"), help="the numbers in use, decided")
    f.add_argument("--why", default="", help="... by what")
    g = sub.add_parser("grade")
    g.add_argument("--style", default="user")
    g.add_argument("--draws", type=int, default=10000)
    g.add_argument("--out", help="the outputs' folder (default: step 2's)")
    s = sub.add_parser("step")
    s.add_argument("--style", default="user")
    s.add_argument("--dry", action="store_true", help="print the fit, write nothing")
    p = sub.add_parser("approach")
    p.add_argument("--style", default="user")
    p.add_argument("--dry", action="store_true", help="print the fit, write nothing")
    c = sub.add_parser("cases")
    c.add_argument("spec")
    c.add_argument("--n", type=int, default=40)
    c.add_argument("--out", help="the folder `grade --out` wrote")
    a = ap.parse_args()
    if getattr(a, "out", None) and a.cmd == "cases":
        globals()["OUT"] = Path(a.out)
    return {"fit": fit, "grade": grade, "step": step_only, "approach": approach_only, "cases": cases}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
