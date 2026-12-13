"""PLAN-utility 2b-0: THE CASTS for the star's shape, gathered once -> OUT/cases.pkl (step2b0). Reads only stored
files (no events run, no `pairs`, no GPU). Every case keeps OUR FEET and every seen live mob at several MOMENTS after
the key-down (MOMENTS, s) and the floor we left, so the shapes can be judged from any reference (star_eval.py).

    python tools/brain/star_build.py            -> OUT/cases.pkl, a summary printed

THE SOURCES
  rec    the user's recording 20261213_101643_2#0 (close_lib.CAP): casts.json's 229 casts (close_casts.py: the
         outcome read off the frames' numbers + the MP step; the facing from the keys; the kind); geometry here from
         its kept replay (capload.Cap, as close_casts.py) at each moment; floor = close_casts.floor_y at the key-down.
  pairs  the five M1b captures' stored pairs (motor/m1b/<NAME>_pairs.json, `replay_throw.py pairs`' output, NOT
         re-run): a cast and the mob whose hit / die pose began on the flight line - selected exactly as
         `replay_throw.py box` does (the first pose a cast on config's line within flight_tol; dx within -150..R+150,
         |dy| <= 200 at the key-down). Hits only. Geometry from amend/cache's compact arrays (read only), the mob by
         its id; checked against the file's own `rel` (at that capture's cast lag).
  bot    the bot's live runs (utility_step2, utility_step2b, utility_step2a, utility_step2b1, 20261213_013450_1):
         every cast of each run's analyst/casts.json (no distance filter), close_bot.py's definitions (fold, the MP
         step, the tracker's reactions 0.2-1.2 s, the drawn numbers on the target's head - step2b1's lines pickles
         and utility_step2b1/analyst/lines.pkl), geometry from ticks.jsonl.
  depth  the slope recording 20261211_224146_1#0's 73 casts (track-plan/step5b-depth cases.csv): the target only, at
         the key-down and the release (its own lag), reacted by the tracker's witnesses (no frames read).
"""
import ast
import csv
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_lib as S  # noqa: E402

MOMENTS = (-0.10, -0.05, -0.033, -0.017, 0.0, 0.017, 0.033, 0.05, 0.067, 0.083, 0.10, 0.125, 0.15, 0.20,
           0.25, 0.30)
BOT_RUNS = ("utility_step2", "utility_step2b", "utility_step2a", "utility_step2b1", "20261213_013450_1")


def snap(cp, t, live_ids=None):
    """Our feet and the seen live mobs at time t -> (x, y, [(id, kind, mx, my)]) or None."""
    i, x, y = S.us_at(cp, t)
    if x is None:
        return None
    ms = [(int(m[0]), int(m[1]), float(m[2]), float(m[3])) for m in cp.mobs[i] if m[5] in S.LIVE]
    return x, y, ms


def build_rec():
    import close_lib as L
    L.patch()
    from capload import Cap
    cp = Cap(L.CAP)
    reg = L.registry()
    R = float(reg.get("us.throw_px"))
    d = json.loads((S.STEP2B1 / "casts.json").read_text(encoding="utf-8"))
    out = []
    for r in d["casts"]:
        t = r["t"]
        i0, x0, _ = S.us_at(cp, t)
        fy = float(S.floor_y(cp, i0)) if x0 is not None else None
        c = {"src": "rec", "cap": L.CAP, "t": t, "R": R, "f": r["f"], "kind": r["kind"], "outcome": r["outcome"],
             "mob": r.get("outcome_mob"), "target": (r.get("target") or {}).get("id"), "how": r.get("how"),
             "mp_cast": r["mp_cast"], "floor": fy, "lines": r.get("lines"), "height": r.get("height"),
             "snap": {o: snap(cp, t + o) for o in MOMENTS}}
        out.append(c)
    return out


def build_pairs():
    sys.path.insert(0, str(S.ROOT / "tools" / "perc" / "track"))
    from neuro.config import Config
    cfg = Config().events
    tol = cfg.flight_tol
    caps = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
            "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}
    out, check = [], Counter()
    for n, cap in caps.items():
        d = json.loads((S.M1B / f"{n}_pairs.json").read_text(encoding="utf-8"))
        R, lag, cast_lag = d["R"], d["lag"], d["cast_lag"][0]
        first = {}
        for p in sorted(d["pairs"], key=lambda p: p["delay"]):
            share, b = cfg.flight["claw"][p["pose"]]
            e = p["delay"] - (share * p["swing"] + b * max(0.0, p["dx"]) + lag)
            if p["exact"] and tol[0] <= e <= tol[1] and p["cast"] not in first:
                first[p["cast"]] = p
        v = [p for p in first.values() if -150 <= p["dx"] <= R + 150 and abs(p["dy"]) <= 200]
        cp = S.cap_cached(cap)
        # the stretch of replay_throw.stretch (stop rule 3 of M1b): kept for the fit / grade split
        t0, t1 = d["t"]
        for p in v:
            t = p["t"]
            i0, x0, _ = S.us_at(cp, t)
            fy = float(S.floor_y(cp, i0)) if x0 is not None else None
            sn = {o: snap(cp, t + o) for o in MOMENTS + (cast_lag,)}
            # check: the file's rel against ours at its cast lag
            s = sn[cast_lag]
            if s is not None and p["rel"] is not None:
                m = next((m for m in s[2] if m[0] == p["id"]), None)
                if m is None:
                    check["mob not live at release"] += 1
                else:
                    ddx = (m[2] - s[0]) * p["facing"] - p["rel"][0]
                    ddy = (m[3] - s[1]) - p["rel"][1]
                    check["rel same (<=2 px)" if abs(ddx) <= 2 and abs(ddy) <= 2 else "rel differs"] += 1
            if n == "M3":
                part = "fit"
            elif n in ("M1", "M2"):
                part = "grade"
            else:
                k = min((3 if n == "JJ2" else 8) - 1, int((t - t0) / (t1 - t0) * (3 if n == "JJ2" else 8))) + 1
                part = "fit" if k % 2 == 1 else "grade"
            out.append({"src": "pairs", "cap": n, "t": t, "R": float(R), "f": p["facing"], "kind": None,
                        "outcome": "hit", "mob": p["id"], "pose": p["pose"], "target": p["id"], "floor": fy,
                        "cast_lag": cast_lag, "rel": p["rel"], "kd": (p["dx"], p["dy"]), "part": part, "snap": sn})
        print(f"pairs {n}: {len(v)} casts (R {R}, cast lag {cast_lag})", flush=True)
        del cp
    print("pairs check against the file's rel:", dict(check))
    return out


