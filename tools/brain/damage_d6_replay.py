"""PLAN-damage D-6, measured offline: runs\\v2\\damage_d4's ticks through TODAY's brain (the utility-build worktree, with its
uncommitted `x` / `end` on each Combat option) in OPEN LOOP, at
  (B) every turned jump-shot "in place" of the run (cast side != our facing at the act; 15 with a walk key down at the
      jump key + 4 without), and every cast that follows a step away (d4_steps.json) within 3 s;
  (5) the two approaches that walked through a mob that was not their target (386.80 s, 396.90 s);
and, over the whole run, the body's hop against the turn tap the keys made (the cause of the forecast's gap).

THE REPLAY (as runs\\v2\\damage_d4\\analyst\\obs\\approach_offer.py): the run's tracked us + mobs (timings.track) and its
keys go to `Utility.step` tick by tick; JenkinsJob2's profile as it is now, the style 'user', the hands' library,
Humanizer off, `combat.live = False`. Injected from the record before each tick (the brain's own `take` does nothing in
open loop): the previous tick's terms.approach / walk; terms.step (as a step under way, so the options after a step are
the shots alone, as live); THE TURN MARK rebuilt from the logged choices (a chosen shot to the side != terms.facing adds
its target when that tick's logged acts hand a shot over - a turn deferred to a swing's end sets none, as live; the
brain's `_track` clears it at the next cast of the keys). Not in the record, not handed over: the mobs'
HP meters (each mob counts as whole), their node (from the graph by the surface under their feet, within 30 px), the
run's measured takeoff lag (0.025 s as damage_bot_replay), any measured `hits.<kind>.<skill>` (D-4 logged none: the style's
table in both).
VARIANTS: `lip` (today's brain) and `nolip` (`us.throw_lip` = None: the lip rule of 579592f off). The casts-a-kill
rolling window (32b2f6e) lives in track/measure.py, which the replay does not run: it cannot change a replayed decision.

WHAT HAPPENED, from the record: the jump key (the shift key-down nearest the cast within -0.35..+0.30 s), our x there,
the take-off tick (first `air` after it), the landing tick (first `stand` >= 0.15 s after the key), the target's and the
step's mob's body gap at the landing (0 = our x inside its centre +- half), and the turn tap's down / up around the key.

THE HOP MODEL CHECK (all jumps of the run made standing with one walk key's press overlapping the jump key's -0.6..+0.3 s):
the actual hop (x at landing - x at the jump key, toward the walk key's side) and the air speed (least squares of x over
the air ticks) against Combat.tap's formula for the same (lead, up) and against "the key's time down up to the take-off".

    C:\\Users\\Yoav\\dev\\neuro\\.venv\\Scripts\\python.exe damage_d6_replay.py [--variant lip|nolip|both]
-> replay_<variant>.json (per-case rows, fidelity), hops.json, d6_replay.txt (the tables) beside this script.
"""
import argparse
import bisect
import json
import pickle
import statistics as stt
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

WT = Path("C:/Users/Yoav/dev/neuro/.claude/worktrees/utility-build")
for p in (WT, WT / "tools" / "brain", WT / "tests"):
    sys.path.insert(0, str(p))
import replay_combat as rc  # noqa: E402
from neuro import profile  # noqa: E402
from neuro.brain.utility import Utility  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402
from neuro.brain.utility.situation import walk_on  # noqa: E402
from neuro.brain.utility.tiers import choose  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.humanize import Humanizer  # noqa: E402
from neuro.motor.gestures import MIN_GAP  # noqa: E402
from neuro.track import facts as F  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

RUN = Path("C:/Users/Yoav/dev/neuro/runs/v2/damage_d4")
AN = RUN / "analyst"
OUT = Path("F:/dev/maple-corpus/work/utility-plan/damage/d6/replay")
APPROACHES = ((386.80, 75, 74), (396.90, 78, 79))      # (the touch, the approach's target, the mob walked into)


