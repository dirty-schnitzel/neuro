"""PLAN-simulator STEP 5'S GATE. No game, no GPU; idle priority but for the speed. Outputs: simulator-plan/s5/.

    (a) the throw rule on the nine tapes          python tools/sim/s5_throw.py run; ... table; ... causes
    (b) following                                 python tools/sim/s5_follow.py grade; ... fresh
    (c) flinch and death                          python tools/sim/s5_gate.py stars
    (d) the world's cost                          python tools/sim/s5_gate.py world [--reps 7]     ms of a core a simulated second, the keys of a run of the bot in this engine fed to the
                                                  world alone, on the performance cores -> s5/world.jsonl; at most 1.3 times step 1's
    the speed gate                                python tools/sim/s5_gate.py speed                b_speed.py plain, both engines turn about, three times a cell -> s5/speed.jsonl
    the rows of kills and EXP an hour             python tools/sim/s5_rows.py
    today's rules still playable                  python tools/sim/s5_old.py"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s5")
STEP_1 = {"HHG2": 0.625, "L1": 0.625, "AT4": 0.729}


# ---- (d) --------------------------------------------------------------------------------------------------------------------
def world(a) -> None:
    import b_speed as SP
    from neuro.sim.events import row
    from neuro.sim.world import World
    SP.pin()
    for cell in a.cells or SP.CELLS:
        r = SP.make(cell, 2001, "new")
        r.run(300.0)
        keys, told, s = [(e["t"], e["role"], e["down"]) for e in r.sent], [row(e) for e in r.world.events if e.t <= 299.0], r.settings
        r.close()
        w, v = World(s), []
        load = SP.busy()
        for _ in range(a.reps):
            w.reset(2001)
            c = time.process_time()
            for k in keys:
                w.key(*k)
            w.run(300.0)
            v.append((time.process_time() - c) * 1000 / 300)
        assert [row(e) for e in w.events if e.t <= 299.0] == told, "the keys fed again gave another run"
        v.sort()
        x = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "note": a.note, "load before": load, "load after": SP.busy(), "min": round(v[0], 3), "median": round(v[len(v) // 2], 3),
             "max": round(v[-1], 3), "n": len(v), "limit": round(1.3 * STEP_1[cell], 3), "kills": sum(e[0] == "kill" for e in told)}
        print(json.dumps(x), flush=True)
        OUT.mkdir(parents=True, exist_ok=True)
        with open(OUT / "world.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(x) + "\n")


# ---- (c) --------------------------------------------------------------------------------------------------------------------
STARS = {"Beeperz": ("REF", "K1", "K4", "M1", "M2", "K2", "K3", "M3"), "Neuralz": ("N5", "H1", "H2"), "JenkinsJob2": ("JJ2",)}
FRESH = ("K2", "K3", "M3", "H1", "H2")      # never read for the star's moments before (tools/sim/d_flight.py: the other seven)


def lag_of(cap: str) -> float:
    """A capture's key -> picture: a jump key to our feet's first move (c_windows.py's clock)."""
    p = OUT / "lags.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if cap not in d:
        import c_windows as W
        if cap == "H1":
            import c_h1
            d[cap] = float(c_h1.Rec1(W.Rules()).lag)
        else:
            d[cap] = float(W.RB.Rec(cap, W.Rules()).lag)
        p.write_text(json.dumps(d, indent=1), encoding="utf-8")
    return d[cap]


def stars(a) -> None:
    """Gate (c): the target's flinch and its death after the key on the recordings (new presses, the target known by its own reaction), less the engine's moments at the same distance and
    swing, the key taken after the recording's own lag. The medians by character; `fresh`: on recordings the rule was not read from."""
    import pickle

    import numpy as np

    from neuro.sim import rules as R
    from neuro.sim.sheet import Sheet
    out = {}
    for who, caps in STARS.items():
        flight, rows = Sheet(who).flight, []
        for cap in caps:
            f = OUT.parent / "c" / f"casts_{cap}.pkl" if cap in ("H1", "H2") else OUT.parents[1] / "movement-plan" / "S2" / f"casts_{cap}.pkl"
            lag, got = lag_of(cap), {"flinch": [], "death": []}
            for q in pickle.loads(f.read_bytes())["casts"]:
                if q["dry"] or q["held"] or q.get("tdx") is None:
                    continue
                first, last = R.star_lands(abs(q["tdx"]), q["sw"], flight)
                for r in q["rc"][:9]:                                           # (what, which mob, when)
                    if r[1] == q["tg"] and r[0] in ("hit", "dying") and 0.2 < r[2] - q["t"] < 1.4:
                        got["flinch" if r[0] == "hit" else "death"].append(r[2] - q["t"] - lag - (first if r[0] == "hit" else last))
            for what, v in got.items():
                if v:
                    rows.append((cap, what, cap in FRESH, v))
                    print(f"  {who:12s}{cap:4s}{'fresh' if cap in FRESH else '     '} {what:7s} n {len(v):5d}  recorded less engine: median {np.median(v):+.3f} s  p10..p90 {np.percentile(v, 10):+.3f}..{np.percentile(v, 90):+.3f}")
        for what in ("flinch", "death"):
            for name, keep in (("all", (True, False)), ("fresh", (True,))):
                v = [float(np.median(r[3])) for r in rows if r[1] == what and r[2] in keep]
                x = np.concatenate([r[3] for r in rows if r[1] == what and r[2] in keep]) if v else []
                if len(x):
                    out[f"{who} {what} {name}"] = [round(float(np.median(x)), 4), len(x), len(v)]
                    print(f"{who:12s}{what:7s}{name:6s} median of {len(x)} casts on {len(v)} recordings {np.median(x):+.3f} s{'  met' if abs(np.median(x)) <= 0.03 else '  MISSED'} (at most 0.03)")
    (OUT / "stars.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def speed(a) -> None:
    import s3_gate
    s3_gate.OUT = OUT
    s3_gate.speed(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["stars", "world", "speed"])
    ap.add_argument("cells", nargs="*")
    ap.add_argument("--reps", type=int, default=7)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    {"stars": stars, "world": world, "speed": speed}[a.what](a)


if __name__ == "__main__":
    main()
