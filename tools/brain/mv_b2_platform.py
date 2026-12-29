"""Movement plan, B2, "platform mode" (K4): the spawns of the user's own platforms, where other hunters kill beside them.
Rounds: mv_b_rounds' even 7.08 s beat, anchored on every birth seen (with other killers on the map it hardly ever waits).
Deaths: every EXP step is given ONE seen death (same kind where the EXP says it, 0.9 s before to 0.2 s after the die pose);
the seen deaths left over are other hunters'.

    python tools/brain/mv_b2_platform.py K4       -> B2/platform.json
  blocks    a 5-minute block: births, kills (ours / others'), live mobs, free points on the platforms; the chance a free point
            fills at a round, there and at the other points in view; from it the map's deaths a minute = chance x F x rounds
  explain   births on the platforms a round by Poisson models, fitted on the odd 5-minute blocks, graded on the even ones
  foresee   after others' deaths seen; the round's moment; how well the number at the next round is foretold
  sim       mv_b_model's simulation: a player who never leaves the platforms, others killing elsewhere at r a minute
  circuit   arrivals at one platform after standing on the other: seconds away, live mobs left behind / found
"""
import json
from collections import defaultdict

import numpy as np

import mv_b2_lib as L

NAMES = L.args(("K4",))
import mv_b_data as B  # noqa: E402
from mv_a2_lib import load  # noqa: E402
from mv_b_model import DT, SPEED, Map, Sim  # noqa: E402
from mv_b_rounds import table  # noqa: E402

MINE = {"K4": (194, 231)}
SPEED.update({19: 98., 21: 120.})
P7 = 7.083


def match(d, exp_kind):
    """-> [(t, kind, x, y, ours)] of every seen death, and the EXP steps with no death seen"""
    de = sorted(d["deaths"], key=lambda x: x["t"])
    used, lost = set(), []
    c = []
    for i, (t, v, *_) in enumerate(d["exp"]):
        if v and v > 0:
            for j, x in enumerate(de):
                o = x["t"] - t
                if -0.2 <= o <= 0.9 and exp_kind.get(int(round(v)), x["kind"]) == x["kind"]:
                    c.append((abs(o - 0.25) + (0 if x["by"] == "us" else .3), i, j))
    done = set()
    for _, i, j in sorted(c):
        if i not in done and j not in used:
            done.add(i)
            used.add(j)
    lost = [e[0] for i, e in enumerate(d["exp"]) if e[1] and e[1] > 0 and i not in done]
    return [(x["t"], x["kind"], x["x"], x["y"], j in used) for j, x in enumerate(de)], lost


def poisson(X, y, off, it=60):
    b = np.zeros(X.shape[1])
    for _ in range(it):
        m = np.exp(np.clip(X @ b + off, -9, 6))
        b += np.linalg.solve(X.T @ (X * m[:, None]) + 1e-3 * np.eye(len(b)), X.T @ (y - m) - 1e-3 * b)
    return b


def ll(m, y):
    m = np.maximum(m, 1e-3)
    return float((y * np.log(m) - m).sum())


