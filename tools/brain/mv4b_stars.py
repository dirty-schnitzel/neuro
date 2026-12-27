"""PLAN-movement MV-4b part 1: THE "OUT OF STARS" STOP on the live hunts of 2026-12-27, played again through Combat's own expectations (the hunts' looks and keys, open loop).

    python tools/brain/mv4b_stars.py [--root CHECKOUT]      the brain of that checkout (another one: the "before"); prints, -> mv4b/stars_<checkout>.json
    python tools/brain/mv4b_stars.py arena [--root ...]     in closed loop: tests/arena.py and arena_floors.py with the stars gone from a moment on - a cast swings and nothing
                   else happens, so nothing dies and the mobs gather -: 3 characters on one floor x 12 seeds, Beeperz on Ant Tunnel IV and the Swamp x 6

as it was      every cast with no MP step, counted or not; the punches seen by eye (analyst/rule_try.py: 20) among the ones not counted; whether the hunt stops
the stars out  from each of many moments on the MP never falls again, everything else as it was (the mobs too, which the bot would no longer kill): how long after the
               first cast that throws nothing the hunt stops
"""
import argparse
import bisect
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mv4b_lib as L  # noqa: E402

PUNCHES = {"A1": [39.51, 57.01, 77.98], "A3": [65.18], "A5": [33.15, 159.24, 162.87, 204.81, 379.25, 398.83, 423.11, 510.58, 540.12, 718.83, 861.90, 960.67, 978.54,
                                                               1037.60, 1038.21, 1038.81]}


GRAPHS = {}


def goal(name, root):
    """(the Combat goal, its Look, (x, y) -> the floor there or the first under it) of the hunt's character with its buffs running, on its map's floors."""
    from neuro import profile
    from neuro.brain.utility import style as styles
    from neuro.brain.utility.combat import Combat
    from neuro.brain.utility.situation import Look
    from neuro.config import Config
    from neuro.humanize import Humanizer
    from neuro.track import facts as F
    from neuro.track.graph import Graph
    from neuro.track.kinds import kinds
    who, at, active = L.WHO.get(name, L.ANT)
    cfg, prof = Config(), profile.load(who)
    reg = F.base(cfg)
    F.add_profile(reg, prof, active=active)
    mobs = {int(p.parent.name): json.loads(p.read_text(encoding="utf-8")) for p in (root / "assets" / "mcw" / "mobs").glob("*/mob.json")}
    kinds(mobs, [], reg)
    c = Combat(styles.load("user"), cfg, Humanizer(0.0, 1), reg, prof, 1.0, None)
    g = GRAPHS.get(at) or GRAPHS.setdefault(at, Graph.for_map(at, root / "assets" / "mcw", edges=False))
    look = Look(reg, prof, graph=g)
    look.off_of = c.ahead
    ids = [k for k, i in g.index.items() if i < len(g.left)]
    lo, hi = np.array([g.left[g.index[k]] for k in ids]), np.array([g.right[g.index[k]] for k in ids])

    def under(x, y):
        ys = np.asarray(g.surface_y(ids, [x] * len(ids)), float) - y
        ys[(x < lo) | (x > hi) | np.isnan(ys) | (ys < -12)] = np.inf
        return int(ids[int(np.argmin(ys))]) if np.isfinite(ys).any() else 0
    return c, look, under


def play(name, rows, keys, root, mp_of=None, t0=-1.0, t1=1e9):
    """The hunt's looks t0..t1 through the goal's expectations. `mp_of(t, mp)`: the MP it reads. -> (the goal, when it stopped)."""
    c, look, under = goal(name, root)
    kt = [e["t"] for e in keys]
    k = bisect.bisect_right(kt, t0)
    for r in rows:
        t = r["t"]
        if t < t0:
            continue
        if t > t1:
            break
        k1 = bisect.bisect_right(kt, t)
        now, k = keys[k:k1], k1
        us, seen = r["us"], bool(r["us"]) and r["us"][0] is not None
        mp = r["mp"] if mp_of is None else mp_of(t, r["mp"])
        s = look.of(t, {"seen": seen, "x": us[0] if seen else None, "y": us[1] if seen else None, "place": us[2] if seen else None, "facing": us[3] if seen else 0, "node": under(us[0], us[1]) if seen else 0,
                        "hp": [r["hp"], r["hp_max"]] if r["hp"] is not None else None, "mp": [mp, r["mp_max"]] if mp is not None else None, "exp": r["exp"], "slots": {}},
                    [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=1, state=m[5], seen=m[6], hp=None, confirmed=True) for m in r["mobs"]] if seen else [], now, [], 1.0, 1.0)
        c._track(s)
        if c.stop_reason:
            return c, t
    return c, None


OUT_AT, LONGEST = 40.0, 90.0


def dry(cls):
    class Dry(cls):
        """The stars are gone at OUT_AT: a cast swings, throws nothing and costs nothing (tests/arena*.py's rules else as they are)."""
        first = None

        def _cast(self, t, held):
            if t < OUT_AT:
                return super()._cast(t, held)
            self.first = t if self.first is None else self.first
            self._swing(t, float(self.reg["us.swing_s"]))
    return Dry


