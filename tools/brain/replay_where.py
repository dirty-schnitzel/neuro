"""WHERE TO GO in OPEN LOOP (PLAN-movement step MV-1): the brain's choice of a place (neuro/brain/utility/where.py) over a
capture's kept replay with THE USER'S KEYS AS OURS, held against where the user went. No video, no GPU, no game.

    python tools/brain/replay_where.py fit   [--on K1 K3] [--dry]     -> the style file's `where.habit_s`
    python tools/brain/replay_where.py grade [K1 K2 K3 K4 N5]         -> work/movement-plan/mv1/open_loop.json

INFORMATION ONLY (stop rule M3): how often the choice names the user's next floor is no gate and no reason to change it.

fit    the choice's habit in SECONDS OF TRAVEL: a softmax over the floors the user casts from (tools/brain/mv_r2_choice.py's rows,
       one per journey: the last cast on one floor -> the next cast on another) on five terms - the seconds there, a live mob
       in view there (`seen`), log2 of their number (`number`), it lies on the side we last moved to (`onward`), we cast from
       it within the last 15 s (`fresh`); each weight over the seconds' weight. Fitted on K1 and K3, graded on the others
       (stop rule M8)
grade  the brain's own objects on the tracker's records at 30 looks a second. AT JOURNEYS: the user left; the choice ranks the
       grounds but the one left, at the end of the last cast's cycle (or at the leaving, if that came first). AT CAST ENDS: every
       cast's end, the user's next cast here or elsewhere; our own ground comes first while Combat has a shot or a step on
       offer - there the brain does not ask where to go. No place is kept from the last answer, nothing is drawn. Each beside
       R's own policy on the same moments ("seen first": more.json, policies.json). K4 also with its two platforms marked.
       `first` / `two`: the ground of the user's next cast is the first / among the first two
"""
import argparse
import bisect
import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from neuro.config import corpus_root  # noqa: E402

R2 = corpus_root() / "work" / "movement-plan" / "R2"
OUT = corpus_root() / "work" / "movement-plan" / "mv1"
TERMS = ("seen", "number", "onward", "fresh")
MARKS = {"K4": (194, 231)}                      # the user played it as platform mode on these two
BUFFS = {"N5": ()}                              # the user kept both of theirs up on the others
FRESH_S = 15.0


# ---------------------------------------------------------------------- the habit's fit
def moments(s) -> list:
    """[(a floor a row: -seconds, seen, log2 number, onward, fresh; the user's row)] of the capture's journeys."""
    out = []
    for r in pickle.loads((R2 / f"choice_rows_{s}.pkl").read_bytes()):
        fl = sorted(r["feat"])
        if r["b"] in fl:
            x = [[-z["secs"], float(z["n"] > 0), np.log2(max(1, z["n"])), float(np.nan_to_num(z["ahead"]) > 0),
                  float(z["since"] < FRESH_S)] for z in (r["feat"][f] for f in fl)]
            out.append((np.array(x), fl.index(r["b"])))
    return out


def softmax_fit(rows) -> np.ndarray:
    w = np.zeros(1 + len(TERMS))
    for _ in range(200):
        g, h = -1e-2 * w, -1e-2 * np.eye(len(w))
        for x, y in rows:
            p = x @ w
            p = np.exp(p - p.max())
            p /= p.sum()
            mu = p @ x
            g, h = g + x[y] - mu, h - (x.T * p) @ x + np.outer(mu, mu)
        step = np.linalg.solve(h, g)
        w = w - step * min(1.0, 1.0 / max(1e-9, abs(step).max()))
        if abs(step).max() < 1e-7:
            break
    return w


def named(rows, w) -> dict:
    first = two = 0
    for x, y in rows:
        o = np.argsort(-(x @ w), kind="stable")
        first, two = first + int(o[0] == y), two + int(y in o[:2])
    return {"first": round(100 * first / len(rows), 1), "two": round(100 * two / len(rows), 1), "n": len(rows)}


