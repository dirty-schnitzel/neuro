"""Movement plan, G2 question 5: the delay key -> picture as an unknown the run measures from its own jumps.

    python tools/nav/mv_g2_delay.py [REF K1 K2 ...]      -> G2/delay.json

One measurement = one LEVEL jump (lands on the floor it left): a parabola through the feet, its crossing of the floor before the first
air frame, less the jump key's time AS RECORDED (the adapter's shift taken off again); amend_move_lib.C.jumps, RMS < 1.5 px, >= -20 ms;
the jump is matched to a take-off within 0.25 s of its key, so a delay up to about 0.2 s can be found. It is known at the landing (0.57 s
after). `60` / `30` = the picture's looks a second it is fitted on; the runs use `30`.
  start    from every jump on: the median of the first N, against the whole capture's median (K2: of its side of the step)
  settle   the N from which on the median of the first n stays within 5 / 15 ms for every n up to 40
  notice   (a) the running median of the last N has crossed half the step; (b) a CUSUM on the jumps (deviations from the median of the
           first 30, clipped to 30 ms, slack 6 ms, alarm 60 ms), its false alarms an hour; on K2's real step and on 13 ms steps put into
           REF, K1 and K2's first part at 200 random jumps
  flags    the forward model at 30 looks (10 px, 2 runs) with the delay believed = the median of the last N jumps landed so far (before
           the first: the first's), against the true delay and against fixed errors; false flags a minute of normal play, throws flagged
"""
import bisect
import sys

import numpy as np

from mv_g2_lib import I, V, args, extra, pc, save, track, txt
from mv_g_model import observe

NS = (1, 3, 5, 10, 20, 40)


def measured(tr, s, step):
    """-> sorted [(key time aligned, known at (picture clock), delay as recorded)]"""
    c = tr.c
    q = c.__class__.__new__(c.__class__)
    q.__dict__.update(c.__dict__)
    ix = np.arange(0, tr.n, step)
    q.T, q.me, q.place, q.node, q.n = tr.T[ix], tr.me[ix], tr.place[ix], tr.node[ix], len(ix)
    q.pr = {k: [[a - extra(s, a), b - extra(s, a)] for a, b in v] for k, v in c.pr.items()}
    return sorted((j["t"] + extra(s, j["t"] + (I.delay(s)[0][1] if s in I.CARD else 0)), j["landing"], j["to_fit"]) for j in q.jumps()
                  if j.get("fit") and j["rms"] < 1.5 and j["to_fit"] > -0.02)


def cusum(v, base, slack=0.006, bar=0.060):
    up = dn = 0.0
    for n, x in enumerate(v):
        d = max(-0.03, min(0.03, x - base))
        up, dn = max(0.0, up + d - slack), max(0.0, dn - d - slack)
        if max(up, dn) > bar:
            return n + 1
    return None


