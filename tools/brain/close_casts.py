"""PLAN-utility 2b-1: EVERY CAST of the user's close-range recording (close_lib.CAP), one row each, with its kind, the
geometry at the star's release, the tracker's reaction and WHAT THE FRAMES SHOW. No GPU; reads the kept replay
(capload.Cap), events.py's run over it (close_events.py) and the drawn lines (close_look.py).

    python tools/brain/close_casts.py            -> OUT/casts.json (one row a cast), OUT/numbers.json (the tracked lines)

A CAST = every attack (Lucky Seven, `space`) key-down, and every held key's re-cast events.py confirmed by its MP step.
  mp        the MP step of the cast's cost (8; 7..9) within 0.45 s after the key-down (capload.Cap.step), and events.py's
            own confirmation (how = key / held / server; None = no cast confirmed: no MP step)
  facing f  the side of the last left / right key-down before the attack key-down (the keys say; +1 right)
  kind      held (events.py's held re-cast) / ground (no jump key-down 0.35 s before .. 0.30 s after) / chord-attack-
            first (the jump key-down 0.01-0.30 s AFTER the attack's) / a jump-shot (the jump key-down up to 0.35 s
            before): "jump no take-off" when our feet never rose 12 px within 0.4 s after the jump key; else by our
            feet's x from the take-off to the landing against f: |dx| < 20 px "jump in place", forward "jump moving",
            away "jump backward"
  release   key-down + LAG (0.125 s = the run's own `us.cast_lag_s` from events.py's measure; the facts' 0.15). There:
            our feet (x, y) and our HEIGHT above the floor we left (close_lib / threat_lib floor rule)
  geometry  every live mob (shadow tracker: live / hit / tentative) at the release frame: cx = its centre in front of
            us (px, + = in front by f); its body = x + the kind's body_box (registry; not mirrored); EDGE GAP g = from our
            x to the body's nearer edge, signed: > 0 its body all in front, 0 our x inside its body, < 0 all behind;
            overlap = the width shared by its body and ours ([x - OUR_HALF, x + OUR_HALF], OUR_HALF 15 px); feet_dy = its
            feet - ours (y down: + below us); top_up = how far its top is ABOVE our feet (+ above); star_over = the
            star's line (our feet - STAR_H 30 px, the hand) above the mob's top (+ = the line passes over its top)
  target    the mob events.py gave a witness of this cast; else the nearest by |edge gap| with feet_dy within
            -160..+200 ("nearest", the shot's mob in this one-mob-at-a-time recording)
  tracker   events.py's witnesses of this cast (verdict us) and any witness on the target 0.15-1.3 s after the key-down
WHAT THE FRAMES SHOW (close_look.py's lines, tracked here): a TRACK = one drawn line followed frame to frame (its centre
  within 14 px sideways, its top moving -8..+3 px a frame); kept with >= 4 frames. Its BIRTH = its first frame; its
  WIDTH = the widest frame (a line is partly lost as it fades). A red track is given to a cast when its birth is 0.25-1.0 s
  after the key-down (the flight line 0.455 s + 1.36 ms a px; the next cast's window starts at its own key-down + 0.25:
  the nearest predicted birth within TOL wins: a punch's number at PUNCH_S 0.36 s, a throw's first line on the flight
  line, its second FLIGHT_B 0.12 s later) and born over a mob's head: its centre within 45 px of the mob's centre on
  screen, its bottom BORN_A 40-66 px above the mob's top (the first line) or BORN_B 70-98 px (the second, stacked).
  MISS = a red track MISS_W (80) px wide or more: the drawn MISS is 89-91 px (the violet one over us, 65 seen); a
  critical number with its burst is 55-64 px. No red MISS was found in the recording.
  The violet tracks (`hurt`) are a mob's touch on us: digits = damage, the 91-px MISS = we evaded (centred on our x,
  70 px above our feet, 0 px off on 72 of 78) - never our attack's.
NUMBERS FOUND (2026-12-13): 229 casts - hit 120, over 74, punch 28, nothing-np 7, miss 0. By-eye checks
  (close_sheet.py check, 10 a class, seed 7): hit 10 / 10 right, over 10 / 10 right (no red number on the target).
  OUTCOME of a cast:
    hit       a red number given to it          miss   only a red MISS given to it (both lines MISS)
    punch     no MP step and a red number       nothing-np   no MP step and nothing drawn
    over      an MP step (a thrown star) and nothing drawn near any mob (a star seen flying over / past: by eye)
  `lines` = the given tracks' kinds in order (e.g. ["num", "MISS"]: one star hit, one missed).
"""
import bisect
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402

