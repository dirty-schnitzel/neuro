"""Movement plan, measurement D2: the user's own play as the log mv_d2_sim.structure reads, so a recording and a simulated
run are counted by the same code (definitions: mv_d2_sim.py's docstring).

    python tools/brain/mv_d2_user.py REF K1 M1 M2 M3        -> OUT/user_<name>.json, a table; M1+M2 added when both are given
    python tools/brain/mv_d2_user.py K3 K4                  when their kept replays are prepared (mv_i0_card.register)
    ... --joined                                            mv_a2_lib's captures: floors cut into several nodes joined, the first
                                                            tap, the plain throws, the Swamp's half blind ground repaired; written
                                                            as user_<name>_joined.json. K3 and M3 also without their ground floor
    python tools/brain/mv_d2_user.py --cases K1 12          12 kills and 12 visits with their times, to look at

Rests (mv_a_lib's: 2 s or more with no play key) are cut out of the clock. A lost second = mv_a_lib's knock, unmeant, redo,
buff, loot, lost. Every frame's class, floor, cycle and kill are mv_a_lib's own; `check` = its figure beside ours.
"""
import json
import sys

import mv_d2_sim as D2
import numpy as np

from mv_d2_sim import OUT, raised, structure

LOST = ("knock", "unmeant", "redo", "buff", "loot", "lost")


A2 = "--joined" in sys.argv


def load(s):
    if A2:
        from mv_a2_lib import load as l2
        return l2(s)
    if s[0] in "KN":
        import mv_i0_card as I
        I.register(s)
    from mv_a_lib import A
    return A(s)


def log(a, dt=.1):
    keep = a.cl != "rest"
    pt = np.concatenate([[0], np.cumsum(np.where(keep, a.dt, 0))])[:-1]
    T = float(pt[-1])
    n = int(T / dt)
    i = np.clip(np.searchsorted(pt, (np.arange(n) + .5) * dt, side="right") - 1, 0, a.n - 1)
    ok = ~np.isnan(a.x)
    x, y = np.interp(a.T, a.T[ok], a.x[ok]), np.interp(a.T, a.T[ok], a.y[ok])
    ia = np.array([s["ia"] for s in a.S])
    stay = lambda t: max(0, int(np.searchsorted(ia, a.ix(t), side="right")) - 1)  # noqa: E731
    at = lambda t: float(pt[a.ix(t)])  # noqa: E731
    casts = [(at(c["start"]), stay(c["start"])) for c in a.casts]
    kills = []
    for k in a.kills:
        t = a.casts[k["cast"]]["start"] if k["cast"] is not None else k["t"]
        kills.append((at(t), stay(t), float(not k["vic"][3]) if k["vic"] else np.nan, k["exp"]))
    return dict(dt=dt, seconds=T, x=x[i], y=y[i], cyc=a.cyc[i], lost=np.isin(a.cl[i], LOST), stays=[(s["node"], float(pt[s["ia"]]), float(pt[s["ib"]])) for s in a.S],
                casts=casts, kills=kills, acts=[(at(t), stay(t)) for t, _, _ in a.lootruns])


def join(L):
    """several recordings of one map as one (their pooled numbers)"""
    out = None
    for g in L:
        if out is None:
            out = {k: (list(v) if isinstance(v, list) else v) for k, v in g.items()}
            continue
        t, n = len(out["x"]) * out["dt"], len(out["stays"])
        for k in ("x", "y", "cyc", "lost"):
            out[k] = np.concatenate([out[k], g[k]])
        out["stays"] += [(a, b + t, c + t) for a, b, c in g["stays"]]
        for k in ("casts", "acts"):
            out[k] += [(a + t, s + n) for a, s in g[k]]
        out["kills"] += [(a + t, s + n, o, e) for a, s, o, e in g["kills"]]
        out["seconds"] = t + g["seconds"]
    return out


def blocks(g, secs=600.):
    """the spread: the same numbers on pieces of 10 play minutes (stays cut at the edges)"""
    R = []
    m = max(1, int(round(g["seconds"] / secs)))
    for b in range(m):
        t0, t1 = g["seconds"] * b / m, g["seconds"] * (b + 1) / m
        i0, i1 = int(t0 / g["dt"]), int(t1 / g["dt"])
        ks = [k for k, s in enumerate(g["stays"]) if s[2] >= t0 and s[1] < t1]
        if not ks:
            continue
        z = lambda s: min(max(s - ks[0], 0), len(ks) - 1)  # noqa: E731
        R.append(structure(dict(dt=g["dt"], seconds=t1 - t0, stays=[(g["stays"][k][0], max(0, g["stays"][k][1] - t0), min(t1, g["stays"][k][2]) - t0) for k in ks],
                                casts=[(a - t0, z(s)) for a, s in g["casts"] if t0 <= a < t1], acts=[(a - t0, z(s)) for a, s in g["acts"] if t0 <= a < t1],
                                kills=[(a - t0, z(s), o, e) for a, s, o, e in g["kills"] if t0 <= a < t1], **{k: g[k][i0:i1] for k in ("x", "y", "cyc", "lost")})))
    return R


