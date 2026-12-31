"""Movement plan, item 0, questions 4 and 5: the character of the card captures against REF, and how well the HUD and the
mobs are read through the card.

    python tools/brain/mv_i0_hud.py          -> I0/hud.json, prints

  glitch     a reading that changes and is back at its old value within 5 frames; impossible: above its maximum, a max that
             changes for under 5 s, EXP falling (no level-up)
  held       the gap between two MP falls of one cast (13 or 16) with the attack key down the whole time from the first
             fall to the second, no turn / jump key between: the attack speed, with Claw Booster and without
  healed     an HP potion drunk by the pet in the same frame as the hit: HP RISES by 250 - the hit; found where the `insert`
             slot's count falls (I0/slots_<s>.pkl: capload does not keep the slots)
  tracks     cap.mobs' ids; live = live / hit; a kill's death = mv_a_lib.A.victims (dying -0.2 .. +0.9 s of the EXP step)
"""
import bisect
import glob
import json
import pickle
from collections import Counter, defaultdict

import numpy as np

import mv_i0_card as I

I.register("K1", "K2", align=False)
from amend_move_lib import C, q  # noqa: E402
from mv_a_lib import A  # noqa: E402

CAP = {"REF": "20261210_103325_2#0", **I.CARD}


def slots(s):
    f = I.OUT / f"slots_{s}.pkl"
    if not f.exists():
        cur, log = {}, []
        for p in sorted(glob.glob(str(I.WORK / CAP[s] / "track" / "rows_*.pkl"))):
            with open(p, "rb") as fh:
                for r in pickle.load(fh):
                    for k, v in (r["facts"].get("slots") or {}).items():
                        v = tuple(v) if v else None
                        if cur.get(k) != v:
                            log.append((r["t"], k, cur.get(k), v))
                            cur[k] = v
        f.write_bytes(pickle.dumps(log))
    return pickle.loads(f.read_bytes())


def glitches(v):
    n, i = 0, 1
    ex = []
    while i < len(v):
        if v[i] != v[i - 1]:
            j = next((j for j in range(i + 1, min(len(v), i + 6)) if v[j] == v[i - 1]), None)
            if j is not None:
                n += 1
                ex.append((i, v[i - 1], v[i], j - i))
                i = j
        i += 1
    return n, ex


