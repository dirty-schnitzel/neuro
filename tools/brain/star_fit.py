"""PLAN-utility 2b-0 (2): THE BAND FITTED FREE on one part of the casts, graded on the rest. No GPU.

    python tools/brain/star_fit.py fit         -> OUT/fit.json, OUT/fit.txt
    python tools/brain/star_fit.py boot [N]    -> OUT/boot.json (the fit's spread: N block-bootstrap re-fits)

THE PARTS (by time and by capture, never at random within a burst):
  FIT    the recording 20261213_101643_2#0's casts with key-down in an EVEN minute (0-60, 120-180, 240-300, 360-) +
         the M1b pairs of replay_throw.stretch's FIT stretches (M3; JJ2's thirds 1, 3; REF's parts 1, 3, 5, 7 of 8)
  GRADE  the recording's ODD minutes + the pairs' GRADE stretches (M1, M2, JJ2's middle third, REF's even parts) +
         the bot's runs (all five) + the slope recording's 70 casts (depth; its target only)
THE OBJECTIVE (on FIT): the mean of three shares - the recording's hits called hit, the pairs' hits called hit, the
  recording's overs explained (no seen live mob inside). Each a share, so the 700 pairs do not drown 37 overs.
THE GRID: the moment o and the vertical reference (star_eval.Set), the step (0 / 20), and x0, c, h0, k, end; the body
  test (xref / yref / near) fitted separately at the best reference (question 4).
"""
import itertools
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_eval as E  # noqa: E402
import star_lib as S  # noqa: E402

REFS = [(0.0, "rel"), (0.017, "rel"), (0.033, "rel"), (0.05, "rel"), (0.067, "rel"), (0.083, "rel"), (0.10, "rel"),
        (0.125, "rel"), (0.125, "kd"), (0.125, "floor"), (0.0, "floor")]
GRID = {"x0": [0, 20, 30, 40, 50, 55, 60, 65, 70, 75, 80, 90, 100], "c": [0, 10, 20, 28, 35, 45],
        "h0": [0, 6, 12, 18, 24, 32, 48], "k": [0, 0.125, 0.2, 0.25, 0.3, 0.4], "end": [-30, 0, 10, 30]}
SMALL = {"x0": [30, 50, 60, 65, 70, 80, 90], "c": [10, 20, 28, 35, 45], "h0": [0, 6, 12, 18, 24, 32],
         "k": [0.125, 0.2, 0.25, 0.3, 0.4], "end": [-30, 0, 10, 30]}


