"""HOW WIDELY THE TAKE-OFFS SPREAD ON ONE LINK, the mover's beside the user's (PLAN-movement MV-3, the amendment, section 8: 0.8 of the user's, the median
over the links, ropes and jumps apart). The style is fitted on REF and K1 alone; graded on K4, N5 and Q8's two recordings (A1, A2). No game, no GPU.

    python tools/nav/takeoff_spread.py user K4 A1 A2 N5 [--cut A1:0-320]        the user's take-offs by link -> mv3/user_takeoffs.json
    python tools/nav/takeoff_spread.py unit A1 A2 K4                              the rope's unit on recordings it was not chosen on: seconds of walk before the
                                                                                window's last good point against REF + K1's, and the share of the window beside it
    python tools/nav/takeoff_spread.py grade RUNS.jsonl [...]                    the mover's, from tools/brain/sim_movers.py's hunts on the same maps

A link = kind, the ground it leaves, the ground or rope it goes to, its side; judged with LEAST take-offs or more on both sides. The spread = the standard
deviation of x; `drift` in time is not taken out (the user has none: E on K4). LAG-1 = the correlation of a take-off with the next one on the same link.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "brain"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv3")
LEAST = 6
MAP = {"K4": 10005063, "A1": 10005063, "A2": 10005063, "N5": 10001011, "K1": 10003061, "REF": 10003061}
NAME = {"Ant Tunnel IV": 10005063, "Henesys Hunting Ground II": 10001011, "Line 1": 10003061}


def of(r, cut) -> list:
    """[(kind, src ground, dst ground or rope, side, x, the px to the window's last point, its share, the walk, time)] of a recording's running take-offs"""
    from replay_links import NEAR
    out = []
    for s, z in r.moves_between((0.0, 1.0))[0]:
        if z["kind"] not in ("grab", "jump") or not z["side"] or any(a <= s["t0"] - r.T[0] <= b for a, b in cut):
            continue
        n = r.net(s["haste"])
        k = n.find(z["kind"], z["node"], z["x"], z["side"], s["dst"], z["v"], NEAR)
        if k is None:
            continue
        lo, hi = n.window(k, z["v"])
        back = hi - z["x"] if z["side"] > 0 else z["x"] - lo
        out.append([z["kind"], n.ground[z["node"]], n.ground.get(s["dst"], s["dst"]), z["side"], round(z["x"], 1), round(back, 1), round(1 - back / (hi - lo), 3), n.motion.walk,
                    round(float(s["t0"] - r.T[0]), 1)])
    return out


def user(names, cuts) -> dict:
    import replay_links as RL
    from neuro.nav.links import hand
    f = OUT / "user_takeoffs.json"
    got = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for c in names:
        got[c] = of(RL.Rec(c, hand()), cuts.get(c, []))
        print(c, len(got[c]), "running take-offs,", sum(x[0] == "grab" for x in got[c]), "of them at a rope", flush=True)
    f.write_text(json.dumps(got), encoding="utf-8")
    return got


def groups(rows) -> dict:
    g = collections.defaultdict(list)
    for x in rows:
        g[tuple(x[:4])].append(x[4])
    return g


def lag1(v) -> float:
    v = np.asarray(v, float)
    return float(np.corrcoef(v[:-1], v[1:])[0, 1]) if len(v) > 3 and v.std() > 0 else np.nan


def grade(files) -> dict:
    """The rows."""
    from neuro.config import Config
    from neuro.brain.utility.places import Places
    from neuro.track.graph import Graph
    users = json.loads((OUT / "user_takeoffs.json").read_text(encoding="utf-8"))
    mine = collections.defaultdict(lambda: collections.defaultdict(list))
    near = {}
    for f in files:
        for line in open(f, encoding="utf-8"):
            row = json.loads(line)
            i = NAME[row["map"]]
            if i not in near:
                p = Places(Graph.for_map(i, ROOT / "assets" / "mcw", edges=False), Config().utility)
                near[i] = lambda n, p=p: n if n < 0 else p.grounds[p.ground_of(n)].nodes[0]
            for m in row["moves"]:
                if m["kind"] in ("grab", "jump") and m["side"]:
                    mine[i][m["kind"], near[i](m["src"]), near[i](m["dst"]), m["side"]].append(m["x"])
    out, lags = {}, {"grab": [], "jump": []}
    for kind in ("grab", "jump"):
        rows = []
        for i in {MAP[c] for c in users if c not in ("K1", "REF")}:
            theirs = groups([x for c, v in users.items() if MAP[c] == i and c not in ("K1", "REF") for x in v])
            for k, v in sorted(theirs.items()):
                w = mine[i].get(k, [])
                if k[0] == kind and len(v) >= LEAST and len(w) >= LEAST:
                    rows.append((i, k, len(v), float(np.std(v)), len(w), float(np.std(w))))
                    lags[kind].append((len(w), lag1(w)))
        ratio = [b / a for _, _, _, a, _, b in rows if a > 0]
        out[kind] = float(np.median(ratio)) if ratio else None
        print(f"{'ropes' if kind == 'grab' else 'jumps'}: the mover's spread over the user's, the median of {len(ratio)} links: {out[kind] if out[kind] is None else round(out[kind], 2)}")
        for i, k, n, a, m, b in rows:
            print(f"   {i} {k[1]} > {k[2]} side {k[3]:+d}: the user {n} take-offs, SD {a:5.1f} px; the mover {m}, SD {b:5.1f} px; x {b / a:.2f}")
        v = [r for n, r in lags[kind] if np.isfinite(r) and n >= 10]
        if v:
            print(f"   one take-off and the next on a link (10 or more): lag-1 correlation median {np.median(v):+.2f}, |median| {np.median(np.abs(v)):.2f} over {len(v)} links")
    return out


def unit(names) -> None:
    """The rope's take-off in its two units on other recordings than the ones it was fitted on."""
    import replay_links as RL
    from neuro.nav.links import hand
    q = lambda v: np.percentile(v, (10, 50, 90))                            # noqa: E731
    rows = {c: [x for x in of(RL.Rec(c, hand()), []) if x[0] == "grab"] for c in ("REF", "K1", *names)}
    fit = rows["REF"] + rows["K1"]
    a, b = q([x[5] / x[7] for x in fit]), q([x[6] for x in fit])
    print(f"REF + K1 ({len(fit)}): seconds of walk before the last good point {a.round(3)}, the share of the window {b.round(2)}")
    rows["all of them"] = [x for c in names for x in rows[c]]
    for c in [*names, "all of them"]:
        v = rows[c]
        if len(v) < 5:
            print(c, len(v), "cases: too few")
            continue
        s, u = q([x[5] / x[7] for x in v]), q([x[6] for x in v])
        w = float(np.median([x[5] / max(1e-6, 1 - x[6]) for x in v if x[6] < 0.999]))           # px, the window's width
        off = float(np.max(np.abs(s - a))) * v[0][7] / w
        print(f"{c} ({len(v)}): {s.round(3)} = off by at most {off:.2f} of the window; the share {u.round(2)} = off by at most {np.max(np.abs(u - b)):.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["user", "unit", "grade"])
    ap.add_argument("names", nargs="+")
    ap.add_argument("--cut", action="append", default=[], help="CAPTURE:FROM-TO, s left out")
    a = ap.parse_args(argv)
    cuts = collections.defaultdict(list)
    for c in a.cut:
        n, span = c.split(":")
        cuts[n].append(tuple(map(float, span.split("-"))))
    OUT.mkdir(parents=True, exist_ok=True)
    return user(a.names, cuts) if a.what == "user" else unit(a.names) if a.what == "unit" else grade(a.names)


if __name__ == "__main__":
    main()