def main():
    for n in NAMES:
        d, R, view, rows = table(n)
        a, T, G = load(n), d["T"], MINE[n]
        lines = {g: tuple(np.asarray(v, float) for v in a.lines[a.rep.get(g, g)]) for g in G}
        on = lambda g, x, y: (x >= lines[g][0][0] - 20) & (x <= lines[g][0][-1] + 20) & (np.abs(y - np.interp(x, *lines[g])) < 60)  # noqa: E731
        own = lambda x, y: any(bool(on(g, x, y)) for g in G)  # noqa: E731
        pts = d["pts"]
        mine = np.array([p["node"] in G for p in pts])
        r = {}
        r["points"] = dict(all=len(pts), ours={str(g): {str(k): sum(p["node"] == g and p["kind"] == k for p in pts) for k in (19, 21)} for g in G}, share=round(float(mine.mean()), 3))
        De, lost = match(d, {41: 19, 45: 21})
        td = np.array([x[0] for x in De])
        ours = np.array([x[4] for x in De])
        here = np.array([own(x[2], x[3]) for x in De])
        r["deaths seen"] = dict(all=len(De), ours=int(ours.sum()), others=int((~ours).sum()), on_our_platforms=int(here.sum()), of_them_others=int((here & ~ours).sum()), exp_steps_with_no_death_seen=len(lost))
        tk = np.sort(np.r_[td[ours], lost])
        to = td[~ours]
        q = lambda t: np.histogram(t, np.r_[-9, R])[0].astype(float)  # noqa: E731
        nR = len(R)
        kU, kO, kHere = q(tk), q(to), q(td[here])
        f, b = np.zeros((2, nR)), np.zeros((2, nR))                     # 0 ours, 1 the other points in view
        vis = np.zeros(nR)
        for x in rows:
            i = 0 if mine[x["p"]] else 1
            vis[x["r"]] += i == 0
            f[i, x["r"]] += x["near"] >= 100
            b[i, x["r"]] += x["spawn"]
        full = vis == mine.sum()
        r["rounds"] = dict(n=nR, with_all_our_points_in_view=int(full.sum()))
        # F: the map's free points at capacity, by simulation with kills all over
        m = Map(d["map"])
        rng = np.random.default_rng(0)
        Fs = []
        for how in (3, 6, 9):
            s = Sim(m, rng)
            for z in range(160):
                for _ in range(14):
                    s.move()
                s.kill(np.isin(np.arange(len(s.x)), rng.choice(len(s.x), min(how, len(s.x)), replace=False)))
                Fs.append((how, s.free().sum()))
                s.round()
        FF = {h: float(np.mean([v for k, v in Fs if k == h])) for h in (3, 6, 9)}
        F = FF[6]
        r["free points on the map at a round (simulated at capacity, by deaths a round)"] = FF
        # live mobs on our platforms, every 0.5 s
        fr = np.arange(0, len(T), 30)
        live = {g: np.zeros(len(fr)) for g in G}
        for i, (fi, x, y, s, st) in d["tr"].items():
            if i in d["births"]:
                k = (fi % 30 == 0) & (st != 1)
                for g in G:
                    z = fi[k][on(g, x[k], y[k])] // 30
                    np.add.at(live[g], z, 1)
        both = sum(live.values())
        per_min = 60 / P7
        r["blocks"] = []
        for A in range(0, int(T[-1]), 300):
            w = (R >= A) & (R < A + 300)
            mins = (min(A + 300, T[-1]) - A) / 60
            c0, c1 = b[0, w].sum() / max(1, f[0, w].sum()), b[1, w].sum() / max(1, f[1, w].sum())
            c = b[:, w].sum() / f[:, w].sum()
            se = np.sqrt(b[:, w].sum()) / f[:, w].sum()
            u, o = ((tk >= A) & (tk < A + 300)).sum() / mins, ((to >= A) & (to < A + 300)).sum() / mins
            hh = (td >= A) & (td < A + 300) & here
            r["blocks"].append(dict(t=A, births_ours_min=round(b[0, w].sum() / mins, 1), kills_on_ours_min=[round((hh & ours).sum() / mins, 1), round((hh & ~ours).sum() / mins, 1)],
                                    live_on_ours=round(float(both[(T[fr] >= A) & (T[fr] < A + 300)].mean()), 2), none_live_share=round(float((both[(T[fr] >= A) & (T[fr] < A + 300)] == 0).mean()), 2),
                                    free_points_ours=round(f[0, w].mean(), 1), chance_ours=round(c0, 3), chance_elsewhere_in_view=round(c1, 3),
                                    map_deaths_min=[round(c * F * per_min, 1), round(se * F * per_min, 1)], our_kills_min=round(u, 1), others_seen_min=round(o, 1), unseen_min=round(c * F * per_min - u - o, 1)))
        cc = np.array([[z["chance_ours"], z["chance_elsewhere_in_view"]] for z in r["blocks"]])
        r["chance by block, ours against elsewhere, corr"] = round(float(np.corrcoef(cc.T)[0, 1]), 2)
        r["births on our platforms"] = dict(all=int(b[0].sum()), a_minute=round(b[0].sum() / (T[-1] / 60), 1), a_round=L.pc(b[0]), rounds_with_none=round(float((b[0] == 0).mean()), 2))
        # explain
        ok = f[0] > 0
        blk = (R // 300).astype(int)
        tr_, te = ok & (blk % 2 == 1), ok & (blk % 2 == 0)
        prev = np.r_[0, b[1][:-1] + b[0][:-1]] / np.maximum(1, np.r_[1, f[0][:-1] + f[1][:-1]])
        ew = np.zeros(nR)
        nb, nf = 0., 0.
        for k in range(nR):
            ew[k] = (nb + 1) / (nf + 6)
            nb, nf = .8 * nb + b[:, k].sum(), .8 * nf + f[:, k].sum()
        same = (b[1] + .5) / (f[1] + 3)
        lin = lambda D_, u: (D_ + u) * f[0] / F  # noqa: E731
        us = np.arange(0, 15, .25)
        fit = lambda D_: us[int(np.argmax([ll(lin(D_, u)[tr_], b[0][tr_]) for u in us]))]  # noqa: E731
        c0 = b[0][tr_].sum() / f[0][tr_].sum()
        M = {"constant chance x free points": c0 * f[0]}
        for nm, D_ in (("our kills + u", kU), ("our kills + the others' deaths seen + u", kU + kO)):
            u = fit(D_)
            M[f"{nm} = {u}"] = lin(D_, u)
        off = np.log(np.maximum(f[0], .1))
        for nm, X in (("log-linear: our kills, others' seen", np.c_[np.ones(nR), kU, kO]), ("log-linear: the births of the last rounds in view", np.c_[np.ones(nR), np.log(ew)]),
                      ("log-linear: all three", np.c_[np.ones(nR), kU, kO, np.log(ew)]), ("(not a forecast) + the births elsewhere in view at the same round", np.c_[np.ones(nR), kU, kO, np.log(ew), np.log(same)])):
            w = poisson(X[tr_], b[0][tr_], off[tr_])
            M[nm + " " + str(w.round(2).tolist())] = np.exp(X @ w + off)
        sat = ll(b[0][te] + 1e-9, b[0][te])
        base = ll(M["constant chance x free points"][te], b[0][te])
        r["explain (graded on the blocks not fitted)"] = {k: dict(corr=round(float(np.corrcoef(v[te], b[0][te])[0, 1]), 3), deviance_explained=round((ll(v[te], b[0][te]) - base) / (sat - base), 3),
                                                                  expected=round(float(v[te].sum()), 1), seen=int(b[0][te].sum())) for k, v in M.items()}
        for nm, D_ in (("only the kills on the whole screen, no u", kU + kO), ("our kills alone, no u", kU)):
            e = lin(D_, 0)[ok]
            r["share of our platforms' births expected from " + nm] = [round(float(e.sum()), 1), int(b[0][ok].sum()), round(float(e.sum() / b[0][ok].sum()), 2)]
        X = np.c_[kU, kO, np.ones(nR)] * (f[0] / F)[:, None]
        w = np.linalg.lstsq(X, b[0], rcond=None)[0]
        res = b[0] - X @ w
        cov = np.linalg.inv(X.T @ X) * res.var()
        r["least squares: births = (a x our kills + b x others' seen + u) x free here / F"] = [(round(float(z), 2), round(float(s), 2)) for z, s in zip(w, np.sqrt(np.diag(cov)))]
        # foresee
        r["by others' deaths seen since the last round"] = {k: dict(rounds=int(m_.sum()), births=int(b[0][m_].sum()), a_free_point=round(float(b[0][m_].sum() / max(1, f[0][m_].sum())), 3), any=round(float((b[0][m_] > 0).mean()), 2), mean=round(float(b[0][m_].mean()), 2))
                                                             for k, m_ in (("0", ok & (kO == 0)), ("1", ok & (kO == 1)), ("2", ok & (kO == 2)), ("3+", ok & (kO >= 3))) if m_.sum()}
        r["by our own kills since the last round"] = {k: dict(rounds=int(m_.sum()), a_free_point=round(float(b[0][m_].sum() / max(1, f[0][m_].sum())), 3), any=round(float((b[0][m_] > 0).mean()), 2), mean=round(float(b[0][m_].mean()), 2))
                                                       for k, m_ in (("0", ok & (kU == 0)), ("1", ok & (kU == 1)), ("2", ok & (kU == 2)), ("3+", ok & (kU >= 3))) if m_.sum()}
        # within the same 5-minute block: is a round with more others' deaths a round with more births
        z = lambda v: v - np.array([v[ok & (blk == k)].mean() if (ok & (blk == k)).any() else 0 for k in blk])  # noqa: E731
        ch = b[0] / np.maximum(1, f[0])
        rng = np.random.default_rng(2)
        obs = float(np.corrcoef(z(kO)[ok], z(ch)[ok])[0, 1])
        perm = []
        for _ in range(1000):
            v = kO.copy()
            for k in set(blk.tolist()):
                i = np.nonzero(blk == k)[0]
                v[i] = np.roll(v[i], rng.integers(1, max(2, len(i))))
            perm.append(np.corrcoef(z(v)[ok], z(ch)[ok])[0, 1])
        r["within a block, corr of others' deaths seen with the next round's chance"] = dict(seen=round(obs, 3), chance_p95=round(float(np.percentile(perm, 95)), 3), p=round(float(np.mean(np.array(perm) >= obs)), 3))
        tb = np.sort([x["t"] for x in d["births"].values() if x["how"] == "faded in" and x["point"] is not None])
        tm = np.sort([x["t"] for x in d["births"].values() if x["how"] == "faded in" and x["point"] is not None and mine[[p["i"] for p in pts].index(x["point"])]])
        aft = lambda t: np.array([((tm > v) & (tm <= v + P7)).sum() for v in t])  # noqa: E731
        rnd = [aft((to + s) % T[-1]) for s in np.linspace(60, T[-1] - 60, 100)]
        r["a birth on our platforms in the 7.08 s after another's death seen"] = dict(n=len(to), any=round(float((aft(to) > 0).mean()), 3), mean=round(float(aft(to).mean()), 2), at_shifted_times=[round(float(np.mean([(z > 0).mean() for z in rnd])), 3), round(float(np.max([(z > 0).mean() for z in rnd])), 3)], mean_shifted=round(float(np.mean([z.mean() for z in rnd])), 2))
        # the moment: from the last birth cluster seen anywhere before
        cl = [c.mean() for c in np.split(tb, np.where(np.diff(tb) > .5)[0] + 1)]
        cm = [c for c in np.split(tm, np.where(np.diff(tm) > .5)[0] + 1)]
        e, gap = [], []
        for c in cm:
            p = [x for x in cl if x < c.mean() - 2]
            if p:
                g = c.mean() - p[-1]
                e.append((g + P7 / 2) % P7 - P7 / 2)
                gap.append(round(g / P7))
        e = np.array(e)
        r["the moment of a birth on ours, from the last birth seen before it"] = dict(n=len(e), within_05=round(float((np.abs(e) < .5).mean()), 3), within_025=round(float((np.abs(e) < .25).mean()), 3), chance=round(1 / P7, 3), abs_error=L.pc(np.abs(e)), rounds_since_the_anchor=L.pc(gap))
        r["the wait at a random moment for the next birth on ours, s"] = L.pc([tm[np.searchsorted(tm, t)] - t for t in np.arange(0, tm[-1] - 1, 1)])
        em = np.arange(0, T[-1], .5)[:len(both)]
        ez = np.nonzero((both[1:] == 0) & (both[:-1] > 0))[0] + 1
        w = [tm[np.searchsorted(tm, em[i])] - em[i] for i in ez if em[i] < tm[-1]]
        r["our platforms just emptied -> the next birth on them, s"] = dict(n=len(w), q=L.pc(w))
        # sim
        r["sim"] = simulate(m, [k for k in range(m.n) if m.node[k] in G], G)
        # circuit
        r["circuit"] = circuit(a, G, live, T, fr, tm, d, pts)
        print("==", n)
        for k, v in r.items():
            print("  ", k)
            for x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else [("", v)]):
                print("      ", *x)
        L.save("platform", n, r)


