"""PLAN-damage's measurement, Q3: THE STEP AWAY and THE WALK / HOP PAST THEN TURN, anchored on THE SHOT BACK (the
definitions: damage_spacing_lib.py). Reads only; writes OUT/<tag>/<--name> (never over an existing file).

    python tools/brain/damage_spacing_q3.py [--tag v1] [--only SPEC ...]

Why anchored on the shot back: the user's examples (REF 1517.09, 1601.89, 3136.09, 3229.20, 3257.27, 3356.30,
3383.31, 3448.46 s) are the casts AFTER the move, and most have no cast at that mob before the move (the user came off
a rope or walked in), so damage_spacing.py's Q1 (anchored on the cast BEFORE) catches 3 of the 8.

THE SHOT BACK = any cast c (the user's ok casts / the bot's) at a mob m: c's target if it has one, else the nearest
near mob on c's side within 150 px gap. Seen from the shot's side f = c.f: rel(t) = (m's centre - our x) x f.
  PAST        within [c.ta - 3 s, c.ta] rel was < -2 px (the mob behind the shot's side: we were going its way, d = -f)
              and rel > 0 at c.t, the mob on our floor (its feet in the floor band) at c.t: the CROSSING = the first frame after the last rel < -2. WHO MOVED: over the 0.4 s
              around it, our x change x d against the mob's (mob through us = the mob's was the larger).
              The MOVE = the walk press of direction d that is down at the crossing (else the last one released
              before it, within 1 s); a HOP = a jump key-down without an attack within 0.4 s, in [crossing - 0.8 s,
              crossing].
  STEP AWAY   not PAST; c's kind not "back"; a walk press of direction -f (away from m), not a turn tap (>= 0.12 s or
              >= 5 px), its key-up in [c.ta - 1.2 s, c.ta + 0.05 s], its key-down after the previous cast's key-down,
              no attack key-down inside it, our x moved >= 10 px away over it, m within 150 px gap at its key-down,
              and no rope / ladder frame from 0.3 s before its key-down to its key-up (by eye on q3c: 4 of the 6
              wrong Beeperz step aways of 10 were a walk off a vine / ladder).
  BACK        c's kind is "back" (the backward jump-shot) with m within 150 px gap at its jump key: counted beside.
For each: the previous cast (the cast before c): the press's start after its key-down and after its body free;
the hold; px walked (key-down -> key-up + 0.05 s, along the move); m's centre (rel, + = in front of the shot back) and
gap at the key-down, at the key-up, at c; the floor room in the move's direction at the key-down; ALREADY GOING = the
press went down before the previous cast's key-down, or m was not within 150 px gap at the key-down, or a press of the
same direction ended within 0.6 s before the previous cast; the shot back reacted (m's reaction), hits on us from the
key-down to c + 1.5 s; THE TURN = c's facing key (direction f, its last down in [the move's key-down, c.t + 0.02]):
"chord" within 0.05 s of c's jump key, "in the air" later, else "tap" (< 0.12 s held) / "walk".
"""
import argparse
import bisect
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_spacing_lib as L  # noqa: E402
from damage_spacing import x_at, mob_x, non_tap, floor_room, TAP_S  # noqa: E402


def att_inside(s, a, b):
    j = bisect.bisect_right(s.att, a + 0.02)
    return j < len(s.att) and s.att[j] < b - 0.02


def mob_of(s, c):
    i = s.at(c["t"])
    nm = L.near_mobs(s, i, 150.0, surv=False) or []
    if c["tid"] is not None:
        return c["tid"], next((m["kind"] for m in nm if m["id"] == c["tid"]), None)
    m = next((m for m in nm if m["side"] == c["f"]), None)
    return (m["id"], m["kind"]) if m else (None, None)


def kind_of(s, mid, t):
    for d in range(0, 60):
        i = s.at(t - d / 30.0)
        for m in s.mobs[i]:
            if m[0] == mid:
                return int(m[1])
    return None


def rel(s, mid, t, f):
    x, m = x_at(s, t), mob_x(s, mid, t, 0.3)
    return None if x is None or m is None else (m - x) * f


def measure(s, c, prev, mid, kind, press, f, mv):
    q = {}
    d, u = press[0], press[1] if press[1] is not None else c["ta"]
    q["press"] = [round(d, 3), round(u, 3)]
    q["hold"] = round(u - d, 3)
    if prev is not None:
        q["start_after_prev_cast"] = round(d - prev["t"], 3)
        q["start_after_prev_free"] = round(d - prev["t_free"], 3)
        q["prev_kind"] = prev["kind"]
        q["prev_at_mob"] = prev["tid"] == mid
    xd, xu = x_at(s, d), x_at(s, u + 0.05)
    q["walked"] = None if xd is None or xu is None else round((xu - xd) * mv, 1)
    for lab, tt in (("start", d), ("up", u), ("shot", c["t"])):
        xx, mx = x_at(s, tt), mob_x(s, mid, tt, 0.6)
        if xx is None or mx is None:
            continue
        q[lab + "_rel"] = round((mx - xx) * f, 1)
        q[lab + "_gap"] = round(s.geo.gap(xx, mx, kind), 1)
    q["room_move"] = floor_room(s, s.at(d), mv)
    q["room_shot_side"] = floor_room(s, s.at(d), -mv)
    ws = [w for w in L.walk_presses_in(s, d - 3.0, d) if w[2] == mv]
    st = q.get("start_gap")
    q["already_going"] = bool((prev is not None and d < prev["t"]) or st is None or st > 150
                              or (prev is not None and any(w[1] is not None and prev["t"] - 0.6 <= w[1] <= prev["t"] + 0.05 for w in ws)))
    q["reacted"] = L.reacted(s, mid, c["t"])
    q["hits_on_us"] = len([h for h in s.hits() if d <= h <= c["t"] + 1.5])
    fk = [w for w in L.walk_presses_in(s, d, c["t"] + 0.02) if w[2] == f]
    if not fk:
        q["turn"] = "no turn key"
    else:
        td, tu = fk[-1][0], fk[-1][1]
        hold = (tu if tu is not None else c["t"]) - td
        if c["tj"] is not None and abs(td - c["tj"]) <= 0.05:
            q["turn"] = "chord"
        elif c["tj"] is not None and td > c["tj"] + 0.05:
            q["turn"] = "in the air"
        else:
            q["turn"] = "tap" if hold < TAP_S else "walk"
        q["turn_key_to_jump"] = None if c["tj"] is None else round(td - c["tj"], 3)
    return q