def build(lip=True):
    cfg, prof = Config(), profile.load("JenkinsJob2")
    reg = F.base(cfg)
    F.add_profile(reg, prof)
    from arena import ASSETS
    from neuro.track.kinds import kinds
    m = json.loads((ASSETS / "maps" / "10004040" / "map.json").read_text(encoding="utf-8"))
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in m.get("mobs") or [] if (ASSETS / "mobs" / str(s["id"]) / "mob.json").exists()}
    kinds(mobs, [], reg)
    reg.put("us.takeoff_lag_s", 0.025, "s", "damage_bot_replay's value")
    if not lip:
        reg.put("us.throw_lip", None, "", "D-6 replay: the lip off")
    graph = Graph.for_map(10004040, ASSETS, edges=False)
    b = Utility(cfg, reg, prof, styles.load("user"), Humanizer(0.0, 1), 10004040, graph, 1.0, hands=rc.hands_lib())
    b.combat.live = False
    return b, graph


def load():
    d = pickle.load(open(AN / "ticks.pkl", "rb"))
    casts = json.loads((AN / "casts.json").read_text(encoding="utf-8"))
    steps = json.loads((AN / "d4_steps.json").read_text(encoding="utf-8"))
    return d, casts, steps


def us_of(T, i):
    return (T[i]["track"] or {}).get("us")


def mob_of(T, i, mid):
    return next((m for m in (T[i]["track"] or {}).get("mobs") or [] if m[0] == mid), None)


def gap(T, i, mid):
    u, m = us_of(T, i), mob_of(T, i, mid)
    if not u or m is None:
        return None
    lo, hi = m[2] - m[4], m[2] + m[4]
    return 0.0 if lo <= u[0] <= hi else round(lo - u[0] if u[0] < lo else u[0] - hi, 1)


def nearest_gap(T, i):
    u = us_of(T, i)
    if not u:
        return None, None
    best = (None, None)
    for m in (T[i]["track"] or {}).get("mobs") or []:
        if m[5] != "live" or abs(m[3] - u[1]) > 40:
            continue
        g = gap(T, i, m[0])
        if g is not None and (best[0] is None or g < best[0]):
            best = (g, m[0])
    return best


def actual(T, TT, K, c):
    """What the body did on cast c (a jump-shot): the jump key, x there, take-off, landing, the turn tap."""
    jd = sorted(k["t"] for k in K if k["key"] == "shift" and k["down"])
    j = [x for x in jd if c["t"] - 0.35 <= x <= c["t"] + 0.30]
    if not j:
        return None
    tj = min(j, key=lambda x: abs(x - c["t"]))
    at = lambda t: max(0, bisect.bisect_right(TT, t) - 1)       # noqa: E731
    i0 = at(tj)
    a = i0
    while a < len(T) - 1 and not (us_of(T, a) and us_of(T, a)[2] == "air") and TT[a] - tj < 0.3:
        a += 1
    k = at(tj + 0.15)
    while k < len(T) - 1 and not (us_of(T, k) and us_of(T, k)[2] == "stand"):
        k += 1
    u0, u1 = us_of(T, i0), us_of(T, k)
    if not (u0 and u1):
        return None
    side = c["side"]
    key = "right" if side > 0 else "left"
    ev = sorted((e["t"], e["down"]) for e in K if e["key"] == key and tj - 0.7 <= e["t"] <= tj + 0.5)
    down = max((t for t, dn in ev if dn and t <= tj + 0.05), default=None)
    up = min((t for t, dn in ev if not dn and down is not None and t > down), default=None)
    return dict(tj=round(tj, 3), x_key=u0[0], takeoff_t=round(TT[a], 3), x_takeoff=(us_of(T, a) or [None])[0],
                land_t=round(TT[k], 3), x_land=u1[0], land_i=k, hop=round((u1[0] - u0[0]) * side, 1),
                tap_lead=None if down is None else round(tj - down, 3), tap_up=None if up is None else round(up - tj, 3))


