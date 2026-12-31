"""WHY A STRETCH PACES: every stretch clear_pace.py found is played again by its arm's code (clear_pace_play.py's reader), and on every look the body model's keys are laid beside the log of our keys.

    python tools/brain/clear_pace_why.py play --side SIDE     the runs of that side with such a stretch, to the end of the last one -> OUT\\why\\*.json (one that is there is not played again)
    python tools/brain/clear_pace_why.py sides                the sides to play
    python tools/brain/clear_pace_why.py table [--by arm]     the stretches by cause

THE FAULT LOOKED FOR (`stuck`): a key the model's middle copy (the one the mover's forecasts start from) holds down while our own key log has it up: every forecast is then of another move (down: a drop for a
jump), the mover throws each take-off away and walks to the next one drawn. A stretch is ITS when the copy was wrong on half of its looks or more and at least PACED forecasts of takes said no in it."""
import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clear_pace as C  # noqa: E402
import clear_pace_play as P  # noqa: E402

WHY = C.OUT / "why"
PACED = 6


def wanted(turns: int = 6, secs: float = 20.0) -> list:
    """[(batch, arm, seed, its stretches, the runs that are the same there)], a stretch played the same in several arms once"""
    got, out = json.loads((C.OUT / "found.json").read_text()), {}
    for r in got.values():
        S = [s for s in r["stretches"] if s["b"] - s["a"] >= secs and s["turns"] >= turns]
        if S:
            key = r["batch"], r["seed"], json.dumps([(s["a"], s["b"], s["casts"], s["turns"]) for s in S])
            out.setdefault(key, [r["batch"], r["arm"], r["seed"], S, []])[4].append(r["arm"])
    return list(out.values())


def side_of(batch: str, arm: str) -> str:
    return json.loads((C.CLEAR / "batches" / batch / "arms.json").read_text(encoding="utf-8"))[arm]["side"]


def play(side: str) -> None:
    import clear_runs as R
    jobs = [w for w in wanted() if side_of(w[0], w[1]) == side]
    WHY.mkdir(parents=True, exist_ok=True)
    P.load(C.CLEAR / "sides" / side)
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    said = []
    P.watch_forecasts(said)
    for batch, arm, seed, S, arms in jobs:
        f = WHY / f"{batch}__{arm}_{seed}.json"
        if f.exists():
            continue
        while R.hunt_on():
            time.sleep(30)
        t0, (_, settings, _) = time.time(), P.arm_of(batch, arm, None)
        r = Run(Settings.from_dict({**settings, "seed": seed}))
        said.clear()
        end, stuck, rows = max(s["b"] for s in S), [], []
        while r.goes_on(end):
            r.step()
            t, c = r.seconds, r.brain.combat
            k = P.stuck_keys(c.where.model)
            if k:
                stuck.append((round(t, 3), "+".join(k)))
            if any(s["a"] <= t <= s["b"] for s in S):
                s, m, b = r.brain.situation, c.way, r.world.body_now()
                rows.append((round(t, 2), round(b.x), round(b.y), s.place, int(r.world.node or 0), None if c.where.goal is None else c.where.P.name(c.where.goal), None if m is None else m.move,
                             m is not None and m.fly is not None, m is not None and m.waiting, "+".join(k), [o.name for o in c.opts][:2], bool(s.seen), sorted(r.world.down)))
        f.write_text(json.dumps({"batch": batch, "arm": arm, "arms": arms, "seed": seed, "end": end, "stretches": S, "stuck": stuck, "rows": rows,
                                 "no": [(round(t, 2), x) for t, x in said if x.startswith("NO")], "yes": [round(t, 2) for t, x in said if x.startswith("yes")],
                                 "events": [(round(t, 2), str(x)) for t, x in r.events_log if any(s["a"] <= t <= s["b"] for s in S)]}), encoding="utf-8")
        r.close()
        print(f"{batch} {arm} {seed}: to {end:.0f} s in {time.time() - t0:.0f} s; stuck {len(stuck) / 30:.1f} s", flush=True)


def spells(stuck: list, gap: float = 0.2) -> list:
    """The looks with a wrong key joined: [(from, to, the key)]"""
    out = []
    for t, k in stuck:
        if out and t - out[-1][1] <= gap:
            out[-1][1] = t
            out[-1][2][k] += 1
        else:
            out.append([t, t, Counter({k: 1})])
    return [(a, b, c.most_common(1)[0][0]) for a, b, c in out]


def cases() -> list:
    out = []
    for f in sorted(WHY.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        T = np.array([t for t, _ in d["stuck"]])
        for s in d["stretches"]:
            a, b = s["a"], s["b"]
            R = [q for q in d["rows"] if a <= q[0] <= b]
            n = max(1, len(R))
            keys = Counter(q[9] for q in R if q[9])
            nos = [x for t, x in d["no"] if a <= t <= b]
            out.append({**s, "file": f.stem, "batch": d["batch"], "arms": d["arms"], "seed": d["seed"], "secs": b - a, "stuck": ((T >= a) & (T <= b)).sum() / 30 / (b - a), "key": keys.most_common(1)[0][0] if keys else "",
                        "no": len(nos), "wait": sum(q[8] for q in R) / n, "hidden": sum(not q[11] for q in R) / n, "still": 0, "rows": R, "events": [e for e in d["events"] if a <= e[0] <= b], "nos": nos})
    return out


def table() -> None:
    D = cases()
    D.sort(key=lambda c: -c["secs"])
    for c in D:
        print(f"{c['file'][:62]:62s} {c['a']:6.1f} {c['secs']:5.1f} s turns {c['turns']:3d} swing {c['swing']:3d} casts {c['casts']:2d} hits {c['touches']} rope {c['rope']:.2f} wait {c['wait']:.2f} hidden {c['hidden']:.2f} | stuck {c['stuck']:.2f} {c['key']:6s} no {c['no']:3d} | {','.join(c['arms'])}")


if __name__ == "__main__":
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("play", "sides", "table"))
    ap.add_argument("--side")
    a = ap.parse_args()
    if a.what == "sides":
        n = Counter(side_of(b, arm) for b, arm, *_ in wanted())
        print("\n".join(n), file=sys.stdout)
        print(sum(n.values()), "runs", sum(max(s["b"] for s in w[3]) for w in wanted()), "s", file=sys.stderr)
    elif a.what == "play":
        play(a.side)
    else:
        table()
