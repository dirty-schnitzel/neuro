"""PLAN-movement MV-5, THE RANGE ROW ON THE SWAMP: can it tell a bad bot from the user there, and what does the live run read?

    python tools/brain/mv5_range.py runs [--seeds 1-12] [--workers 4]      simulated hunts of 996 s: the bot, and the same bot made bad (ARMS) -> mv5/range/<arm>_<seed>.json
    python tools/brain/mv5_range.py read [HUNT_FOLDER ...]                 the table; -> mv5/range/range.json

The measure is cf_swamp_range.py's, by the same functions: a window = 60 s of play; the share of its features (mv_h_test.ALL) outside the 2.5-97.5 % of the user's windows on
this map (K3t, CFt, M3); a run = the mean over its windows. The limit 0.203 = the user's largest mean of five windows in a row, judged by the user's OTHER recordings, + 0.03.
A BAD BOT ON THE SAME MAP, with the same gear: ours with the walk through the last kill switched off (`utility.walk_on`): it stops, looks, goes - the fault MV-1 was
built against, "already walking at the last kill" 0-31 % on the old bots. A simulated run is read as a hunt's folder (sim_exam.py `write`, `hunt`), a live hunt by the same lines.
IT CAN TELL when the limit lets the user's own recordings through and stops the bad bot's runs."""
import argparse
import ctypes
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
MV5 = Path(r"F:\dev\maple-corpus\work\movement-plan\mv5")
OUT, SETTINGS = MV5 / "range", MV5.parent / "eye" / "swamp_36_m17_bot.json"
ARMS = {"bot": {}, "stops": {"utility.walk_on": False}}
LIMIT, USER = 0.203, ("K3t", "CFt", "M3")


def rows_of(folder) -> dict:
    """A hunt's folder -> {"rows": its windows, "exam": the ten measures and the gate's rows}"""
    import numpy as np
    import mv_h2_features as F2
    import mv_h_features as F
    import mv_h_lib as MH
    import sim_exam as EX
    got, measures = [], EX.measures

    def keep(s, *a, **k):
        got.append(s)
        return measures(s, *a, **k)
    EX.measures = keep
    try:
        exam = EX.hunt(folder)
    finally:
        EX.measures = measures
    s = got[0]
    known = json.loads((MV5.parent / "careful" / "swamp" / "H2" / "seams.json").read_text(encoding="utf-8"))["K3t"]
    for a, b in F2.seams(s, known):                                 # (one ground cut into two nodes is one floor, as on the user's side)
        s.node = np.where(s.node == b, a, s.node)
    s = MH.derive(s)
    return {"rows": [{k: None if v is None or not np.isfinite(v) else float(v) for k, v in w.items()} for w in F.windows(s, F2.events(s))], "exam": exam}


def one(job) -> str:
    arm, seed = job
    k = ctypes.windll.kernel32
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)
    import sim_exam as EX
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    d = json.loads(SETTINGS.read_text(encoding="utf-8"))
    d["seed"] = seed
    d["player"]["options"] = {**d["player"]["options"], "tune": ARMS[arm]}
    r = Run(Settings.from_dict(d))
    r.film = []
    r.run()
    with tempfile.TemporaryDirectory(prefix="mv5_") as t:
        got = rows_of(EX.write(r, Path(t) / "hunt"))
    (OUT / f"{arm}_{seed}.json").write_text(json.dumps({**got, "seed": seed, "kills": r.kills, "stop": r.stop and str(r.stop)}), encoding="utf-8")
    return f"{arm} {seed}: {len(got['rows'])} windows, already walking {got['exam']['A: already walking at the last kill']}, pauses {got['exam']['pauses a minute']}"