def parts(cases):
    fit, grade = [], {}
    for c in cases["rec"]:
        (fit if int(c["t"] // 60) % 2 == 0 else grade.setdefault("rec odd minutes", [])).append(c)
    for c in cases["pairs"]:
        (fit if c["part"] == "fit" else grade.setdefault("pairs grade stretches", [])).append(c)
    for c in cases["bot"]:
        grade.setdefault(f"bot {c['cap']}", []).append(c)
    return fit, grade


class Fast:
    """A Set split into its sources, judged with bincount (fast)."""

    def __init__(self, cases, o, ref):
        self.st = E.Set(cases, o, ref)
        st = self.st
        self.src = np.array([c["src"] for c, _, _ in st.cases])
        self.rec_hit = (self.src == "rec") & st.hit
        self.rec_over = (self.src == "rec") & ~st.hit
        self.pair_hit = (self.src == "pairs") & st.hit
        self.bot_hit = (self.src == "bot") & st.hit
        self.bot_over = (self.src == "bot") & ~st.hit

    def judge(self, ins):
        n = self.st.n
        t = np.bincount(self.st.ci, weights=(ins & self.st.tg).astype(float), minlength=n) > 0
        a = np.bincount(self.st.ci, weights=ins.astype(float), minlength=n) > 0
        return t, a

    def shares(self, ins):
        t, a = self.judge(ins)
        out = {}
        for k, m, want in (("rec_hit", self.rec_hit, t), ("pair_hit", self.pair_hit, t), ("rec_over", self.rec_over, ~a),
                           ("bot_hit", self.bot_hit, t), ("bot_over", self.bot_over, ~a)):
            out[k] = (int(want[m].sum()), int(m.sum()))
        return out


def objective(sh):
    v = [sh[k][0] / sh[k][1] for k in ("rec_hit", "pair_hit", "rec_over") if sh[k][1]]
    return float(np.mean(v))


def grid_iter(G):
    keys = list(G)
    for vals in itertools.product(*(G[k] for k in keys)):
        yield dict(zip(keys, vals))


def search(fs, G, base):
    res = []
    for g in grid_iter(G):
        p = dict(base, **g)
        sh = fs.shares(S.shape_b(fs.st.a, p))
        res.append((objective(sh), p, sh))
    res.sort(key=lambda z: -z[0])
    return res


def fmt(sh):
    return ", ".join(f"{k} {a}/{b}" for k, (a, b) in sh.items() if b)


def depth_grade(cases, p, use_A=False):
    """The slope recording: its target only - reacted -> inside, not -> outside. rel (release) and kd geometry."""
    out = {}
    for which in ("rel", "kd"):
        cnt = Counter()
        for c in cases["depth"]:
            dx, dy = c[which]
            b = S.body(c["mob_kind"])
            r = {"d_lo": dx + b[0], "d_hi": dx + b[2], "d_c": dx, "v": dy, "top": b[1], "half": max(-b[0], b[2]),
                 "R": c["R"]}
            a = S.arrays([r])
            ins = bool(S.shape_a(a)[0] if use_A else S.shape_b(a, p)[0])
            cnt[("reacted" if c["reacted"] else "no reaction") + (" inside" if ins else " outside")] += 1
        out[which] = dict(cnt)
    return out


def cmd_fit():
    cases = E.load()
    fit, grade = parts(cases)
    lines = []
    W = lines.append
    W(f"2b-0 (2) THE FREE FIT (star_fit.py fit). FIT: {Counter(c['src'] for c in fit)}; GRADE: "
      f"{ {k: len(v) for k, v in grade.items()} }")
    W(f"objective = mean(rec hits called hit, pairs hits called hit, rec overs explained) on FIT")
    best_all = []
    base = dict(S.MEOW)
    for o, ref in REFS:
        fs = Fast(fit, o, ref)
        A = fs.shares(S.shape_a(fs.st.a))
        M = fs.shares(S.shape_b(fs.st.a, S.MEOW))
        for s in (0.0, 20.0):
            res = search(fs, GRID, dict(base, s=s))
            b = res[0]
            tol = 1.0 / max(1, fs.rec_over.sum()) / 3          # one over of the fit part, in the mean of three
            near = [r for r in res if r[0] >= b[0] - tol]
            rng = {k: (min(r[1][k] for r in near), max(r[1][k] for r in near)) for k in GRID}
            W(f"o {o:.3f} ref {ref:5s} step {s:>4}: best {b[0]:.4f} {({k: b[1][k] for k in GRID})} -> {fmt(b[2])}; "
              f"{len(near)} fits within one over: {rng}")
            best_all.append((b[0], o, ref, s, b[1], b[2], rng, len(near)))
        W(f"                         [shape A here: {objective(A):.4f} {fmt(A)}; meowdb's B: {objective(M):.4f} {fmt(M)}]")
    best_all.sort(key=lambda z: -z[0])
    top = best_all[0]
    W("")
    W(f"BEST reference: o {top[1]} ref {top[2]} step {top[3]}: {top[4]}")
    # (4) the body test at the best reference
    o, ref, s = top[1], top[2], top[3]
    fs = Fast(fit, o, ref)
    W("")
    W("(4) THE BODY TEST at that reference (each refitted on the same grid):")
    body = {}
    for xref, yref, near_ in itertools.product(("body", "centre"), ("body", "feet", "mid"), (False, True)):
        res = search(fs, GRID, dict(base, s=s, xref=xref, yref=yref, near=near_))
        b = res[0]
        body[(xref, yref, near_)] = b
        W(f"  x {xref:6s} y {yref:4s} near-end {near_!s:5s}: best {b[0]:.4f} {({k: b[1][k] for k in GRID})} -> {fmt(b[2])}")
    # grade: meowdb's band, the free fit, shape A - on every graded part, at the best reference and at the release
    W("")
    W("GRADE (never fitted on): shape A at the release (+0.125, our feet then) as built; meowdb's band and the free "
      "fit at the best reference")
    free = top[4]
    out = {"best": {"o": o, "ref": ref, "params": free, "obj": top[0], "fit_shares": top[5], "range": top[6]},
           "grade": {}, "refs": [(r[1], r[2], r[3], r[0], r[4], r[6], r[7]) for r in best_all]}
    for gname, cs in grade.items():
        row = {}
        fa = Fast(cs, 0.125, "rel")
        row["A"] = fa.shares(S.shape_a(fa.st.a))
        fb = Fast(cs, o, ref)
        row["meowdb"] = fb.shares(S.shape_b(fb.st.a, S.MEOW))
        row["meowdb_step"] = fb.shares(S.shape_b(fb.st.a, S.MEOW_STEP))
        row["free"] = fb.shares(S.shape_b(fb.st.a, free))
        fr = Fast(cs, 0.125, "rel")
        row["meowdb_at_release"] = fr.shares(S.shape_b(fr.st.a, S.MEOW))
        out["grade"][gname] = row
        W(f"  {gname}:")
        for k, v in row.items():
            W(f"     {k:18s} {fmt(v)}")
    W("  depth (slope recording, target only; reacted inside / no reaction outside):")
    for nme, p, ua in (("A", None, True), ("meowdb", S.MEOW, False), ("free", free, False)):
        d = depth_grade(cases, p, ua)
        out["grade"].setdefault("depth", {})[nme] = d
        W(f"     {nme:8s} {d}")
    (S.OUT / "fit.txt").write_text("\n".join(lines), encoding="utf-8")
    (S.OUT / "fit.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("\n".join(lines))


def cmd_boot(n=100):
    """Block bootstrap of the FIT part (30 s blocks of the recording, 60 s blocks of each pair capture), re-fitted on
    SMALL at the fit's best reference and step -> the spread of each number."""
    cases = E.load()
    fit, _ = parts(cases)
    best = json.loads((S.OUT / "fit.json").read_text(encoding="utf-8"))["best"]
    o, ref = best["o"], best["ref"]
    s = best["params"]["s"]
    blocks = sorted({(c["src"], c["cap"], int(c["t"] // (30 if c["src"] == "rec" else 60))) for c in fit})
    rng = np.random.default_rng(7)
    out = []
    for b in range(n):
        pick = Counter(blocks[i] for i in rng.integers(0, len(blocks), len(blocks)))
        cs = [c for c in fit for _ in range(pick.get((c["src"], c["cap"], int(c["t"] // (30 if c["src"] == "rec"
                                                                                       else 60))), 0))]
        fs = Fast(cs, o, ref)
        res = search(fs, SMALL, dict(S.MEOW, s=s))
        out.append({k: res[0][1][k] for k in SMALL} | {"obj": res[0][0]})
        print(b, out[-1], flush=True)
    summ = {k: {"p5": float(np.percentile([r[k] for r in out], 5)), "p50": float(np.median([r[k] for r in out])),
                "p95": float(np.percentile([r[k] for r in out], 95)), "min": min(r[k] for r in out),
                "max": max(r[k] for r in out)} for k in SMALL}
    (S.OUT / "boot.json").write_text(json.dumps({"o": o, "ref": ref, "s": s, "n": n, "summary": summ, "fits": out},
                                                indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        cmd_fit()
    else:
        cmd_boot(int(sys.argv[2]) if len(sys.argv) > 2 else 100)