LAG = 0.125
OUR_HALF, STAR_H = 15.0, 30.0
COST = 8
MISS_W = 80
FLIGHT = (0.455, 0.00136)
FLIGHT_B, PUNCH_S, TOL = 0.12, 0.36, 0.16
BORN_A, BORN_B = (-66.0, -40.0), (-98.0, -70.0)
LIVE = ("live", "hit", "tentative")


def load():
    L.patch()
    from capload import Cap
    import oldpickle
    cp = Cap(L.CAP)
    ev = oldpickle.loads((L.OUT / f"{L.CAP.replace('#', '_')}_events.pkl").read_bytes())
    lines = pickle.loads((L.OUT / f"{L.CAP.replace('#', '_')}_lines.pkl").read_bytes())
    return cp, ev, lines


def tracks(lines, colour="red"):
    """Follow each drawn line from frame to frame (the module's text) -> [track dict]."""
    live, done = [], []
    for n, t, ls in lines:
        cur = [l for l in (ls or []) if l[0] == colour]
        nxt = []
        used = set()
        for tr in live:
            lx = tr["last"]
            best = None
            for j, l in enumerate(cur):
                if j in used:
                    continue
                cx, lcx = (l[1] + l[3]) / 2, (lx[1] + lx[3]) / 2
                dy = l[2] - lx[2]
                if abs(cx - lcx) <= 14 and -8 <= dy <= 3:
                    d = abs(cx - lcx) + abs(dy)
                    if best is None or d < best[0]:
                        best = (d, j)
            if best is not None:
                j = best[1]
                used.add(j)
                l = cur[j]
                tr["last"], tr["n"], tr["t1"] = l, tr["n"] + 1, t
                tr["w"] = max(tr["w"], l[3] - l[1])
                tr["g"] = max(tr["g"], l[5])
                tr["h"] = max(tr["h"], l[4] - l[2])
                tr["miss_frames"] = 0
                nxt.append(tr)
            else:
                tr["miss_frames"] += 1
                (nxt if tr["miss_frames"] <= 2 else done).append(tr)
        for j, l in enumerate(cur):
            if j not in used:
                nxt.append({"t0": t, "n0": n, "first": l, "last": l, "n": 1, "t1": t, "w": l[3] - l[1],
                            "h": l[4] - l[2], "g": l[5], "miss_frames": 0, "colour": colour})
        live = nxt
    done += live
    out = [tr for tr in done if tr["n"] >= 4]
    for tr in out:
        f = tr["first"]
        tr["box0"] = [int(v) for v in f[1:5]]
        tr.pop("first"), tr.pop("last"), tr.pop("miss_frames")
    return sorted(out, key=lambda r: r["t0"])


