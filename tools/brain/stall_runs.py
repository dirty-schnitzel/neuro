"""PART B: the simulated bot read by the SAME reader as the live hunts (stall_lib.py, stall_moments.py, stall_cycles.py, stall_still.py), on mv4d_runs.py's worker and pairs; its files go to
stalls/runs, nothing of mv4d's is written.

    python tools/brain/stall_runs.py run NAME --side DIR [mv4d_runs.py's options]
    python tools/brain/stall_runs.py pairs BASE NAME ... [mv4d_runs.py's options]
    python tools/brain/stall_runs.py like NAME          the simulated bot's pauses beside the live ones (stalls/moments.json's hunts H7, H4, H3): medians over the runs

Each run's row gets, beside mv4d_runs' figures: `s: <class>` seconds a minute (stall_moments.py's classes), `gap: <group>` seconds a minute after the swing (stall_cycles.py's groups), `next cast: <moment>`
the median s from it to the next cast with a mob to shoot, `still 0.2/0.3/0.5` still stretches a minute. The hits are the world's; the rest is read off the looks the bot itself was given, as live.
"""
import json
import os
import pickle
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mv4d_runs as V  # noqa: E402

V.OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\stalls")
MOMENTS = ("hit", "rope's top", "another floor", "after a jump-shot", "swing's end, a mob there", "a mob comes into reach")


def _record():
    base = V_record()

    class Rec(base):
        def __init__(self, *a):
            super().__init__(*a)
            self.looks, self.clines, self.boosts = [], [], []

        def after(self, seen, acts):
            super().after(seen, acts)
            u, at = seen.us, seen.at
            c = self.b.combat
            log = self.b.log
            self.looks.append(dict(mode="COMBAT", t=float(seen.t), me=tuple(at) if at else None, us=(u["x"], None, u["place"]), place=u["place"], hp=u["hp"][0], mp=u["mp"][0], exp=None,
                                   cam=(seen.view[0][0], seen.view[0][1]), mobs=[(m.id, m.kind, m.x, m.y, self.half.get(m.kind, 30.0), m.state, True) for m in seen.mobs], omobs=[], fg=log.get("fg"),
                                   opts=[(o.name, o.data.get("target"), o.gain, o.V, o.u, o.p, o.data.get("touch"), o.data.get("turn"), o.secs) for o in c.opts],
                                   ch=[(q["goal"], q["chosen"], q["target"], q["context"], []) for q in log.get("choices") or []], acts=log.get("acts") or [], terms={"state": None}))
    return Rec


V_record = V._record


def reader(r):
    """the run as stall_lib.S"""
    import stall_lib as Z
    q, m = r.record, r.settings.map
    tmp = Path(tempfile.gettempdir()) / f"stall_{os.getpid()}"
    tmp.mkdir(exist_ok=True)
    rows = q.looks
    keys = [dict(t=e["t"], key=e["key"], down=e["down"]) for e in q.sent]
    log = "\n".join(f"{t:7.2f}s {x}" for t, x in q.events_log)
    for c in q.buff_casts:
        log += f"\n{c['t']:7.2f}s {c['name']} cast"
    (tmp / "log.txt").write_text(log, encoding="utf-8")
    pickle.dump(dict(rows=rows, keys=keys, run=str(tmp)), open(tmp / "SIM.pkl", "wb"))

    class Sim(Z.S):
        def __init__(self):
            Z.B.MAP["SIM"], Z.B.HOP["SIM"] = m, 91.0
            Z.BOTS = (*[b for b in Z.BOTS if b != "SIM"], "SIM")
            Z.CUT["SIM"] = []
            Z.OUT, keep = tmp, Z.OUT
            try:
                Z.S.__init__(self, "SIM")
            finally:
                Z.OUT = keep
            self.hits = [dict(t=e.t, hud=e.t + 0.43) for e in r.world.events if e.what == "touch" and e.hit]
    return Sim()


