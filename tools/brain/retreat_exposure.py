"""R4 of the retreat measurement: EXPOSURE, USER AND BOT, ONE DEFINITION (retreat_lib.py: the sources, the floor band,
"survives").

    python tools/brain/retreat_exposure.py      -> .../threat/retreat/r4.json (+ printed)

For every user stretch (mobs from the shadow tracker AND from world.py, both in the kept replay) and both bot runs
(world.py's mobs; bot2 also the tracker's; bot2 also with our place INFERRED as bot1's is, to show what bot1's missing
place does):
  per frame   the frames inside the stretch where we are seen and not on a rope, taken at 30 a second (every 2nd of
              the user's 60, every bot tick): the share with a mob in the floor band within 30 / 60 / 100 px gap,
              counted two ways - LIVE (any seen live / hit / tentative mob) and SURV (that mob is not seen dying in
              the 1.0 s after the frame: a mob our star in flight is about to kill does not count)
  per cast    the casts (user: replay_combat.user_casts ok; bot: casts.json) at whose moment we are seen, not on a
              rope: the share with a SURVIVING mob (retreat_lib: not dying within 1.3 s) within 30 / 60 / 100 px
Beside it: the median number of mobs in the band within 150 px per frame, and hits a minute.
FOUND (2026-12-13): the mob source (tracker / world.py) and the place source (track / inferred) change no share by more
than 0.005. Casts with a surviving mob within 30 px: JJ2 1.6 % (fit and grade), BK 1.9 %, Beeperz 8.6-9.4 %; bot1
17.8 %, bot2 41.1 %. Frames: JJ2 1.4-2.1 %, BK 3.0 %, Beeperz 6.9-7.7 %; bot1 5.6 %, bot2 6.4 %.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import retreat_lib as L  # noqa: E402
from capload import LIVE  # noqa: E402

LIMITS = (30, 60, 100)


def exposure(S, label):
    step = 1 if S.bot else 2
    nfr = 0
    live = {g: 0 for g in LIMITS}
    surv = {g: 0 for g in LIMITS}
    n150 = []
    for a, b in S.iv:
        i0, i1 = int(np.searchsorted(S.T, a)), int(np.searchsorted(S.T, b))
        for i in range(i0, i1, step):
            x = S.me[i, 0]
            if np.isnan(x) or S.place[i] in ("rope", None):
                continue
            nfr += 1
            gy = S.floor_y(i)
            gl, gs, c150 = 1e9, 1e9, 0
            for m in S.mobs[i]:
                if m[5] not in LIVE or not S.band[0] <= m[3] - gy <= S.band[1]:
                    continue
                g = S.geo.gap(x, m[2], m[1])
                c150 += g < 150
                gl = min(gl, g)
                if g < gs and S.survives(m[0], S.T[i], 1.0):
                    gs = g
            n150.append(c150)
            for lim in LIMITS:
                live[lim] += gl < lim
                surv[lim] += gs < lim
    casts = L.casts_of(S)
    nc = 0
    cs = {g: 0 for g in LIMITS}
    for c in casts:
        if not S.inside(c["t"]):
            continue
        i = S.at(c["t"])
        if np.isnan(S.me[i, 0]) or S.place[i] in ("rope", None):
            continue
        nc += 1
        near = S.near(i, 150) or []
        g = min((m["gap"] for m in near if S.survives(m["id"], c["t"])), default=1e9)
        for lim in LIMITS:
            cs[lim] += g < lim
    return {"source": label, "who": L.who_of(S.spec), "spec": S.spec, "mobs_from": S.mobs_from,
            "place_src": S.place_src, "minutes": round(S.minutes(), 2), "frames": nfr,
            **{f"frames_live<{g}": round(live[g] / max(nfr, 1), 4) for g in LIMITS},
            **{f"frames_surv<{g}": round(surv[g] / max(nfr, 1), 4) for g in LIMITS},
            "casts": nc, **{f"casts_surv<{g}": round(cs[g] / max(nc, 1), 4) for g in LIMITS},
            "mobs_150_p50": float(np.median(n150)) if n150 else None,
            "mobs_150_mean": round(float(np.mean(n150)), 3) if n150 else None,
            "hits": len(S.hits()), "hits_a_min": round(len(S.hits()) / S.minutes(), 3)}


def main():
    rows = []
    for spec in L.USER_SPECS:
        for mf in ("track", "world"):
            rows.append(exposure(L.Src(spec, mf), f"{spec}@{mf}"))
            print(rows[-1])
    rows.append(exposure(L.Src("bot1", "world"), "bot1@world"))
    print(rows[-1])
    rows.append(exposure(L.Src("bot2", "world"), "bot2@world"))
    print(rows[-1])
    rows.append(exposure(L.Src("bot2", "track"), "bot2@track"))
    print(rows[-1])
    S = L.Src("bot2", "world")
    S.place, S.place_src = S.run.place_inf, "inferred"
    rows.append(exposure(S, "bot2@world,place inferred"))
    print(rows[-1])
    # pooled per character / group (frames and casts weighted)
    pooled = {}
    for r in rows:
        if r["who"] == "bot":
            continue
        grp = "BK" if r["spec"] == "BK" else ("fit" if r["spec"] in L.tl.FIT else "grade")
        key = f"{r['who']}/{grp}@{r['mobs_from']}"
        p = pooled.setdefault(key, {"frames": 0, "casts": 0, "minutes": 0.0, "hits": 0,
                                    **{f"f{g}": 0.0 for g in LIMITS}, **{f"l{g}": 0.0 for g in LIMITS},
                                    **{f"c{g}": 0.0 for g in LIMITS}})
        p["frames"] += r["frames"]; p["casts"] += r["casts"]; p["minutes"] += r["minutes"]; p["hits"] += r["hits"]
        for g in LIMITS:
            p[f"f{g}"] += r[f"frames_surv<{g}"] * r["frames"]
            p[f"l{g}"] += r[f"frames_live<{g}"] * r["frames"]
            p[f"c{g}"] += r[f"casts_surv<{g}"] * r["casts"]
    for k, p in pooled.items():
        for g in LIMITS:
            p[f"frames_surv<{g}"] = round(p.pop(f"f{g}") / max(p["frames"], 1), 4)
            p[f"frames_live<{g}"] = round(p.pop(f"l{g}") / max(p["frames"], 1), 4)
            p[f"casts_surv<{g}"] = round(p.pop(f"c{g}") / max(p["casts"], 1), 4)
    L.save("r4.json", {"rows": rows, "pooled": pooled})
    print(f"\n{'source':32} {'min':>6} {'frames':>7} " + " ".join(f"fS<{g:<3}" for g in LIMITS) + "  "
          + " ".join(f"fL<{g:<3}" for g in LIMITS) + f" {'casts':>5} " + " ".join(f"cS<{g:<3}" for g in LIMITS) + "  hits/min")
    for k, r in list(pooled.items()) + [(r["source"], r) for r in rows if r["who"] == "bot"]:
        print(f"{k:32} {r['minutes']:6.1f} {r['frames']:7} " + " ".join(f"{r[f'frames_surv<{g}']:.3f} " for g in LIMITS)
              + " " + " ".join(f"{r[f'frames_live<{g}']:.3f} " for g in LIMITS) + f" {r['casts']:5} "
              + " ".join(f"{r[f'casts_surv<{g}']:.3f} " for g in LIMITS) + f" {r['hits'] / max(r['minutes'], 1e-9):.2f}")


if __name__ == "__main__":
    main()
