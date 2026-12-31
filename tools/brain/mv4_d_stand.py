"""PLAN-movement MV-4, measurement D, questions 3-5: STANDING by one rule for a recording and a live hunt; the answer to a new mob; presses that are no move.

    python tools/brain/mv4_d_stand.py       -> mv4/d/stand.json, answers.json; prints

  standing  from the position 30 times a second: the feet's x moved 12 px or less between 0.25 s before and 0.25 s after the look, in a run of 0.3 s or
            more, not in the air; on a rope (and y within 6 px too) it is `hanging`, counted apart.
"""
import bisect
import collections
import json
import sys

import numpy as np

from mv4_d_acts import D, HOME, LIVE, OUT, runs


def still30(d):
    a = d.a
    k = np.arange(0, a.n, 2)                                            # 30 looks a second
    T, x, y, pl = a.T[k], a.x[k], a.y[k], a.pl[k]
    n = len(k)
    lo, hi = np.maximum(np.arange(n) - 8, 0), np.minimum(np.arange(n) + 8, n - 1)
    rope = pl == a.cp.ROPE
    s = (np.abs(x[hi] - x[lo]) <= 12) & (pl != a.cp.AIR) & (~rope | (np.nan_to_num(np.abs(y[hi] - y[lo]), nan=99) <= 6))
    for m in (s & rope, s & ~rope):
        for i, j in runs(m):
            if T[j - 1] - T[i] < .3:
                s[i:j] = False
    out = np.repeat(s, 2)[:a.n]
    return out & (a.pl != a.cp.ROPE), out & (a.pl == a.cp.ROPE)


