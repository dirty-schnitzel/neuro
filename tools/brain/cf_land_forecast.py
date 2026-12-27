"""PART C: how well a mob's place is foretold on CF and K3, from the kept tracks of every live mob (not only those that touched us).

    python tools/brain/cf_land_forecast.py      -> careful/land_forecast.json, land_forecast.txt (prints)

Every 0.5 s, every live mob on a floor and really seen (state live, a track 0.35 s old or more, the place not carried by the tracker): its x now against its x
in s seconds (the nearest sample within 0.03 s, seen too). (a) stay; (b) walk: on at the speed of the last 0.30 s (under 15 px/s = stands), turning at its
floor's ends (the joined floors; one-way seams not known to it). `calm` = no hit on it from 1.0 s before to the end of the horizon; `hit` = the rest.
MOVING = 15 px/s or more now. Error = |foretold - real|, px. A mob that died or left before the horizon is out (counted). (c) the best of both: walk for s seconds of
at most cap s. Also: how often a mob changes direction or state (stand / walk) - the reason for the error.
"""
import json

import cf_rope_lib as R
import numpy as np

OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def main():
    res, S = {}, (0.3, 0.6, 1.0, 1.5)
    for s in ("CF", "K3"):
        w = R.W(s)
        rows, gone = [], {h: 0 for h in S}
        for k, z in w.mobs.items():
            t = z.t[0] + 0.4
            while t < z.t[-1]:
                n = int(np.searchsorted(z.t, t))
                t += 0.5
                if not z.seen[n] or z.floor[n] <= 0 or z.t[n] - z.t[max(0, n - 18)] > 0.5 or not z.seen[max(0, n - 18):n + 1].all():
                    continue
                v = w.v(k, n)
                a, b = R.HALF, w.ends.get(int(z.floor[n]))
                r = [z.kind, v, []]
                h0 = z.hit[(z.t >= z.t[n] - 1.0) & (z.t <= z.t[n])].any()
                for h in S:
                    m = min(int(np.searchsorted(z.t, z.t[n] + h)), len(z.t) - 1)
                    if abs(z.t[m] - z.t[n] - h) > 0.03 or not z.seen[m] or z.dying[n:m + 1].any() or z.floor[m] != z.floor[n]:
                        gone[h] += 1
                        r[2].append(None)
                        continue
                    hit = bool(h0 or z.hit[n:m + 1].any())
                    r[2].append((abs(z.x[m] - w.ahead(k, n, h, "stay")), abs(z.x[m] - w.ahead(k, n, h, "walk")), hit, w.v(k, m)))
                rows.append(r)
        pr(f"\n== {s}: {len(rows)} moments of {len({k for k in w.mobs})} mobs; no real place at the horizon", gone)
        for kind, kn in ((29, "Ligator"), (18, "Jr. Necki")):
            K = [r for r in rows if r[0] == kind]
            sp = np.array([abs(r[1]) for r in K])
            pr(f" {kn}: n {len(K)}, standing {np.mean(sp < 15):.0%}; speed of the walking p10/50/90 {np.round(np.percentile(sp[sp >= 15], [10, 50, 90]))}")
            for j, h in enumerate(S):
                for nm, sel in (("calm", lambda e, r: not e[2]), ("calm, walking", lambda e, r: not e[2] and abs(r[1]) >= 15), ("calm, standing", lambda e, r: not e[2] and abs(r[1]) < 15),
                                ("hit", lambda e, r: e[2])):
                    E = [(r[2][j], r[1]) for r in K if r[2][j] is not None and sel(r[2][j], r)]
                    if len(E) < 5:
                        continue
                    a, b = np.array([e[0][0] for e in E]), np.array([e[0][1] for e in E])
                    kept = np.mean([(abs(e[0][3]) >= 15) == (abs(e[1]) >= 15) and (abs(e[1]) < 15 or e[0][3] * e[1] > 0) for e in E])
                    pr(f"   {h:.1f} s {nm:15} n {len(E):5}  stay p50/90/max {np.percentile(a, 50):4.0f} {np.percentile(a, 90):4.0f} {a.max():4.0f} in 40: {np.mean(a <= 40):4.0%}   walk {np.percentile(b, 50):4.0f} {np.percentile(b, 90):4.0f} {b.max():4.0f} in 40: {np.mean(b <= 40):4.0%}"
                       f"   in 20: {np.mean(a <= 20):4.0%} {np.mean(b <= 20):4.0%}   still doing the same {kept:.0%}")
                    res[f"{s} {kn} {h} {nm}"] = dict(n=len(E), stay=[float(np.percentile(a, q)) for q in (50, 90, 100)], walk=[float(np.percentile(b, q)) for q in (50, 90, 100)],
                                                     stay40=float(np.mean(a <= 40)), walk40=float(np.mean(b <= 40)), same=float(kept))
    (R.L.CAREFUL / "land_forecast.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (R.L.CAREFUL / "land_forecast.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
