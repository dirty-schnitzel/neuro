"""WHAT A HIT ON US DOES - the per-hit records (questions 1-6 of the damage planner's brief; damage_hits_lib.py holds
the sources and the definitions of a HIT, the TOUCHER and the SIDE). Per hit:

  ONSET     the hit dated by our movement: an upward KICK of our feet = the vertical speed (from our feet's y, over
            consecutive seen frames) falls by > KICK px/s from one sample to the next, with no jump key-down in
            [t - 0.15, t + 0.03] and not on a rope on either side; or a SIDEWAYS KICK = the sideways speed changes by
            > KICK px/s against the held walk key (or from rest). Looked for in [t_hud - 0.9, t_hud + 0.05]; of
            several, the one with the largest change. LAG = t_hud - onset.
  KNOCK     from the onset to the first of 3 frames in a row standing (STAND): dx (signed, + = away from the toucher;
            `dir_world` = -1 left / +1 right), up = how far our feet rose above their y at the onset, the air time;
            `off_ledge` = we stand again > 20 px lower than the floor we were on (a platform below); `slope` = our
            floor's dy / dx over the 0.3 s before the onset when standing (0 = flat).
            Compared with the toucher's side, our FACING (the last walk key-down) and our MOVEMENT (sideways speed
            over the 0.15 s before the onset).
  HELD      the keys held at the onset (walk, attack, jump) and what each did after: a held walk key -> the first
            frame after the onset from which we move its way >= 1 px a frame for 3 frames (`walk_resume`); a held
            attack key -> the next MP fall (a re-cast) while still held; a running swing (an MP fall in the 0.6 s
            before the onset).
  ACT       every walk / jump / attack key-DOWN in [onset, onset + 2.5 s]: a walk key-down took effect = we move its
            way >= 1 px a frame for 3 frames within 0.5 s; a jump key-down = our feet rise >= 4 px within 0.2 s
            while standing at the key-down (`air` at the key-down: listed apart, a jump in the air does nothing);
            an attack key-down = an MP fall (not a potion) within 0.45 s.
  AGAIN     (question 3) the next hit's time from this onset; the frames of [onset, onset + 4 s] with a seen mob's body
            over our feet's x (feet within 60 px): their first / last time and the longest run with no hit in it.
  CAST      (question 5) a cast = an MP fall of the HUD with an attack key down in the 0.6 s before or held (a buff
            key-down in the 1.5 s before: not a cast); its time = that key-down (a held re-cast: the MP fall less
            the median key-down -> MP lag). The first cast after the onset against the source's own cast gaps.
  THROUGH   (question 6) in [onset, onset + 2.5 s]: a seen mob whose body we passed over (our feet's x crossed from
            one side of its body to the other, feet within 60 px) with no hit in that time.

    python tools/brain/damage_hits.py [SOURCE ...]     -> OUT/hits.json (+ printed rows)
"""
import argparse
import bisect
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_hits_lib as L  # noqa: E402

KICK = 250.0
WIN0, WIN1 = 0.9, 0.05


def vel(s, i0, i1, axis):
    """[(i, t, v)] the speed on an axis between consecutive seen frames i-1 -> i (px/s)."""
    out = []
    for i in range(max(1, i0), min(s.n, i1 + 1)):
        a, b = s.me[i - 1, axis], s.me[i, axis]
        if np.isnan(a) or np.isnan(b):
            continue
        dt = s.T[i] - s.T[i - 1]
        if dt <= 0:
            continue
        out.append((i, float(s.T[i]), float((b - a) / dt)))
    return out


def standing_from(s, i, need=3):
    """The first frame >= i that starts `need` frames in a row standing; None."""
    run = 0
    for k in range(i, s.n):
        if s.place(k) == "stand":
            run += 1
            if run == need:
                return k - need + 1
        else:
            run = 0
    return None


def pivot_speeds(s, i, w):
    """(vx before, vx after, vy before, vy after) over w frames on each side of frame i (px/s); None if unseen."""
    a, b = i - w, i + w
    if a < 0 or b >= s.n:
        return None
    p0, p1, p2 = s.me[a], s.me[i], s.me[b]
    if np.isnan(p0[0]) or np.isnan(p1[0]) or np.isnan(p2[0]):
        return None
    d0, d1 = s.T[i] - s.T[a], s.T[b] - s.T[i]
    if d0 <= 0 or d1 <= 0 or d0 > 0.12 or d1 > 0.12:
        return None
    return ((p1[0] - p0[0]) / d0, (p2[0] - p1[0]) / d1, (p1[1] - p0[1]) / d0, (p2[1] - p1[1]) / d1)


