"""Movement plan, measurement D: the movement policies against each other in the simulator of measurement C.

    python tools/brain/mv_d_policies.py tune      each policy's one or two free numbers, on their own seeds -> OUT/D/tune.json
    python tools/brain/mv_d_policies.py run       every policy in every setting -> OUT/D/policies.json
    python tools/brain/mv_d_policies.py limits    the best ones with no human limits / with the whole map in sight -> limits.json
    python tools/brain/mv_d_policies.py stay      platform mode: patrol, stand, leave -> stay.json
    python tools/brain/mv_d_policies.py shake     the ranking under other values of the simulator's weak numbers -> shake.json
    python tools/brain/mv_d_policies.py cost      seconds a decision -> cost.json

SETTINGS  the map and the mode: "roam" Line 1 <Area 1>; "eight" / "three" Ant Tunnel IV, platform mode on the marked sets
below. The body: "buffs" (Haste + Claw Booster always up), "bare" (neither), "final" (Speed 140, Jump 120, both up). The
others: "alone", "REF", "M1" (the in-view hazard measured there, the off-view one fitted by mv_c_fit).
Runs of 60 minutes after 2 minutes of warm-up, no rests; every policy gets the same seeds.
"""
import json
import sys
import time
from dataclasses import replace
from multiprocessing import Pool

import mv_c_sim  # noqa: F401  (first: it sets one thread a process)
import numpy as np

import mv_c_policies as Q
from mv_c_sim import OUT as OC, World, run

OUT = OC.parent / "D"
EIGHT = {477, 16, 468, 194, 231, 235, 330, 363}     # the floors stood on longest on M1 (A/budget.txt), 94 % of its time
THREE = {231, 468, 477}
MODE = {"roam": (10003061, None, "REF"), "eight": (10005063, EIGHT, "M1"), "three": (10005063, THREE, "M1")}
KEYS = ("exp_h", "kills_min", "floors_min", "trip_share", "cyc", "walk", "idle", "loot", "tax", "shoot0", "kills_visit", "repeat", "off", "trip_kills", "alive")


def fitted():
    return json.loads((OC / "fit.json").read_text(encoding="utf-8"))


def user_kw(mode):
    x = fitted()["REF1" if mode == "roam" else "M1"]["best"]
    return dict(zip(("delta", "lam", "theta", "keep", "hop"), x[:5]))


def env(mode, others, **kw):
    T = json.loads((OC / "test.json").read_text(encoding="utf-8"))      # the off-view rate that gives the births seen in view
    p = MODE[mode][2]
    if others == "alone":
        h = dict(h_in=0., h_out=0.)
    else:
        src = "REF1" if others == "REF" else "M1"
        h = dict(h_in=Q.tables()[1][src]["h_in"], h_out=T[f"{src}>{src} births"]["env"]["h_out"])
    h.update(kw)
    return Q.env_of(p, **h)


def body(mode, who, **kw):
    b = Q.body_of(MODE[mode][2], up=1.)
    if who == "bare":
        b = replace(b, swing=b.swing_slow)
    if kw.pop("free", False):
        b = Q.limits_off(b)
    return replace(b, **kw) if kw else b


def policies(mode):
    f = OUT / "tune.json"
    T = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    t = {k: v["best"] for k, v in T.get("roam" if mode == "roam" else "eight", {}).items()}
    return {"1 nearest": ("Nearest", {}), "2 brain v2": ("V2", {}),
            "3a B3, one place": ("Nodes", dict(ahead=1, **t.get("nodes1", {}))), "3b B3, two places": ("Nodes", dict(ahead=2, **t.get("nodes2", {}))),
            "4 circuit": ("Circuit", t.get("circuit", dict(share=.5))), "5 beam": ("Beam", t.get("beam", {})),
            "6 user-like": ("UserLike", user_kw(mode)), "6b its rule, tuned": ("UserLike", t.get("rate", dict(theta=0.)))}


def one(a):
    key, mode, who, ek, bk, pol, secs, seed = a
    mid, area, _ = MODE[mode]
    w = World.get(mid, {"buffs": "haste", "bare": "none", "final": "final"}[who])
    n, kw = pol
    kw = dict(kw)
    if "inner" in kw:
        kw["inner"] = getattr(Q, kw["inner"][0]).bind(**kw["inner"][1])
    r = run(w, body(mode, who, **bk), env(mode, **ek), getattr(Q, n).bind(**kw), secs, seed=seed, area=area)
    return key, {k: float(r[k]) for k in KEYS}