def simulate(m, pt, G, reps=60, minutes=12, rate=25.0):
    """The player stands on the platforms G and kills there at up to `rate` a minute while a mob lives on them; the others kill
    r a minute, at random among the mobs elsewhere. From a full map. -> our kills a minute, minute by minute."""
    out = {}
    for r in (0, 5, 10, 20, 30, 40, 50, 60):
        K = np.zeros((reps, minutes))
        alive = []
        for rep in range(reps):
            rng = np.random.default_rng(rep)
            s = Sim(m, rng)
            nxt, last_full = rng.random() * P7, False
            t = 0.
            while t < minutes * 60:
                if t >= nxt:
                    if len(s.x) < s.C:
                        s.round()
                        nxt += P7
                    else:
                        nxt += P7 / 7
                s.move()
                own = np.isin(s.nd, G)
                z = np.zeros(len(s.x), bool)
                if own.any() and rng.random() < rate / 60 * DT:
                    z[rng.choice(np.nonzero(own)[0])] = True
                    K[rep, int(t // 60)] += 1
                oth = np.nonzero(~own)[0]
                k = min(rng.poisson(r / 60 * DT), len(oth))
                if k:
                    z[rng.choice(oth, k, replace=False)] = True
                s.kill(z)
                if t > minutes * 30:
                    alive.append(own.sum())
                t += DT
        out[f"others {r} a minute"] = dict(our_kills_by_minute=K.mean(0).round(1).tolist(), last_6_minutes=round(float(K[:, 6:].mean()), 1), sd_of_a_minute=round(float(K[:, 6:].std()), 1), live_on_ours=round(float(np.mean(alive)), 2))
    return out


def circuit(a, G, live, T, fr, tm, d, pts):
    """Visits to the platforms: stands of 1 s and more on one of G; an arrival = the first stand after one on the other."""
    nd = a.nd[fr]
    runs, k = [], 0
    while k < len(fr):
        j = k
        while j < len(fr) and nd[j] == nd[k]:
            j += 1
        if nd[k] in G:
            if runs and runs[-1][0] == nd[k] and not any(nd[q] > 0 and nd[q] != nd[k] for q in range(runs[-1][2], k)):
                runs[-1][2] = j
            else:
                runs.append([int(nd[k]), k, j])
        k = max(j, k + 1)
    runs = [r for r in runs if r[2] - r[1] >= 2]
    node = {p["i"]: p["node"] for p in pts}
    born = {g: np.sort([x["t"] for x in d["births"].values() if x["point"] is not None and node[x["point"]] == g]) for g in G}
    out, last = [], {}
    for g, i, j in runs:
        if g in last and any(z[0] != g and last[g] <= z[1] < i for z in runs):
            t0, t1 = T[fr[last[g] - 1]], T[fr[i]]
            out.append((g, t1 - t0, live[g][last[g] - 1], live[g][i], ((born[g] > t0) & (born[g] <= t1)).sum()))
        last[g] = j
    o = np.array(out, float)
    r = {"arrivals": len(o), "seconds away": L.pc(o[:, 1])}
    for x, y in ((0, 5), (5, 10), (10, 20), (20, 40), (40, 1e9)):
        m = (o[:, 1] >= x) & (o[:, 1] < y)
        if m.any():
            r[f"{x}-{y:.0f} s"] = dict(n=int(m.sum()), left=round(float(o[m, 2].mean()), 2), born_since=round(float(o[m, 4].mean()), 2), found=round(float(o[m, 3].mean()), 2), se=round(float(o[m, 3].std() / np.sqrt(m.sum())), 2), any=round(float((o[m, 3] > 0).mean()), 2))
    e = o[:, 2] + o[:, 4]
    r["left + born since, against found: mean error, sd, corr"] = [round(float((e - o[:, 3]).mean()), 2), round(float((e - o[:, 3]).std()), 2), round(float(np.corrcoef(e, o[:, 3])[0, 1]), 2)]
    r["seconds away against found, corr"] = round(float(np.corrcoef(o[:, 1], o[:, 3])[0, 1]), 2)
    from mv_b_rounds import on_screen, ui_of
    ui, sees = ui_of(d), {}
    for g in G:
        lx, ly = a.lines[a.rep.get(g, g)]
        x = np.linspace(lx[0] + 10, lx[-1] - 10, 15)
        sees[g] = np.array([on_screen(d, i, x, np.interp(x, lx, ly), ui).mean() if not np.isnan(d["cam"][i, 0]) else 0 for i in fr])
    for g in G:
        for h in G:
            m = nd == h
            r[f"standing on {h}: share of platform {g} in view, mean, p10"] = [round(float(sees[g][m].mean()), 2), round(float(np.percentile(sees[g][m], 10)), 2)]
    return r


if __name__ == "__main__":
    main()