def replay(b, graph, d, want, approach_ticks, hook=None):
    """The open loop over every tick; at the ticks of `want` (index -> tag) and `approach_ticks` the options dumped."""
    c = b.combat
    T = d["ticks"]
    keys = sorted(({"t": e["t"], "key": e["key"], "down": e["down"]} for e in d["keys"] if e.get("inj", True)),
                  key=lambda e: e["t"])
    kt = [e["t"] for e in keys]

    def node(x, y):
        best = min(((abs(float(graph.surface_y([int(n)], [x])[0]) - y), int(n)) for n in
                    [kk for kk, ii in graph.index.items() if ii < len(graph.left)]
                    if graph.left[graph.index[int(n)]] <= x <= graph.right[graph.index[int(n)]]), default=(99, 0))
        return best[1] if best[0] < 30 else 0

    k, last, floor = 0, None, 0
    fid = Counter()
    dec = Counter()
    rows = {}
    prev_terms, prev_choice = {}, None
    for i, tk in enumerate(T):
        t = tk["t"]
        k1 = bisect.bisect_right(kt, t)
        ks, k = keys[k:k1], k1
        tr = tk["track"]
        terms_now = tk["terms"] or {}
        if prev_choice is not None:         # THE TURN MARK, rebuilt from the logged choice a tick before
            name, side, face, tgt = prev_choice
            if face and side and side != face and tgt is not None and "shot" in name and "backward" not in name:
                c.turned.add(int(tgt))
            prev_choice = None
        ch = next((x for x in tk["choices"] if x[0] == "combat"), None)
        handed = any(a.get("act") in ("jump_shot", "ground_shot", "held_shot") for a in tk["acts"] or [])
        if ch is not None and ch[2] and handed:     # a turning shot sets the mark only when handed over (not deferred)
            sd = 1 if ch[2].endswith("right") else -1 if ch[2].endswith("left") else 0
            prev_choice = (ch[2], sd, terms_now.get("facing") or 0, ch[4])
        if not tr or not tr.get("us"):
            prev_terms = terms_now
            continue
        x, y, place, face = tr["us"]
        vx = 0.0 if last is None or t - last[0] > 0.2 else (x - last[1]) / (t - last[0])
        last = (t, x)
        if place == "stand":
            floor = node(x, y) or floor
        us = {"seen": True, "x": x, "y": y, "place": place, "node": floor, "from_node": floor, "facing": face, "vx": vx,
              "hp": [tk["hp"], tk["hp_max"]], "mp": [tk["mp"], tk["mp_max"]], "exp": tk["exp"], "slots": {}}
        ms = [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=node(m[2], m[3]), state=m[5], seen=m[6], hp=None,
                              confirmed=True) for m in tr["mobs"]]
        ap = prev_terms.get("approach")
        c.approach = None if not ap else (int(ap[0]), float(ap[1]))
        c.walk = prev_terms.get("walk") or 0
        stp = prev_terms.get("step")
        if stp:
            if c.step is None or c.step["side"] != stp[0]:
                c.step = {"side": int(stp[0]), "x0": x, "px": float(stp[1]), "until": t + 3.0}
                c.stepped = True
        else:
            c.step = None
        b.step(t, us, ms, ks, [])
        s = b.situation
        opts = c.opts or []
        prev_terms = terms_now
        if opts and tk.get("best"):
            mine = max(opts, key=lambda o: o.V).name
            fid["every tick: same best (max V)" if mine == tk["best"] else "every tick: other best"] += 1
        if ch is not None and ch[3] and opts:
            live_names = {o[0] for o in ch[3]}
            mine_names = {o.name for o in opts}
            for o in opts:
                o.V = o.V if o.V is not None else 0.0
            pool = list(opts)
            top = choose(pool, b.style.tau("combat", s.rho), b.style.kappa("combat"), 1.0, Humanizer(0.0, 1))
            live_top = max(ch[3], key=lambda o: (o[3] if o[3] is not None else -1))[0]
            dec["decisions"] += 1
            dec["same option set"] += live_names == mine_names
            dec["same top-p option"] += top.name == live_top
            dec["live chosen = replay top"] += top.name == ch[2]
        if hook is not None and i in want:
            hook(i, b, s)
        tag = want.get(i)
        if tag is None and i not in approach_ticks:
            continue
        near = c._survivors(s, c._flying())
        tap = c.tap(s, near)
        picks = next((v for kk, v in c._taps.items()), None)
        for o in opts:
            o.V = o.V if o.V is not None else 0.0
        choose(opts, b.style.tau("combat", s.rho), b.style.kappa("combat"), 1.0, Humanizer(0.0, 1)) if opts else None
        r = {"i": i, "t": round(t, 3), "tag": tag, "us": tr["us"], "x_cast": None if s.x_cast is None else round(s.x_cast, 1),
             "facing": s.facing, "turn": s.turn, "floor": int(s.floor) if s.floor is not None else None,
             "tap": None if tap is None else {"lead": tap.lead, "x": round(tap.x, 1), "v": round(tap.v, 1),
                                               "end": round(tap.end, 1)},
             "tap_picks": None if picks is None else [[round(v, 3) for v in p] for p in picks],
             "near": [(int(s.mob_id[j]), round(mx, 1), round(rr, 1), left) for j, mx, rr, left in near],
             "mobs": [(int(s.mob_id[j]), int(s.mob_kind[j]), round(float(s.mob_x[j]), 1), round(float(s.mob_y[j]), 1),
                       int(s.mob_node[j])) for j in range(len(s.mob_id))],
             "opts": [{"name": o.name, "V": round(o.V, 3), "habit": round(o.habit, 4), "p": round(o.p or 0.0, 4),
                       "target": o.data.get("target"), "x": o.data.get("x"), "end": o.data.get("x_end"),
                       "touch": o.data.get("touch"), "lead": o.data.get("lead"), "turn": o.data.get("turn")}
                      for o in opts],
             "live": None if ch is None else {"chosen": ch[2], "target": ch[4], "acts": tk["acts"],
                                              "opts": [(o[0], o[1], o[2], o[3]) for o in ch[3]]},
             "live_best": tk.get("best"), "terms": terms_now}
        if i in approach_ticks:
            side = c.walk
            walked = []
            for sd in (-1, 1):
                dd = (s.mob_x - s.x) * sd
                okm = s.mob_seen & s.mob_live & (dd > 0)
                walked.append({"side": sd, "mobs": [(int(s.mob_id[j]), round(float(dd[j]), 1), int(s.mob_node[j]),
                                                     int(s.mob_node[j]) == int(s.floor))
                                                    for j in np.flatnonzero(okm).tolist()]})
            r["approach"] = {"walk": side, "drawn": c.approach, "ahead": walked}
        rows[i] = r
    return rows, dict(fid), dict(dec)