def batch(pool, jobs):
    out = {}
    for k, r in pool.imap_unordered(one, jobs, chunksize=2):
        out.setdefault(k, []).append(r)
    return {k: {m: [r[m] for r in v] for m in KEYS} for k, v in out.items()}


def line(v):
    e = np.array(v["exp_h"])
    m = {k: float(np.nanmean(v[k])) for k in KEYS}
    return (f"{e.mean():6.0f} ±{e.std() / np.sqrt(len(e)):4.0f} (runs {np.percentile(e, 10):.0f}..{np.percentile(e, 90):.0f}) kills/min {m['kills_min']:.1f} floors/min {m['floors_min']:.1f} "
            f"| cycle {m['cyc']:.0%} moves {m['trip_share']:.0%} walk {m['walk']:.0%} idle {m['idle']:.0%} loot {m['loot']:.0%} lost {m['tax']:.0%} | nothing shootable {m['shoot0']:.0%} | same 3 floors {m['repeat']:.0%} | off the marks {m['off']:.0%}")


def tune():
    G = {"nodes1": ("Nodes", [dict(lam=a, margin=b) for a in (0., .5, 1., 1.5) for b in (.2, .6)], dict(ahead=1)),
         "nodes2": ("Nodes", [dict(lam=a, margin=b) for a in (0., .5, 1., 1.5) for b in (.2, .6)], dict(ahead=2)),
         "circuit": ("Circuit", [dict(share=s) for s in (.2, .3, .4, .5, .65, .8, 1.)], {}),
         "beam": ("Beam", [dict(lam=a, depth=d) for a in (.3, .6, 1., 1.5) for d in (3, 5, 7)], {}),
         "rate": ("UserLike", [dict(delta=d, lam=a, theta=0., keep=k) for d in (.3, 1., 2.5, 5.) for a in (.2, .5, 1.) for k in (.05, .3)], {})}
    out = {}
    with Pool(18) as pool:
        for mode in ("roam", "eight"):
            others = "REF" if mode == "roam" else "M1"
            J = [((n, i), mode, "buffs", dict(others=others), {}, (c, dict(g, **fix)), 3600, 5000 + s) for n, (c, gr, fix) in G.items() for i, g in enumerate(gr) for s in range(9)]
            R = batch(pool, J)
            out[mode] = {}
            for n, (c, gr, fix) in G.items():
                z = [(float(np.mean(R[(n, i)]["exp_h"])), gr[i]) for i in range(len(gr))]
                b = max(z, key=lambda q: q[0])
                out[mode][n] = dict(best=b[1], exp_h=b[0], grid=z)
                print(mode, n, "best", b, "| all", [round(q[0]) for q in z], flush=True)
    (OUT / "tune.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def go(name, J):
    with Pool(18) as pool:
        t = time.time()
        R = batch(pool, J)
    for k in R:
        print(k.ljust(62), line(R[k]), flush=True)
    (OUT / name).write_text(json.dumps(R, indent=1), encoding="utf-8")
    print("s", round(time.time() - t))
    return R


SET = {"roam": [("buffs", "alone"), ("buffs", "REF"), ("buffs", "M1"), ("bare", "alone"), ("bare", "REF"), ("bare", "M1"), ("final", "REF")]}
SET["eight"] = SET["three"] = [("buffs", "alone"), ("buffs", "REF"), ("buffs", "M1"), ("bare", "alone"), ("bare", "REF"), ("bare", "M1"), ("final", "M1")]


def runs(seeds=24):
    J = [(f"{mode} | {who} | {oth} | {p}", mode, who, dict(others=oth), {}, pol, 3600, s)
         for mode in MODE for who, oth in SET[mode] for p, pol in policies(mode).items() for s in range(seeds)]
    go("policies.json", J)


def limits(seeds=24):
    J = []
    for mode in ("roam", "eight"):
        oth = "REF" if mode == "roam" else "M1"
        for p in ("1 nearest", "2 brain v2", "3b B3, two places", "5 beam", "6 user-like", "6b its rule, tuned"):
            pol = policies(mode)[p]
            for nm, ek, bk in (("as a human", {}, {}), ("no limits", {}, dict(free=True)), ("whole map seen", dict(sight="all"), {}), ("no limits, whole map", dict(sight="all"), dict(free=True)),
                               ("only the shooting delay off", {}, dict(delay=None)), ("only the walk at full speed, no pause", {}, dict(walk=1., cyc_v=1., leave=0., over=0.))):
                J += [(f"{mode} | {p} | {nm}", mode, "buffs", dict(others=oth, **ek), bk, pol, 3600, s) for s in range(seeds)]
    go("limits.json", J)


def stay(seeds=24):
    J = []
    for mode in ("eight", "three"):
        for oth in ("alone", "REF", "M1"):
            for p in ("2 brain v2", "5 beam", "6b its rule, tuned"):
                pol = policies(mode)[p]
                for nm, q in (("patrol the marks", pol), ("stand and wait", ("Stand", dict(inner=pol))), ("leave 15 s", ("Leave", dict(inner=pol, away=15.))), ("leave 30 s", ("Leave", dict(inner=pol, away=30.))),
                              ("leave 60 s", ("Leave", dict(inner=pol, away=60.)))):
                    J += [(f"{mode} | {oth} | {p} | {nm}", mode, "buffs", dict(others=oth), {}, q, 3600, s) for s in range(seeds)]
    go("stay.json", J)


SHAKE = {"as measured": ({}, {}), "others off view x3": (dict(_h3=1), {}), "others as 2 hunters with a place": (dict(spots=2), {}), "capacity +25 %": (dict(_c=1.25), {}), "capacity -25 %": (dict(_c=.75), {}),
         "mobs 40 % slower": (dict(mob_v=.6), {}), "delay of the other part": ({}, dict(_d=1)), "walk 0.80": ({}, dict(walk=.8)), "every move + 0.25 s": ({}, dict(over=.27)),
         "a cast kills 0.7 / 0.5": ({}, dict(_k=1)), "loot x2": ({}, dict(_l=1))}


def shake(seeds=18):
    J = []
    for mode in ("roam", "eight"):
        oth = "REF" if mode == "roam" else "M1"
        for sn, (ek, bk) in SHAKE.items():
            ek, bk = dict(ek), dict(bk)
            e0, b0 = env(mode, oth), body(mode, "buffs")
            if ek.pop("_h3", 0):
                ek["h_out"] = e0.h_out * 3
            if "_c" in ek:
                ek["C"] = int(round(World.get(MODE[mode][0], "haste").C * ek.pop("_c")))
            if bk.pop("_d", 0):
                bk["delay"] = Q.body_of("M1" if mode == "roam" else "REF").delay
            if bk.pop("_k", 0):
                bk["kill"] = .7 if mode == "roam" else .5
            if bk.pop("_l", 0):
                bk["loot_s"] = b0.loot_s * 2
            for p, pol in policies(mode).items():
                J += [(f"{mode} | {sn} | {p}", mode, "buffs", dict(others=oth, **ek), bk, pol, 3600, 300 + s) for s in range(seeds)]
    R = go("shake.json", J)
    for mode in ("roam", "eight"):
        P = list(policies(mode))
        print("\n", mode, "EXP/h against policy 6b's in the same world, %")
        for sn in SHAKE:
            b = np.mean(R[f"{mode} | {sn} | {P[-1]}"]["exp_h"])
            print(sn.ljust(34), f"{b:6.0f}", "  ".join(f"{p.split()[0]} {100 * (np.mean(R[f'{mode} | {sn} | {p}']['exp_h']) / b - 1):+5.1f}" for p in P))


def cost():
    out = {}
    for mode in ("roam", "eight"):
        for p, (n, kw) in policies(mode).items():
            cls = getattr(Q, n)
            T = []
            org = cls.choose

            def timed(self, v, org=org):
                t = time.perf_counter()
                r = org(self, v)
                T.append(time.perf_counter() - t)
                return r
            cls.choose = timed
            one(("x", mode, "buffs", dict(others="REF"), {}, (n, kw), 600, 1))
            cls.choose = org
            out[f"{mode} | {p}"] = dict(n=len(T), p50_ms=1e3 * float(np.median(T)), p95_ms=1e3 * float(np.percentile(T, 95)), max_ms=1e3 * max(T))
            print(mode, p, {k: round(x, 3) for k, x in out[f"{mode} | {p}"].items()})
    (OUT / "cost.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"tune": tune, "run": runs, "limits": limits, "stay": stay, "shake": shake, "cost": cost}[sys.argv[1]]()
