"""WHERE TO GO in OPEN LOOP (PLAN-movement step MV-1): the brain's choice of a place (neuro/brain/utility/where.py) over a
capture's kept replay with THE USER'S KEYS AS OURS, held against where the user went. No video, no GPU, no game.

    python tools/brain/replay_where.py fit   [--on K1 K3] [--dry]     -> the style file's `where.habit_s`
    python tools/brain/replay_where.py left  [--on K1 K3] [--dry]     -> the style file's `where.left` (the ground just left: where.py)
    python tools/brain/replay_where.py grade [K1 K2 K3 K4 N5]         -> work/movement-plan/mv1/open_loop.json
    python tools/brain/replay_where.py left-grade [K1 .. CFt K3t] --out DIR     the same journeys, the rule of the ground just left off and on -> DIR/left_<name>.json

INFORMATION ONLY (stop rule M3): how often the choice names the user's next floor is no gate and no reason to change it.

fit    the choice's habit in SECONDS OF TRAVEL: a softmax over the floors the user casts from (tools/brain/mv_r2_choice.py's rows,
       one per journey: the last cast on one floor -> the next cast on another) on five terms - the seconds there, a live mob
       in view there (`seen`), log2 of their number (`number`), it lies on the side we last moved to (`onward`), we cast from
       it within the last 15 s (`fresh`); each weight over the seconds' weight. Fitted on K1 and K3, graded on the others
       (stop rule M8)
left   one term more, on the same journeys, the five weights of `fit --on` HELD (they go on choosing where the rule is not asked): 1 for a floor whose ground the user stood on
       less than N respawn rounds before, at the moments when the brain's rule would open the list - live mobs in view, and all of them on such grounds, none shot from the
       ground he is leaving -, else 0. A moment without it counts the same at every N, so the likelihoods of N = 2, 3, 4, 5 are held against each other over the same
       journeys; the best N is written. The user's stands: mv_r2_lib's bundle. What the rows do not hold: which mobs he had hit; what is believed out of view (their `number`
       is 0 there, the brain's log2 of what it believes)
grade  the brain's own objects on the tracker's records at 30 looks a second. AT JOURNEYS: the user left; the choice ranks the
       grounds but the one left, at the end of the last cast's cycle (or at the leaving, if that came first). AT CAST ENDS: every
       cast's end, the user's next cast here or elsewhere; our own ground comes first while Combat has a shot or a step on
       offer - there the brain does not ask where to go. No place is kept from the last answer, nothing is drawn. Each beside
       R's own policy on the same moments ("seen first": more.json, policies.json). K4 also with its two platforms marked.
       `first` / `two`: the ground of the user's next cast is the first / among the first two
left-grade   at the journeys of `grade`: the order without the rule and with it, and whether it opened the list. One capture a process (CFt, K3t: the Swamp's new kept replays)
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
ROUNDS = (2, 3, 4, 5)                           # the N tried by `left`
SWAMP = ("CFt", "K3t")                          # cf_swamp_plan.py's rows and bundles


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


# ---------------------------------------------------------------------- the ground just left
def rows_dir(s) -> Path:
    return corpus_root() / "work" / "movement-plan" / "careful" / "swamp" / "R2" if s in SWAMP else R2


def left_moments(s) -> list:
    """[(moments()'s x and y, how long ago he stood on each row's ground, how long ago on the one of the grounds with a live mob in view he left first)] of the capture's
    journeys, s; INF: never, or it is the ground he leaves (the latter: also when one can be shot from there)."""
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    from neuro.track.graph import Graph
    global R2
    old, R2 = R2, rows_dir(s)
    try:
        xy, rows = moments(s), [r for r in pickle.loads((R2 / f"choice_rows_{s}.pkl").read_bytes()) if r["b"] in r["feat"]]
        b = pickle.loads((R2 / f"bundle_{s}.pkl").read_bytes())
    finally:
        R2 = old
    P = Places(Graph.for_map(b.map, ROOT / "assets" / "mcw", edges=False), Config().utility)
    ground = {int(f): P.ground_of(int(f)) for f in {*np.unique(b.floor).tolist(), *(f for r in rows for f in (*r["feat"], *r["pf_shoot"], r["a"]))}}
    on = np.array([-1 if ground[int(f)] is None else ground[int(f)] for f in b.floor])
    stood = {g: b.T[(np.asarray(b.pl) == b.STAND) & (on == g)] for g in set(on.tolist()) - {-1}}
    out = []
    for r, (x, y) in zip(rows, xy):
        here = ground[int(r["a"])]

        def ago(g):
            k = 0 if g == here or g not in stood else int(np.searchsorted(stood[g], r["t"], side="right"))
            return float(r["t"] - stood[g][k - 1]) if k else np.inf
        seen = {ground[int(f)] for f in r["pf_shoot"]}
        first = np.inf if r["here_shoot"] is not None or not seen else max(ago(g) for g in seen)
        out.append((x, y, np.array([ago(ground[int(f)]) for f in sorted(r["feat"])]), first))
    return out


def one_weight(rows) -> tuple:
    """`rows`: [(the utilities as they stand, the new column, the user's row)] -> (its weight, its standard error, the log likelihood, the one without it)."""
    def ll(w):
        u = [o + w * z for o, z, _ in rows]
        return float(sum(v[y] - v.max() - np.log(np.exp(v - v.max()).sum()) for v, (_, _, y) in zip(u, rows)))
    w, h = 0.0, 0.0
    for _ in range(200):
        g = h = 0.0
        for o, z, y in rows:
            p = np.exp(o + w * z - (o + w * z).max())
            p /= p.sum()
            m = float(p @ z)
            g, h = g + z[y] - m, h + float(p @ z ** 2) - m * m
        if h < 1e-9:                            # (he never, or always, went there: no weight fits)
            return 0.0, np.inf, ll(0.0), ll(0.0)
        step = float(np.clip(g / h, -1.0, 1.0))
        w += step
        if abs(step) < 1e-8:
            break
    return w, h ** -0.5, ll(w), ll(0.0)


def left(on, dry, style="user") -> None:
    from neuro.brain.utility import style as styles
    from neuro.config import Config
    round_s = Config().utility.respawn_s
    five = softmax_fit([r for s in on for r in moments(s)])
    names = ("K1", "K3", "K2", "K4", "REF", "N5", *SWAMP)
    data = {s: left_moments(s) for s in dict.fromkeys((*on, *names))}

    def rows(ss, n):
        return [(x @ five, (ago < n * round_s).astype(float) * (first < n * round_s), y) for s in ss for x, y, ago, first in data[s]]

    def said(ss, n):
        got = rows(ss, n)
        w, se, ll, ll0 = one_weight(got)
        k = [(z[y] > 0, int(np.argmax(o) == y), int(np.argmax(o + best * z) == y)) for o, z, y in got if z.any()] if best is not None else []
        more = "" if best is None else (f"; opened: he went to a ground just left {sum(a for a, _, _ in k)} of {len(k)}, named first with one list {sum(c for _, c, _ in k)}, "
                                        f"and with the term {sum(c for _, _, c in k)}")
        print(f"   {'+'.join(ss):6s} N {n}: {len(got)} journeys, {sum(z.any() for _, z, _ in got):3d} with the term: {w / five[0]:+.2f} s +- {se / five[0]:.2f} "
              f"(standard error), log likelihood {ll:.2f}, without the term {ll0:.2f}{more}")
        return w / five[0], se / five[0], ll, sum(z.any() for _, z, _ in got)
    best = None
    print(f"the five held at {np.round(five, 3).tolist()} (`fit --on {' '.join(on)}`); fitted on {on}:")
    tried = {n: said(on, n) for n in ROUNDS}
    n = max(ROUNDS, key=lambda k: tried[k][2])
    v, se, ll, k = tried[n]
    best = v * five[0]
    print(f"the best: N {n}, {v:+.3f} s +- {se:.3f}. Each capture by itself at this N, its own fit:")
    for s in names:
        said((s,), n)
    if dry:
        return
    p = styles.path_of(style)
    d = json.loads(p.read_text(encoding="utf-8"))
    d["where"]["left"] = {"habit_s": round(v, 3), "rounds": n, "fitted": {"by": "tools/brain/replay_where.py left", "date": date.today().isoformat(), "on": list(on),
                                                                       "moments": int(k), "se_s": round(se, 3)}}
    p.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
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
    if s in I.CARD:                             # (REF is no card capture: replay_brain knows it)
        I.register(s)
        replay_brain.CAPS[s] = I.CARD[s]
    cp = replay_brain.cap_of(s)
    cp.stay["map"] = int(cp.stay["map"])
    plain = cp.facts
    cp.facts = lambda active=BUFFS.get(s, ("Haste", "Claw Booster")): plain(active=active)
    style, cfg = styles.load("user"), Config()
    cfg.utility.where_just_left = True          # (grade: put out again below; left-grade: asked both ways)
    todo = asked(L.bundle(s), s)
    events = sorted((e for e in cp.events if e.get("t") is not None), key=lambda e: e["t"])
    at = [e["t"] for e in events]
    st = {"k": 0, "e": 0, "w": None}
    rows = []

    def on_tick(t, brain):
        c, sit = brain.combat, brain.situation
        if st["w"] is None:
            st["w"] = W.Where(style, cfg, Humanizer(0.0, 1), brain.registry, cp.g, marks and frozenset(marks), 1.0)
            st["rule"], st["w"].just_left = st["w"].just_left, None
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
            row = {"t": round(tm, 3), "what": what, "from": a, "to": b, "stays": here == to, "theirs": theirs,
                   "order": order(c, w, sit, what, here), "is": to}
            if what == "journeys" and st["rule"] is not None:
                w.just_left = st["rule"]
                row["order_left"] = order(c, w, sit, what, here)
                row["opened"], w.just_left = st["opened"], None
            rows.append(row)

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
            if ms is mobs:
                st["opened"] = None if w.opened is None else {**w.opened, "rows": [dict(r) for r in w.rows], "back": [
                    int(w.P.ground_of(int(x))) for x in w.opened["left"]]}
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


def left_grade(s: str, out: Path) -> None:
    if s in SWAMP:
        import cf_swamp_plan
        grade = cf_swamp_plan.where().grade_one
    else:
        grade = grade_one
    J = [r for r in grade((s, None))["rows"] if r["what"] == "journeys"]
    out.mkdir(parents=True, exist_ok=True)
    (out / f"left_{s}.json").write_text(json.dumps(J, indent=1, default=str), encoding="utf-8")
    op, rest = [r for r in J if r["opened"]], [r for r in J if not r["opened"]]
    def right(rs, k):                           # noqa: E306
        return sum(r[k][:1] == [r["is"]] for r in rs)

    def back(rs, k):
        return sum(bool(r[k]) and r[k][0] in r["opened"]["back"] for r in rs)
    print(f"{s:4s} the rule opens the list at {len(op):3d} of {len(J):3d} journeys. There the user's next floor named first: off {right(op, 'order'):3d}, on {right(op, 'order_left'):3d}; "
          f"to a ground just left: the user {sum(r['is'] in r['opened']['back'] for r in op)}, off {back(op, 'order')}, on {back(op, 'order_left')}. "
          f"The other {len(rest)}: off {right(rest, 'order')}, on {right(rest, 'order_left')}, orders that differ {sum(r['order'] != r['order_left'] for r in rest)}", flush=True)


def calm() -> None:
    """A worker at idle priority: other sessions and the game go first."""
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("do", choices=["fit", "left", "grade", "left-grade"])
    ap.add_argument("names", nargs="*", default=["K1", "K2", "K3", "K4", "N5"])
    ap.add_argument("--on", nargs="+", default=["K1", "K3"])
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.do == "left":
        left(a.on, a.dry)
        return
    if a.do == "left-grade":
        calm()
        for s in a.names:
            left_grade(s, a.out or OUT)
        return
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