def main():
    for s in args():
        tr, e = track(s)
        res = {}
        cut = [z[0] for z in I.delay(s)[1:]] if s in I.CARD else []
        J = {60: measured(tr, s, 1), 30: measured(tr, s, 2)}
        mins = (tr.T[-1] - tr.T[0]) / 60
        # the start
        for hz in (60, 30):
            t, v = np.array([j[1] for j in J[hz]]), np.array([j[2] for j in J[hz]])
            sides = [(0, len(t))] if not cut else [(0, int(np.searchsorted(t, cut[0]))), (int(np.searchsorted(t, cut[0])), len(t))]
            for a, b in sides:
                w, tw = v[a:b], t[a:b]
                true = float(np.median(w))
                tab, settle = {}, {5: [], 15: []}
                for n in (1, 2, 3, 5, 8, 12, 20, 30):
                    m = np.array([np.median(w[i:i + n]) - true for i in range(len(w) - n + 1)]) * 1000
                    tab[n] = dict(within5=round(float(np.mean(abs(m) <= 5)), 3), within15=round(float(np.mean(abs(m) <= 15)), 3),
                                  worst=round(float(abs(m).max()), 1), n=len(m))
                secs = {5: [], 15: []}
                for i in range(len(w) - 40):
                    m = np.array([abs(np.median(w[i:i + n]) - true) * 1000 for n in range(1, 41)])
                    for lim in (5, 15):
                        bad = np.flatnonzero(m > lim)
                        k = 1 if not len(bad) else int(bad[-1]) + 2
                        settle[lim].append(k)
                        secs[lim].append(tw[min(len(tw) - 1, i + k - 1)] - tw[i])
                nm = f"{hz} looks, jumps {a}-{b}"
                res[nm] = dict(median_ms=round(true * 1000, 1), spread_ms=pc(w * 1000, 1), a_minute=round(len(v) / mins, 1), table=tab,
                               settle5=pc(settle[5], 0), settle15=pc(settle[15], 0), settle5_s=pc(secs[5], 0), settle15_s=pc(secs[15], 0))
                print(f"== {s} {nm}: median {true * 1000:.1f} ms, one jump {txt(pc(w * 1000, 1))}; {len(v) / mins:.1f} level jumps a minute")
                print("   N: within 5 ms / 15 ms / worst ms", {n: (x["within5"], x["within15"], x["worst"]) for n, x in tab.items()})
                print(f"   settles within 5 ms after N {txt(pc(settle[5], 0))} (s {txt(pc(secs[5], 0))}); within 15 ms {txt(pc(settle[15], 0))}")
        # the step
        t, v = np.array([j[1] for j in J[30]]), np.array([j[2] for j in J[30]])
        end = int(np.searchsorted(t, cut[0])) if cut else len(t)
        false = {}
        k = 30
        base, n_al = np.median(v[:30]), 0
        while k < end:                                       # false alarms: re-based on the 30 before each alarm
            a = cusum(v[k:end], base)
            if a is None:
                break
            n_al += 1
            k += a
            base = np.median(v[max(0, k - 30):k])
        hours = (t[end - 1] - t[0]) / 3600
        rng = np.random.default_rng(1)
        rows = {"cusum": []} | {n: [] for n in NS}
        rsec = {"cusum": []} | {n: [] for n in NS}
        for i in rng.integers(40, max(41, end - 60), 200):
            for sg in (-1, 1):
                w = v[:end].copy()
                w[i:] += sg * 0.013
                a = cusum(w[i:], np.median(w[i - 30:i]))
                rows["cusum"].append(a)
                rsec["cusum"].append(None if a is None else t[i + a - 1] - t[i - 1])
                for n in NS:
                    b0 = np.median(w[max(0, i - 40):i])
                    a = next((q for q in range(1, end - i + 1) if sg * (np.median(w[max(0, i + q - n):i + q]) - b0) >= 0.0065), None)
                    rows[n].append(a)
                    rsec[n].append(None if a is None else t[i + a - 1] - t[i - 1])
        res["made-up 13 ms steps"] = {str(k): dict(jumps=pc(x, 0), seconds=pc(rsec[k], 0), never=sum(z is None for z in x)) for k, x in rows.items()}
        res["cusum false alarms"] = [n_al, round(hours, 2)]
        print(f"  a made-up 13 ms step noticed after (jumps; s) - the CUSUM's false alarms {n_al} in {hours:.2f} h:")
        for k, x in rows.items():
            print(f"     {k}: {txt(pc(x, 0))}; s {txt(pc(rsec[k], 0))}; never {sum(z is None for z in x)}")
        if cut:
            w = v[end:]
            old = float(np.median(v[:end]))
            real = {"cusum": cusum(w, np.median(v[end - 30:end]))}
            step = float(np.median(w)) - old
            for n in NS:
                real[n] = next((q for q in range(1, len(w) + 1) if np.median(v[max(0, end + q - n):end + q]) - old >= step / 2), None)
            res["the real step"] = dict(at=cut[0], ms=round(step * 1000, 1),
                                        noticed={str(k): None if a is None else [a, round(float(t[end + a - 1] - cut[0]), 1)] for k, a in real.items()})
            print(f"  THE REAL STEP at {cut[0]}: {step * 1000:.1f} ms; noticed [jumps, s]:", res["the real step"]["noticed"])
            print("   the 20 jumps before / after it, ms:", np.round(v[end - 20:end] * 1000), np.round(w[:30] * 1000))
        # the flags
        idx = np.arange(0, tr.n, 2)
        TT = tr.T[idx]
        true_al = tr.lag                                     # the aligned keys' own
        ex = np.array([extra(s, x) for x in TT])
        run = {"true": np.zeros(len(idx))}
        for d in (-30, -15, -13, -5, 5, 13, 15, 30):
            run[f"wrong by {d:+d} ms"] = np.full(len(idx), -d / 1000)     # believed longer by d: the keys taken later
        for n in NS + (10 ** 6,):
            est, known = [], []
            for q in range(len(v)):
                est.append(float(np.median(v[max(0, q + 1 - n):q + 1])))
                known.append(t[q])
            kk = np.searchsorted(known, TT - 0.03)
            run[f"median of the last {n}" if n < 10 ** 6 else "median of all so far"] = true_al - (np.array([est[max(0, z - 1)] for z in kk]) - ex)
        if cut:
            run["never noticing the step"] = np.where(TT < cut[0], 0.0, cut and (I.delay(s)[1][1] - I.delay(s)[0][1]))
        flags = {}
        for spread in (0.017, 0.028):
            for name, noise in run.items():
                r = observe(tr, idx=idx, noise=noise, spread=spread, limit=10.0, runs=2)
                fa, m, lags, hid = V.judge(tr, e, r)
                ok = V.normal(tr, e, r["t"])
                dt = np.diff(r["t"], append=r["t"][-1])
                part = {}
                for nm, a, b in (("before", 0, cut[0]), ("after", cut[0], 1e9), ("2 min after", cut[0], cut[0] + 120)) if cut else ():
                    w = ok & (r["t"] >= a) & (r["t"] < b)
                    part[nm] = [int((w & r["flag"]).sum()), round(float(dt[w].sum()) / 60, 2)]
                off = pc(-noise * 1000, 1)
                flags[f"{spread} {name}"] = dict(false_min=round(fa, 2), throws=V.say(lags), off_ms=off, part=part)
                print(f"  copies +-{spread * 1000:.0f} ms, {name:26s} false {fa:5.2f}/min; throws {V.say(lags):38s} believed - true ms "
                      f"{off['p10']} / {off['p50']} / {off['p90']}  {part or ''}", flush=True)
        res["flags"] = flags
        save("delay", s, res)


if __name__ == "__main__":
    main()
