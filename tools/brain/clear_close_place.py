"""THE PLACE A STEP AWAY PROMISES A SHOT FROM (combat.py `_place`, `need`): is there one when we stand there, and why not (the clearing loop's round 5, config `step_true`). A SIMULATION.

    python tools/brain/clear_close_place.py MAP SEEDS [--on] [--tune ...] [--profile Beeperz] [--seconds 996] [--save FILE]

REACHED = the first look at which `need` px are walked (3 px short counts) with the step still under way, or a shot handed over before it, for that place. NOT ON OFFER there, by the first line that fits:
  dead       the mob it was from is gone, dying or our stars are enough for it
  the place  by `_shot_from` itself there is none here now, and the mob is 15 px or more from where the choice had it (`came after us`, `went off`), or it is not: `stood`, with what differs
  the shot   `_shot_from` says there is one, the brain's own shots at that mob are not on offer: why each (clear_close.why)
Also the seconds from the choice, or the body's free moment, to the next star, the turns, the touches; every step of the hunt, with a shot on offer beside it or not."""
import argparse
import ctypes
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import clear_close as C  # noqa: E402

from neuro.sim.run import Run  # noqa: E402
from neuro.sim.settings import Settings  # noqa: E402

FIRST = {"utility.where_just_left": True, "utility.foresee_end": True}


def hunt(m: int, seed: int, tune: dict, profile: str, seconds: float, keep: bool = False) -> dict:
    r = Run(Settings.from_dict({"map": m, "character": {"profile": profile}, "seconds": seconds, "seed": seed, "player": {"name": "brain", "options": {"buffs": True, "likeness": 1.0, "tune": tune}}})).watch()
    c, rows, last = r.player.brain.combat, [], [None]
    options, take, c.shot_t = c.options, c.take, -1.0
    if keep:
        behind = c._behind
        c._behind = lambda s, out: out if c.step is not None else behind(s, out)

    def took(s, o, acts):
        take(s, o, acts)
        if o.data["do"] == "shot" and any(type(a).__name__ == "Play" for a in acts):
            c.shot_t = r.player.now
        if o.data["do"] == "step":
            j = next(k for k, i in enumerate(s.mob_id) if int(i) == o.data["target"])
            lo_hi = next((n[4:] for n in c._survivors(s, c._flying()) if n[0] == j), (0.0, None, None))
            rows.append(dict(t=r.player.now, free=s.free_at, x=s.x_cast, side=o.data["side"], need=o.data["need"], px=o.data["px"], id=o.data["target"], mx=float(s.mob_x[j]), my=float(s.mob_y[j]), v=lo_hi[0], fy=s.floor_y, half=float(s.mob_half[j]),
                             shot=any(q.data["do"] == "shot" for q in c.opts), passing=o.data["target"] in c.passing(s.t), there=None, why=None, on=r.player.now, step=c.step))
            last[0] = rows[-1]

    def offered(s):
        out = options(s)
        w = last[0]
        if w is None or w["there"] is not None or s.x is None:
            return out
        if c.step is not w["step"]:
            if c.kept and c.kept.get("step") is w["step"]:              # handed over for its foretold end (it may be taken back: the step goes on)
                w["handed"] = True
                return out
            w["there"] = "a shot" if w.get("handed") or c.shot_t > w["t"] and c.shot_t >= w["on"] else "ended before"
            return out
        w["handed"] = False
        w["on"] = r.player.now                                          # (the step was still under way on this look)
        if (s.x - w["x"]) * w["side"] >= w["need"] - 3 and s.place == "stand":
            if any(o.data["do"] == "shot" for o in out):
                w["there"] = "a shot"
                return out
            j = next((k for k, i in enumerate(s.mob_id) if int(i) == w["id"]), None)
            if j is None or not s.mob_live[j] or c._left(s, j, c._flying().get(w["id"], 0)) < 1:
                w["there"] = "dead"
                return out
            d = (float(s.mob_x[j]) - w["mx"]) * w["side"]
            if not c._shot_from(s, j, np.array([s.x_cast]))[0]:
                w["there"] = "the place: " + ("came after us" if d >= 15 else "went off" if d <= -15 else "stood")
            else:
                w["there"] = "the shot"
            side = 1 if s.mob_x[j] >= s.x_cast else -1
            w["why"] = {k: v for (k, sd), v in C.why(c, s, j).items() if sd == side and k != "hold"}
            w["d"], w["dx"], w["dy"], w["dy0"], w["over"], w["turned"], w["vnow"], w["tap"] = d, abs(float(s.mob_x[j]) - s.x_cast), float(s.mob_y[j]) - s.floor_y, w["my"] - w["fy"], (s.x_cast - w["x"]) * w["side"] - w["need"], w["id"] in c.turned, s.speed(j), None
        return out
    c.options, c.take = offered, took
    r.run()
    plays, k0 = [(t, p) for t, p in r.record.plays if p.anchor == "step_end" and getattr(p, "since", None) is not None and p.first is not None], r.player.motor.t0
    casts = sorted(e.t for e in r.world.events if e.what == "cast")
    hits = [e.t for e in r.world.events if e.what == "touch" and e.hit]
    for w in rows:
        w.pop("step")
        u = max(w["t"], w["free"])
        w["wait"] = next((t for t in casts if t > w["t"]), np.nan) - u
        w["hit"] = any(u < t <= u + 2.5 for t in hits)
    W = sorted((t, 1 if role == "right" else -1) for t, role, down in r.eye.track.keys if down and role in ("left", "right"))
    turns = [t for (_, a), (t, b) in zip(W, W[1:]) if a != b]
    return dict(rows=rows, minutes=r.seconds / 60, stop=r.stop, died=r.died, digest=r.digest(), figures=r.measures()["figures"], turns=len(turns), quick=sum(b - a < 0.6 for a, b in zip(turns, turns[1:])), stats=dict(c.stats), ms=float(np.median(r.player.brain.ms)), known=[p.first - p.since for _, p in plays], start=k0)


