"""PLAN-damage D-6 part (E), measurement: `Combat.arc`'s touch forecast for a JUMP OVER A STUMP with the mob held
still (as built), moved as it really moved, and moved by forecasts a brain could make at the decision - beside what
happened. And, on the whole capture: how predictable a Stump's walk is over a jump's 0.5-0.7 s from what is seen
before. Reads stored files only (the kept replay, keys.jsonl, D-5's crossings.json); no GPU, no game, nothing pressed.
Writes only into OUT (an existing file is never overwritten - the run stops instead).

    python tools/brain/damage_d6_arc.py jumps   -> OUT/jumps.json, OUT/jumps.txt     (the 12 + the 1 NEAR of D-5)
    python tools/brain/damage_d6_arc.py walks   -> OUT/walks.json, OUT/walks.txt     (every tracked Stump's walk)

CAP = 20261218_001422_1#0 (JenkinsJob2, Perion Street Corner). OUT = CORPUS/work/utility-plan/damage/d6/arc.
IN  = CORPUS/work/utility-plan/damage/d5/cross/crossings.json (tools/brain/damage_d5_cross.py find).

DEFINITIONS
  JUMP        D-5's: take-off i0 = the last frame before the tracker's place turns "air" after the `shift` key-down, the
              landing i1 = the first "stand" frame after it. Our take-off x0 = the kept replay's feet x at i0; v = our x speed
              over the 0.10 s before i0 (D-5's SPEED), side = the landing's side.
  OUR PATH    `Combat.arc`'s, as built: x(t) = x0 + side v t, y(t) = surface(x0) - (up t - g t^2 / 2), up / g = the arena's
              JenkinsJob2 registry (548.5 px/s, 1947 px/s^2); t in [0, secs], secs = arc's own landing time (it solves the
              surface at the landing). Sampled every 1 ms here (arc itself takes the curve's ends of the body's span:
              checked equal for the still mob).
  TOUCH (the brain's rule, `Combat._cross`): BODY = clear < 0, clear = min over the path's moments whose x is inside the
              mob's body span [mx(t) + left, mx(t) + right] of (my(t) + top - y(t)) (registry `mob.<kind>.body_box`:
              -31, -51, +31 for Stump and Dark Stump); LAND = |land x - mx(at the landing)| <= r, r = `_survivors`' =
              the body's wider half (`situation._body`: max(-left, right) = 31) + the style's `touch_px` (20) = 51 px.
              Forecast touch = BODY or LAND.
  MOB MODELS  mx(t), my(t) for t from the take-off:
    A  frozen          the mob where it is at the take-off frame (arc as built).
    B  real            its tracked x, y each frame (linear between frames).
    B' real + our real our tracked feet instead of the arc's path (D-5's `clear`, `land_dx_now`).
    C1 vx 0.25 s       the tracker's own speed rule (`Track.vx_s` 0.25: newest minus oldest SEEN sighting within 0.25 s,
                       at least 0.05 s apart) at the take-off frame, held over the air.
    C2 vx 0.5 s        the same over 0.5 s.
    C3 kind x facing   the registry's `mob.<kind>.speed` toward its recorded facing at the take-off frame.
    C1k / C3k          C1 / C3 computed at the jump KEY-DOWN (a decision no later than the key), extrapolated from the
                       mob's x there over (take-off - key) + the air.
              In C the mob's y = its chain's surface at the moved x (graph.surface_y of its node), else held.
  PRIOR       a touch shown on us (the same HUD / purple rules) in [take-off - 3.0, take-off - 0.2) s: HC's client
              cannot be hit again for 2 s after a hit shown (docs/game_rules.md B3; Classic World's own number: not known).
  HAPPENED    touched = a HUD HP fall or a purple text event in [take-off - 0.2, landing + 0.6] s (D-5's json: `hud`,
              `purple`); clean = neither.
WALKS (the predictability): every 0.10 s on the capture, every Stump / Dark Stump track that is SEEN (src "acq") at the
  decision moment t, whose state is "live" from t - 0.5 to t + H, seen at least 60 % of the frames over that window
  (no "hit" / "dying" inside: a knock-back is not a walk). H = 0.5, 0.6, 0.7 s. Actual displacement d = x(t + H) - x(t);
  each model's forecast (0 / C1 / C2 / C3) -> error = d - forecast, px. Its motion over H is classed by the tracked x every
  0.05 s: KEPT (speed over each 0.1 s step >= 40 % of its kind's speed, the sign of the first one), TURNED (a step at that
  speed against the first one's sign), STOPPED (a 0.2 s stretch moving < 10 px), else MIXED. TOWARD US = the sign of
  vx (C2) equals the sign of (our x - its x), our feet within 300 px.
"""
import argparse
import glob
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("BRAIN_NOCACHE", "1")
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import damage_d5_cross as d5  # noqa: E402  (its sys.path: tests/, tools/perc)
from neuro.config import corpus_root  # noqa: E402

