"""PLAN-movement MV-4f's RUNS AND ITS GATE: the simulated bot read by the pauses' reader (stall_runs.py, on mv4d_runs.py's cells and pairs), and beside its figures every answer itself, so that the
gate can pool them.

    python tools/brain/mv4f_runs.py run NAME --side DIR [--cells swamp,line1] [--seeds 81-120] [--tune utility.answer_top=false ...] [--workers 4]     -> mv4f/runs/NAME_CELL.jsonl
    python tools/brain/mv4f_runs.py gate BEFORE AFTER [--cells ...] [--seeds ...]      the answers (p10, p50, p90 beside the user's), the stops, EXP, hits a kill, casts and hits a minute, seed by seed
    python tools/brain/mv4f_runs.py moments BEFORE AFTER [--seeds ...]                 every shot seen coming: the seed, the second, which; and BEFORE's pauses of the same kind on that seed

DIR: a folder with the code to play (a worktree, or `git archive`). A run is 600 s, about a minute of a core with the reading. The same command goes on where it stopped; while a live hunt runs the
workers wait. A ROW HAS, beside stall_runs.py's figures: `turn`, `top` = [(when, the answer, s)] - the later of the swing's end and the landing -> the next cast, the shot after a turn in a run; the last
look on a rope left at its top -> the next cast, a mob to shoot there - ; `plays` = [(when handed over, "turn" | "top" | "plant", side)] of the shots seen coming that were made; `back` = how many were
taken back, by why; `held` = [when] of a held key's further casts."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mv4d_runs as V  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4f")


def _record(base):
    class Rec(base):
        def __init__(self, *a):
            super().__init__(*a)
            self.seen, self.back = [], Counter()

        def after(self, seen, acts):
            super().after(seen, acts)
            k = getattr(self.b.combat, "kept", None)
            for a in acts:
                if type(a).__name__ == "TakeBack":
                    self.back[a.why] += 1
                    self.seen = [x for x in self.seen if x[1] is not a.play]
                elif k is not None and k["play"] is a:
                    self.seen.append((round(seen.arrival, 3), a, a.anchor if a.answers else "plant"))
    return Rec


def work() -> None:
    """A worker, in a side's folder: neuro is the side's (loaded first)."""
    import neuro.sim  # noqa: F401
    import neuro.sim.run  # noqa: F401
    import stall_runs as W

    def figures(r) -> dict:
        q = r.record
        return {**W.figures(r), **answers(W.reader(r)), "back": dict(q.back), "held": [round(c["t"], 2) for c in q.casts if c["held"]],
                "plays": [[t, k, a.side] for t, a, k in q.seen if a.handle is not None and not (a.handle.refused or a.handle.cancelled)]}
    V._record, V.figures = lambda: _record(W._record()), figures
    V.work()


def answers(z) -> dict:
    import stall_moments as M
    from stall_cycles import gaps
    turn = [(q["t"] + max(q["sw"], q["land"] or 0), q["cyc"] - max(q["sw"], q["land"] or 0)) for q in gaps(z) if q["k"] == "run" and not q["side"]]
    top = [(t, a["cast"]) for t, a in ((t, M.answer(z, t)) for t, _ in M.events(z)["rope's top"]) if a["shoot"]]
    return {k: [[round(float(t), 2), round(float(x), 4)] for t, x in v] for k, v in (("turn", turn), ("top", top))}


def users() -> dict:
    """The user's own by the same reader: CF, K3 and the two together."""
    f = OUT / "user.json"
    if not f.exists():
        import stall_lib as Z
        OUT.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({s: answers(Z.load(s)) for s in ("CF", "K3")}), encoding="utf-8")
    return json.loads(f.read_text(encoding="utf-8"))


KEYS = ("EXP an hour", "hits a kill", "hits a minute", "casts a minute", "kills an hour", "touches a kill", "still 0.2 s or more a minute", "still 0.3 s or more a minute", "still 0.5 s or more a minute", "s: standing", "s: DEAD",
        "hold, % of the casts", "casts that hit nothing, %", "the brain's p50, ms")


