"""Two events runs of one capture, case by case (PLAN-motor step M1b: "every row of PLAN-tracker step 5b as it was,
or one case apart with the case named"): the casts, each HUD step's cause, and every blow and death whose verdict
differs - with where the mob stood for our cast before it, at the key-down and at the star's release, and how far
its pose began off the flight line.

    python tools/perc/track/replay_events_diff.py CAP [--a _m1b_base] [--b _m1b]

`--a`, `--b`: the tags of the two runs (replay_events.py run CAP --tag TAG -> OUT/<cap>_events<TAG>.pkl).
"""
import argparse
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import replay_events as RE  # noqa: E402
import replay_ranged as RR  # noqa: E402

from neuro.config import Config  # noqa: E402


def load(cap, tag):
    return pickle.loads(RE.path(cap, "events" + tag).read_bytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--a", default="_m1b_base")
    ap.add_argument("--b", default="_m1b")
    a = ap.parse_args()
    A, B = load(a.cap, a.a), load(a.cap, a.b)
    ca = [(round(c.t, 4), c.key, c.how) for c in A["casts"]]
    cb = [(round(c.t, 4), c.key, c.how) for c in B["casts"]]
    print(f"casts: {len(ca)} / {len(cb)}; the same list: {ca == cb}")
    for stat in ("mp", "hp", "exp"):
        ha = [(e["t"], e["d"], e["cause"]) for e in A["events"] if e["ev"] == stat]
        hb = [(e["t"], e["d"], e["cause"]) for e in B["events"] if e["ev"] == stat]
        print(f"{stat} steps: {len(ha)} / {len(hb)}; the same causes: {ha == hb}")
    for what in ("mob_hit", "mob_died"):
        ea = {(e["id"], round(e["t"], 2)): e for e in A["events"] if e["ev"] == what}
        eb = {(e["id"], round(e["t"], 2)): e for e in B["events"] if e["ev"] == what}
        ch = Counter()
        for k in sorted(set(ea) | set(eb), key=lambda k: k[1]):
            x, y = ea.get(k), eb.get(k)
            va = None if x is None else (x["by"] if what == "mob_hit" else x["credit"])
            vb = None if y is None else (y["by"] if what == "mob_hit" else y["credit"])
            if va != vb:
                ch[(va, vb)] += 1
        print(f"{what}: {len(ea)} / {len(eb)}; verdicts that differ: {dict(ch) or 'none'}")
    # the deaths whose killing blow changed owner: where the mob stood for the cast before it
    D = RR.Data(a.cap, B)
    cfg = Config().events
    lag, clag = B["lags"]["us.takeoff_lag_s"][0], B["lags"]["us.cast_lag_s"][0]
    L7 = [c for c in B["casts"] if c.skill == RR.ATTACK]
    da = {e["id"]: e for e in A["events"] if e["ev"] == "mob_died"}
    db = {e["id"]: e for e in B["events"] if e["ev"] == "mob_died"}
    print(f"deaths whose killing blow's owner differs (the lags of the run: take-off {lag} s, cast {clag} s):")
    for i in sorted(set(da) & set(db), key=lambda i: db[i]["t"]):
        x, y = da[i], db[i]
        if x["by"] == y["by"]:
            continue
        near = [c for c in L7 if y["t"] - 1.6 <= c.t <= y["t"]]
        txt = ""
        for c in near[-2:]:
            p0, me0 = D.mob_at(i, c.t), c.me
            tr = c.t + clag
            k = min(len(D.T) - 1, int(np.searchsorted(D.T, tr)))
            p1, me1 = D.mob_at(i, tr), D.me[k]
            if p0 is None or me0 is None:
                txt += f" | cast {c.t:.2f}: no place"
                continue
            dx0 = (p0[0] - me0[0]) * (c.facing or 1)
            off = y["t"] - c.t - (cfg.flight["claw"]["die"][0] * c.swing + cfg.flight["claw"]["die"][1] * max(0, dx0) + lag)
            rel = "no place" if p1 is None or me1 is None else \
                f"dx {(p1[0] - me1[0]) * (c.facing or 1):.0f}, dy {p1[1] - me1[1]:.0f}"
            txt += (f" | cast {c.t:.2f} ({c.how}): at the key-down dx {dx0:.0f}, dy {p0[1] - me0[1]:.0f}; at the release "
                    f"{rel}; the die pose {off:+.3f} s off the line")
        print(f"  frame {y.get('n')} t {y['t']:.2f} mob {i} (kind {y['kind']}): {x['by']} / {x['credit']} -> {y['by']} / "
              f"{y['credit']}{txt}")


if __name__ == "__main__":
    main()
