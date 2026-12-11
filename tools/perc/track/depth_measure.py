"""Lucky Seven's depth below our feet - step 2: how deep below our feet (dy = the mob's feet y - ours, y down) a throw
takes a target, by the share of casts a mob REACTED to, from level ground and from a slope, ground shots and jump-shots
apart. It does NOT use the box `us.throw_box` (events.py's judge does: its "by us" would be circular here) - each
witness (events.py's raw witnesses: a NEW HP meter, a meter FALLING, a HIT pose beginning, a DIE pose beginning) is
given to a cast by time alone.

    python tools/perc/track/depth_measure.py CAP            (after depth_run.py CAP)
    -> CORPUS/work/track-plan/step5b-depth/<cap>_depth.json, <cap>_cases.csv, <cap>_scatter.png, <cap>_profile.png

Definitions
  cast       events.py's Lucky Seven casts (key = a key-down cast, held = a held key's re-cast, server); its key-down
             t, facing (the last left / right key-down), our feet at t.
  witness    events.py's witnesses of ANY verdict (us / another / unknown). Its time: (t_lo + t) / 2.
  given to   a METER (mnew / mfall): the cast whose key-down is 0.25-0.75 s before it (seen 0.31-0.65; casts are >= 0.749 s
             apart, so one at most). A POSE (hit / die): a cast c with t in [w - 1.6, w]: predicted delay = the flight line of config Events.flight (hit line for
             hit / mnew / mfall, die line for die) = share x c.swing + the run's takeoff lag + b x |dx| at c's key-down;
             the cast with the smallest |delay - predicted| wins if within TOL (0.25 s; the meters are noisier).
  reacted    a cast that was given at least one witness; its TARGET = the mob of its witnesses (the first by time).
  no reaction its TARGET = the nearest mob in front (by dx) among the confirmed living tracks seen within 0.05 s of
             the key-down with 0 <= dx <= 450 and -150 <= dy <= 300 (any depth: the question is the depth); casts
             with no mob there: "no candidate", left out. "single" = that was the only candidate.
  dy, dx     the target's feet - ours at the key-down (kd), at the release (kd + the run's cast lag), kd + 0.2, kd + 0.5.
  shot       ground: our place at the key-down AND at the release is 'stand' (not air / rope); else jump.
  terrain    the foothold under our feet at the key-down: |gradient| > 0.05 = slope, else level; also the floor's
             height under the target minus under us (dfloor) and whether a foothold crosses the line from our hand
             (feet - 30 px) to the mob's middle (feet - 20 px) - `blocked`.
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import oldpickle  # noqa: E402
import replay_events as RE  # noqa: E402

from neuro.config import Config, corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "track-plan" / "step5b-depth"
TOL = 0.25
METER_WIN = (0.25, 0.75)   # key-down -> a meter appears / falls (seen 0.31-0.65 here; casts are >= 0.749 s apart)
XMAX = 450.0               # candidates in front up to this far (beyond R: a cast that reached farther shows it)
REACH = 330.0           # Keen Eyes 9 (the live profile, level set 2026-12-11) -> 200 + 130; 12-10's frozen: 300
HAND, MID = 30.0, 20.0
BINS = [(-1e9, 0), (0, 15), (15, 30), (30, 45), (45, 60), (60, 70), (70, 80), (80, 90), (90, 100), (100, 110),
        (110, 120), (120, 130), (130, 1e9)]


def segs(map_id):
    m = json.loads((ROOT / "assets" / "mcw" / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
    return np.array([(f["x1"], f["y1"], f["x2"], f["y2"]) for f in m["footholds"].values()], float)


class Floor:
    def __init__(self, S):
        self.S = S
        self.H = S[S[:, 0] != S[:, 2]]

    def under(self, x, y, up=4.0):
        """(surface y, gradient) of the first non-vertical foothold at or below (x, y - up)."""
        best = None
        for x1, y1, x2, y2 in self.H:
            lo, hi = min(x1, x2), max(x1, x2)
            if lo <= x <= hi:
                yy = y1 + (y2 - y1) * (x - x1) / (x2 - x1)
                if yy >= y - up and (best is None or yy < best[0]):
                    best = (yy, (y2 - y1) / (x2 - x1))
        return best

    def crosses(self, a, b):
        """Does any foothold (walls too) cross the segment a -> b?"""
        (ax, ay), (bx, by) = a, b
        for x1, y1, x2, y2 in self.S:
            d = (bx - ax) * (y2 - y1) - (by - ay) * (x2 - x1)
            if abs(d) < 1e-9:
                continue
            t = ((x1 - ax) * (y2 - y1) - (y1 - ay) * (x2 - x1)) / d
            u = ((x1 - ax) * (by - ay) - (y1 - ay) * (bx - ax)) / d
            if 0 < t < 1 and 0 <= u <= 1:
                return True
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    a = ap.parse_args()
    cap = a.cap
    d = oldpickle.loads(RE.path(cap, "frames").read_bytes())
    res = oldpickle.loads(RE.path(cap, "events_depth").read_bytes())
    fr = d["frames"]
    T = np.array([f[1] for f in fr])
    ME = [f[5] for f in fr]
    PL = [f[6] for f in fr]
    pos = defaultdict(list)                     # id -> (t, x, y, seen, pose, kind, state, confirmed)
    for f in fr:
        for v in f[7]:
            r = dict(zip(RE.REC, v))
            pos[r["id"]].append((f[1], r["x"], r["y"], r["seen"], r["pose"], r["kind"], r["state"], r["confirmed"],
                                 r["life"]))
    PT = {k: np.array([p[0] for p in v]) for k, v in pos.items()}
    fl = Floor(segs(d["map"]))
    cfg = Config().events
    line = cfg.flight["claw"]
    lag = res["lags"]["us.takeoff_lag_s"][0] or cfg.takeoff_lag_s
    clag = res["lags"]["us.cast_lag_s"][0] or cfg.cast_lag_s
    casts = sorted([c for c in res["casts"] if c.skill == "Lucky Seven"], key=lambda c: c.t)

    def me_at(t):
        i = int(np.clip(np.searchsorted(T, t), 0, len(T) - 1))
        for j in (i, i - 1, i + 1, i - 2, i + 2):
            if 0 <= j < len(T) and ME[j] is not None and abs(T[j] - t) < 0.06:
                return ME[j], PL[j]
        return None, None

    def mob_at(tid, t, slack=0.25):
        rows = pos.get(tid) or []
        ts = PT.get(tid)
        if ts is None or not len(ts):
            return None
        k = int(np.searchsorted(ts, t))
        best = None
        for j in range(max(0, k - 30), min(len(rows), k + 30)):
            p = rows[j]
            if p[3] and abs(p[0] - t) <= slack and (best is None or abs(p[0] - t) < abs(best[0] - t)):
                best = p
        return best

    def pred(c, kind, dxabs):
        share, b = line["die" if kind == "die" else "hit"]
        return share * (c.swing or 0.749) + lag + b * max(0.0, dxabs)

    # 1. every witness to a cast, by time alone
    given = defaultdict(list)                   # cast index -> [(witness, delay, residual)]
    lost = []
    for r, by, _ in res["witnesses"]:
        wt = (r.t_lo + r.t) / 2
        best = None
        if r.kind in ("mnew", "mfall"):          # a meter: 0.31-0.65 s after the key-down on this capture (no
            for i, c in enumerate(casts):       # flight line); the cast with its key-down METER_WIN before it
                if METER_WIN[0] <= wt - c.t <= METER_WIN[1]:
                    best = (i, round(wt - c.t, 3))
            if best is None:
                lost.append((r.kind, by, round(r.t, 2), r.id))
            else:
                given[best[0]].append((r, by, best[1]))
            continue
        for i, c in enumerate(casts):
            if not (wt - 1.6 <= c.t <= wt) or c.me is None:
                continue
            p = mob_at(r.id, c.t)
            dxa = abs(p[1] - c.me[0]) if p is not None else abs(r.x - c.me[0])
            res_ = (wt - c.t) - pred(c, r.kind, dxa)
            if abs(res_) <= TOL and (best is None or abs(res_) < abs(best[1])):
                best = (i, res_)
        if best is None:
            lost.append((r.kind, by, round(r.t, 2), r.id))
        else:
            given[best[0]].append((r, by, round(best[1], 3)))

    rows = []
    for i, c in enumerate(casts):
        if c.me is None or not c.facing:
            rows.append({"i": i, "t": round(c.t, 3), "how": c.how, "skip": "no feet or facing"})
            continue
        me0, pl0 = me_at(c.t)
        me0 = me0 or c.me
        cands = []
        for tid, rr in pos.items():
            ts = PT[tid]
            if ts[0] > c.t + 0.05 or ts[-1] < c.t - 0.05:
                continue
            k = int(np.searchsorted(ts, c.t - 0.05))
            for p in rr[k:k + 8]:
                if abs(p[0] - c.t) <= 0.05 and p[3] and p[7] and p[6] != "dying":
                    dx = (p[1] - me0[0]) * c.facing
                    dy = p[2] - me0[1]
                    if 0 <= dx <= XMAX and -150 <= dy <= 300:
                        cands.append((dx, dy, tid, p[5]))
                    break
        cands.sort()
        w = given.get(i, [])
        if w:
            w.sort(key=lambda x: x[0].t)
            tid = w[0][0].id
            reacted = True
        elif cands:
            tid = cands[0][2]
            reacted = False
        else:
            rows.append({"i": i, "t": round(c.t, 3), "how": c.how, "skip": "no candidate"})
            continue
        ids = {x[0].id for x in w}
        row = {"i": i, "t": round(c.t, 3), "how": c.how, "facing": c.facing, "reacted": reacted, "target": int(tid),
               "n_cand": len(cands), "single": len(cands) == 1 and (not w or cands[0][2] == tid),
               "target_in_cands": any(x[2] == tid for x in cands), "witnesses": sorted({x[0].kind for x in w}),
               "by_events": sorted({x[1] for x in w}), "multi_mob": len(ids) > 1,
               "cands": [(round(x[0]), round(x[1]), int(x[2])) for x in cands[:5]]}
        rel = c.t + clag
        for name, tt in (("kd", c.t), ("rel", rel), ("p20", c.t + 0.2), ("p50", c.t + 0.5)):
            m, pl = me_at(tt)
            p = mob_at(tid, tt)
            row[f"place_{name}"] = pl
            if m is None or p is None:
                row[f"dx_{name}"] = row[f"dy_{name}"] = None
                continue
            row[f"dx_{name}"] = round((p[1] - m[0]) * c.facing, 1)
            row[f"dy_{name}"] = round(p[2] - m[1], 1)
            if name == "kd":
                row["me"] = (m[0], m[1])
                row["mob"] = (p[1], p[2])
                row["mob_kind"] = int(p[5])
        row["shot"] = "ground" if row.get("place_kd") == "stand" and row.get("place_rel") == "stand" else "jump"
        if "me" in row:
            mx, my = row["me"]
            u = fl.under(mx, my)
            v = fl.under(row["mob"][0], row["mob"][1])
            row["grad_us"] = None if u is None else round(u[1], 3)
            row["above_floor"] = None if u is None else round(u[0] - my, 1)
            row["terrain"] = None if u is None else ("slope" if abs(u[1]) > 0.05 else "level")
            row["grad_mob"] = None if v is None else round(v[1], 3)
            row["dfloor"] = None if u is None or v is None else round(v[0] - u[0], 1)
            row["blocked"] = fl.crosses((mx, my - HAND), (row["mob"][0], row["mob"][1] - MID))
            # the same at the release (a jump-shot's hand is higher then)
            m2, _ = me_at(rel)
            p2 = mob_at(tid, rel)
            row["blocked_rel"] = None if m2 is None or p2 is None else fl.crosses((m2[0], m2[1] - HAND), (p2[1], p2[2] - MID))
        rows.append(row)

    OUT.mkdir(parents=True, exist_ok=True)
    tag = cap.replace("#", "_")
    ok = [r for r in rows if "skip" not in r and r.get("dy_kd") is not None]

    def bin_of(v):
        for lo, hi in BINS:
            if lo <= v < hi:
                return (lo, hi)

    def lab(b):
        lo, hi = b
        return "<0" if lo < -1e8 else (f"{lo}+" if hi > 1e8 else f"{lo}..{hi}")

    summary = {"cap": cap, "reach": REACH, "lag": lag, "cast_lag": clag, "casts": len(casts),
               "skipped": dict(Counter(r["skip"] for r in rows if "skip" in r)),
               "witnesses": len(res["witnesses"]), "witnesses_not_given": lost, "tables": {}}
    print(f"== {cap}: {len(casts)} Lucky Seven casts ({dict(Counter(c.how for c in casts))}); takeoff lag {lag}, cast lag "
          f"{clag}; witnesses {len(res['witnesses'])}, not given to a cast {len(lost)}: {lost}")
    print(f"   skipped: {summary['skipped']}; used {len(ok)}")
    resid = [x[2] for v in given.values() for x in v if x[0].kind in ("hit", "die")]
    md = [x[2] for v in given.values() for x in v if x[0].kind in ("mnew", "mfall")]
    print(f"   meter delays given n {len(md)}: min {min(md)} median {np.median(md)} max {max(md)}")
    print(f"   residuals of the given witnesses p0/5/50/95/100: {np.percentile(resid, [0, 5, 50, 95, 100]).round(3).tolist()}")
    for moment in ("kd", "rel", "p20", "p50"):
        print(f"\n-- dy at {moment}")
        tabs = {}
        for shot in ("ground", "jump"):
            for terr in ("level", "slope"):
                sub = [r for r in ok if r["shot"] == shot and r.get("terrain") == terr and r.get(f"dy_{moment}") is not None]
                cell = {}
                for b in BINS:
                    v = [r for r in sub if bin_of(r[f"dy_{moment}"]) == b]
                    if v:
                        cell[lab(b)] = [sum(r["reacted"] for r in v), len(v)]
                tabs[f"{shot}/{terr}"] = cell
                print(f"  {shot:6} {terr:5} n {len(sub):3}: " + "  ".join(f"{k}: {x[0]}/{x[1]}" for k, x in cell.items()))
        summary["tables"][moment] = tabs
    with open(OUT / f"{tag}_cases.csv", "w", newline="", encoding="utf-8") as f:
        keys = sorted({k for r in rows for k in r})
        wr = csv.DictWriter(f, fieldnames=keys)
        wr.writeheader()
        for r in rows:
            wr.writerow(r)
    summary["rows"] = rows
    (OUT / f"{tag}_depth.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    print(f"\n-> {OUT}")


if __name__ == "__main__":
    main()