def told(name: str, H: list) -> None:
    R, mins = [w for h in H for w in h["rows"]], sum(h["minutes"] for h in H)
    n = Counter(w["there"] for w in R)
    got = [w for w in R if w["there"] not in (None, "ended before")]
    none = [w for w in got if w["there"] != "a shot"]
    f = lambda v: f"{np.mean([min(w['wait'], 6) for w in v if np.isfinite(w['wait'])]):.2f} s" if v else "-"           # noqa: E731
    print(f"{name}: steps {len(R)} = {len(R) / mins:.2f} a minute ({sum(w['shot'] for w in R)} with a shot on offer, {sum(w['passing'] for w in R)} from a mob passed); reached {len(got)}, NO SHOT THERE {len(none)} = {100 * len(none) / max(1, len(got)):.0f} % = {len(none) / mins:.2f} a minute")
    print("   " + ", ".join(f"{k} {v}" for k, v in n.most_common()))
    print(f"   to the next star: all {f(R)}, a shot there {f([w for w in got if w['there'] == 'a shot'])}, none there {f(none)}; hit within 2.5 s: all {100 * np.mean([w['hit'] for w in R]):.0f} %, none there {100 * np.mean([w['hit'] for w in none]):.0f} %" if none else "")
    k = [x for h in H for x in h["known"]]
    if k:
        print(f"   a step's end foretold: {len(k)} shots; from the place for it known to its first key {min(k):.3f} s at least, p10 50 {np.percentile(k, 10):.3f} {np.percentile(k, 50):.3f}")
    print(f"   turns {sum(h['turns'] for h in H) / mins:.2f} a minute, quick {sum(h['quick'] for h in H) / mins:.2f}; " + ", ".join(f"{k} {np.mean([h['figures'][k] for h in H]):.3f}" for k in ("EXP an hour", "kills an hour", "touches a kill", "hits a minute", "pauses a minute")) + f"; the brain p50 {np.median([h['ms'] for h in H]):.3f} ms; stops {[h['stop'] for h in H]}, died {[h['died'] for h in H]}")


if __name__ == "__main__":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("map", type=int)
    ap.add_argument("seeds")
    ap.add_argument("--on", action="store_true")
    ap.add_argument("--keep", action="store_true", help="a TRIAL in this tool alone: while a step is under way the rule for a mob behind us (combat.py `_behind`) declines no shot")
    ap.add_argument("--tune", nargs="*", default=[])
    ap.add_argument("--profile", default="Beeperz")
    ap.add_argument("--seconds", type=float, default=996.0)
    ap.add_argument("--save")
    a = ap.parse_args()
    lo, _, hi = a.seeds.partition("-")
    tune, H = {**FIRST, **({"utility.step_true": True} if a.on else {}), **{k: json.loads(v) for k, _, v in (x.partition("=") for x in a.tune)}}, []
    from clear_runs import hunt_on
    for n in range(int(lo), int(hi or lo) + 1):
        while hunt_on():
            __import__("time").sleep(30)
        H.append(hunt(a.map, n, tune, a.profile, a.seconds, a.keep))
        told(f"{a.map} seed {n} {'on' if a.on else 'off'}{' keep' if a.keep else ''} {H[-1]['digest'][:16]}", H[-1:])
    if len(H) > 1:
        told(f"{a.map} together", H)
    if a.save:
        pickle.dump(H, open(a.save, "wb"), 4)