CAP = d5.CAP
OUT = corpus_root() / "work" / "utility-plan" / "damage" / "d6" / "arc"
IN = corpus_root() / "work" / "utility-plan" / "damage" / "d5" / "cross" / "crossings.json"
STUMPS = (6, 11)
DT = 0.001
PRIOR_S = 3.0


def write(name, text):
    p = OUT / name
    if p.exists():
        raise SystemExit(f"{p} exists: nothing is overwritten")
    OUT.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def raw_mobs(cap):
    """per frame {id: (x, y, node, state, facing +-1, seen)} from the kept replay's shadow records (facing and the
    sighting are not in capload's arrays)."""
    files = sorted(glob.glob(str(corpus_root() / "work" / cap / "track" / "rows_*.pkl")))
    out = []
    for f in files:
        with open(f, "rb") as fh:
            rows = pickle.load(fh)
        for r in rows:
            out.append({m["id"]: (float(m["x"]), float(m["y"]), m.get("node"), m["state"],
                                  1 if m.get("facing") == "right" else -1, m.get("src") == "acq", int(m["mob"]))
                        for m in (r.get("shadow") or [])})
        del rows
    return out


def vx_rule(T, raw, mid, i, span, min_s=0.05):
    """the tracker's speed rule: newest minus oldest SEEN sighting within `span` s before frame i."""
    pts = []
    k = i
    while k >= 0 and T[i] - T[k] <= span:
        m = raw[k].get(mid)
        if m is not None and m[5]:
            pts.append((T[k], m[0]))
        k -= 1
    if len(pts) < 2 or pts[0][0] - pts[-1][0] < min_s:
        return 0.0
    return (pts[0][1] - pts[-1][1]) / (pts[0][0] - pts[-1][0])


def mob_track(T, raw, mid, i0, i1):
    ts, xs, ys = [], [], []
    for q in range(max(0, i0 - 5), min(len(T), i1 + 40)):
        m = raw[q].get(mid)
        if m is not None:
            ts.append(T[q] - T[i0]), xs.append(m[0]), ys.append(m[1])
    return np.array(ts), np.array(xs), np.array(ys)


def judge(path_t, px, py, land_x, t_land, mxf, myf, body, r):
    """(clear or None, land distance signed past the mob's centre along side is computed by the caller, touch parts)."""
    left, top, right = body
    mx, my = mxf(path_t), myf(path_t)
    ins = (px >= mx + left) & (px <= mx + right)
    clear = float(np.min((my + top - py)[ins])) if ins.any() else None
    mxl = float(mxf(np.array([t_land]))[0])
    return clear, land_x - mxl


def edges(path_t, px, py, mxf, myf, top, side):
    """(near, far): where along SIDE from the mob's centre (px; + = past it) our feet rise above the body's top before
    the apex (near) and fall below it after (far). None: never below on that side within the path."""
    mx, my = mxf(path_t), myf(path_t)
    along = (px - mx) * side
    below = py > my + top
    k = int(np.argmin(py))
    up_, dn = np.flatnonzero(below[:k]), np.flatnonzero(below[k:]) + k
    return (round(float(along[up_].max()), 1) if len(up_) else None,
            round(float(along[dn].min()), 1) if len(dn) else None)