def onset(s, t_hud):
    """The ONSET (the module's text): the pivot frame of the largest unexplained change of our speed."""
    jumps = s.downs("jump")
    wd = sorted((t0, 1 if k == "right" else -1) for k in ("left", "right") for t0, _ in s.pr.get(k, []))
    w = 3 if s.fps == 60 else 2
    cands = []
    for i in range(s.at(t_hud - WIN0), s.at(t_hud + WIN1) + 1):
        sp = pivot_speeds(s, i, w)
        if sp is None:
            continue
        vxb, vxa, vyb, vya = sp
        t = float(s.T[i])
        pls = (s.place(i - w), s.place(i), s.place(i + w))
        if "rope" in pls or None in pls:
            continue
        landing = pls[2] == "stand" and pls[0] == "air"
        dy = vya - vyb
        # UP: a rise after, a change no jump key-down explains, not a landing
        if vya < -150 and dy < -KICK and not any(t - 0.2 <= j <= t + 0.03 for j in jumps) and not landing:
            cands.append((abs(dy), t, "up", i, round(vxb, 1), round(vxa, 1)))
            continue
        dx = vxa - vxb
        if abs(vxa) < 80 or (abs(dx) < 150 and np.sign(vxa) == np.sign(vxb)) or landing:
            continue
        # no walk key-down that way just before; on the ground no held walk key that way (a walk's own start)
        if any(t - 0.2 <= t0 <= t + 0.03 and d == np.sign(dx) for t0, d in wd):
            continue
        held = [1 if k == "right" else -1 for k in s.held(t, ["left", "right"])]
        if pls[0] == "stand" and held and held[-1] == np.sign(vxa) and np.sign(vxb) != -np.sign(vxa):
            continue
        cands.append((abs(dx), t, "side", i, round(vxb, 1), round(vxa, 1)))
    if not cands:
        return None
    # a kick spans several pivots: keep each cluster's largest, then the largest of all (an UP kick first)
    best = max(cands, key=lambda c: (c[2] == "up", c[0]))
    return {"t": best[1], "i": best[3], "how": best[2], "kick": round(best[0], 1), "vx_before": best[4],
            "vx_after": best[5], "n_cands": len(cands),
            "others": sorted({round(c[1] - best[1], 2) for c in cands if abs(c[1] - best[1]) > 0.1})}


def heading(s, mid, t, back=3.0, win=0.3, min_v=15.0):
    """The mob's HEADING at t = the sign of its last sideways movement: the newest window of `win` s within `back` s
    before t (+ 0.05 s) over which its own track moved faster than min_v px/s; 0 = not seen moving."""
    tr = s.geo.tracks().get(mid)
    if tr is None:
        return 0
    ts, xs, _ = tr
    j1 = bisect.bisect_right(ts, t + 0.05) - 1
    while j1 > 0 and ts[j1] >= t - back:
        j0 = bisect.bisect_left(ts, ts[j1] - win)
        if j0 < j1 and ts[j1] - ts[j0] >= win * 0.6:
            v = (xs[j1] - xs[j0]) / (ts[j1] - ts[j0])
            if abs(v) >= min_v:
                return int(np.sign(v))
        j1 -= 1
    return 0


def facing_at(s, t):
    W = sorted((t0, k) for k in ("left", "right") for t0, _ in s.pr.get(k, []))
    j = bisect.bisect_right([w[0] for w in W], t) - 1
    return (1 if W[j][1] == "right" else -1) if j >= 0 else 0


def moves_way(s, t, way, within=0.5, need=3, step=1.0):
    """The time from t until we move `way` (-1 / +1) >= step px a frame (60 fps equivalent) for `need` samples; None."""
    i = s.at(t)
    run, first = 0, None
    per = step * 60.0
    for k in range(i + 1, s.n):
        if s.T[k] - t > within:
            break
        a, b = s.me[k - 1, 0], s.me[k, 0]
        if np.isnan(a) or np.isnan(b):
            continue
        v = (b - a) / max(s.T[k] - s.T[k - 1], 1e-3)
        if v * way >= per:
            run += 1
            first = first if first is not None else s.T[k - 1]
            if run >= need:
                return round(float(first - t), 3)
        else:
            run, first = 0, None
    return None