def model_hop(lead, up, f, cap=float("inf")):
    """Combat.tap's formula for one tap: (px before the jump key, v at it, px to the landing)."""
    v = f.walk_speed
    up = min(0.0, max(up, MIN_GAP - lead))
    px, v0 = walk_on(0.0, f.walk_force, v, up - max((f.walk_start_s or 0.0) - lead, -cap))
    if up < 0 and f.drag:
        dt = min(-up, v0 / f.drag)
        px, v0 = px + v0 * dt - f.drag * dt * dt / 2, v0 - f.drag * dt
    return px, v0, px + v0 * (f.air_s or 0.0)


def all_hops(d, f):
    """Every jump key-down made standing, with exactly one walk key press overlapping -0.6..+0.3 s around it."""
    T, K = d["ticks"], d["keys"]
    TT = [t["t"] for t in T]
    at = lambda t: max(0, bisect.bisect_right(TT, t) - 1)       # noqa: E731
    walk = {}
    presses = []
    for e in sorted(K, key=lambda e: e["t"]):
        if e["key"] in ("left", "right"):
            if e["down"]:
                walk[e["key"]] = e["t"]
            elif e["key"] in walk:
                presses.append((walk.pop(e["key"]), e["t"], e["key"]))
    att = sorted(e["t"] for e in K if e["key"] == "space" and e["down"])
    out = []
    for e in K:
        if e["key"] != "shift" or not e["down"]:
            continue
        tj = e["t"]
        i0 = at(tj)
        u0 = us_of(T, i0)
        if not u0 or u0[2] != "stand":
            continue
        ps = [p for p in presses if p[0] <= tj + 0.3 and p[1] >= tj - 0.6]
        a = i0
        while a < len(T) - 1 and not (us_of(T, a) and us_of(T, a)[2] == "air") and TT[a] - tj < 0.3:
            a += 1
        if not (us_of(T, a) and us_of(T, a)[2] == "air"):
            continue
        k = a
        while k < len(T) - 1 and not (us_of(T, k) and us_of(T, k)[2] == "stand") and TT[k] - tj < 1.2:
            k += 1
        u1 = us_of(T, k)
        if not u1 or u1[2] != "stand" or abs(u1[1] - u0[1]) > 12:
            continue
        air = [(TT[q], us_of(T, q)[0]) for q in range(a, k) if us_of(T, q) and us_of(T, q)[2] == "air"]
        if len(ps) > 1:
            continue
        sd = 0 if not ps else (1 if ps[0][2] == "right" else -1)
        ref = sd or (u0[3] or 1)
        vair = None
        if len(air) >= 4:
            tt = np.array([q[0] for q in air]); xx = np.array([q[1] for q in air])
            vair = float(np.polyfit(tt, xx, 1)[0]) * ref
        # vx on the ground just before the jump key (0.1 s)
        ib = at(tj - 0.1)
        ub = us_of(T, ib)
        vpre = None if not ub else (u0[0] - ub[0]) / max(TT[i0] - TT[ib], 1e-3) * ref
        r = dict(t=round(tj, 3), side=sd, hop=round((u1[0] - u0[0]) * ref, 1), x_key=u0[0], x_land=u1[0],
                 x_takeoff=us_of(T, a)[0], ground=round((us_of(T, a)[0] - u0[0]) * ref, 1),
                 takeoff_dt=round(TT[a] - tj, 3), air_t=round(TT[k] - TT[a], 3), vair=None if vair is None else round(vair, 1),
                 vpre=None if vpre is None else round(vpre, 1),
                 shot=any(tj - 0.05 <= x <= TT[k] for x in att))
        if ps:
            down, up, _ = ps[0]
            r.update(lead=round(tj - down, 3), up=round(up - tj, 3))
            px, v0, end = model_hop(r["lead"], r["up"], f)
            r.update(model_px_before=round(px, 1), model_v=round(v0, 1), model_hop=round(end, 1),
                     model_from_key=round(end - px, 1))
        out.append(r)
    return out