def q3(ds, R):
    for s, d in ds.items():
        a = d.a
        st, ha = still30(d)
        m = np.zeros(a.n, bool)
        for i, j in d.S["both"]:
            m[i:j] = True
        old = np.zeros(a.n, bool)
        for i, j in d.e.stretches(d.e.hm == 0):
            old[i:j] = True
        r10, r2 = np.zeros(a.n, bool), np.zeros(a.n, bool)
        for x, y, _ in a.rests:
            r2[a.ix(x):a.ix(y)] = True
            if y - x >= 10:
                r10[a.ix(x):a.ix(y)] = True
        rope = a.pl == a.cp.ROPE
        sec = lambda z: float(a.dt[z].sum())  # noqa: E731
        print(f"#### {s}")
        # A2's own way: `stand, no key` + `rope` + `stand, key` of the stretches of the first wave
        o = {k: sec(old & (d.e.act == k)) for k in ("stand, no key", "stand, key", "rope")}
        hang_rest = sec(old & (d.e.act == "rope") & r10)
        t = sec(old)
        print("  A2's classes on A2's stretches:", {k: round(100 * v / t, 1) for k, v in o.items()}, "all three", round(100 * sum(o.values()) / t, 1), "| the rope's still time out of both", round(100 * (o["stand, no key"] + o["stand, key"]) / (t - o["rope"]), 1),
              "| only its rests of 10 s+ out", round(100 * (sum(o.values()) - hang_rest) / (t - hang_rest), 1), "| s", round(t), {k: round(v) for k, v in o.items()}, round(hang_rest))
        for nm, e in (("the stretches of this measurement", m), ("A2's stretches", old)):
            for lab, base in (("all rests kept", e), ("rests of 10 s+ out", e & ~r10), ("rests of 2 s+ out", e & ~r2)):
                t = sec(base)
                hz = base & ~ha
                v = dict(s=round(t), rope_in=round(100 * sec(base & (st | ha)) / t, 1), stand_over_all=round(100 * sec(base & st) / t, 1), hang_cut_from_both=round(100 * sec(hz & st) / sec(hz), 1))
                R[f"{s}, {nm}, {lab}"] = v
                print(f"  {nm}, {lab}:", v)
        # windows; standing with the hang cut from both, rests in and rests of 10 s+ out
        for wl in (120, 1200):
            if a.T[-1] < wl:
                continue
            for lab, base in (("rests kept", m & ~ha), ("rests of 10 s+ out", m & ~ha & ~r10)):
                v = []
                for t0 in np.arange(0, a.T[-1] - wl + 1, wl if wl == 120 else 60):
                    k = slice(a.ix(t0), a.ix(t0 + wl))
                    e, x = float(a.dt[k][base[k]].sum()), float(a.dt[k][base[k] & st[k]].sum())
                    v.append((round(e, 1), round(100 * x / e, 1) if e > 0 else None))
                z = [b for e, b in v if b is not None and e >= (5 if wl == 120 else 0)]
                R[f"{s}, {wl} s windows, {lab}"] = v
                print(f"  windows of {wl} s, {lab}: empty s / standing %:", v)
                if z:
                    print("     p10/50/90 of those with 5 s or more:", np.percentile(z, (0, 10, 50, 90, 100)).round(1), len(z), "in 20-60 %:", sum(20 <= b <= 60 for b in z))
        rng = np.random.default_rng(2)
        for lab, base in (("rests kept, hang cut", m & ~ha), ("rests of 10 s+ and hang cut", m & ~ha & ~r10), ("rests kept, rope standing too", m)):
            per = [(float(a.dt[i:j][base[i:j]].sum()), float(a.dt[i:j][base[i:j] & (st | (ha if 'too' in lab else st))[i:j]].sum())) for i, j in d.S["both"]]
            per = np.array([p for p in per if p[0] > 0])
            for want in (60, 120, 200, 400):
                k = max(int(round(want / per[:, 0].mean())), 1)
                b = []
                for _ in range(4000):
                    z = per[rng.integers(0, len(per), k)]
                    b.append(100 * z[:, 1].sum() / z[:, 0].sum())
                b = np.array(b)
                R[f"{s}, resampled {want} s, {lab}"] = dict(stretches=k, p=np.percentile(b, (5, 10, 50, 90, 95)).round(1).tolist(), inside=round(float(np.mean((b >= 20) & (b <= 60))), 2))
                print(f"  {lab}: a hunt with {want} s empty ({k} stretches): 5/10/50/90/95 %", np.percentile(b, (5, 10, 50, 90, 95)).round(1), "inside 20-60:", round(float(np.mean((b >= 20) & (b <= 60))), 2))
        # by the length of the stretch
        for lo, hi in ((.5, 2), (2, 5), (5, 10), (10, 99)):
            z = np.zeros(a.n, bool)
            n = 0
            for i, j in d.S["both"]:
                if lo <= a.T[j - 1] - a.T[i] < hi:
                    z[i:j] = True
                    n += 1
            if n:
                print(f"  stretches of {lo}-{hi} s: n {n}, {sec(z):.0f} s, standing {100 * sec(z & st) / sec(z):.0f} %, hanging {100 * sec(z & ha) / sec(z):.0f} %")


def first_seen(a):
    f = {}
    for i, ms in enumerate(a.cp.mobs):
        for m in ms:
            f.setdefault(m[0], i)
    return f