def read(folders) -> None:
    import contextlib
    import io

    import numpy as np
    with contextlib.redirect_stdout(io.StringIO()):
        import cf_swamp_range as C                                  # (puts the user's windows, K3t's and CFt's too, into mv_h_test's arrays)
    T, M = C.T, C.M
    base, out = list(T.ROWS), {}

    def put(name, rows):
        new = base + [dict(src=name, k=i, _loot=0, **w) for i, w in enumerate(rows)]
        T.SRC, T.K = np.array([r["src"] for r in new]), np.array([r["k"] for r in new])
        T.X = np.array([[np.nan if r.get(f) is None else r[f] for f in T.NAMES] for r in new], float)
    five = lambda u: float(max(np.mean(u[i:i + 5]) for i in range(max(1, len(u) - 4))))  # noqa: E731
    say = lambda name, u, x=None: print(f"{name:34} windows {len(u):3}  mean {np.mean(u):.3f}  largest five {five(u):.3f}  over 0.20 {np.mean(u > .2):.2f}" + (  # noqa: E731
        "" if x is None else f"  already walking {x['A: already walking at the last kill']:.2f}  still there {x['B: still there 1 s after it']:.2f}  pauses {x['pauses a minute']:.1f}"))
    print("THE USER, each recording judged by his others")
    for of in USER:
        u = M.outside([q for q in USER if q != of], of, T.ALL)
        out[of] = dict(mean=float(np.mean(u)), five=five(u), n=len(u))
        say(of, u)
    runs = {a: sorted(OUT.glob(f"{a}_*.json"), key=lambda p: int(p.stem.rsplit("_", 1)[1])) for a in ARMS}
    for a, files in runs.items():
        v, w, far = [], [], {}
        for p in files:
            d = json.loads(p.read_text(encoding="utf-8"))
            put("X", d["rows"])
            u = M.outside(list(USER), "X", T.ALL)
            v.append(float(np.mean(u)))
            w.append(d["exam"])
            for f in T.ALL:
                lo, hi = M.bounds(list(USER), f)
                q = T.X[T.sel("X"), T.NAMES.index(f)]
                q = q[np.isfinite(q)]
                if len(q) and np.isfinite(lo):
                    far.setdefault(f, []).append(float(np.mean((q < lo - 1e-9) | (q > hi + 1e-9))))
        if not v:
            continue
        x = lambda k: [e[k] for e in w if e[k] is not None]     # noqa: E731
        out[a] = dict(means=v, stopped=int(np.sum(np.array(v) > LIMIT)))
        print(f"\nTHE SIMULATED {a.upper()}, {len(v)} runs: mean outside {np.mean(v):.3f} [{min(v):.3f}, {max(v):.3f}]; OVER {LIMIT}: {out[a]['stopped']} of {len(v)}; already walking "
              f"{np.mean(x('A: already walking at the last kill')):.2f}, still there {np.mean(x('B: still there 1 s after it')):.2f}, pauses {np.mean(x('pauses a minute')):.1f}")
        print("   most outside:", {f: round(float(np.mean(q)), 2) for f, q in sorted(far.items(), key=lambda z: -np.mean(z[1]))[:8]})
    if len([a for a in ARMS if a in out]) == 2:
        a, b = np.array(out["bot"]["means"]), np.array(out["stops"]["means"])
        out["auc"] = float(np.mean([(y > a).mean() + (y == a).mean() / 2 for y in b]))
        print(f"\nthe two arms' runs told apart by the mean: AUC {out['auc']:.2f}")
    for f in folders:
        d = rows_of(f)
        put("X", d["rows"])
        u = M.outside(list(USER), "X", T.ALL)
        print(f"\nLIVE {f}")
        say("", u, d["exam"])
        far = {}
        for g in T.ALL:
            lo, hi = M.bounds(list(USER), g)
            q = T.X[T.sel("X"), T.NAMES.index(g)]
            q = q[np.isfinite(q)]
            if len(q) and np.isfinite(lo):
                far[g] = (round(float(np.mean((q < lo - 1e-9) | (q > hi + 1e-9))), 2), round(float(np.median(q)), 2), round(float(lo), 2), round(float(hi), 2))
        print("   most outside (share of windows, its median, the user's low, high):", dict(sorted(far.items(), key=lambda z: -z[1][0])[:8]))
        out[str(f)] = dict(mean=float(np.mean(u)), five=five(u), n=len(u), exam=d["exam"], far=far)
        print("   the exam's rows:", json.dumps(d["exam"]))
    (OUT / "range.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("what", choices=("runs", "read"))
    p.add_argument("folders", nargs="*", type=Path)
    p.add_argument("--seeds", default="1-12")
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.what == "read":
        return read(a.folders)
    lo, hi = map(int, a.seeds.split("-"))
    jobs = [(arm, s) for s in range(lo, hi + 1) for arm in ARMS if not (OUT / f"{arm}_{s}.json").exists()]
    with ProcessPoolExecutor(a.workers) as ex:
        for line in ex.map(one, jobs):
            print(line, flush=True)


if __name__ == "__main__":
    main()
