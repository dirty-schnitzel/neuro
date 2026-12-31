"""The damage plan's measurement, question 4: THE BOT'S DRY JUMP-SHOTS - would another chord offset from the user's range
have held the target? Reads only the runs' own files (no GPU, no game): runs/v2/<run>/ticks.jsonl (the tracker's us and
mobs on every tick: timings.track), keys.jsonl (the keys the Motor sent), analyst/casts.json (the run-analyst's casts:
the attack key-down `t`, the kind, the side, `reacted`, and - on 2b1b / 2b1b_2 - the `target` id; on 2b1 the target is
the choice's target on the decision tick `act_t`).

    python tools/brain/damage_offset_bot.py [--tag T] [--force]   -> OUT/bot_T.txt, OUT/bot_T.json
    OUT = F:/dev/maple-corpus/work/utility-plan/damage/offset

DEFINITIONS (beside damage_offset.py's)
  A BOT JUMP-SHOT  a cast of the analyst's with kind in place / moving / backward; its jump key-down = the last jump
                   key-down (the profile's `jump` key) 0..0.6 s before the attack key-down; offset = their difference.
  THE RUN'S LAG    the median, over jump key-downs made standing (the last tick before it: us `stand`), of the first
                   tick with us in the air - the key-down, less half a tick period (the take-off lies between the last
                   standing tick and the first air tick: half a period on average). It stands for the user captures'
                   take-off lag; the judged moment of an offset o = tj + o + lag - 1/60, as on the user's captures.
  OUR FEET there   linear between the two ticks around that moment (the tracker's us, map px); the floor = our feet at
                   the last standing tick before the first air tick; the landing = the first stand / rope tick after it.
  THE TARGET there its record at the tick nearest the moment (by id, within 0.10 s); ALIVE = present and live / hit /
                   tentative at the bot's own judged moment. Its geometry at the jump key-down as damage_offset.py's.
  DRY              `reacted` is False (the analyst's: no reaction of the target, no own number).
  HELD / WINDOWS / POOLS   as damage_offset.py: meowdb's band with the near end, facing = the cast's `side`, R = 330
                   (band.py of the runs: us.throw_band [65, 330, 28, 12.25, 0.25]); the pool = the library's draw at
                   JenkinsJob2's tier (us.swing_s 0.75 s): jump_shot, back_shot for backward.
"""
import argparse
import bisect
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import damage_offset as D  # noqa: E402
import star_lib as S  # noqa: E402

RUNS = ("utility_step2b1", "utility_step2b1b", "utility_step2b1b_2")
SWING = 0.75
R = 330.0