def q4(ds, R):
    rows = []
    for s, d in ds.items():
        a, T = d.a, d.a.T
        born = first_seen(a)
        press = sorted((p, k) for k in ("left", "right", "up", "down", "shift", "space", "c") for p, _ in a.cp.pr.get(k, []))
        pt = [p for p, _ in press]
        ct = [c["t"] for c in a.casts]
        for r in d.st:
            if r["why"] != "mob":
                continue
            j = r["j"]
            A = [z for z in d.acts if z["id"] == r["id"]]
            ms = [m for m in a.cp.mobs[min(j + 2, a.n - 1)] if m[5] in LIVE and a.rep.get(int(m[4] or 0)) in HOME and T[j] < d.e.doomed.get(m[0], 1e9)]
            if not ms:
                continue
            m = min(ms, key=lambda z: abs(z[2] - a.x[j]) + (0 if a.rep.get(int(z[4])) == a.floor[j] else 300))
            b = born[m[0]]
            sx = m[2] - a.cp.cam[b][0]
            new = T[j] - T[b] < .3
            sd = np.sign(m[2] - a.x[j])
            k = bisect.bisect_right(pt, T[j])
            c = bisect.bisect_left(ct, T[j])
            i8 = a.ix(T[j] + .8)
            to = a.x[i8] - a.x[j]
            same = a.rep.get(int(m[4])) == a.floor[j]
            rows.append(dict(id=r["id"], cap=s, kind=r["kind"], act=A[-1]["act"], new=bool(new), inside=bool(60 <= sx <= 1306) if np.isfinite(sx) else None, dx=round(float(m[2] - a.x[j])), same=bool(same),
                             in_reach=bool(same and abs(m[2] - a.x[j]) <= 400), key=round(float(pt[k] - T[j]), 2) if k < len(pt) else None, which=press[k][1] if k < len(pt) else None,
                             cast=round(float(ct[c] - T[j]), 2) if c < len(ct) else None, cast_from_birth=round(float(ct[c] - T[b]), 2) if c < len(ct) else None, moved08=round(float(to * sd)),
                             gap08=round(float(abs(m[2] - a.x[j]))), toward_key=bool(any(p <= T[j] and (u is None or u > T[j]) for p, u in a.cp.pr.get("right" if sd > 0 else "left", [])))))
    (OUT / "answers.json").write_text(json.dumps(rows, indent=0), encoding="utf-8")
    p = lambda v: "-" if not len(v) else f"n {len(v)}: " + " | ".join(f"{z:.2f}" for z in np.percentile(v, (0, 10, 50, 90, 100)))  # noqa: E731
    G = {"walk": ("walk",), "hops": ("hops", "hop0"), "stand": ("stand",), "hang": ("hang", "climb"), "change": ("change",), "shot / land / buff": ("shot", "land", "buff")}
    for cap in ("K4", "A1"):
        for g, names in G.items():
            z = [r for r in rows if r["cap"] == cap and r["kind"] == "both" and r["act"] in names]
            if z:
                n = [r for r in z if r["new"]]
                R[f"answer {cap} {g}"] = dict(n=len(z), key=[r["key"] for r in z], cast=[r["cast"] for r in z])
                print(f"{cap} both, in a {g}: n {len(z)} (new-born {len(n)}, on our platform {sum(r['same'] for r in z)}, in reach {sum(r['in_reach'] for r in z)}): first key {p([r['key'] for r in z])}; first cast {p([r['cast'] for r in z])}; key already towards it {sum(r['toward_key'] for r in z)}; which {dict(collections.Counter(r['which'] for r in z))}")
    z = [r for r in rows if r["kind"] == "both" and r["new"] and r["in_reach"]]
    print("new mob on our platform, in reach (K4 + A1):", len(z), "cast from its first frame", p([r["cast_from_birth"] for r in z]), "under 0.5 s:", sum(r["cast_from_birth"] < .5 for r in z), "0.5-0.82:", sum(.5 <= r["cast_from_birth"] < .82 for r in z))
    for lab, y in (("under 150 px", [r for r in z if abs(r["dx"]) < 150]), ("150-400 px", [r for r in z if abs(r["dx"]) >= 150])):
        print("   ", lab, len(y), "moved towards it in the first 0.8 s", p([r["moved08"] for r in y]), "20 px+ towards", sum(r["moved08"] >= 20 for r in y), "away", sum(r["moved08"] <= -20 for r in y), "stayed", sum(abs(r["moved08"]) < 20 for r in y))
    z = [r for r in rows if r["kind"] == "both" and r["new"] and not r["same"]]
    print("new mob on the other platform:", len(z), "first key", p([r["key"] for r in z]), "cast", p([r["cast"] for r in z]))
    # every mob born on the user's own platform, on the whole recording: how soon a kill of it was cast
    for s, d in ds.items():
        a = d.a
        born = first_seen(a)
        v = []
        for k in a.kills:
            if k["vic"] and k["cast"] is not None:
                i = born[k["vic"][0]]
                sx = a.cp.cam[i][0]
                m = next(m for m in a.cp.mobs[i] if m[0] == k["vic"][0])
                if np.isfinite(sx) and 60 <= m[2] - sx <= 1306:
                    v.append(a.casts[k["cast"]]["t"] - a.T[i])
        v = np.array(v)
        print(s, "killing cast after the mob's first frame (born in view):", p(v), "under 0.82 s", int((v < .82).sum()), "under 0.5", int((v < .5).sum()))