def jumps(a):
    d = d5.Data(a.cap)
    raw = raw_mobs(a.cap)
    js = json.loads(IN.read_text(encoding="utf-8"))
    f, T, g = d.f, d.T, d.graph
    up, grav = f.jump_speed, f.gravity
    r_touch = d.combat.st["touch_px"]
    rows = []
    import frames as fr
    clip = fr.clip(a.cap, tool="damage_d6_arc.py")
    allrows = clip.frames()
    rt = np.array([q[2] for q in allrows])
    for tag, lst in (("slope", js["crossings"]), ("flat", js["flat"]), ("near", js["near"])):
        for c in lst:
            i0, i1, mid, kind, side = c["i0"], c["i1"], c["mob"], c["kind"], c["side"]
            x0, v = c["x_off"], abs(c["speed"])
            body = d.body(kind)
            r = max(-body[0], body[2]) + r_touch
            node = c["node"]
            m0 = raw[i0][mid]
            mx0, my0, mnode, facing = m0[0], m0[1], m0[2], m0[4]
            fl = d.ter.under(x0, c["y_off"])[0]
            land_a, secs_a, clear_a = d5.forecast(d, [x0], side, [v], node, mx0, my0, kind,
                                                  float(fl) if fl is not None else c["y_off"])
            secs = float(secs_a[0])
            y0 = float(np.asarray(g.surface_y([int(node)], [x0]), float)[0])
            if np.isnan(y0):
                y0 = float(fl) if fl is not None else c["y_off"]
            pt = np.arange(0.0, secs + DT / 2, DT)
            px = x0 + side * v * pt
            py = y0 - (up * pt - grav * pt * pt / 2)
            land_x = float(land_a[0])

            def surf(xs, nd=mnode, yy=my0):
                if nd is None:
                    return np.full(len(xs), yy)
                ys = np.asarray(g.surface_y([int(nd)] * len(xs), np.asarray(xs, float)), float)
                return np.where(np.isnan(ys), yy, ys)
            tt, tx, ty = mob_track(T, raw, mid, i0, i1)
            k_key = d.at(c["t_key"])
            mk = raw[k_key].get(mid) or m0
            lead_k = float(T[i0] - T[k_key])
            sp = d.ar.reg.get(f"mob.{kind}.speed")
            vx = {"C1": vx_rule(T, raw, mid, i0, 0.25), "C2": vx_rule(T, raw, mid, i0, 0.5), "C3": facing * float(sp),
                  "C1k": vx_rule(T, raw, mid, k_key, 0.25), "C3k": mk[4] * float(sp)}
            models = {
                "A": (lambda t: np.full(len(np.atleast_1d(t)), mx0), lambda t: np.full(len(np.atleast_1d(t)), my0)),
                "B": (lambda t: np.interp(t, tt, tx), lambda t: np.interp(t, tt, ty)),
            }
            for k_, vv in vx.items():
                if k_.endswith("k"):
                    xs0, off = mk[0], lead_k
                else:
                    xs0, off = mx0, 0.0
                models[k_] = ((lambda t, a0=xs0, b=vv, o=off: a0 + b * (np.atleast_1d(t) + o)),
                              (lambda t, a0=xs0, b=vv, o=off: surf(a0 + b * (np.atleast_1d(t) + o))))
            res = {}
            for name, (mxf, myf) in models.items():
                clear, dl = judge(pt, px, py, land_x, secs, mxf, myf, body, r)
                res[name] = {"clear": None if clear is None else round(clear, 1), "land_past": round(dl * side, 1),
                             "body": clear is not None and clear < 0, "land": abs(dl) <= r}
                res[name]["touch"] = res[name]["body"] or res[name]["land"]
                res[name]["near"], res[name]["far"] = edges(pt, px, py, mxf, myf, body[1], side)
            # B': our tracked feet + the real mob (D-5)
            res["B'"] = {"clear": c["clear"], "land_past": c["land_dx_now"], "body": c["clear"] is not None and c["clear"] < 0,
                         "land": abs(c["land_dx_now"]) <= r}
            res["B'"]["touch"] = res["B'"]["body"] or res["B'"]["land"]
            qq = [q for q in range(i0, i1 + 1) if not np.isnan(d.me[q, 0]) and raw[q].get(mid) is not None]
            rt_ = np.array([T[q] - T[i0] for q in qq])
            res["B'"]["near"], res["B'"]["far"] = edges(
                rt_, np.array([d.me[q, 0] for q in qq]), np.array([d.me[q, 1] for q in qq]),
                lambda t: np.interp(t, tt, tx), lambda t: np.interp(t, tt, ty), body[1], side)
            # A's sampled clearance against arc's own
            happened = bool(c["hud"] or c["purple"])
            # PRIOR: a touch shown on us in the PRIOR_S before the window D-5 graded (HC's 2 s "cannot be hit again",
            # docs/game_rules.md B3) - the same HUD and purple rules
            ta = float(T[i0]) - PRIOR_S
            pev, _ = d5.purple_events(d, ta, float(T[i0]) - 0.2, clip, rt, allrows)
            phud = [h["t"] for h in d.hits if ta <= h["t"] < float(T[i0]) - 0.2]
            prior = sorted([e["t"] for e in pev] + phud)
            t_touch = sorted([h["t"] for h in c["hud"]] + [p["t"] for p in c["purple"]])
            # when (relative to take-off) did our feet's x pass the real mob's centre, and the gap to the touch's text
            mvd = float(np.interp(secs, tt, tx) - mx0) * side
            rows.append({
                "tag": tag, "t_key": c["t_key"], "mob": mid, "kind": kind, "side": side, "v": v, "off_dx": c["off_dx"],
                "air_tracked": c["air_s"], "air_arc": round(secs, 3), "arc_clear_built": c["arc_user"]["clear"],
                "mob_vx": {k_: round(vv, 1) for k_, vv in vx.items()}, "facing_toward_us": facing == -side,
                "mob_moved_in_air_arc": round(mvd, 1), "key_to_takeoff": round(lead_k, 3),
                "happened": "touched" if happened else "clean",
                "touch_t_rel": [round(t - float(T[i0]), 3) for t in t_touch],
                "prior_touch_rel": [round(t - float(T[i0]), 3) for t in prior], "land_t_rel": round(float(T[i1] - T[i0]), 3),
                "models": res})
    order = ["A", "B", "B'", "C1", "C2", "C3", "C1k", "C3k"]
    lines = [f"{a.cap}: D-5's jumps over a Stump; r = 31 + touch_px {r_touch} = {31 + r_touch} px; forecast touch = "
             "BODY (clear < 0) or LAND (|land - mob x| <= r)", ""]
    hdr = f"{'tag':5} {'t_key':>7} {'mob':>4} {'v':>4} {'off':>4} {'vxC1':>6} {'vxC2':>6} {'vxC3':>6} {'moved':>6} {'what':8} | " + \
        " | ".join(f"{m:^16}" for m in order)
    lines.append(hdr)
    for w in rows:
        cells = []
        for m in order:
            q = w["models"][m]
            cl = "  -  " if q["clear"] is None else f"{q['clear']:+5.0f}"
            p = ("B" if q["body"] else "-") + ("L" if q["land"] else "-")
            ok = "ok" if q["touch"] == (w["happened"] == "touched") else "XX"
            cells.append(f"{cl} {q['land_past']:+4.0f} {p} {ok}")
        lines.append(f"{w['tag']:5} {w['t_key']:7.2f} {w['mob']:4d} {w['v']:4.0f} {w['off_dx']:+4.0f} {w['mob_vx']['C1']:+6.0f} "
                     f"{w['mob_vx']['C2']:+6.0f} {w['mob_vx']['C3']:+6.0f} {w['mob_moved_in_air_arc']:+6.0f} {w['happened']:8} | "
                     + " | ".join(cells))
    lines += ["", "cells: clear (px, - = never over the body) | land past the mob's centre along side (px) | B body / L land | "
              "ok = forecast agrees with what happened", ""]
    graded = [w for w in rows if w["tag"] != "near"]
    for m in order:
        agree = sum(1 for w in graded if w["models"][m]["touch"] == (w["happened"] == "touched"))
        body = sum(1 for w in graded if w["models"][m]["body"])
        land = sum(1 for w in graded if w["models"][m]["land"])
        lines.append(f"model {m:4}: agrees {agree} of {len(graded)}; BODY touch forecast in {body}, LAND touch in {land}")
    lines += ["", "EDGES (along side from the mob's centre, px): near = where the feet rise above the body's top, far = where "
              "they fall below it again; the body spans -31..+31"]
    lines.append(f"{'tag':5} {'t_key':>7} {'what':8} {'prior':>6} | " + " | ".join(f"{m:^11}" for m in order))
    for w in rows:
        pr = f"{w['prior_touch_rel'][-1]:+.2f}" if w["prior_touch_rel"] else "-"
        cells = []
        for m in order:
            q = w["models"][m]
            cells.append(("  -  " if q["near"] is None else f"{q['near']:+5.0f}") + " " +
                         ("  -  " if q["far"] is None else f"{q['far']:+5.0f}"))
        lines.append(f"{w['tag']:5} {w['t_key']:7.2f} {w['happened']:8} {pr:>6} | " + " | ".join(cells))
    lines += ["(prior = the last touch shown on us before the take-off, s; - none in 3 s)", "",
              "SCAN (descriptive, not a fit): agreement of 12 when touch = the feet below the body's top within w px of "
              "its centre (near >= -w or far <= w), no LAND term; 'all' = every jump, 'no prior' = the jumps with a touch "
              "shown in the 1.5 s before the take-off left out (n in brackets)"]
    for m in order:
        for lab, sel in (("all", lambda w: True), ("no prior", lambda w: not any(t >= -1.5 for t in w["prior_touch_rel"]))):
            ws = [w for w in graded if sel(w)]
            agr = []
            for wpx in range(0, 41):
                agr.append(sum(1 for w in ws if ((w["models"][m]["near"] is not None and w["models"][m]["near"] >= -wpx) or
                                                 (w["models"][m]["far"] is not None and w["models"][m]["far"] <= wpx))
                               == (w["happened"] == "touched")))
            best = max(agr)
            span = [k for k, v in enumerate(agr) if v == best]
            lines.append(f"  {m:4} {lab:8} (n {len(ws):2d}): at w 31 {agr[31]}; best {best} for w {span[0]}..{span[-1]}")
    lines += ["", "touch times relative to the take-off (HUD / purple), landing time:"]
    for w in rows:
        lines.append(f"  {w['tag']} {w['t_key']:.2f} {w['happened']}: touch {w['touch_t_rel']} landing {w['land_t_rel']}; "
                     f"key->take-off {w['key_to_takeoff']} s; facing toward us at take-off {w['facing_toward_us']}; "
                     f"touches shown in the {PRIOR_S} s before (take-off - 0.2 s) {w['prior_touch_rel']}")
    write("jumps.json", json.dumps({"cap": a.cap, "r": 31 + r_touch, "rows": rows}, indent=1))
    p = write("jumps.txt", "\n".join(lines) + "\n")
    print("\n".join(lines))
    print("->", p)