def figures(r):
    import numpy as np
    out = V_figures(r)
    import stall_cycles as Y
    import stall_moments as M
    import stall_still as W
    z = reader(r)
    g, f = M.grid(z), out["figures"]
    n = max(1, g.play.sum())
    for k in M.NAMES[1:]:
        f[f"s: {k}"] = 60 * float(((g.c == k) & g.play).sum()) / n
    f["s: DEAD"] = 60 * float(g.dead.sum()) / n
    f["s: standing"] = f["s: stand+"] + f["s: stand-"]
    q = Y.gaps(z)
    mi = sum(x["cyc"] for x in q) / 60
    for k in Y.GROUPS:
        v = [x["gap"] for x in q if x["k"] == k]
        f[f"gap: {k}"], f[f"gaps a minute: {k}"] = sum(v) / mi, len(v) / mi
    ru = [x["gap"] for x in q if x["k"] == "run"]
    f["run gap p50"], f["run gap p90"] = float(np.median(ru)), float(np.percentile(ru, 90))
    for nm, s in (("same side", True), ("a turn", False)):
        v = [x["cyc"] - max(x["sw"], x["land"] or 0) for x in q if x["k"] == "run" and bool(x["side"]) == s]
        f[f"run, {nm}: free -> cast"] = float(np.median(v)) if len(v) > 2 else None
    f["casts read"] = len(z.C)
    ev = M.events(z)
    for nm in MOMENTS:
        v = [x for x in (M.answer(z, t) for t, _ in ev[nm]) if x["shoot"]]
        f[f"next cast: {nm}"] = float(np.median([x["cast"] for x in v])) if len(v) > 2 else None
        f[f"n: {nm}"] = len(v) / z.min
    st = W.still(z)
    for x in (0.2, 0.3, 0.5):
        f[f"still {x} s or more a minute"] = sum(w["s"] >= x for w in st) / z.min
    f["lag"] = z.lag
    f["casts a minute"] = f.get("casts a minute") or 60 * sum(e.what == "cast" for e in r.world.events) / r.seconds
    return out


V_figures = V.figures


def work():
    """a worker, in a side's folder: neuro is the side's (loaded first)"""
    import neuro.sim  # noqa: F401
    import neuro.sim.run  # noqa: F401
    V._record, V.figures = _record, figures
    import io
    import contextlib
    V.work()


def run(a):
    import neuro_side  # noqa: F401


def like(name):
    import numpy as np
    L = json.load(open(V.OUT / "live_figures.json", encoding="utf-8"))
    R = V.rows(name, "swamp")
    F = [r["figures"] for r in R.values()]
    print(f"{'':46s}" + "".join(f"{s:>8s}" for s in L) + f"   simulated {name}: mean [5-95 %], {len(F)} runs")
    for k in L["H3"]:
        v = [f[k] for f in F if f.get(k) is not None]
        if v:
            print(f"{k:46s}" + "".join(f"{L[s][k]:8.2f}" if L[s].get(k) is not None else "       -" for s in L) + f"   {np.mean(v):8.2f} [{np.percentile(v, 5):.2f} {np.percentile(v, 95):.2f}]")


def live():
    """the live hunts' and the user's figures by the same names -> stalls/live_figures.json"""
    import stall_lib as Z

    class Fake:
        pass
    out = {}
    for s in Z.BOTS + Z.USERS:
        z = Z.load(s)
        globals()["V_figures"] = lambda r: {"figures": {}}
        globals()["reader"] = lambda r, z=z: z
        w = Fake()
        w.world, w.seconds = Fake(), z.min * 60
        w.world.events = []
        f = figures(w)["figures"]
        n = sum(z.inplay(c[0]) for c in z.C)
        f["casts a minute"] = n / z.min
        f["hits a minute"] = sum(z.inplay(h["t"]) for h in z.hits) / z.min
        f["EXP an hour"] = 60 * sum(e for t, e in z.exp if z.inplay(t)) / z.min
        out[s] = f
    json.dump(out, open(V.OUT / "live_figures.json", "w"), default=float)


def main():
    if sys.argv[1] == "like":
        return like(sys.argv[2])
    if sys.argv[1] == "live":
        return live()
    if sys.argv[1] == "run":                                # mv4d_runs.run with this module as the workers'
        side = sys.argv[sys.argv.index("--side") + 1]
        sys.path.insert(0, side)
        import neuro.sim.experiment as X
        pool = X.pool
        X.pool = lambda jobs, done, module, tree, workers: pool(jobs, done, "stall_runs", tree, min(3, workers))
    V.main()


if __name__ == "__main__":
    main()