def shots(a):
    """how the shots are made, which the simulator does not have: the share of casts with a jump key up to 0.35 s before the
    cast's (jump), with the feet off the floor at its key (air); of the cycles, the share that moves the feet <= 12 px"""
    d = np.array([abs(a.x[a.ix(c["end"])] - a.x[a.ix(c["start"])]) for c in a.casts])
    e = {}
    ks = [k for k in a.kills if k["cast"] is not None]
    for p, k in zip(ks, ks[1:]):                             # casts since the kill before it, by the kill's EXP
        e.setdefault(k["exp"], []).append(k["cast"] - p["cast"])
    return dict(n=len(d), jump=float(np.mean([c["t"] - c["start"] > .001 for c in a.casts])), air=float(np.mean([c["pl"] == a.cp.AIR for c in a.casts])),
                cycle_still=float(np.nanmean(d <= 12)), cycle_px=np.nanpercentile(d, [10, 50, 90]).round(1).tolist(),
                casts_by_exp={str(k): dict(n=len(v), mean=float(np.mean(v)), hist={i: v.count(i) for i in sorted(set(v))}) for k, v in e.items() if len(v) > 5})


def cases(s, n):
    a = load(s)
    rng = np.random.default_rng(1)
    print("kills: EXP step at, cast at, floor stood on, the mob's floor, |dx|, dy")
    for k in sorted(rng.choice(len(a.kills), n, replace=False)):
        k = a.kills[k]
        print(f"  {k['t']:8.2f} {a.casts[k['cast']]['t']:8.2f}", a.casts[k["cast"]]["floor"], k["vic"] and (k["vic"][4], round(k["vic"][1]), round(k["vic"][2])))
    print("visits: floor, from, to, x at both")
    for k in sorted(rng.choice(len(a.S), n, replace=False)):
        q = a.S[k]
        print(f"  {q['node']:4d} {q['ta']:8.2f} {q['tb']:8.2f}  {a.x[q['ia']]:.0f} {a.x[q['ib']]:.0f}")


def main(names):
    G, R = {}, {}
    for s in names:
        a = load(s)
        G[s] = log(a)
        se = a.secs()
        play = sum(se.values()) - se["rest"]
        R[s] = structure(G[s], dist=True)
        R[s]["check"] = dict(shoot=se["shoot"] / play, trip=(se["trip+"] + se["trip-"]) / play, leave=(se["runup"] + se["pass"]) / play, floors_min=len(a.X) / play * 60, kills_min=len(a.kills) / play * 60)
        R[s]["minutes"], R[s]["shots"] = play / 60, shots(a)
        R[s]["blocks"] = blocks(G[s])
        if A2 and s in ("K3", "M3"):
            R[s + "up"] = {**raised(G[s], a.rep[60]), "minutes": play / 60, "blocks": [], "check": {}}
    if "M1" in G and "M2" in G:
        g = join([G["M1"], G["M2"]])
        R["M1+M2"] = {**structure(g, dist=True), "minutes": g["seconds"] / 60, "blocks": blocks(g), "check": {}}
    OUT.mkdir(parents=True, exist_ok=True)
    for s, r in R.items():
        (OUT / f"user_{s}{'_joined' if A2 else ''}.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    keys = [k for k in next(iter(R.values())) if k not in ("ground_time", "ground_kills", "low_exp_kills", "dist", "check", "blocks", "minutes", "shots")]
    print(" " * 12 + "".join(f"{s} ({r['minutes']:.1f} min)".rjust(28) for s, r in R.items()))
    for k in keys:
        print(k.ljust(12) + "".join((f"{r[k]:.3g}" + (f" [{min(b[k] for b in r['blocks']):.3g}..{max(b[k] for b in r['blocks']):.3g}]" if len(r["blocks"]) > 1 else "")).rjust(28) for r in R.values()))
    for s, r in R.items():
        print(s, "mv_a_lib's own:", {k: round(v, 3) for k, v in r["check"].items()}, "\n   ", r.get("dist"), "\n   ", r.get("shots"), {k: r[k] for k in ("ground_time", "ground_kills", "low_exp_kills") if k in r})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "--cases":
        cases(sys.argv[2], int(sys.argv[3]))
    else:
        main([s for s in sys.argv[1:] if s[0] != "-"])