def q5(ds, R):
    for s, d in ds.items():
        a, T = d.a, d.a.T
        for kind in ("both", "other"):
            m = np.zeros(a.n, bool)
            for i, j in d.S[kind]:
                m[i:j] = True
            mi = a.dt[m].sum() / 60
            at = lambda t: bool(m[a.ix(t)])  # noqa: E731
            ct = np.array([c["t"] for c in a.casts])
            falls = np.array([c["t"] for c in a.casts])
            pr = [p for k in ("space", "c") for p, _ in a.cp.pr.get(k, [])]
            dry = [p for p in pr if at(p) and np.abs(falls - p).min() > .35]
            C = [c for c in a.casts if at(c["t"])]
            what = collections.Counter()
            L = []
            for c in C:
                i = c["i"]
                v = [(abs(z[2] - a.x[i]), z) for z in a.cp.mobs[i] if abs(z[3] - a.y[i]) < 130]
                near = min(v, key=lambda z: z[0], default=None)
                w = "nothing within 460 px" if near is None or near[0] > 460 else ("a mob the cast before had killed" if T[i] >= d.e.doomed.get(near[1][0], 1e9) else "a mob " + near[1][5]) + (" past 400 px" if near[0] > 400 else "")
                what[w] += 1
                L.append((round(c["t"], 1), w, bool(c["exp"])))
            wd = sorted((p, u if u is not None else p + .1, k) for k in ("left", "right") for p, u in a.cp.pr.get(k, []))
            on, trn = [], 0
            for n, (p, u, k) in enumerate(wd):
                if at(p) and a.pl[a.ix(p)] == a.cp.STAND:
                    i0, i1 = a.ix(p), a.ix(min(u, T[-1]) + .15)
                    if abs(a.x[a.ix(p - .1)] - a.x[i0]) < 4 and np.nanmax(np.abs(a.x[i0:i1 + 1] - a.x[i0])) < 12:
                        turned = n > 0 and wd[n - 1][2] != k
                        trn += turned
                        on.append((round(p, 1), round(u - p, 2), k, "turned" if turned else "same way"))
            bf = [round(float(x), 1) for x, y, _ in a.buffruns if at(x)]
            allb = len(a.buffruns)
            other = collections.Counter(k for k, v in a.cp.pr.items() if k not in ("left", "right", "up", "down", "shift", "space", "c", "1", "2") for p, _ in v if at(p))
            R[f"presses {s} {kind}"] = dict(minutes=round(float(mi), 2), dry=dry, casts=L, on_spot=on, buffs=bf)
            print(f"{s} {kind}, {mi:.1f} min: attack presses with no cast {len(dry)}; casts {len(C)}: {dict(what)}, paid {sum(z[2] for z in L)}; direction taps with no travel {len(on)} ({trn} turned us) {on}; buff runs {len(bf)} of {allb} {bf}; other keys {dict(other)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ds = {s: D(s) for s in ("K4", "A1")}
    R = {}
    q3(ds, R), q4(ds, R), q5(ds, R)
    (OUT / "stand.json").write_text(json.dumps(R, indent=1, default=lambda z: z.item() if hasattr(z, "item") else str(z)), encoding="utf-8")