class _TkCap:
    """close_bot.Ticks dressed as a Cap for star_lib.us_at / floor_y / snap."""

    def __init__(self, tk):
        self.tk = tk
        self.T, self.me, self.n = tk.T, tk.me, tk.n
        self.STAND = "stand"
        self.place = np.array([p if isinstance(p, str) else ("stand" if p == 0 else str(p)) for p in tk.place],
                              dtype=object)
        self.mobs = [[(m[0], m[1], m[2], m[3], None, m[4]) for m in ms] for ms in tk.mobs]

    def at(self, t):
        return self.tk.at(t)


def build_bot():
    import close_bot as CB
    import close_lib as L
    L.patch()
    reg = L.registry()
    R = float(reg.get("us.throw_px"))
    out = []
    for name in BOT_RUNS:
        d = S.RUNS / name
        tk = CB.Ticks(d)
        cap = _TkCap(tk)
        cj = json.loads((d / "analyst" / "casts.json").read_text(encoding="utf-8"))
        casts = cj["casts"] if isinstance(cj, dict) else cj
        lp = S.STEP2B1 / f"{name}_lines.pkl"
        if not lp.exists():
            lp = d / "analyst" / "lines.pkl"
        lines = pickle.loads(lp.read_bytes()) if lp.exists() else None
        jd = [e["t"] for e in map(json.loads, open(d / "keys.jsonl", encoding="utf-8"))
              if e["key"] == "shift" and e["down"]]
        n0 = len(out)
        for c in casts:
            t = float(c["t"])
            f = int(c.get("side") or c.get("key_side") or 0) or 1
            kind = CB.fold(c, jd)
            us, ms = CB.geometry(tk, reg, t + CB.LAG, f)
            cand = [m for m in ms if -160 <= m["feet_dy"] <= 200]
            tgt = cand[0] if cand else None
            st = tk.mp_step(t)
            rx = CB.reactions(tk, t)
            nums = CB.numbers(lines, tk, reg, t, tgt) if tgt is not None else None
            i0, x0, _ = S.us_at(cap, t)
            fy = float(S.floor_y(cap, i0)) if x0 is not None else None
            out.append({"src": "bot", "cap": name, "t": t, "R": R, "f": f, "kind": kind, "target": tgt["id"] if tgt else
                        None, "mp_cast": bool(st and 7 <= st[0] <= 9), "mp_step": st, "react": rx, "numbers": nums,
                        "frames": lines is not None, "floor": fy, "snap": {o: snap(cap, t + o) for o in MOMENTS}})
        print(f"bot {name}: {len(out) - n0} casts (frames {lines is not None})", flush=True)
    return out


def build_depth():
    p = S.DEPTH / "20261211_224146_1_0_cases.csv"
    j = json.loads((S.DEPTH / "20261211_224146_1_0_depth.json").read_text(encoding="utf-8"))
    out = []
    with open(p, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r.get("skip") or not r.get("dx_rel"):
                continue
            out.append({"src": "depth", "cap": "20261211_224146_1#0", "t": float(r["t"]), "R": 330.0,
                        "f": int(r["facing"]), "kind": r["shot"], "terrain": r["terrain"],
                        "reacted": r["reacted"] == "True", "mob_kind": int(float(r["mob_kind"])),
                        "rel": (float(r["dx_rel"]), float(r["dy_rel"])), "kd": (float(r["dx_kd"]), float(r["dy_kd"])),
                        "dfloor": float(r["dfloor"]) if r["dfloor"] else None, "how": r["how"],
                        "single": r["single"] == "True"})
    return out, {k: j[k] for k in list(j)[:6]}


def main():
    cases = {"rec": build_rec()}
    print(f"rec: {len(cases['rec'])} casts {Counter(c['outcome'] for c in cases['rec'])}", flush=True)
    cases["bot"] = build_bot()
    cases["depth"], dmeta = build_depth()
    print(f"depth: {len(cases['depth'])} casts", flush=True)
    cases["pairs"] = build_pairs()
    S.OUT.mkdir(parents=True, exist_ok=True)
    with open(S.OUT / "cases.pkl", "wb") as fh:
        pickle.dump(cases, fh, protocol=pickle.HIGHEST_PROTOCOL)
    print({k: len(v) for k, v in cases.items()}, "->", S.OUT / "cases.pkl")


if __name__ == "__main__":
    main()
