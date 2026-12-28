"""PLAN-simulator STEP 5, GATE (a): THE THROW RULE ON THE NINE TAPES. The engine (neuro/sim) fed the user's own keys from a recorded moment on, our body and the mobs held where the
tracker had them (c_windows.py's variant `both`): what is left is the throw, the damage and the cast rule. Kept replays only: no game, no GPU; idle priority. Outputs: simulator-plan/s5/throw/.

    python tools/sim/s5_throw.py run CAPTURE [...] [--first 0] [--seeds 2] [--tag X]     the windows, a row each -> win_<capture>_both<tag>.jsonl (c_windows.py's row)
    python tools/sim/s5_throw.py table [CAPTURE ...] [--tag X]                           simulated / real kills at 15 s beside today's (c/table_both.json) -> table<tag>.json
    python tools/sim/s5_throw.py causes [CAPTURE ...] [--tag X] [--list CLASS]           each cast of a window's first 2 s that took another mob, by cause -> causes<tag>.json

SINCE STEP 7 the held worlds and their windows are neuro/sim/players/tape.py, the tapes tools/sim/exam_tapes.py's, the characters neuro/sim/exam.py's: the exam (python -m neuro sim exam throws) runs the
same windows and is what a change of a rule is held against. Here the rows are kept, with the causes of the casts that took another mob. WHAT DIFFERS from c_windows.py: tape.py's head."""
import argparse
import bisect
import collections
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import c_table  # noqa: E402
from neuro.sim import exam as X  # noqa: E402
from neuro.sim.players.tape import Held, window  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)         # (c_table: means of what these rows leave empty)
PLAN = Path(r"F:\dev\maple-corpus\work\simulator-plan")
OUT, TODAY = PLAN / "s5" / "throw", PLAN / "c" / "table_both.json"
CAPS = ("REF", "K1", "K4", "M1", "M2", "N5", "JJ2", "H2", "H1")
CLOSE = 0.12                                # s: a simulated cast this near a real one is the same key press


class Sides:
    """The two sheets of REF, one of the others."""

    def __init__(self, cap: str, need: bool = False):
        self.tape = X.tape(cap)
        self.worlds = [(t, Held(self.tape, s, need=need)) for t, s in X.sheets(cap)]

    def at(self, t: float) -> Held:
        return next(w for t0, w in reversed(self.worlds) if t >= t0)


def run(a) -> None:
    for s in a.caps or CAPS:
        t, sides, skip, rows = time.perf_counter(), Sides(s, a.need), collections.Counter(), []
        for t0 in sides.tape.starts():
            for seed in range(a.first, a.first + a.seeds):
                o = window(sides.tape, sides.at(t0), t0, seed)
                if isinstance(o, str):
                    skip[o] += 1
                    break
                rows.append({**o, "v": "both", "where": [], "err": {}, "n0": 0, "later": 0})
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"win_{s}_both{a.tag}.jsonl").write_text("".join(json.dumps(o, default=float) + "\n" for o in rows), encoding="utf-8")
        print(s, "lag", round(sides.tape.lag, 4), len(rows), "rows", dict(skip), f"{time.perf_counter() - t:.0f} s", flush=True)