def fit(on, dry, style="user") -> None:
    from neuro.brain.utility import style as styles
    rows = [r for s in on for r in moments(s)]
    w = softmax_fit(rows)
    habit = {k: round(float(v / w[0]), 3) for k, v in zip(TERMS, w[1:])}
    print(f"on {on}: {len(rows)} journeys, {w[0]:.3f} a second; in seconds of travel {habit}")
    for s in ("REF", "K1", "K2", "K3", "K4", "N5"):
        print(f"   {s:4s}{' (fitted on)' if s in on else '':12s} {named(moments(s), w)}")
    if dry:
        return
    p = styles.path_of(style)
    d = json.loads(p.read_text(encoding="utf-8"))
    old = d.get("where") or {"fresh_s": FRESH_S, "margin_s": [0.2, 0.5]}
    d["where"] = {**old, "habit_s": habit, "fitted": {"by": "tools/brain/replay_where.py fit", "date": date.today().isoformat(),
                                                    "on": list(on), "moments": len(rows), "per_second": round(float(w[0]), 3)}}
    p.write_text(json.dumps(d, indent=1), encoding="utf-8")
    print(f"written: {p}")


# ---------------------------------------------------------------------- the open loop
def asked(b, s) -> list:
    """[(when, "journeys" / "cast ends", the floor we are on, the floor of the user's next cast, R's first two)], in time."""
    import mv_r2_lib as L
    import mv_r2_platform as PL
    out = []
    for r in pickle.loads((R2 / f"choice_rows_{s}.pkl").read_bytes()):
        out.append((float(r["t"]), "journeys", int(r["a"]), int(r["b"]), [int(f) for f in r["orders"]["seen first"][:2]]))
    rests = PL.longrest(b)
    for c, d in zip(b.casts, b.casts[1:]):
        t = float(min(c["end"], d["start"]))
        i = L.ix(b, t)
        if (c["floor"] <= 0 or d["floor"] <= 0 or PL.cut(b, t) or rests[i:L.ix(b, d["start"])].any() or not np.isfinite(b.x[i])
                or b.floor[i] != c["floor"]):
            continue
        out.append((t, "cast ends", int(c["floor"]), int(d["floor"]), None))
    return sorted(out, key=lambda z: z[0])


def grade_one(job) -> dict:
    s, marks = job
    import mv_i0_card as I
    import mv_r2_lib as L
    import replay_brain
    import replay_combat as RC
    from neuro.brain.utility import style as styles
    from neuro.brain.utility import where as W
    from neuro.config import Config
    from neuro.humanize import Humanizer
    from neuro.perception import hud
    from neuro.runtime.hunt_utility import PLAY_H, PLAY_W
    W.ROWS = 10 ** 6                            # (the log's rows: every candidate)
    I.register(s)
    replay_brain.CAPS[s] = I.CARD[s]
    cp = replay_brain.cap_of(s)
    cp.stay["map"] = int(cp.stay["map"])
    plain = cp.facts
    cp.facts = lambda active=BUFFS.get(s, ("Haste", "Claw Booster")): plain(active=active)
    walks = cp.walk_presses()
    cp.walk_t, cp.walk_side = [w[0] for w in walks], [1 if w[2] == "right" else -1 for w in walks]
    style, cfg = styles.load("user"), Config()
    todo = asked(L.bundle(s), s)
    events = sorted((e for e in cp.events if e.get("t") is not None), key=lambda e: e["t"])
    at = [e["t"] for e in events]
    st = {"k": 0, "e": 0, "w": None}
    rows = []

    def on_tick(t, brain):
        c, sit = brain.combat, brain.situation
        if st["w"] is None:
            st["w"] = W.Where(style, cfg, Humanizer(0.0, 1), brain.registry, cp.g, marks and frozenset(marks), 1.0)
            c.where = st["w"]                   # (Combat asks nothing itself: the brain is given no picture)
        w = st["w"]
        cam = cp.cam[cp.at(t)]
        if np.isfinite(cam[0]):
            x, y = float(cam[0]), float(cam[1])
            sit.view = ((x, y, x + PLAY_W, y + PLAY_H),
                        tuple((x + a, y + b, x + c_, y + d) for a, b, c_, d in (*hud.UI_RECTS[:2], hud.QUICKSLOT_RECT)))
        e1 = bisect.bisect_right(at, t)
        sit.events, st["e"] = events[st["e"]:e1], e1
        w.observe(sit)
        while st["k"] < len(todo) and todo[st["k"]][0] <= t:
            tm, what, a, b, theirs = todo[st["k"]]
            st["k"] += 1
            if t - tm > 0.2 or not sit.seen:
                continue
            here, to = w.P.ground_of(a), w.P.ground_of(b)
            if to is None or here is None or (what == "journeys" and here == to):
                continue                        # (one ground here, two floors there)
            rows.append({"t": round(tm, 3), "what": what, "from": a, "to": b, "stays": here == to, "theirs": theirs,
                         "order": order(c, w, sit, what, here), "is": to})

    def order(c, w, sit, what, here) -> list:
        g = c.gaps(sit.f)
        cyc, out = sit.f.cycle(g["off"], g["move"]), []
        if what == "cast ends" and any(o.data["do"] in ("shot", "step", "cross") for o in c.opts):
            out.append(here)
        mobs = c._counted(sit, w.in_view(sit))
        if what == "journeys":                  # they left: "never left" is not asked
            mobs = [m._replace(hit=False) for m in mobs]
        for ms in (mobs, []):                   # the seen places, then - with none left to name - the believed ones
            w.goal, w.goal_for = None, set()
            w.choose(sit, ms, cyc, g["move"], c._casts_of)
            for r in w.rows:
                k = w.P.ground_of(int(str(r["place"]).split(".")[0]))
                if k not in out and not (what == "journeys" and k == here):
                    out.append(k)
            if what == "cast ends" and not w.rows and here not in out:
                out.append(here)                # nothing to go for: it stays
        w.goal, w.goal_for = None, set()
        return out[:4]

    brain = RC.replay(s, style, RC.hands_lib(), on_tick)
    w = st["w"]
    return {"name": s, "marks": marks, "rows": rows, "c": round(w.c, 2), "r": round(w.r, 3), "ticks": len(brain.ms),
            "arrivals": list(w.arrivals)}