def q(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "n 0"
    return (f"n {len(v)}  min {v[0]:.1f}  p25 {v[len(v) // 4]:.1f}  median {stt.median(v):.1f}  "
            f"p75 {v[3 * len(v) // 4]:.1f}  max {v[-1]:.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="both", choices=("lip", "nolip", "both"))
    a = ap.parse_args()
    d, casts, steps = load()
    T, K = d["ticks"], d["keys"]
    TT = [t["t"] for t in T]
    hop_rows = json.loads((AN / "d4_step_hop.json").read_text(encoding="utf-8"))
    turned = {round(r["t"], 2): r for r in hop_rows["all"] if r["kind"] == "in place" and r["turned"]}
    want, cases = {}, []
    for cc in casts:
        key = round(cc["t"], 2)
        tag = None
        if key in turned:
            tag = "turned" + ("+walk" if turned[key]["walk_at_jump"] else "")
        st_ = next((s for s in steps if 0 < cc["t"] - s["t"] <= 3.0 and
                    next((x for x in casts if x["t"] > s["t"]), None) is cc), None)
        if st_ is not None:
            tag = (tag + "|" if tag else "") + "after-step"
        if tag is None:
            continue
        i = min(range(len(TT)), key=lambda j: abs(TT[j] - cc["act_t"]))
        want[i] = tag
        act = actual(T, TT, K, cc) if cc["what"] in ("jump_shot", "back_shot") else None
        g_t = g_s = None
        if act:
            g_t = gap(T, act["land_i"], cc["target"])
            g_s = gap(T, act["land_i"], st_["mob"]) if st_ else None
            act["near_gap"] = nearest_gap(T, act["land_i"])
        cases.append(dict(t=round(cc["t"], 2), act_t=round(cc["act_t"], 3), i=i, tag=tag, chosen=cc["chosen"],
                          target=cc["target"], side=cc["side"], what=cc["what"], kind=cc["kind"],
                          step=None if st_ is None else {"t": st_["t"], "mob": st_["mob"], "side": st_["side"]},
                          actual=act, gap_target_land=g_t, gap_stepmob_land=g_s))
    appr = set()
    for t0, tgt, other in APPROACHES:
        for i, tk in enumerate(T):
            if t0 - 4.0 <= tk["t"] <= t0 + 0.3:
                appr.add(i)
    variants = ["lip", "nolip"] if a.variant == "both" else [a.variant]
    res = {}
    for v in variants:
        b, graph = build(lip=(v == "lip"))
        rows, fid, dec = replay(b, graph, d, want, appr)
        res[v] = dict(rows=rows, fid=fid, dec=dec)
        f = b.situation.f
        json.dump(dict(cases=cases, rows={str(k): r for k, r in rows.items()}, fidelity=fid, decisions=dec),
                  open(OUT / f"replay_{v}.json", "w", encoding="utf-8"), indent=1, default=str)
    hops = all_hops(d, f)
    json.dump(hops, open(OUT / "hops.json", "w", encoding="utf-8"), indent=1)
    facts = dict(walk_speed=f.walk_speed, walk_force=f.walk_force, drag=f.drag, air_s=f.air_s, hop_px=f.hop_px,
                 walk_start_s=f.walk_start_s, takeoff_lag_s=f.takeoff_lag_s)
    L = []
    say = lambda z="": (L.append(z), print(z, flush=True))      # noqa: E731
    say(f"facts: {facts}")
    for v in variants:
        say(f"[{v}] fidelity {res[v]['fid']}  decisions {res[v]['dec']}")
    # ---- per case
    for v in variants:
        rows = res[v]["rows"]
        say(f"\n==== [{v}] the cases (forecast vs what happened; err = (end - x_land) x side, + = forecast beyond the landing)")
        for cs in cases:
            r = rows.get(cs["i"])
            act = cs["actual"]
            if r is None:
                say(f"  {cs['t']:7.2f} no replay row")
                continue
            o = next((o for o in r["opts"] if o["name"] == cs["chosen"]), None)
            top = max(r["opts"], key=lambda o: o["p"]) if r["opts"] else None
            err = None if (o is None or act is None or o["end"] is None) else round((o["end"] - act["x_land"]) * cs["side"], 1)
            cs.setdefault("rep", {})[v] = dict(opt=o, top=None if top is None else top["name"], err=err, tap=r["tap"],
                                              x_cast=r["x_cast"])
            say(f"  {cs['t']:7.2f} {cs['tag']:20} live chose {cs['chosen']!r:30} -> mob {cs['target']}; replay top "
                f"{None if top is None else (top['name'], top['target'], top['p'])}")
            if o is not None:
                say(f"           replay's same option: V {o['V']} habit {o['habit']} p {o['p']} x {o['x']} end {o['end']} "
                    f"touch {o['touch']} lead {o['lead']}; x_cast {r['x_cast']} tap {r['tap']}")
            else:
                say(f"           the live choice is NOT on offer in the replay; replay options: "
                    f"{[(x['name'], x['target'], x['p']) for x in r['opts']]}")
            if act:
                say(f"           actual: key {act['tj']} x {act['x_key']} takeoff x {act['x_takeoff']} landing x {act['x_land']} "
                    f"(hop {act['hop']:+}) tap lead {act['tap_lead']} up {act['tap_up']}; gap at landing: target "
                    f"{cs['gap_target_land']}, step's mob {cs['gap_stepmob_land']}, nearest live {act['near_gap']}; "
                    f"err {err}")
    # ---- the key number
    for v in variants:
        e15 = [cs["rep"][v]["err"] for cs in cases if cs["tag"].startswith("turned+walk") and cs.get("rep", {}).get(v)]
        e4 = [cs["rep"][v]["err"] for cs in cases if cs["tag"].startswith("turned") and not cs["tag"].startswith("turned+walk")
              and cs.get("rep", {}).get(v)]
        say(f"\n[{v}] end - landing (toward the side), 15 turned+walk: {q(e15)}  | raw {e15}")
        say(f"[{v}] end - landing, the 4 turned without a walk key at the jump key: {q(e4)} | raw {e4}")
    # ---- the hop model
    say("\n==== the hop model, every standing jump with one walk press around its key")
    groups = {}
    for h in hops:
        if "lead" not in h:
            g = "no walk key"
        elif h["lead"] < 0:
            g = "walk key after the jump key"
        elif h["up"] <= 0:
            g = "tap up before the jump key"
        elif h["up"] <= h["takeoff_dt"]:
            g = "tap up between the key and the take-off tick"
        elif h["up"] < 0.5:
            g = "tap up in the air (< 0.5 s)"
        else:
            g = "walk key held on (>= 0.5 s)"
        h["group"] = g
        groups.setdefault(g, []).append(h)
    for g, hs in groups.items():
        say(f"  {g:45} hop {q([h['hop'] for h in hs])}")
        say(f"  {'':45} model {q([h.get('model_hop') for h in hs])}")
        say(f"  {'':45} model - actual {q([None if h.get('model_hop') is None else h['model_hop'] - h['hop'] for h in hs])}")
        say(f"  {'':45} v in the air {q([h['vair'] for h in hs])}; lead {q([h.get('lead') for h in hs])}")
    (OUT / "d6_replay.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    json.dump(cases, open(OUT / "cases.json", "w", encoding="utf-8"), indent=1, default=str)
    json.dump(hops, open(OUT / "hops.json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