def table(a) -> dict:
    today = json.loads(TODAY.read_text(encoding="utf-8"))
    c_table.OUT, out = OUT, {}
    for s in a.caps or CAPS:
        if not (OUT / f"win_{s}_both{a.tag}.jsonl").exists():
            continue
        o, was = c_table.table(c_table.rows(s, "both", a.tag)), today[s]
        h, g = o["H"][15], was["H"]["15"]
        out[s] = o
        print(f"{s:4s} {o['windows']} windows x {o['seeds']:.0f}  kills {h['sim']}/{h['real']} = {h['kills'][0]:.3f} [{h['kills'][1]:.3f}-{h['kills'][2]:.3f}] (today {g['kills'][0]:.3f}), EXP {h['exp'][0]:.3f}, "
              f"casts {h['casts'][0]:.3f} (today {g['casts'][0]:.3f}), the same mob 0-2 s {o['target']['0-2'].get('same')} (today {was['target']['0-2'].get('same')}), 5-15 s {o['target']['5-15'].get('same')} "
              f"(today {was['target']['5-15'].get('same')}), hits on us {h['hits'][0]}/{h['hits'][1]} (today {g['hits'][0]})", flush=True)
    (OUT / f"table{a.tag}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def causes(a) -> dict:
    """c_causes.py's classes, by the places the game had when it took the key; `gone`: the simulated target was dying already; `killed before`: an earlier simulated cast had killed the real
    target; `none`: the engine found nobody though the real one is in the band."""
    res = {}
    for s in a.caps or CAPS:
        p = OUT / f"win_{s}_both{a.tag}.jsonl"
        if not p.exists():
            continue
        sides = Sides(s)
        tape = sides.tape
        C, out, n, L = collections.Counter(), collections.defaultdict(list), 0, []
        for r in map(json.loads, p.read_text(encoding="utf-8").splitlines()):
            if r["seed"] != a.first:
                continue
            for q in r["rcasts"]:
                if q[0] >= 2 or q[1] is None:
                    continue
                n += 1
                z = min(r["scasts"], key=lambda k: abs(k[0] - q[0]), default=None)
                if z is not None and abs(z[0] - q[0]) <= CLOSE and z[1] == q[1]:
                    C["same"] += 1
                    continue
                what, more = why(tape, sides.at(r["t0"]), r, q, z)
                C[what] += 1
                if more is not None:
                    out[what].append(more)
                L.append((what, r["t0"] + q[0], q, z, more))
        res[s] = dict(n=n, **C, out={k: [len(v), round(float(np.median(v))), round(float(max(v)))] for k, v in out.items()})
        print(s, res[s], flush=True)
        for what, t, q, z, more in L:
            if a.list and what == a.list:
                print(f"    {t:9.2f} real {q} | simulated {z} | {more}")
    tot = collections.Counter()
    for r in res.values():
        tot.update({k: v for k, v in r.items() if k != "out"})
    print("all", dict(tot), "; mismatches", tot["n"] - tot["same"])
    (OUT / f"causes{a.tag}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def why(tape, w, r, q, z) -> tuple:
    if z is None or abs(z[0] - q[0]) > CLOSE:
        return "no cast", None
    if any(k[1] == q[1] and k[0] < z[0] for k in r["sim"]):
        return "killed before", None
    i = min(w.frame(r["t0"] + q[0] + tape.lag), len(tape.T) - 1)

    def at(mob):
        v = tape.tracks.get(mob)
        if v is None:
            return None
        k = bisect.bisect_right(v.f, i) - 1
        return (v, k) if k >= 0 and i - v.f[k] <= 3 and v.live[k] else None
    g = at(q[1])
    if g is None or tape.place[i] < 0 or not np.isfinite(tape.x[i]) or g[0].kind not in w.kinds:
        return "unknown", None
    (v, k), f = g, z[6]
    ux, uy, box, band = float(tape.x[i]), float(tape.y[i]), w.kinds[g[0].kind].box, w.now.band
    d, dy = (float(v.x[k]) - ux) * f, float(v.y[k]) - uy
    if abs(dy) > 150:
        return "unknown", None
    lo, hi = (d + box[0], d + box[2]) if f > 0 else (d - box[2], d - box[0])
    x0, x1, up, half, widen = band
    h = half + widen * (min(hi, x1) - x0)
    if lo > x1:
        return "beyond", lo - x1
    if hi < x0:
        return "near", x0 - hi
    if dy + box[1] > -up + h:
        return "low", dy + box[1] + up - h
    if dy < -up - h:
        return "high", -up - h - dy
    if z[1] is None:
        return "none", d
    u = at(z[1])
    if u is None:
        return "gone", None
    e = d - (float(u[0].x[u[1]]) - ux) * f
    return ("tie" if 0 <= e <= 20 else "nearer" if e > 20 else "farther"), e


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["run", "table", "causes"])
    ap.add_argument("caps", nargs="*")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--need", action="store_true", help="a mob the user really killed takes exactly the casts it really took: what the luck of the damage costs")
    ap.add_argument("--tag", default="")
    ap.add_argument("--list")
    a = ap.parse_args()
    {"run": run, "table": table, "causes": causes}[a.what](a)


if __name__ == "__main__":
    main()
