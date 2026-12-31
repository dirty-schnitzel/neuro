"""PLAN-damage's measurement, the rows: WHAT THE USER DOES WHEN A MOB IS CLOSE, beside the bot (definitions:
damage_spacing_lib.py). Reads only; writes OUT/<tag>/ (never over an existing folder).

    python tools/brain/damage_spacing.py rows [--tag v1] [--only SPEC ...]
        -> q1.json  one row a cast followed by a surviving mob 0-150 px (gap) at the body-free moment: the focal mob,
                    its conditions and THE NEXT ACTION's class
           q2.json  one row a DEAD-ZONE ENTRY (a surviving near mob enters the zone while we stand)
           q4.json  one row a moving jump-shot toward a surviving mob with gap < 150 px at the decision
           q5.json  per source: casts and frames with a surviving mob within 30 / 60 px
       (Q3's rows are Q1's step-aways and pasts, with their own measures: damage_spacing_tables.py)

Q1, THE CAST'S MOMENT. te = min(the body free, the next cast's first action key); us seen and not on a rope there.
The FOCAL mob = the nearest near mob that survives the cast (not dying within 1.3 s of its key-down) with gap <= 150
at te. Its conditions at te: gap band; side front / behind (against the facing belief = the last walk key-down);
moving (a walk key held, or 6 px or more moved in the 0.15 s before); target (focal = the cast's target: the user's
reacted mob else the nearest in the box in front, the bot's chosen target); another live near mob on the other side
within R (`other`, its gap); in the dead zone; the room on our floor behind us (away from the focal); closing speed.
THE NEXT ACTION, from te to the next cast's first action key (tE; no next cast within NEXT_S = 2.5 s: tE = te + 2.5):
moved = our x from te to tE toward the focal (+); passed = at tE our x is past the focal's centre (by 2 px); walks =
walk presses down in [cast, tE) that are not turn taps (>= 0.12 s held, or moved >= 5 px); then, first that holds:
    no cast: walk away / walk past / walk toward / stay   no cast within 2.5 s (moved <= -10 / passed / >= 10 / else)
    backward jump-shot           the next cast is the kind "back"
    another mob, other side      the next cast's target is another mob (else, with no target, it goes the other way)
                                 and it is on the other side of us than the focal
    another mob, same side       ... on the focal's side (a star at a mob beyond it)
    past then shoot back         passed, and the next cast at the focal
    step away then shoot back    moved <= -10 with a walk press away from the focal
    forward moving jump-shot     the next cast is a moving jump (toward the focal)
    walk toward then shoot       moved >= 10 with a walk press toward
    wait then shoot              in place / ground / held, no walk press, and WAIT_S (0.4 s) or more from te to tE
    jump-shot in place | ground / held   the rest by kind;   other: <kind>   the user's own kinds (turn in chord, ...)

Q2, THE DEAD-ZONE ENTRY. Every standing frame: the near mobs within 150 px gap that survive (not dying within 1.3 s)
and stand ON OUR FLOOR (feet within FLOOR_V = 25 px of our floor's y: the floor band alone lets in mobs on the
platform above that no throw reaches - seen by eye on REF; Q5's dead-zone shares use the same rule).
A mob ENTERS at a standing frame where it is in the zone and was near and not in it at the last standing frame within
0.6 s before (cause: "our landing" - an air frame in between; "our walk" - our x moved more than its x over the 0.2 s
before; "mob walk" - else); "appeared" = not near at any standing frame in the 0.6 s before (seen first / the band).
Repeats of one mob within 0.3 s of its exit are one episode. Then: the next cast (delay from the entry to its key-down
and to its first key), its kind, at the entering mob?, the mob's gap and centre at it, still in the zone?, did it react;
the action between (Q1's classes from the entry), how the episode ended, a hit on us within 2 s; in_combat = a cast
in the 3 s before the entry.

Q4, THE MOVING JUMP-SHOT. Kind "moving jump" with its jump key known; its mob = the cast's target if it survives the
cast, else the nearest surviving near mob on the travel side; gap < 150 at the decision (jump key - 0.3 s, as
replay_combat). Take-off = the first air frame after the jump key; landing = the next standing frame. Along the
travel direction: the mob's body at take-off and at landing; the landing BEFORE the body (px short of its near edge),
INSIDE, or PAST (px beyond its far edge). Reacted = the mob's reaction to this cast; a hit on us from the jump key to
the landing + 1 s.

Q5. Casts with a near mob that survives the cast within 30 / 60 px gap at the key-down; frames (us seen, not on a
rope) with a surviving near mob within 30 / 60 px; frames with a surviving mob in the dead zone.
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

NEXT_S, WAIT_S, TAP_S, TAP_PX = 2.5, 0.4, 0.12, 5.0
FLOOR_V = 25.0          # a mob "on our floor": its feet within 25 px of our floor's y (Q2, Q5's dead zone)


def x_at(s, t):
    return L.seen_x(s, s.at(t))


def mob_x(s, mid, t, tol=0.5):
    p = s.mob_at(mid, t, tol)
    return None if p is None else p[0]


def non_tap(s, w):
    d, u, k = w
    u2 = u if u is not None else d + 0.5
    xa, xb = x_at(s, d), x_at(s, u2 + 0.05)
    mv = abs(xb - xa) if xa is not None and xb is not None else 0.0
    return (u2 - d) >= TAP_S or mv >= TAP_PX


def next_action(s, t_from, te, focal, side, nxt):
    """Q1's classes (the module's text) -> dict."""
    has = nxt is not None and nxt["ta"] - te <= NEXT_S
    tE = nxt["ta"] if has else te + NEXT_S
    tE = max(tE, te)
    x0, x1 = x_at(s, te), x_at(s, tE)
    m0 = mob_x(s, focal, te) if focal is not None else None
    m1 = mob_x(s, focal, tE) if focal is not None else None
    if m1 is None:
        m1 = m0
    moved = None if x0 is None or x1 is None else round((x1 - x0) * side, 1)
    passed = bool(x1 is not None and m1 is not None and (m1 - x1) * side < -2)
    walks = [w for w in L.walk_presses_in(s, t_from, tE) if non_tap(s, w)]
    away = [w for w in walks if w[2] == -side]
    tow = [w for w in walks if w[2] == side]
    jumps_free = [j for j in s.jumps if te <= j < tE and not any(abs(j - c) < 0.4 for c in s.att if c >= j - 0.05)]
    r = {"tE": round(tE, 3), "moved": moved, "passed": passed, "n_walk": len(walks), "n_away": len(away),
         "n_toward": len(tow), "hop": bool(jumps_free), "delay": round(tE - te, 3) if has else None,
         "next_kind": nxt["kind"] if has else None, "next_t": nxt["t"] if has else None}
    if not has:
        r["cls"] = ("no cast: walk away" if moved is not None and moved <= -10 else "no cast: walk past" if passed
                    else "no cast: walk toward" if moved is not None and moved >= 10 else "no cast: stay")
        return r
    side_n = side if m1 is None or x1 is None or abs(m1 - x1) < 1 else (1 if m1 > x1 else -1)
    if nxt["tid"] is not None:
        at_focal = nxt["tid"] == focal
    else:
        at_focal = nxt["f"] == side_n
    r["next_at_focal"] = at_focal
    r["next_toward"] = nxt["f"] == side_n
    k = nxt["kind"]
    if k == "back":
        r["cls"] = "backward jump-shot"
    elif not at_focal:
        r["cls"] = "another mob, other side" if nxt["f"] != side_n else "another mob, same side"
    elif passed:
        r["cls"] = "past then shoot back"
    elif moved is not None and moved <= -10 and away:
        r["cls"] = "step away then shoot back"
    elif k == "moving jump":
        r["cls"] = "forward moving jump-shot"
    elif moved is not None and moved >= 10 and tow:
        r["cls"] = "walk toward then shoot"
    elif k in ("jump in place", "ground", "held"):
        if not walks and tE - te >= WAIT_S:
            r["cls"] = "wait then shoot"
        else:
            r["cls"] = "jump-shot in place" if k == "jump in place" else "ground / held"
    else:
        r["cls"] = "other: " + k
    return r


def floor_room(s, i, away):
    try:
        v = s.floor_room(i, away)
    except Exception:
        return None
    return None if v is None else round(v, 1)


# ------------------------------------------------------------------------------------------------------- Q1
def q1(s):
    rows, skipped = [], Counter()
    C = s.casts
    for k, c in enumerate(C):
        if not s.inside(c["t"]):
            continue
        nxt = C[k + 1] if k + 1 < len(C) else None
        te = min(c["t_free"], nxt["ta"]) if nxt is not None else c["t_free"]
        te = max(te, c["t"])
        i = s.at(te)
        if np.isnan(s.me[i, 0]) or s.place[i] == "rope":
            skipped["unseen / rope"] += 1
            continue
        nm = L.near_mobs(s, i, 150.0, surv=False)
        nm = [m for m in nm if L.survives(s, m["id"], c["t"]) and L.survives(s, m["id"], te)]
        if not nm:
            continue
        f = nm[0]
        side = f["side"]
        fac = s.facing(te)
        x = float(s.me[i, 0])
        xb = x_at(s, te - 0.15)
        moving = L.held_walk(s, te) != 0 or (xb is not None and abs(x - xb) >= 6)
        oth = [m for m in L.near_mobs(s, i, s.R, surv=True) or [] if m["side"] != side and m["id"] != f["id"]]
        v = s.geo.vx(f["id"], float(s.T[i]))
        hits = [h for h in s.hits() if c["t"] <= h <= te + 2.5]
        row = {"spec": s.spec, "group": L.group(s.spec), "who": L.who(s.spec), "t": round(c["t"], 3),
               "kind": c["kind"], "te": round(te, 3), "t_free": round(c["t_free"], 3), "free_wait": round(c["t_free"] - c["t"], 3),
               "focal": f["id"], "mkind": f["kind"], "gap": f["gap"], "band": L.gap_band(f["gap"]), "dc": f["dc"],
               "side": side, "front": side == fac, "moving": bool(moving), "place": s.place[i],
               "target": c["tid"] == f["id"], "other": bool(oth), "other_gap": oth[0]["gap"] if oth else None,
               "dead": f["dead"], "punch": f["punch"], "room": floor_room(s, i, -side),
               "closing": None if v is None else round(v * -side, 1), "n_near": len(nm),
               "reacted_cast": L.reacted(s, f["id"], c["t"]), "hit_on_us": len(hits)}
        # the same conditions AT THE CAST (before any key of the next action can change them): the facing = the
        # cast's own side, moving = a walk key held in the 0.3 s before its key-down or a moving jump
        ic = s.at(c["t"])
        fc = next((m for m in (L.near_mobs(s, ic, 400.0, surv=False) or []) if m["id"] == f["id"]), None)
        row["front_cast"] = side == c["f"]
        row["moving_cast"] = bool(c["kind"] == "moving jump" or any(
            w[0] <= c["t"] and (w[1] is None or w[1] >= c["t"] - 0.3) for w in L.walk_presses_in(s, c["t"] - 10, c["t"])))
        row["gap_cast"] = None if fc is None else fc["gap"]
        row["dead_cast"] = None if fc is None else fc["dead"]
        row["facing_te"] = fac
        row["v"] = round(f["y"] - s.floor_y(i), 1)
        row.update(next_action(s, c["t"], te, f["id"], side, nxt))
        if row.get("next_t") is not None:
            row["next_hit_focal"] = L.reacted(s, f["id"], row["next_t"])
            j = s.at(row["next_t"])
            xn = L.seen_x(s, j)
            mn = mob_x(s, f["id"], row["next_t"])
            row["next_gap"] = None if xn is None or mn is None else round(s.geo.gap(xn, mn, f["kind"]), 1)
            row["next_dc"] = None if xn is None or mn is None else round((mn - xn) * side, 1)
        rows.append(row)
    return rows, dict(skipped)


# ------------------------------------------------------------------------------------------------------- frames pass
def frames_pass(s):
    """-> (per frame: {mid: (gap, dead, punch, dc, kind)} of surviving near mobs within 150 px, standing or not;
    place list); only inside the stretch."""
    per = [None] * s.n
    for i in range(s.n):
        t = float(s.T[i])
        if not s.inside(t) or np.isnan(s.me[i, 0]) or s.place[i] == "rope" or s.place[i] is None:
            continue
        x = float(s.me[i, 0])
        gy = None
        d = {}
        for m in s.mobs[i]:
            if m[5] not in L.LIVE:
                continue
            g = s.geo.gap(x, m[2], m[1])
            if g > 150:
                continue
            if gy is None:
                gy = s.floor_y(i)
            if not s.band[0] <= m[3] - gy <= s.band[1] or not L.survives(s, m[0], t):
                continue
            dz = L.dead(x, gy, m[2], m[3], m[1], s.R, s.box_of)
            if abs(m[3] - gy) > FLOOR_V:                       # Q2 / Q5's dead zone: mobs on OUR floor only
                dz = dict(dz, dead=False)
            d[m[0]] = (round(float(g), 1), dz["dead"], dz["punch"], round(float(m[2] - x), 1), int(m[1]))
        per[i] = d
    return per


def q5(s, per):
    out = {"spec": s.spec, "group": L.group(s.spec), "who": L.who(s.spec), "minutes": round(s.minutes(), 2)}
    cs = [c for c in s.casts if s.inside(c["t"])]
    n30 = n60 = nd = nseen = 0
    for c in cs:
        i = s.at(c["t"])
        nm = L.near_mobs(s, i, 60.0, surv=False)
        if nm is None:
            continue
        nseen += 1
        nm = [m for m in nm if L.survives(s, m["id"], c["t"])]
        if any(m["gap"] <= 30 for m in nm):
            n30 += 1
        if nm:
            n60 += 1
        gy = s.floor_y(i)
        if any(m["dead"] and abs(m["y"] - gy) <= FLOOR_V for m in nm):
            nd += 1
    out.update(casts=len(cs), casts_seen=nseen, casts_30=n30, casts_60=n60, casts_dead=nd)
    fr = [d for d in per if d is not None]
    out.update(frames=len(fr), frames_30=sum(any(v[0] <= 30 for v in d.values()) for d in fr),
               frames_60=sum(any(v[0] <= 60 for v in d.values()) for d in fr),
               frames_dead=sum(any(v[1] for v in d.values()) for d in fr))
    for k in ("casts_30", "casts_60", "casts_dead"):
        out[k + "_share"] = round(out[k] / max(nseen, 1), 4)
    for k in ("frames_30", "frames_60", "frames_dead"):
        out[k + "_share"] = round(out[k] / max(len(fr), 1), 4)
    return out


# ------------------------------------------------------------------------------------------------------- Q2
def q2(s, per):
    rows = []
    last_ok = {}            # mid -> t of the last standing frame where it was near and NOT dead
    last_near = {}          # mid -> t of the last standing frame where it was near
    in_ep = {}              # mid -> episode row (open)
    exit_t = {}
    last_stand_t = None
    air_since = False
    for i in range(s.n):
        d = per[i]
        if d is None:
            continue
        t = float(s.T[i])
        if s.place[i] != "stand":
            air_since = True
            # an open episode is kept through the air
            continue
        landed = air_since
        air_since = False
        for mid, (g, dz, pu, dc, kind) in d.items():
            was_near = mid in last_near and t - last_near[mid] <= 0.6
            was_ok = mid in last_ok and t - last_ok[mid] <= 0.6
            last_near[mid] = t
            if dz:
                if mid in in_ep:
                    in_ep[mid]["last_dead_t"] = t
                    continue
                if mid in exit_t and t - exit_t[mid] <= 0.3 and exit_t.get(("row", mid)) is not None:
                    ep = exit_t[("row", mid)]
                    ep["last_dead_t"] = t
                    in_ep[mid] = ep
                    continue
                if not was_near:
                    cause = "appeared"
                elif landed:
                    cause = "our landing"
                else:
                    xa, xb = L.seen_x(s, s.at(t - 0.2)), float(s.me[i, 0])
                    ma, mb = mob_x(s, mid, t - 0.2), d[mid][3] + xb
                    dus = abs(xb - xa) if xa is not None else 0.0
                    dmob = abs(mb - ma) if ma is not None else 0.0
                    cause = "our walk" if dus > dmob else "mob walk"
                if was_near and not was_ok:
                    cause += " (was in zone)"
                ep = {"spec": s.spec, "group": L.group(s.spec), "who": L.who(s.spec), "t": round(t, 3), "mob": mid,
                      "mkind": kind, "gap": g, "dc": dc, "punch": pu, "cause": cause, "last_dead_t": t}
                rows.append(ep)
                in_ep[mid] = ep
            else:
                last_ok[mid] = t
                if mid in in_ep:
                    exit_t[mid] = t
                    exit_t[("row", mid)] = in_ep.pop(mid)
        for mid in list(in_ep):
            if mid not in d:
                exit_t[mid] = t
                exit_t[("row", mid)] = in_ep.pop(mid)
    # after: the next cast and the action
    ct = s.ct
    for ep in rows:
        t = ep["t"]
        mid = ep["mob"]
        ep["dur"] = round(ep.pop("last_dead_t") - t, 3)
        j = bisect.bisect_left(ct, t)
        prev = s.casts[j - 1] if j > 0 else None
        ep["in_combat"] = bool(prev is not None and t - prev["t"] <= 3.0)
        nxt = s.casts[j] if j < len(s.casts) else None
        i = s.at(t)
        side = 1 if ep["dc"] >= 0 else -1
        ep["front"] = side == s.facing(t)
        hits = [h for h in s.hits() if t <= h <= t + 2.0]
        ep["hit_on_us_2s"] = len(hits)
        a = next_action(s, t, t, mid, side, nxt)
        ep.update({("act_" + k): v for k, v in a.items()})
        if nxt is not None and nxt["t"] - t <= 10:
            ep["next_delay"] = round(nxt["t"] - t, 3)
            ep["next_delay_first_key"] = round(nxt["ta"] - t, 3)
            ep["next_kind"] = nxt["kind"]
            ep["next_at_mob"] = nxt["tid"] == mid
            k = s.at(nxt["t"])
            xn, mn = L.seen_x(s, k), mob_x(s, mid, nxt["t"])
            if xn is not None and mn is not None:
                ep["next_gap"] = round(s.geo.gap(xn, mn, ep["mkind"]), 1)
                ep["next_dc"] = round(mn - xn, 1)
                gy = s.floor_y(k)
                my = s.mob_at(mid, nxt["t"], 0.5)[1]
                ep["next_dead"] = L.dead(xn, gy, mn, my, ep["mkind"], s.R, s.box_of)["dead"]
            ep["next_reacted"] = L.reacted(s, mid, nxt["t"])
            ep["next_place"] = s.place[k]
        # how it ended
        te = t + ep["dur"]
        died = not L.survives(s, mid, te) or (s.deaths.get(mid) is not None and len(s.deaths[mid])
                                              and np.any((s.deaths[mid] >= t) & (s.deaths[mid] <= te + 1.0)))
        ep["ended"] = "died" if died else "left"
    return rows


# ------------------------------------------------------------------------------------------------------- Q4
def q4(s):
    rows = []
    for c in s.casts:
        if not s.inside(c["t"]) or c["kind"] != "moving jump" or c["tj"] is None:
            continue
        a, b = L.flight(s, c["tj"])
        if a is None or b is None:
            continue
        xa, xb = L.seen_x(s, a), L.seen_x(s, b)
        if xa is None or xb is None or abs(xb - xa) < 5:
            continue
        dirn = 1 if xb > xa else -1
        td = c["tj"] - 0.3
        i = s.at(td)
        nm = L.near_mobs(s, i, 150.0, surv=False)
        if not nm:
            continue
        nm = [m for m in nm if L.survives(s, m["id"], c["t"])]
        m = next((m for m in nm if m["id"] == c["tid"]), None)
        if m is None:
            m = next((m for m in nm if m["side"] == dirn), None)
        if m is None or m["side"] != dirn and m["gap"] > 0:
            continue
        mid, kind = m["id"], m["kind"]
        lt, _, rbx = s.box_of(kind)
        out = {"spec": s.spec, "group": L.group(s.spec), "who": L.who(s.spec), "t": round(c["t"], 3),
               "tj": round(c["tj"], 3), "mob": mid, "mkind": kind, "gap_dec": m["gap"], "dc_dec": round(m["dc"] * dirn, 1),
               "target": c["tid"] == mid, "dead_dec": m["dead"], "jump_len": round(abs(xb - xa), 1),
               "air_s": round(float(s.T[b] - s.T[a]), 3)}
        for lab, fr, xu in (("to", a, xa), ("land", b, xb)):
            mx = mob_x(s, mid, float(s.T[fr]), 0.6)
            if mx is None:
                out[lab] = None
                continue
            lo, hi = sorted(((mx + lt - xa) * dirn, (mx + rbx - xa) * dirn))
            u = (xu - xa) * dirn
            out[lab] = "before" if u < lo else "inside" if u <= hi else "past"
            out[lab + "_px"] = round(lo - u if u < lo else u - hi if u > hi else 0.0, 1)
            out[lab + "_dc"] = round((mx - xu) * dirn, 1)
        jx = s.at(c["tj"])
        mj = mob_x(s, mid, c["tj"])
        xj = L.seen_x(s, jx)
        out["gap_key"] = None if mj is None or xj is None else round(s.geo.gap(xj, mj, kind), 1)
        out["reacted"] = L.reacted(s, mid, c["t"])
        out["hit_on_us"] = len([h for h in s.hits() if c["tj"] <= h <= float(s.T[b]) + 1.0])
        rows.append(out)
    return rows


Q3_CLS = ("step away then shoot back", "past then shoot back", "no cast: walk away", "no cast: walk past")


def q3(s, rows1):
    """Q3: Q1's rows of the classes Q3_CLS, measured (the module's text, Q3)."""
    out = []
    for r in rows1:
        if r["cls"] not in Q3_CLS:
            continue
        side, fid, kind = r["side"], r["focal"], r["mkind"]
        mv = -side if r["cls"] in ("step away then shoot back", "no cast: walk away") else side
        t0, te, tE = r["t"], r["te"], r["tE"]
        ws = [w for w in L.walk_presses_in(s, t0 - 3.0, tE) if w[2] == mv]
        best, ov = None, 0.0
        for w in ws:
            u = w[1] if w[1] is not None else tE
            o = min(u, tE) - max(w[0], te - 0.3)
            if o > ov:
                best, ov = w, o
        q = {k: r.get(k) for k in ("spec", "group", "who", "t", "kind", "te", "cls", "focal", "mkind", "gap", "dc",
                               "front", "moving", "target", "other", "room", "next_t", "next_kind", "next_hit_focal")}
        q["dir"] = "away" if mv == -side else "toward"
        if best is None:
            q["press"] = None
            out.append(q)
            continue
        d, u = best[0], best[1] if best[1] is not None else tE
        q["press"] = [round(d, 3), round(u, 3)]
        q["start_after_cast"] = round(d - t0, 3)
        q["start_after_free"] = round(d - r["t_free"], 3)
        q["hold"] = round(u - d, 3)
        xd, xu = x_at(s, d), x_at(s, u + 0.05)
        q["walked"] = None if xd is None or xu is None else round((xu - xd) * mv, 1)
        q["already_going"] = bool(d < t0 or any(w[1] is not None and t0 - 0.6 <= w[1] <= t0 + 0.05 for w in ws if w is not best))
        q["hop"] = any(d <= j <= u + 0.1 for j in s.jumps if not any(abs(j - c) < 0.4 for c in s.att if c >= j - 0.05))
        for lab, tt in (("start", d), ("up", u), ("next", r.get("next_t"))):
            if tt is None:
                continue
            xx, mx = x_at(s, tt), mob_x(s, fid, tt, 0.6)
            if xx is None or mx is None:
                continue
            q[lab + "_dc"] = round((mx - xx) * side, 1)
            q[lab + "_gap"] = round(s.geo.gap(xx, mx, kind), 1)
        q["room_move"] = floor_room(s, s.at(d), mv)
        q["hits_on_us"] = len([h for h in s.hits() if d <= h <= (r.get("next_t") or tE) + 1.5])
        # the next shot's turn: its facing key's last down before the attack key
        nt = r.get("next_t")
        if nt is not None:
            nx = next((c for c in s.casts if abs(c["t"] - nt) < 1e-3), None)
            fk = [w for w in L.walk_presses_in(s, d, nt + 0.02) if nx is not None and w[2] == nx["f"]]
            if nx is None or not fk:
                q["turn"] = "no turn key"
            else:
                td, tu = fk[-1][0], fk[-1][1]
                hold = (tu if tu is not None else nt) - td
                if nx["tj"] is not None and abs(td - nx["tj"]) <= 0.05:
                    q["turn"] = "chord"
                elif nx["tj"] is not None and td > nx["tj"] + 0.05:
                    q["turn"] = "in the air"
                else:
                    q["turn"] = "tap" if hold < TAP_S else "walk"
                q["turn_key_to_jump"] = None if nx["tj"] is None else round(td - nx["tj"], 3)
        out.append(q)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["rows"])
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    specs = a.only or (list(L.USER) + list(L.BOTS))
    out = L.OUT / a.tag
    if out.exists():
        raise SystemExit(f"{out} exists: never overwritten")
    R1, R2, R3, R4, R5, SK = [], [], [], [], [], {}
    for sp in specs:
        s = L.src(sp)
        r1, sk = q1(s)
        per = frames_pass(s)
        r2 = q2(s, per)
        r4 = q4(s)
        r5 = q5(s, per)
        R3 += q3(s, r1)
        R1 += r1; R2 += r2; R4 += r4; R5.append(r5); SK[sp] = sk
        print(f"{sp:12s} q1 {len(r1):4d}  q2 {len(r2):4d}  q4 {len(r4):4d}  casts {r5['casts']}  "
              f"30px {r5['casts_30_share']:.3f}  frames30 {r5['frames_30_share']:.4f}", flush=True)
    out.mkdir(parents=True)
    for name, obj in (("q1.json", {"rows": R1, "skipped": SK}), ("q2.json", R2), ("q3.json", R3), ("q4.json", R4), ("q5.json", R5)):
        (out / name).write_text(json.dumps(obj, indent=0, default=str), encoding="utf-8")
        print("->", out / name)


if __name__ == "__main__":
    main()