def main():
    cp, ev, lines = load()
    reg = L.registry()
    T, me, place = cp.T, cp.me, cp.place
    keys = cp.keys
    jump_k = cp.profile.roles()["jump"]
    att_k = "space"
    downs = sorted(e["t"] for e in keys if e["key"] == att_k and e["down"])
    jd = sorted(e["t"] for e in keys if e["key"] == jump_k and e["down"])
    W = sorted((e["t"], e["key"]) for e in keys if e["key"] in ("left", "right") and e["down"])
    wt = [w[0] for w in W]
    casts = ev["casts"]
    by_t = {round(c.t, 4): c for c in casts}
    wit = ev["witnesses"]

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][1] == "right" else -1) if j >= 0 else 0

    def us_at(t, win=0.12):
        i = cp.at(t)
        for d in range(0, 12):
            for k in (i - d, i + d):
                if 0 <= k < cp.n and abs(T[k] - t) <= win and not np.isnan(me[k, 0]):
                    return k, float(me[k, 0]), float(me[k, 1])
        return i, None, None

    def floor_y(i):
        k = i
        while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
            k -= 1
        return me[k, 1] if place[k] == cp.STAND and not np.isnan(me[k, 1]) else me[i, 1]

    rows = []
    items = [(t, by_t.get(round(t, 4))) for t in downs]
    seen_t = {round(t, 4) for t in downs}
    items += [(c.t, c) for c in casts if round(c.t, 4) not in seen_t]
    items.sort(key=lambda z: z[0])
    names = {6: "Stump", 11: "Dark Stump", 5: "Red Snail", 2: "Snail", 3: "Blue Snail"}
    for t, c in items:
        r = {"t": round(t, 4), "how": c.how if c else None}
        st = cp.step(cp.mp, t, 0.45, -1)
        r["mp_step"] = [st[0], round(st[1], 3)] if st else None
        r["mp_cast"] = bool(st and COST - 1 <= st[0] <= COST + 1) or bool(c)
        f = facing(t)
        r["f"] = f
        # kind
        j = bisect.bisect_left(jd, t - 0.35)
        tj = jd[j] if j < len(jd) and jd[j] <= t + 0.30 else None
        r["tj"] = round(tj - t, 3) if tj is not None else None
        i0, x0, y0 = us_at(t)
        fy = floor_y(i0) if x0 is not None else None
        if c is not None and c.how == "held":
            kind = "held"
        elif tj is None:
            kind = "ground"
        elif tj > t:
            kind = "chord-attack-first"
        else:
            ia, xa, ya = us_at(tj)
            rise = 0.0
            k = cp.at(tj)
            while k < cp.n and T[k] <= tj + 0.4:
                if not np.isnan(me[k, 1]) and ya is not None:
                    rise = max(rise, ya - me[k, 1])
                k += 1
            if ya is None or rise < 12:
                kind = "jump no take-off"
            else:
                k = cp.at(tj + 0.2)
                while k < cp.n - 1 and place[k] != cp.STAND and T[k] - tj < 1.5:
                    k += 1
                xl = me[k, 0]
                dxm = (xl - xa) * f if not np.isnan(xl) else 0.0
                r["jump_dx"] = round(float(dxm), 1)
                kind = "jump in place" if abs(dxm) < 20 else "jump moving" if dxm > 0 else "jump backward"
        r["kind"] = kind
        # geometry at the release
        tr_ = t + LAG
        ir, xr, yr = us_at(tr_)
        r["us"] = [xr, yr] if xr is not None else None
        r["height"] = round(float(fy - yr), 1) if (xr is not None and fy is not None and not np.isnan(fy)) else None
        ms = []
        if xr is not None:
            for m in cp.mobs[ir]:
                if m[5] not in LIVE:
                    continue
                b = L.body(reg, m[1])
                lo, hi = sorted(((m[2] + b[0] - xr) * f, (m[2] + b[2] - xr) * f))
                g = lo if lo > 0 else hi if hi < 0 else 0.0
                ov = max(0.0, min(m[2] + b[2], xr + OUR_HALF) - max(m[2] + b[0], xr - OUR_HALF))
                ms.append({"id": m[0], "kind": names.get(m[1], str(m[1])), "kid": m[1], "x": m[2], "y": m[3],
                           "cx": round((m[2] - xr) * f, 1), "gap": round(g, 1), "near": round(lo, 1),
                           "far": round(hi, 1), "overlap": round(ov, 1), "feet_dy": round(m[3] - yr, 1),
                           "top_up": round(yr - (m[3] + b[1]), 1),
                           "star_over": round((m[3] + b[1]) - (yr - STAR_H), 1), "state": m[5]})
        ms.sort(key=lambda z: abs(z["gap"]))
        r["mobs"] = ms[:4]
        r["mobs_all"] = ms
        # tracker
        mine = [(w[0], w[1]) for w in wit if w[2] is not None and abs(w[2].t - t) < 1e-3]
        r["witness"] = [[w.kind, w.id, round(w.t - t, 3), v] for w, v in mine]
        tid = next((w.id for w, v in mine if v == "us"), None) or (mine[0][0].id if mine else None)
        tgt = next((m for m in ms if m["id"] == tid), None) if tid is not None else None
        r["target_how"] = "witness" if tgt else None
        if tgt is None:
            cand = [m for m in ms if -160 <= m["feet_dy"] <= 200]
            tgt = cand[0] if cand else None
            r["target_how"] = "nearest" if tgt else None
        r["target"] = tgt
        if tgt is not None:
            r["any_witness"] = sorted({w[0].kind for w in wit if w[0].id == tgt["id"] and 0.15 <= w[0].t - t <= 1.3})
        rows.append(r)

    # the drawn numbers: tracks and their owners
    trs = tracks(lines, "red")
    vio = tracks(lines, "violet")
    cam = cp.cam
    for tr in trs:
        i = cp.at(tr["t0"])
        bx = tr["box0"]
        cx, bot = (bx[0] + bx[2]) / 2, bx[3]
        best = None
        for m in cp.mobs[i]:
            if m[5] not in LIVE + ("dying",):
                continue
            b = L.body(reg, m[1])
            sx, top = m[2] - cam[i, 0], m[3] + b[1] - cam[i, 1]
            rel = bot - top
            line = "A" if BORN_A[0] <= rel <= BORN_A[1] else "B" if BORN_B[0] <= rel <= BORN_B[1] else None
            if abs(cx - sx) <= 45 and line:
                d = abs(cx - sx)
                if best is None or d < best[0]:
                    best = (d, m[0], line, round(rel, 1))
        tr["mob"], tr["line"], tr["rel"] = (best[1], best[2], best[3]) if best else (None, None, None)
        tr["miss"] = tr["w"] >= MISS_W
        tr["cast"] = None
        if tr["mob"] is None:
            continue
        # its cast: the nearest predicted birth among casts 0.25-1.05 s before (a punch: PUNCH_S; a throw: the
        # flight line at that mob's distance; line B FLIGHT_B later)
        bc = None
        for k, r in enumerate(rows):
            dt = tr["t0"] - r["t"]
            if not 0.25 <= dt <= 1.05:
                continue
            mm = next((m for m in r["mobs_all"] if m["id"] == tr["mob"]), None)
            dx = abs(mm["cx"]) if mm else 0.0
            pred = (FLIGHT[0] + FLIGHT[1] * dx) if r["mp_cast"] else PUNCH_S
            pred += FLIGHT_B if tr["line"] == "B" else 0.0
            if abs(dt - pred) <= TOL and (bc is None or abs(dt - pred) < bc[0]):
                bc = (abs(dt - pred), k)
        tr["cast"] = rows[bc[1]]["t"] if bc else None
    byc = {}
    for tr in trs:
        if tr["cast"] is not None:
            byc.setdefault(tr["cast"], []).append(tr)
    for r in rows:
        mine = sorted(byc.get(r["t"], []), key=lambda z: z["t0"])
        r["lines"] = [["MISS" if z["miss"] else "num", round(z["t0"] - r["t"], 3), z["mob"], z["w"], z["box0"]]
                      for z in mine]
        on_mob = [z for z in mine if z["mob"] is not None]
        nums = [z for z in on_mob if not z["miss"]]
        miss = [z for z in on_mob if z["miss"]]
        thrown = r["mp_cast"]
        if nums:
            r["outcome"] = "hit" if thrown else "punch"
        elif miss:
            r["outcome"] = "miss" if thrown else "punch-miss"
        else:
            r["outcome"] = "over" if thrown else "nothing-np"
        r["outcome_mob"] = (nums or miss)[0]["mob"] if (nums or miss) else None
        r["hurt"] = [round(z["t0"] - r["t"], 3) for z in vio if 0 <= z["t0"] - r["t"] <= 1.0]
    for r in rows:
        r.pop("mobs_all", None)
    out = {"cap": L.CAP, "lag": LAG, "miss_w": MISS_W, "n": len(rows), "casts": rows}
    (L.OUT / "casts.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    (L.OUT / "numbers.json").write_text(json.dumps({"red": trs, "violet": vio}, indent=1, default=float),
                                        encoding="utf-8")
    print(f"{len(rows)} casts; kinds {Counter(r['kind'] for r in rows)}")
    print(f"outcomes {Counter(r['outcome'] for r in rows)}")
    print(f"red tracks {len(trs)} (given to a cast {sum(1 for z in trs if z['cast'] is not None)}, on a mob "
          f"{sum(1 for z in trs if z['mob'] is not None)}); widths {sorted(Counter(z['w'] for z in trs).items())}")


if __name__ == "__main__":
    main()