def closed(job) -> tuple:
    """(where, seed, the stop's seconds after the first cast that throws nothing or None, why, the casts not counted)"""
    where, seed, root = job
    sys.path[:0] = [str(Path(root) / "tests"), str(root)]
    from arena import Arena, final_profile
    from arena_floors import Floors
    both = ("Haste", "Claw Booster")
    if where in ("JenkinsJob2", "the reference", "the final state"):
        who, kw = {"JenkinsJob2": ("recorded/JenkinsJob2-2026-12-10", {"power": 48}), "the reference": ("recorded/Beeperz-2026-12-10", {"power": 200, "active": both}),
                   "the final state": (final_profile(), {"power": 200, "active": both})}[where]
        a = dry(Arena)(who, seed=seed, **kw)
    else:
        a = dry(Floors)("recorded/Beeperz-2026-12-22", map_id=int(where), seed=seed, active=both)
    a.run(OUT_AT + LONGEST)
    end = a.ticks / a.fps
    return where, seed, None if a.stop is None or a.first is None else round(end - a.first, 2), a.stop, a.brain.combat.stats["casts that may have punched"]


def arena(root) -> None:
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(w, s, str(root)) for w in ("10005063", "10003111") for s in range(1, 7)] + [
        (w, s, str(root)) for s in range(1, 13) for w in ("JenkinsJob2", "the reference", "the final state")]
    with ProcessPoolExecutor(4) as ex:
        got = list(ex.map(closed, jobs))
    for w in dict.fromkeys(j[0] for j in jobs):
        v = [g for g in got if g[0] == w]
        x = [g[2] for g in v if g[2] is not None]
        print(f"{w:16} stopped {len(x)} of {len(v)}: p50 {np.median(x):.1f}, max {max(x):.1f} s after the first cast that throws nothing; not counted {sum(g[4] for g in v)}; "
              f"{sorted({(g[3] or 'NO STOP').rsplit(': ', 1)[-1] for g in v})}")
    (L.OUT / f"stars_arena_{root.name}.json").write_text(json.dumps(got), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", choices=["arena"])
    ap.add_argument("--root", type=Path, default=HERE.parents[1])
    ap.add_argument("--every", type=float, default=20.0)
    ap.add_argument("--hunt", help="one hunt (a process each)")
    a = ap.parse_args()
    root = a.root.resolve()
    if a.what == "arena":
        arena(root)
        return
    if a.hunt is None:
        import subprocess
        names = ["A5", "A1", "A2", "A3", "A6"]
        P = [subprocess.Popen([sys.executable, __file__, "--root", str(root), "--every", str(a.every), "--hunt", x], stdout=subprocess.PIPE, text=True) for x in names[:1]]
        P.append(subprocess.Popen([sys.executable, __file__, "--root", str(root), "--every", str(a.every), "--hunt", ",".join(names[1:])], stdout=subprocess.PIPE, text=True))
        got = [json.loads(ln) for p in P for ln in p.communicate()[0].splitlines() if ln.startswith("{")]
        n = sum(len(PUNCHES.get(g["hunt"], ())) for g in got)
        for g in got:
            print(f"{g['hunt']}: casts {g['casts']}, no MP step in time {g['none']}, counted {g['counted']}, not counted {g['excused']}; punches by eye not counted {g['punches']} of "
                  f"{len(PUNCHES.get(g['hunt'], ()))}; stops: {g['stop']}")
        print(f"PUNCHES NOT COUNTED: {sum(g['punches'] for g in got)} of {n}")
        v = [x for g in got for x in g["out"]]
        w = [x for x in v if x is not None]
        print(f"THE STARS OUT, from {len(v)} moments: the hunt stops after p50 / p90 / max {' / '.join(f'{q:.1f}' for q in np.percentile(w, (50, 90, 100)))} s; over 15 s "
              f"{sum(x > 15 for x in w)}, never within 60 s {len(v) - len(w)}")
        (L.OUT / f"stars_{root.name}.json").write_text(json.dumps(got, indent=1), encoding="utf-8")
        return
    sys.path.insert(0, str(root))
    for name in a.hunt.split(","):
        rows = L.load(name)
        keys = sorted((json.loads(x) for x in open(L.RUNS / L.HUNTS[name] / "keys.jsonl", encoding="utf-8")), key=lambda e: e["t"])
        keys = [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in keys]
        c, stop = play(name, rows, keys, root)
        lost = {}
        for ln in c.lines:
            if m := re.search(r"the cast at ([\d.]+) s was not seen(.*)", ln):
                lost[float(m[1])] = "not counted" in m[2]
        hit = sum(any(abs(t - p) < 0.06 and ex for t, ex in lost.items()) for p in PUNCHES.get(name, ()))
        out = []
        for t0 in np.arange(10.0, rows[-1]["t"] - 60.0, a.every):
            held = {}

            def none(t, mp, t0=t0, held=held):          # the MP goes up, never down
                if t < t0 or mp is None:
                    held["was"] = mp
                    return mp
                was = held.get("was")
                held["add"] = held.get("add", 0) + (max(0, mp - was) if was is not None else 0)
                held["was"] = mp
                held.setdefault("base", mp)
                return min(held["base"] + held["add"], 10 ** 6)
            q, at = play(name, rows, keys, root, none, t0 - 5.0, t0 + 60.0)
            first = next((x for x in sorted(q.unjudged_at) if x >= t0), None) if hasattr(q, "unjudged_at") else None
            ks = [e["t"] for e in keys if e["down"] and e["key"] == "space" and e["t"] >= t0]
            first = first or (ks[0] if ks else t0)
            out.append(None if at is None else round(at - first, 2))
        print(json.dumps({"hunt": name, "casts": c.stats["casts"], "none": c.stats["casts with no MP step"], "counted": sum(not x for x in lost.values()), "excused": sum(lost.values()),
                          "punches": hit, "stop": None if stop is None else f"{stop:.2f} s", "out": out}), flush=True)


if __name__ == "__main__":
    main()