def load_run(run):
    base = S.RUNS / run
    T, US, MOBS, CH = [], [], [], {}
    with open(base / "ticks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            o, tm = r.get("obs") or {}, r.get("timings") or {}
            tr = tm.get("track") or {}
            t = o.get("t")
            if t is None:
                continue
            T.append(float(t))
            us = tr.get("us")
            US.append((float(us[0]), float(us[1]), us[2]) if us and us[0] is not None else (np.nan, np.nan, None))
            MOBS.append([(m[0], int(m[1]), float(m[2]), float(m[3]), m[5]) for m in tr.get("mobs") or []])
            u = tm.get("u") or {}
            if u.get("t") is not None:
                for c in u.get("choices") or []:
                    if c.get("goal") == "combat" and c.get("target") is not None:
                        CH[round(float(u["t"]), 4)] = c.get("target")
    keys = [json.loads(l) for l in open(base / "keys.jsonl", encoding="utf-8") if l.strip()]
    casts = json.loads((base / "analyst" / "casts.json").read_text(encoding="utf-8"))
    return {"T": np.array(T), "US": US, "MOBS": MOBS, "CH": CH, "keys": keys, "casts": casts}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    from neuro import profile as P
    from neuro.motor.library import Library
    prof = P.load(S.ROOT / "profiles" / "JenkinsJob2.toml")
    roles = prof.roles()
    jk, ak = roles["jump"], roles["attack"]
    lib = Library.load(str(D.STYLE), seed=1)
    pools = {k: sorted(float(i["off"]) for i in lib.pool(k, SWING).items if "off" in i) for k in ("jump_shot", "back_shot")}
    L, J = [], {"runs": {}, "pools": {k: D.q(v) for k, v in pools.items()}}
    P_ = L.append
    P_("damage_offset_bot.py: the bot's jump-shots, the offsets that would have held the target (definitions: the "
       "docstring). Pools at tier 0.75: " + "; ".join(f"{k} {D.fq(D.q(v))}" for k, v in pools.items()))
    allrows = []
    for run in RUNS:
        d = load_run(run)
        T, US, MOBS = d["T"], d["US"], d["MOBS"]
        per = float(np.median(np.diff(T)))
        J_ = sorted(e["t"] for e in d["keys"] if e["key"] == jk and e["down"])
        A_ = sorted(e["t"] for e in d["keys"] if e["key"] == ak and e["down"])
        # the run's take-off lag
        lags = []
        for tj in J_:
            i = bisect.bisect_right(T, tj) - 1
            if i < 0 or US[i][2] != "stand":
                continue
            j = i + 1
            while j < len(T) and T[j] - tj <= 0.25 and US[j][2] == "stand":
                j += 1
            if j < len(T) and T[j] - tj <= 0.25 and US[j][2] == "air":
                lags.append(T[j] - tj)
        lag = float(np.median(lags)) - per / 2 if lags else 0.05

        def feet(t):
            i = bisect.bisect_right(T, t) - 1
            if i < 0 or i + 1 >= len(T):
                return None
            a_, b_ = US[i], US[i + 1]
            if np.isnan(a_[0]) or np.isnan(b_[0]):
                c_ = a_ if not np.isnan(a_[0]) else b_
                return None if np.isnan(c_[0]) else (c_[0], c_[1])
            w = (t - T[i]) / max(1e-9, T[i + 1] - T[i])
            return a_[0] + w * (b_[0] - a_[0]), a_[1] + w * (b_[1] - a_[1])

        def mob(t, mid):
            i = int(np.argmin(np.abs(T - t)))
            for dd in range(0, 4):
                for k in (i - dd, i + dd):
                    if 0 <= k < len(T) and abs(T[k] - t) <= 0.10:
                        for m in MOBS[k]:
                            if m[0] == mid:
                                return m
            return None

        rows = []
        for c in d["casts"]:
            if c.get("kind") not in ("in place", "moving", "backward"):
                continue
            ta = float(c["t"])
            k = bisect.bisect_left(J_, ta) - 1
            if k < 0 or ta - J_[k] > 0.6:
                continue
            tj = J_[k]
            tgt = c.get("target")
            if tgt is None and c.get("act_t") is not None:
                tgt = d["CH"].get(round(float(c["act_t"]), 4))
            f = c.get("key_side") or c.get("side")
            presumed = False
            if tgt is None:
                # utility_step2b1 logged no target: PRESUMED = the nearest live mob in front at the jump key-down
                # (its centre 0..R + 31 px ahead, its feet -75..+110 px from ours: the facts' rectangle that run's brain
                # used - star_lib.A_DY), as the brain's box looked then
                i0 = int(np.argmin(np.abs(T - tj)))
                x0 = US[i0][0]
                y0 = US[i0][1]
                cand = [((m[2] - x0) * f, m[0]) for m in MOBS[i0] if m[4] in S.LIVE and 0 <= (m[2] - x0) * f <= R + 31
                        and S.A_DY[0] <= m[3] - y0 <= S.A_DY[1]]
                if not cand or np.isnan(x0):
                    continue
                tgt, presumed = min(cand)[1], True
            # the floor, the take-off, the landing
            i = bisect.bisect_right(T, tj) - 1
            j = i + 1
            while j < len(T) and US[j][2] == "stand" and T[j] - tj <= 0.3:
                j += 1
            if j >= len(T) or US[j][2] != "air":
                continue
            k0 = j - 1
            floor = US[k0][1]
            Lk = j
            while Lk < len(T) and US[Lk][2] not in ("stand", "rope") and T[Lk] - T[j] < 2.0:
                Lk += 1
            tland = T[Lk] if Lk < len(T) else T[-1]
            # the target at the jump key and at the bot's own moment
            m0 = mob(tj, tgt)
            if m0 is None:
                continue
            us0 = feet(tj) or (US[i][0], US[i][1])
            body = S.body(m0[1])
            off = ta - tj
            sweep = []
            o = 0.0
            while tj + o + lag - D.FRAME < tland:
                tm = tj + o + lag - D.FRAME
                ft, m = feet(tm), mob(tm, tgt)
                h = None
                if ft is not None and m is not None:
                    h = m[4] in S.LIVE and D.held_by_band(m[1], m[2], m[3], ft[0], ft[1], f, R)
                elif ft is not None:
                    h = False
                sweep.append((round(o, 4), h))
                o += D.STEP
            tm = ta + lag - D.FRAME
            ft, m = feet(tm), mob(tm, tgt)
            alive = m is not None and m[4] in S.LIVE
            own = bool(alive and ft is not None and D.held_by_band(m[1], m[2], m[3], ft[0], ft[1], f, R))
            row = {"run": run, "t": ta, "tj": tj, "off": off, "kind": c["kind"], "f": f, "target": tgt,
                   "presumed": presumed,
                   "tg_name": S.name(m0[1]), "tg_h": -body[1], "d_c": (m0[2] - us0[0]) * f, "v": m0[3] - floor,
                   "reacted": c.get("reacted"), "alive": alive, "own_held": own, "sweep": sweep, "tland": tland,
                   "rise_at_key": None if ft is None else floor - ft[1], "band_at_key": c.get("band_at_key")}
            pool = pools["back_shot" if c["kind"] == "backward" else "jump_shot"]
            hs = [bool(D.held_at(row, p)) for p in pool]
            row["pool_share"] = float(np.mean(hs))
            row["pool_any"] = any(hs)
            row["pool_held_offsets"] = D.q([p for p, h in zip(pool, hs) if h])
            row["windows"] = D.windows(row)
            row["median_held"] = bool(D.held_at(row, float(np.median(pool))))
            rows.append(row)
        J["runs"][run] = {"lag": round(lag, 4), "lag_n": len(lags), "tick_period": round(per, 4),
                          "jump_shots": len(rows), "casts": len(d["casts"])}
        P_(f"\n=== {run}: casts {len(d['casts'])}; jump-shots with a target found {len(rows)}; the run's lag "
           f"{lag:.3f} s (n {len(lags)}, tick period {per:.3f}); kinds {dict(Counter(r['kind'] for r in rows))}")
        allrows += rows
    for run in RUNS + ("2b1b + 2b1b_2 (targets logged)", "ALL"):
        rows = [r for r in allrows if run == "ALL" or r["run"] == run
                or (run.startswith("2b1b +") and r["run"] != "utility_step2b1")]
        for lab, sub in (("hits (reacted)", [r for r in rows if r["reacted"]]),
                         ("dry, target alive", [r for r in rows if r["reacted"] is False and r["alive"]]),
                         ("dry, target not alive at the key", [r for r in rows if r["reacted"] is False and not r["alive"]])):
            n = len(sub)
            if not n:
                continue
            own = sum(r["own_held"] for r in sub)
            med = sum(r["median_held"] for r in sub)
            anyp = sum(r["pool_any"] for r in sub)
            anyw = sum(bool(r["windows"]) for r in sub)
            rnd = sum(r["pool_share"] for r in sub)
            J["runs"].setdefault(run, {})[lab] = {"n": n, "own": own, "median": med, "random": round(rnd, 1),
                                                   "pool_any": anyp, "any_offset": anyw}
            P_(f"  [{run}] {lab}: n {n}; held at the bot's own offset {own}; at the pool's median {med}; a random draw "
               f"{rnd:.1f} expected; by some pool offset {anyp}; by some offset 0..landing {anyw}")
    P_("\n=== the dry jump-shots at a live target, one a line (offset, kind, target geometry at the jump key, rise at "
       "the key, the held windows, the pool offsets that hold it)")
    dry = [r for r in allrows if r["reacted"] is False and r["alive"]]
    for r in sorted(dry, key=lambda r: (r["run"], r["t"])):
        ws = [(round(a_, 3), round(b_, 3)) for a_, b_ in r["windows"]]
        ph = r["pool_held_offsets"]
        P_(f"  {r['run'][12:] + ('*' if r['presumed'] else ''):7s} {r['t']:8.2f} off {r['off']:.3f} {r['kind']:9s} {r['tg_name']:11s} d_c {r['d_c']:6.1f} "
           f"v {r['v']:+6.1f} rise {r['rise_at_key'] if r['rise_at_key'] is None else round(r['rise_at_key'], 1)} "
           f"own {'HELD' if r['own_held'] else 'out'}; windows {ws}; pool share {r['pool_share']:.2f}"
           + (f", held pool offsets {ph['min']:.3f}-{ph['max']:.3f} (med {ph['med']:.3f})" if ph.get("n") else ""))
    # by class
    P_("\n=== the dry ones at a live target by class (geometry at the jump key)")
    for cl in ("close low (centre < 130, on our floor)", "far on our floor (centre >= 130)",
               "above (feet >= 40 px over our floor)", "other (below our floor, or 15-40 px above)"):
        sub = [r for r in dry if D.cls(r) == cl]
        if sub:
            P_(f"  {cl}: n {len(sub)}; own held {sum(r['own_held'] for r in sub)}; some pool offset holds "
               f"{sum(r['pool_any'] for r in sub)}; random draw {sum(r['pool_share'] for r in sub):.1f}; any offset "
               f"{sum(bool(r['windows']) for r in sub)}")
    OUT = D.OUT
    t1, t2, t3 = OUT / f"bot_{a.tag}.txt", OUT / f"bot_{a.tag}.json", OUT / f"bot_{a.tag}.pkl"
    for p in (t1, t2, t3):
        if p.exists() and not a.force:
            raise SystemExit(f"{p} exists (--force)")
    OUT.mkdir(parents=True, exist_ok=True)
    t1.write_text("\n".join(L) + "\n", encoding="utf-8")
    t2.write_text(json.dumps(J, indent=1, default=str), encoding="utf-8")
    with open(t3, "wb") as fh:
        pickle.dump(allrows, fh)
    print("\n".join(L))


if __name__ == "__main__":
    main()