def table(res) -> dict:
    out = {}
    pol = json.loads((R2 / "policies.json").read_text(encoding="utf-8"))
    for what in ("journeys", "cast ends"):
        rows = [r for r in res["rows"] if r["what"] == what and (not res["marks"] or r["to"] in res["marks"])]
        n = max(1, len(rows))
        d = {"n": len(rows), "first": round(100 * sum(r["order"][:1] == [r["is"]] for r in rows) / n, 1),
             "two": round(100 * sum(r["is"] in r["order"][:2] for r in rows) / n, 1)}
        if what == "cast ends":
            stays = [r for r in rows if r["stays"]]
            goes = [r for r in rows if not r["stays"]]
            d["user stays, it goes"] = round(100 * sum(r["order"][:1] != [r["is"]] for r in stays) / max(1, len(stays)), 1)
            d["user goes, it goes there"] = round(100 * sum(r["order"][:1] == [r["is"]] for r in goes) / max(1, len(goes)), 1)
            who = f"only {res['marks']}" if res["marks"] else "every floor"
            q = pol.get(res["name"], {}).get(f"{who} | cast ends | seen first")
            if q:
                d["R"] = {"n": q["n"], "first": round(100 * q["first right"] / q["n"], 1), "two": round(100 * q["first two right"] / q["n"], 1),
                          "user stays, it goes": round(100 * q["stays, policy goes"] / max(1, q["user stays"]), 1)}
        elif not res["marks"]:
            d["R"] = {"n": len(rows), "first": round(100 * sum(r["theirs"][:1] == [r["to"]] for r in rows) / n, 1),
                      "two": round(100 * sum(r["to"] in r["theirs"] for r in rows) / n, 1)}
        out[what] = d
    return out


def calm() -> None:
    """A worker at idle priority: other sessions and the game go first."""
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("do", choices=["fit", "grade"])
    ap.add_argument("names", nargs="*", default=["K1", "K2", "K3", "K4", "N5"])
    ap.add_argument("--on", nargs="+", default=["K1", "K3"])
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    if a.do == "fit":
        fit(a.on, a.dry)
        return
    jobs = [(s, None) for s in a.names] + [(s, MARKS[s]) for s in a.names if s in MARKS]
    with ProcessPoolExecutor(min(a.procs, len(jobs)), initializer=calm) as ex:
        got = list(ex.map(grade_one, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    tabs = {f"{r['name']}{' marked' if r['marks'] else ''}": {**table(r), "c": r["c"], "r": r["r"], "ticks": r["ticks"]} for r in got}
    (OUT / "open_loop.json").write_text(json.dumps({"table": tabs, "rows": {k: r["rows"] for k, r in zip(tabs, got)}}, indent=1,
                                                   default=str), encoding="utf-8")
    for k, d in tabs.items():
        print(f"{k:10s} c {d['c']}, r {d['r']}")
        for what in ("journeys", "cast ends"):
            print(f"    {what:10s} {d[what]}")


if __name__ == "__main__":
    main()