def mp_falls(s):
    """[(t, size)] the MP falls of the HUD (a chain within 0.25 s = one)."""
    out, last = [], None
    for i in range(s.n):
        v = s.mp[i]
        if v is None:
            continue
        if last is not None and v < last[1]:
            if out and s.T[i] - out[-1][2] <= 0.25:
                out[-1] = (out[-1][0], out[-1][1] + last[1] - v, float(s.T[i]))
            else:
                out.append((float(s.T[i]), last[1] - v, float(s.T[i])))
        last = (i, v)
    return [(t, sz) for t, sz, _ in out]


def casts_of(s):
    """The source's casts (the module's text): [(t, how)] with how "down" / "held"."""
    att = s.roles["attack"]
    downs = s.downs("attack")
    buffs = s.downs("buff")
    res, lags = [], []
    for t, sz in mp_falls(s):
        if any(0 <= t - b <= 1.5 for b in buffs):
            continue
        d = [x for x in downs if 0 <= t - x <= 0.6]
        if d:
            res.append((d[-1], "down", t))
            lags.append(t - d[-1])
        elif s.held(t, att):
            res.append((None, "held", t))
    lag = float(np.median(lags)) if lags else 0.13
    out = sorted(((c[0] if c[0] is not None else c[2] - lag), c[1]) for c in res)
    # one key-down -> one cast (two MP falls after one key-down: the second is a held re-cast)
    ded, seen = [], set()
    for t, how in out:
        if how == "down" and round(t, 4) in seen:
            how = "held"
            t = t + 0.0
        seen.add(round(t, 4))
        ded.append((t, how))
    return ded, lag


def overlaps(s, t0, t1):
    """[(t, mob id, state)] frames in [t0, t1] where a seen mob's body box (the kind's stand box at its feet) holds our
    feet's x and overlaps our box in height (HC's: from our feet to 50 px above them)."""
    import threat_lib as tl
    out = []
    top = {}
    for i in range(s.at(t0), s.at(t1) + 1):
        x, y = s.me[i]
        if np.isnan(x):
            continue
        for m in s.mobs[i]:
            if m[5] not in tl.LIVE or s.geo.gap(x, m[2], m[1]) != 0:
                continue
            k = int(m[1])
            if k not in top:
                b = s.geo.reg.get(f"mob.{k}.body_box")
                top[k] = float(b[1]) if b else -40.0
            if y >= m[3] + top[k] and y - 50 <= m[3]:
                out.append((float(s.T[i]), m[0], m[5]))
    return out


def runs_of(ts, maxgap):
    """Group sorted times into runs (a gap > maxgap ends one): [(start, end)]."""
    out = []
    for t in ts:
        if out and t - out[-1][1] <= maxgap:
            out[-1][1] = t
        else:
            out.append([t, t])
    return [tuple(r) for r in out]


def through(s, t0, t1):
    """Mobs whose body we crossed over in [t0, t1]: [(t, id, kind, dir)]."""
    import threat_lib as tl
    sides = {}
    out = []
    for i in range(s.at(t0), s.at(t1) + 1):
        x, y = s.me[i]
        if np.isnan(x):
            continue
        for m in s.mobs[i]:
            if m[5] not in tl.LIVE or abs(m[3] - y) > L.TOUCH_DY:
                continue
            lt, rb = s.geo.box.get(int(m[1]), (-20.0, 20.0))
            sd = -1 if x < m[2] + lt else 1 if x > m[2] + rb else 0
            if sd == 0:
                continue
            prev = sides.get(m[0])
            if prev is not None and prev != sd:
                out.append((round(float(s.T[i]), 3), m[0], int(m[1]), "right" if sd > 0 else "left"))
            sides[m[0]] = sd
    return out