def gate(a) -> None:
    import numpy as np
    rng, U = np.random.default_rng(7), users()
    for c in a.cells:
        R = {n: V.rows(n, c) for n in (a.names[0], *a.names[1:])}
        S = [s for s in a.seeds if all(s in r for r in R.values())]
        print(f"\n== {c}: {len(S)} seeds, {S[0]}-{S[-1]}" if S else f"\n== {c}: none")
        for k in ("turn", "top") if S else ():
            print(f"  {'the shot after a turn' if k == 'turn' else 'at a rope`s top'}, s: n | p10 p50 p90 [95 %, the runs drawn again]")
            for s, v in {"CF": U["CF"][k], "K3": U["K3"][k], "both": U["CF"][k] + U["K3"][k]}.items():
                print(f"    {'the user, ' + s:24s}{len(v):6d} | " + "  ".join(f"{x:.3f}" for x in np.percentile([x for _, x in v], (10, 50, 90))))
            for n, r in R.items():
                v = [np.array([x for _, x in r[s][k]]) for s in S]
                w = np.concatenate(v)
                b = np.array([np.percentile(np.concatenate([v[i] for i in rng.integers(0, len(v), len(v))]), (10, 50, 90)) for _ in range(1000)])
                lo, hi = np.percentile(b, (2.5, 97.5), axis=0)
                print(f"    {n:24s}{len(w):6d} | " + "  ".join(f"{x:.3f} [{p:.3f} {q:.3f}]" for x, p, q in zip(np.percentile(w, (10, 50, 90)), lo, hi)))
        A = R[a.names[0]]
        for n in a.names[1:] if S else ():
            B = R[n]
            for r in (*A.values(), *B.values()):
                f = r["figures"]
                f["hits a kill"] = 60 * f["hits a minute"] / f["kills an hour"] if f["kills an hour"] else None
            print(f"  {n} against {a.names[0]}, {len(S)} pairs; the same run {sum(A[s]['digest'] == B[s]['digest'] for s in S)}; stops {[B[s]['stop'] for s in S if B[s]['stop']]}, "
                  f"died {sum(B[s]['died'] is not None for s in S)} (before {sum(A[s]['died'] is not None for s in S)}); taken back {dict(sum((Counter(B[s]['back']) for s in S), Counter()))} of "
                  f"{sum(len(B[s]['plays']) + sum(B[s]['back'].values()) for s in S)}, made {dict(Counter(p[1] for s in S for p in B[s]['plays']))}; held casts {sum(len(A[s]['held']) for s in S)} -> {sum(len(B[s]['held']) for s in S)}")
            for k in KEYS:
                p = V.pair([A[s]["figures"].get(k) for s in S], [B[s]["figures"].get(k) for s in S])
                if p:
                    x, y, d, h, _ = p
                    print(f"    {k:34s}{x:10,.3f} -> {y:10,.3f}  {d:+9.3f} +-{h:<8.3f}" + (f"{100 * d / x:+6.1f} +-{100 * h / x:.1f} %" if x else "") + ("  *" if abs(d) > h > 0 else ""))


def moments(a) -> None:
    c = a.cells[0]
    A, B = V.rows(a.names[0], c), V.rows(a.names[1], c)
    for s in a.seeds:
        if s in A and s in B:
            print(f"seed {s}: made {[(t, k, d) for t, k, d in B[s]['plays']]}")
            for k in ("turn", "top"):
                print(f"    {k}: before {[tuple(x) for x in A[s][k] if x[1] >= 0.35]}\n          after  {[tuple(x) for x in B[s][k]]}")
            print(f"    held before {A[s]['held']}, after {B[s]['held']}")


def main() -> None:
    V.OUT = OUT
    what = sys.argv[1]
    if what == "run":
        side = sys.argv[sys.argv.index("--side") + 1]
        sys.path.insert(0, side)
        import neuro.sim.experiment as X
        pool = X.pool
        X.pool = lambda jobs, done, module, tree, workers: pool(jobs, done, "mv4f_runs", tree, workers)
        return V.main()
    sys.argv[1] = "pairs"
    parse, V.pairs = V.pairs, lambda a: (setattr(a, "names", [a.base, *a.names]), {"gate": gate, "moments": moments}[what](a))
    try:
        V.main()
    finally:
        V.pairs = parse


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