def events(s):
    out = []
    C = [c for c in s.casts]
    for k, c in enumerate(C):
        if not s.inside(c["t"]):
            continue
        prev = C[k - 1] if k > 0 else None
        mid, kind = mob_of(s, c)
        if mid is None:
            continue
        kind = kind if kind is not None else kind_of(s, mid, c["t"])
        if kind is None:
            continue
        f = c["f"]
        base = {"spec": s.spec, "group": L.group(s.spec), "who": L.who(s.spec), "t": round(c["t"], 3),
                "kind": c["kind"], "mob": mid, "mkind": kind, "f": f}
        # PAST
        i0, i1 = s.at(c["ta"] - 3.0), s.at(c["ta"])
        lastneg = None
        for i in range(i0, i1 + 1):
            x = s.me[i, 0]
            if np.isnan(x):
                continue
            m = mob_x(s, mid, float(s.T[i]), 0.1)
            if m is None:
                continue
            if (m - x) * f < -2:
                lastneg = i
        r_shot = rel(s, mid, c["t"], f)
        if lastneg is not None and r_shot is not None and r_shot > 0:
            tx = float(s.T[min(lastneg + 1, s.n - 1)])
            pm = s.mob_at(mid, c["t"], 0.3)
            if pm is None or not s.band[0] <= pm[1] - s.floor_y(s.at(c["t"])) <= s.band[1]:
                continue                                    # the shot back is not at a mob on our floor
            d = -f
            xa, xb = x_at(s, tx - 0.3), x_at(s, tx + 0.1)
            ma, mb = mob_x(s, mid, tx - 0.3, 0.3), mob_x(s, mid, tx + 0.1, 0.3)
            us = None if xa is None or xb is None else (xb - xa) * d
            mo = None if ma is None or mb is None else (mb - ma) * -d
            ws = [w for w in L.walk_presses_in(s, tx - 4.0, tx + 0.05) if w[2] == d]
            press = next((w for w in reversed(ws) if w[1] is None or w[1] >= tx), None)
            if press is None:
                press = next((w for w in reversed(ws) if w[1] is not None and tx - w[1] <= 1.0), None)
            hop = [j for j in s.jumps if tx - 0.8 <= j <= tx and not att_inside(s, j - 0.05, j + 0.4)]
            row = dict(base, cls="past", crossing=round(tx, 3), cross_before_shot=round(c["ta"] - tx, 3),
                       us_moved=None if us is None else round(us, 1), mob_moved=None if mo is None else round(mo, 1),
                       who_moved=("mob" if us is not None and mo is not None and mo > us else "us"),
                       hop=bool(hop), place_at_cross=s.place[s.at(tx)])
            if press is not None:
                row.update(measure(s, c, prev, mid, kind, press, f, d))
            else:
                row["press"] = None
            out.append(row)
            continue
        # BACK
        if c["kind"] == "back":
            g = None
            xx, mx = x_at(s, c["ta"]), mob_x(s, mid, c["ta"], 0.3)
            if xx is not None and mx is not None:
                g = s.geo.gap(xx, mx, kind)
            if g is not None and g <= 150:
                out.append(dict(base, cls="back", gap_key=round(g, 1), reacted=L.reacted(s, mid, c["t"])))
            continue
        # STEP AWAY
        lo = prev["t"] if prev is not None else c["ta"] - 3.0
        for w in reversed(L.walk_presses_in(s, lo, c["ta"] + 0.05)):
            if w[2] != -f or w[1] is None or not (c["ta"] - 1.2 <= w[1] <= c["ta"] + 0.05):
                continue
            if not non_tap(s, w) or att_inside(s, w[0], w[1]):
                continue
            if any(s.place[k] == "rope" for k in range(s.at(w[0] - 0.3), s.at(w[1]) + 1)):
                continue                                    # off a rope / ladder: a descent, not a step (by eye)
            xd, xu = x_at(s, w[0]), x_at(s, w[1] + 0.05)
            if xd is None or xu is None or (xu - xd) * -f < 10:
                continue
            xx, mx = x_at(s, w[0]), mob_x(s, mid, w[0], 0.5)
            if mx is None or s.geo.gap(xx, mx, kind) > 150 or (mx - xx) * f < -2:
                continue
            row = dict(base, cls="step away")
            row.update(measure(s, c, prev, mid, kind, w, f, -f))
            out.append(row)
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--name", default="q3b.json")
    a = ap.parse_args()
    specs = a.only or (list(L.USER) + list(L.BOTS))
    p = L.OUT / a.tag / a.name
    if p.exists():
        raise SystemExit(f"{p} exists")
    rows = []
    for sp in specs:
        s = L.src(sp)
        r = events(s)
        rows += r
        print(f"{sp:12s} casts {sum(s.inside(c['t']) for c in s.casts):4d} ", dict(Counter(x["cls"] for x in r)), flush=True)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rows, indent=0, default=str), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