def record(s, h, hits_t, casts, lag):
    t_hud = h["t"]
    rec = {"src": s.name, "who": L.who(s.name), "char": L.char(s.name), "t_hud": round(t_hud, 3), "size": h["size"],
           "share": h["share"]}
    tc = L.toucher(s, t_hud, look=WIN0)
    on = onset(s, t_hud)
    rec["onset"] = None if on is None else {k: (round(v, 3) if isinstance(v, float) else v) for k, v in on.items()
                                            if k != "i"}
    t0 = on["t"] if on else t_hud - 0.47
    rec["lag"] = None if on is None else round(t_hud - on["t"], 3)
    i0 = s.at(t0)
    side = None
    if tc is not None:
        g, i, m = tc
        x = s.me[i, 0]
        side = 1 if m[2] >= x else -1
        rec["toucher"] = {"id": m[0], "kind": int(m[1]), "name": s.geo.name.get(int(m[1])), "gap": round(g, 1),
                          "dy": round(float(m[3] - s.me[i, 1]), 1), "t": round(float(s.T[i]) - t0, 3), "state": m[5],
                          "near": g <= 30}
        mo = L.mob_at(s, i0, m[0])
        rec["toucher"]["gap_at_onset"] = None if mo is None or np.isnan(s.me[i0, 0]) else round(
            s.geo.gap(s.me[i0, 0], mo[2], mo[1]), 1)
        if mo is not None and not np.isnan(s.me[i0, 0]):
            side = 1 if mo[2] >= s.me[i0, 0] else -1
            lt, rb_ = s.geo.box.get(int(mo[1]), (-20.0, 20.0))
            rec["toucher"]["center_dx_at_onset"] = round(float(mo[2] + (lt + rb_) / 2 - s.me[i0, 0]), 1)
            rec["toucher"]["feet_dx_at_onset"] = round(float(mo[2] - s.me[i0, 0]), 1)
        v = s.geo.vx(m[0], t0, win=0.4)
        rec["toucher"]["vx_before"] = None if v is None else round(v, 1)
        rec["toucher"]["heading"] = heading(s, m[0], t0)
        rec["toucher"]["ever_hit_before"] = any(mm[0] == m[0] and mm[5] == "hit"
                                                for k in range(max(0, s.at(t0 - 20)), i0 + 1) for mm in s.mobs[k])
    else:
        rec["toucher"] = None
    rec["side"] = side
    pl0 = s.place(max(0, i0 - 1))
    rec["place_at_onset"] = pl0
    fac = facing_at(s, t0)
    rec["facing"] = fac
    j = s.at(t0 - 0.15)
    mv = None
    if not np.isnan(s.me[j, 0]) and not np.isnan(s.me[i0 - 1, 0]) and s.T[i0 - 1] > s.T[j]:
        mv = float((s.me[i0 - 1, 0] - s.me[j, 0]) / (s.T[i0 - 1] - s.T[j]))
    rec["move_vx_before"] = None if mv is None else round(mv, 1)
    # slope of our floor before the onset
    sl = None
    pts = [(s.me[k, 0], s.me[k, 1]) for k in range(s.at(t0 - 0.3), i0) if s.place(k) == "stand" and not np.isnan(s.me[k, 0])]
    if len(pts) >= 4 and abs(pts[-1][0] - pts[0][0]) >= 8:
        sl = round(float((pts[-1][1] - pts[0][1]) / (pts[-1][0] - pts[0][0])), 3)
    rec["slope"] = sl
    # the knock
    k1 = standing_from(s, i0 + 1) if on else None
    if on is not None and pl0 == "stand":
        # starting on the ground the first 'stand' frames may be the kick's own; land = after being in the air
        k = i0
        while k < s.n and s.place(k) == "stand" and s.T[k] - t0 < 0.15:
            k += 1
        k1 = standing_from(s, k)
    if on is not None and k1 is not None and s.T[k1] - t0 < 3.0:
        x0, y0 = s.me[i0 - 1] if not np.isnan(s.me[i0 - 1, 0]) else s.me[i0]
        ys = [s.me[k, 1] for k in range(i0, k1 + 1) if not np.isnan(s.me[k, 1])]
        xl = s.me[k1, 0]
        rec["knock"] = {"dx_world": round(float(xl - x0), 1),
                        "dx_away": None if side is None else round(float((xl - x0) * -side), 1),
                        "up": round(float(y0 - min(ys)), 1) if ys else None,
                        "air_s": round(float(s.T[k1] - t0), 3),
                        "land_dy": round(float(s.me[k1, 1] - y0), 1),
                        "off_ledge": bool(s.me[k1, 1] - y0 > 20)}
        dxw = xl - x0
        rec["knock"]["dir_world"] = int(np.sign(dxw)) if abs(dxw) >= 3 else 0
        d = rec["knock"]["dir_world"]
        rec["knock"]["vs_mob"] = None if side is None or d == 0 else ("away" if d == -side else "toward")
        rec["knock"]["vs_facing"] = None if fac == 0 or d == 0 else ("back" if d == -fac else "forward")
        rec["knock"]["vs_move"] = None if mv is None or abs(mv) < 30 or d == 0 else (
            "against" if np.sign(mv) != d else "with")
        hd = (rec["toucher"] or {}).get("heading") or 0
        rec["knock"]["vs_mob_heading"] = None if hd == 0 or d == 0 else ("with" if hd == d else "against")
        # the peak sideways speed in the first 0.2 s
        vxs = [v for (_, tt, v) in vel(s, i0, s.at(t0 + 0.2), 0)]
        rec["knock"]["vx_peak_away"] = None if not vxs or d == 0 else round(float(max(v * d for v in vxs)), 1)
        t_stand = float(s.T[k1])
    else:
        rec["knock"] = None
        t_stand = None
    rec["t_stand"] = None if t_stand is None else round(t_stand - t0, 3)
    # HELD keys at the onset
    walk = {"left": -1, "right": 1}
    held = {"walk": s.held(t0, ["left", "right"]), "attack": s.held(t0, s.roles["attack"]),
            "jump": s.held(t0, s.roles["jump"]), "updown": s.held(t0, ["up", "down"])}
    rec["held"] = held
    hw = {}
    for k in held["walk"]:
        pr = s.press_at(k, t0)
        up = None if pr[1] is None else round(pr[1] - t0, 3)
        res = moves_way(s, t0, walk[k], within=3.0)
        hw[k] = {"up_after": up, "resume": res, "resume_before_up": res is not None and (up is None or res <= up),
                 "resume_after_stand": None if res is None or t_stand is None else round(res - (t_stand - t0), 3)}
    rec["held_walk"] = hw
    mpf = [t for t, _ in mp_falls(s)]
    if held["attack"]:
        k = held["attack"][0]
        pr = s.press_at(k, t0)
        nxt = next((t for t in mpf if t > t0 and (pr[1] is None or t <= pr[1] + 0.3)), None)
        rec["held_attack"] = {"key": k, "down_before": round(t0 - pr[0], 3),
                              "up_after": None if pr[1] is None else round(pr[1] - t0, 3),
                              "next_mp_fall": None if nxt is None else round(nxt - t0, 3)}
    else:
        rec["held_attack"] = None
    rec["swing_running"] = any(t0 - 0.6 <= t <= t0 for t in mpf)
    # ACT: key-downs after the onset
    acts = []
    for role in ("walk", "jump", "attack"):
        for k in s.roles[role]:
            for d0, d1 in s.pr.get(k, []):
                if not (t0 <= d0 <= t0 + 2.5):
                    continue
                pl = s.place(s.at(d0))
                extra = {}
                if role == "walk":
                    ok = moves_way(s, d0, walk[k], within=0.5) is not None
                    kd = (rec["knock"] or {}).get("dir_world") or 0
                    extra["vs_knock"] = None if not kd else ("with" if walk[k] == kd else "against")
                elif role == "jump":
                    # a take-off: our feet 30 px above their y at the key-down within 0.35 s (a knock rises 19 px)
                    ib = s.at(d0)
                    yb = s.me[ib, 1]
                    ok = any(not np.isnan(s.me[kk, 1]) and yb - s.me[kk, 1] >= 30
                             for kk in range(ib, s.at(d0 + 0.35) + 1))
                    extra["stand_frames_before"] = sum(1 for kk in range(max(0, ib - 3), ib + 1)
                                                       if s.place(kk) == "stand")
                else:
                    ok = any(d0 + 0.03 <= t <= d0 + 0.45 for t in mpf)
                    # inside a swing: an MP fall or another attack key-down in the 0.6 s before
                    extra["in_swing"] = any(d0 - 0.6 <= t < d0 for t in mpf) or any(
                        d0 - 0.6 <= x < d0 for x in s.downs("attack"))
                acts.append({"role": role, "key": k, "dt": round(d0 - t0, 3), "ok": bool(ok), "place": pl,
                             "hold": None if d1 is None else round(d1 - d0, 3),
                             "before_stand": t_stand is not None and d0 < t_stand, **extra})
    rec["acts"] = sorted(acts, key=lambda a: a["dt"])
    # AGAIN
    nxt = next((t for t in hits_t if t > t_hud + 0.01), None)
    rec["next_hit_dt"] = None if nxt is None else round(nxt - t_hud, 3)
    ov = overlaps(s, t0, t0 + 4.0)
    ts = sorted({t for t, _, _ in ov})
    gap = 1.5 / s.fps
    rs = runs_of(ts, gap)
    rec["overlap"] = {"frames": len(ts), "first": None if not ts else round(ts[0] - t0, 3),
                      "last": None if not ts else round(ts[-1] - t0, 3),
                      "runs": [(round(a - t0, 3), round(b - t0 + 1 / s.fps, 3)) for a, b in rs],
                      "ids": sorted({str(m) for _, m, _ in ov})}
    # CAST
    ct = [t for t, _ in casts]
    j = bisect.bisect_right(ct, t0)
    rec["cast_prev_dt"] = None if j == 0 else round(t0 - ct[j - 1], 3)
    rec["cast_next_dt"] = None if j >= len(ct) else round(ct[j] - t0, 3)
    rec["cast_next_how"] = None if j >= len(ct) else casts[j][1]
    # THROUGH
    rec["through"] = [(round(t - t0, 3), mid, kind, d) for t, mid, kind, d in through(s, t0, t0 + 2.5)]
    return rec