def main():
    res = {}
    for s in ("REF", "K1", "K2"):
        c, a = C(s), A(s)
        cp = a.cp
        mins = c.dur / 60
        r = res[s] = {}
        # ---- the HUD
        g = {k: glitches(getattr(cp, k)) for k in ("hp", "mp", "exp", "hp_max", "mp_max")}
        d = np.diff(np.array(cp.exp, float))
        r["hud"] = dict(glitches={k: v[0] for k, v in g.items()}, examples={k: v[1][:4] for k, v in g.items() if v[0]},
                        over_max=int(np.sum(c.hp > c.hpmax) + np.sum(c.mp > c.mpmax)), unread=int(np.isnan(c.hp).sum()),
                        exp_falls=[(round(float(c.T[i + 1]), 1), int(d[i])) for i in np.flatnonzero(d < 0)][:6],
                        maxima=sorted({(int(x), int(y)) for x, y in zip(c.hpmax[::50], c.mpmax[::50])}))
        # ---- potions and masked hits
        lg = slots(s)
        cnt = lambda v: v[2] if v and v[0] == "item" else None  # noqa: E731
        drunk = defaultdict(list)
        got = Counter()
        last = {}                                       # the last count read, so an unread slot between hides nothing
        for t, k, o, n in lg:
            if cnt(n) is None:
                continue
            p = last.get(k)
            last[k] = (n[1], n[2])
            if p and p[0] == n[1]:
                if n[2] < p[1]:
                    drunk[k, n[1]].append(t)
                elif n[2] > p[1]:
                    got[k, n[1]] += n[2] - p[1]
        r["slot falls"] = {f"{k[0]} {k[1]}": len(v) for k, v in drunk.items()}
        r["slot rises (picked up)"] = {f"{k[0]} {k[1]}": v for k, v in got.items()}
        ins = sorted(t for (k, _), v in drunk.items() if k == "insert" for t in v)
        seen_h = [z for z in c.hpch if z[2] < 0 and abs(z[2] + 30) > 3]
        rises = [z for z in c.hpch if z[2] > 100]
        r["hits seen as an HP fall"] = len(seen_h)
        r["HP rises over 100"] = q([z[2] for z in rises], 0)
        r["HP rises under 250 (a hit healed in the same frame)"] = sum(100 < z[2] < 250 for z in rises) if s != "REF" else None
        r["HP before a rise"] = q([c.hp[z[3] - 1] for z in rises], 0)
        r["insert falls next to a rise"] = [sum(any(abs(z[1] - t) < 1 for z in rises) for t in ins), len(ins)]
        mr = [z for z in c.mpch if z[2] > 100]
        r["MP rises"] = dict(Counter(int(z[2]) for z in mr).most_common(6))
        r["MP before a rise"] = q([c.mp[z[3] - 1] for z in mr], 0)
        end = [t for k in ("end", "home") for t, _ in c.pr.get(k, [])]
        r["MP rises within 1 s of an MP potion key"] = [sum(any(-0.05 < z[1] - t < 1 for t in end) for z in mr), len(mr)]
        r["HP lowest share"] = round(float(np.nanmin(c.hp / c.hpmax)), 3)
        r["MP share p10/p50"] = [round(float(v), 2) for v in np.nanpercentile(c.mp / c.mpmax, [10, 50])]
        r["casts masked (MP +134 / +184)"] = sum(int(z[2]) in (134, 184) for z in mr)
        # ---- the buffs
        for k, nm, size in (("1", "Haste", 15), ("2", "Claw Booster", 30)):
            f = [z[1] for z in c.mpch if int(-z[2]) == size]
            pr = [d for d, _ in c.pr.get(k, [])]
            pay = [min((t - d for t in f if 0 <= t - d < 1.6), default=None) for d in pr]
            up = sum(min(100.0, (f[i + 1] if i + 1 < len(f) else c.t1) - f[i]) for i in range(len(f)))
            r[nm] = dict(presses=len(pr), casts=len(f), presses_with_a_fall_after=sum(p is not None for p in pay), running=round(up / c.dur, 3),
                         gap_s=q(np.diff(f), 0))
        # ---- the attack speed
        fl = [z for z in c.mpch if int(-z[2]) in (13, 16)]
        turn = sorted(d for k in ("left", "right", "shift") for d, _ in c.pr.get(k, []))
        out = {True: [], False: []}
        for x, y in zip(fl, fl[1:]):
            if y[0] - x[0] > 1.1:
                continue
            h = next((p for p in c.pr["space"] if p[0] <= x[0] and p[1] >= y[0] - 0.1), None)
            if h is None or bisect.bisect_left(turn, x[0] - 0.3) != bisect.bisect_left(turn, y[0]):
                continue
            b = c.up("booster", x[0] - 0.1), c.up("booster", y[0] - 0.1)
            if b[0] == b[1]:
                out[b[0]].append(y[0] - x[0])
        r["held gap, booster"], r["held gap, none"] = q(out[True]), q(out[False])
        pg = [y[0] - x[0] for x, y in zip(fl, fl[1:]) if y[0] - x[0] < 0.9]
        r["all cast gaps under 0.9 s"] = q(pg)
        # ---- EXP
        ex = Counter(int(k["exp"]) for k in a.kills)
        r["exp"] = dict(first=cp.exp[0], last=cp.exp[-1], a_min=round(sum(k["exp"] for k in a.kills) / mins), a_play_min=round(
            sum(k["exp"] for k in a.kills) / (mins - a.secs()["rest"] / 60)), steps=ex.most_common(8), casts_a_kill=round(len(a.casts) / len(a.kills), 2))
        # ---- the mobs
        first, last_, live, onscr = {}, {}, np.zeros(c.n), Counter()
        kinds = Counter()
        for i, ms in enumerate(cp.mobs):
            for m in ms:
                if m[0] not in first:
                    first[m[0]] = i
                    kinds[m[1]] += 1
                last_[m[0]] = i
                live[i] += m[5] in ("live", "hit")
        life = np.array([(cp.T[last_[k]] - cp.T[first[k]]) for k in first])
        r["mobs"] = dict(tracks=len(first), a_min=round(len(first) / mins, 1), life_s=q(life, 2), under_half_s=round(float((life < .5).mean()), 3),
                         live_a_frame=q(live, 0), live_mean=round(float(live.mean()), 2), kinds=dict(kinds.most_common(6)),
                         kills=len(a.kills), a_min_kills=round(len(a.kills) / mins, 1), kills_with_a_death=round(float(np.mean([k["vic"] is not None for k in a.kills])), 3),
                         events=dict(Counter(e.get("ev") for e in cp.events if "mob" in str(e.get("ev")) or "spawn" in str(e.get("ev")))))
        meta = json.loads((I.WORK / CAP[s] / "track" / "meta.json").read_text(encoding="utf-8"))
        r["tracker counters a min"] = {k: round(v / mins, 1) for k, v in meta["tracker_stats"].items()}
        r["code"] = meta["code"], meta["made"]
        pv = [e for e in cp.events if e.get("ev") == "player_new"]
        r["players any share, mv_a_lib (player_new events)"] = round(float((a.M["players"] > 0).mean()), 3), len(pv)
        dr = np.array([len(x) for x in cp.drops])
        r["drops lying a frame"] = q(dr, 0), round(float(dr.mean()), 2)
    res = json.loads(json.dumps(res, default=float))
    (I.OUT / "hud.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for k in res["REF"]:
        print("--", k)
        for s in res:
            print("    ", s, res[s][k])


if __name__ == "__main__":
    main()