def walks(a):
    d = d5.Data(a.cap)
    raw = raw_mobs(a.cap)
    T, me = d.T, d.me
    n = len(T)
    sp = {k: float(d.ar.reg.get(f"mob.{k}.speed")) for k in STUMPS}
    ids = sorted({mid for fr in raw for mid, m in fr.items() if m[6] in STUMPS})
    out = {H: [] for H in (0.5, 0.6, 0.7)}
    toward = {"n": 0, "toward": 0, "away": 0, "still": 0}
    speeds = []
    step = 0.10
    tgrid = np.arange(T[0] + 0.6, T[-1] - 0.8, step)
    idx = np.searchsorted(T, tgrid)
    for mid in ids:
        xs = np.array([fr[mid][0] if mid in fr else np.nan for fr in raw])
        st = np.array([fr[mid][3] if mid in fr else "" for fr in raw])
        seen = np.array([bool(fr[mid][5]) if mid in fr else False for fr in raw])
        fac = np.array([fr[mid][4] if mid in fr else 0 for fr in raw])
        kind = next(fr[mid][6] for fr in raw if mid in fr)
        v_k = sp[kind]
        for i in idx:
            if i >= n or not seen[i]:
                continue
            for H in (0.5, 0.6, 0.7):
                ia = int(np.searchsorted(T, T[i] - 0.5))
                ib = int(np.searchsorted(T, T[i] + H))
                if ib >= n or ia < 0:
                    continue
                win = slice(ia, ib + 1)
                if not np.all(st[win] == "live") or seen[win].mean() < 0.6 or np.isnan(xs[win]).any():
                    continue
                dx = xs[ib] - xs[i]
                c1, c2 = vx_rule(T, raw, mid, i, 0.25), vx_rule(T, raw, mid, i, 0.5)
                c3 = fac[i] * v_k
                hh = T[ib] - T[i]
                # motion class over H, 0.1 s steps
                tq = T[i] + np.arange(0.0, hh + 1e-9, 0.05)
                xq = np.interp(tq, T[i:ib + 1], xs[i:ib + 1])
                v10 = (xq[2:] - xq[:-2]) / 0.1
                fast = np.abs(v10) >= 0.4 * v_k
                cls = "mixed"
                if fast.any():
                    s0 = np.sign(v10[np.flatnonzero(fast)[0]])
                    if np.any(fast & (np.sign(v10) == -s0)):
                        cls = "turned"
                    elif fast.all():
                        cls = "kept"
                slow = [abs(xq[k + 4] - xq[k]) < 10 for k in range(len(xq) - 4)]
                if cls != "turned" and any(slow):
                    cls = "stopped" if not fast.all() else cls
                if not fast.any():
                    cls = "stopped"
                out[H].append({"mid": mid, "t": round(float(T[i]), 2), "d": round(float(dx), 1), "C1": round(c1, 1),
                               "C2": round(c2, 1), "C3": round(c3, 1), "h": round(float(hh), 3), "cls": cls,
                               "moving_before": abs(c2) >= 0.4 * v_k})
                if H == 0.6:
                    speeds.append(abs(c2))
                    if not np.isnan(me[i, 0]) and abs(me[i, 0] - xs[i]) <= 300:
                        toward["n"] += 1
                        if abs(c2) < 0.4 * v_k:
                            toward["still"] += 1
                        elif np.sign(c2) == np.sign(me[i, 0] - xs[i]):
                            toward["toward"] += 1
                        else:
                            toward["away"] += 1

    def stats(e):
        e = np.asarray(e, float)
        a_ = np.abs(e)
        return {"n": int(len(e)), "median": round(float(np.median(e)), 1), "abs_p50": round(float(np.percentile(a_, 50)), 1),
                "abs_p90": round(float(np.percentile(a_, 90)), 1), "abs_p95": round(float(np.percentile(a_, 95)), 1),
                "min": round(float(e.min()), 1), "max": round(float(e.max()), 1),
                "within_10": round(float((a_ <= 10).mean()), 3), "within_20": round(float((a_ <= 20).mean()), 3)}
    res = {"speeds_registry": sp, "toward_us_H0.6": toward,
           "speed_C2_moving": stats([s for s in speeds if s >= 0.4 * min(sp.values())]) if speeds else None}
    lines = [f"{a.cap}: Stump / Dark Stump walks; registry speeds {sp}; decision moments every {step} s, conditions in the docstring", ""]
    for H, lst in out.items():
        if not lst:
            continue
        d_ = np.array([w["d"] for w in lst])
        per = {}
        for subset, sel in (("all", lambda w: True), ("moving before (|C2| >= 40 % kind speed)", lambda w: w["moving_before"]),
                            ("still before", lambda w: not w["moving_before"])):
            ws = [w for w in lst if sel(w)]
            if not ws:
                continue
            dd = np.array([w["d"] for w in ws])
            per[subset] = {"n": len(ws), "frozen": stats(dd), "C1": stats(dd - np.array([w["C1"] * w["h"] for w in ws])),
                           "C2": stats(dd - np.array([w["C2"] * w["h"] for w in ws])),
                           "C3": stats(dd - np.array([w["C3"] * w["h"] for w in ws])),
                           "class": {c: sum(1 for w in ws if w["cls"] == c) for c in ("kept", "turned", "stopped", "mixed")}}
        res[f"H{H}"] = per
        lines.append(f"H = {H} s: {len(lst)} decision moments on {len({w['mid'] for w in lst})} tracks; |actual dx| p50 "
                     f"{np.percentile(np.abs(d_), 50):.0f}, p90 {np.percentile(np.abs(d_), 90):.0f}, max {np.abs(d_).max():.0f} px")
        for subset, p in per.items():
            lines.append(f"  {subset}: n {p['n']}; motion over H {p['class']}")
            for m in ("frozen", "C1", "C2", "C3"):
                s = p[m]
                lines.append(f"    error of {m:6}: median {s['median']:+6.1f}  |err| p50 {s['abs_p50']:5.1f} p90 {s['abs_p90']:5.1f} "
                             f"p95 {s['abs_p95']:5.1f}  min {s['min']:+6.1f} max {s['max']:+6.1f}  within 10 px {s['within_10']:.2f}, 20 px {s['within_20']:.2f}")
        lines.append("")
    lines.append(f"toward us (H 0.6, our feet within 300 px): {toward}")
    lines.append(f"|C2| of the moving ones: {res['speed_C2_moving']}")
    write("walks.json", json.dumps({"cap": a.cap, "summary": res, "moments": {str(k): v for k, v in out.items()}}, default=lambda o: o.item()))
    p = write("walks.txt", "\n".join(lines) + "\n")
    print("\n".join(lines))
    print("->", p)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("do", choices=("jumps", "walks"))
    ap.add_argument("--cap", default=CAP)
    ap.add_argument("--out", default=None, help="another output folder (a trial run); default OUT")
    a = ap.parse_args()
    if a.out:
        global OUT
        OUT = Path(a.out)
    {"jumps": jumps, "walks": walks}[a.do](a)


if __name__ == "__main__":
    main()