def source_rows(name):
    s = L.source(name)
    hits, mis, costs = L.hits_of(s)
    casts, lag = casts_of(s)
    ht = [h["t"] for h in hits]
    rows = [record(s, h, ht, casts, lag) for h in hits]
    # the next hit's own onset (or its HUD time less this source's median lag), from this hit's onset
    lags = [r["lag"] for r in rows if r["lag"] is not None]
    ml = float(np.median(lags)) if lags else 0.45
    for a, b in zip(rows, rows[1:]):
        ta = a["t_hud"] - (a["lag"] if a["lag"] is not None else ml)
        tb = b["t_hud"] - (b["lag"] if b["lag"] is not None else ml)
        a["next_onset_dt"] = round(tb - ta, 3)
        a["next_onset_exact"] = a["lag"] is not None and b["lag"] is not None
    if rows:
        rows[-1]["next_onset_dt"], rows[-1]["next_onset_exact"] = None, False
    ct = np.array([t for t, _ in casts])
    gaps = np.diff(ct) if len(ct) > 1 else np.array([])
    meta = {"src": name, "cap": s.cap, "who": L.who(name), "char": L.char(name), "minutes": round((s.T[-1] - s.T[0]) / 60, 2),
            "hits": len(hits), "misreads": len(mis), "costs": len(costs), "casts": len(casts),
            "cast_mp_lag": round(lag, 3), "cast_gaps": L.q(gaps[gaps < 5.0].tolist()) if len(gaps) else None,
            "cast_gaps_all": [round(float(g), 3) for g in gaps]}
    return meta, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="*")
    a = ap.parse_args()
    names = a.src or list(L.USER) + list(L.BOT)
    out = {"sources": [], "hits": []}
    for nm in names:
        meta, rows = source_rows(nm)
        out["sources"].append(meta)
        out["hits"] += rows
        for r in rows:
            k = r["knock"] or {}
            tc = r["toucher"] or {}
            print(f"{nm:11} {r['t_hud']:8.2f} lag {r['lag']!s:6} {('-' if not r['onset'] else r['onset']['how']):4} "
                  f"pl {r['place_at_onset']!s:5} side {r['side']!s:3} fac {r['facing']:2} mv {r['move_vx_before']!s:7} "
                  f"dx {k.get('dx_away')!s:6} up {k.get('up')!s:5} air {k.get('air_s')!s:6} {k.get('vs_mob')!s:6} "
                  f"{k.get('vs_facing')!s:7} gap {tc.get('gap')!s:5} next {r['next_hit_dt']!s:7} "
                  f"held {r['held']['walk']}{r['held']['attack']}{r['held']['jump']}", flush=True)
    p = L.out_path("hits.json")
    p.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
