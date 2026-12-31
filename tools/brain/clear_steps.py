"""THE END OF A STEP AWAY, one simulated hunt (the clearing loop's round 2, config `foresee_end`): the stand between the walk key's up and the next one's down, where the shot after it took us against
its forecast, the turns that follow each other. A SIMULATION: nothing here reads the game or presses a key.

    python tools/brain/clear_steps.py [--seed 7] [--seconds 300] [--tune utility.foresee_end=true ...] [--code DIR] [--save FILE] [--list]

--code DIR: another folder's neuro/ (a frozen side) instead of this worktree's. Beside the stand the user's: tools/brain/clear_change.py. A step counts when the next shot of ours turns back from
it: the last end of its walk key before the shot's attack key -> the first press of the other one after the step was chosen."""
import argparse
import bisect
import ctypes
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--seconds", type=float, default=300.0)
ap.add_argument("--map", type=int, default=10003111)
ap.add_argument("--profile", default="recorded/Beeperz-2026-12-27")
ap.add_argument("--tune", nargs="*", default=[])
ap.add_argument("--code", default=str(Path(__file__).resolve().parents[2]))
ap.add_argument("--save")
ap.add_argument("--list", action="store_true")
a = ap.parse_args()
sys.path[:] = [a.code] + [p for p in sys.path if Path(p or ".").resolve() != Path(__file__).resolve().parent]
import numpy as np  # noqa: E402

from neuro.sim.run import Run  # noqa: E402
from neuro.sim.settings import Settings  # noqa: E402

tune = {k: json.loads(v) for k, _, v in (x.partition("=") for x in a.tune)}
s = Settings.from_dict({"map": a.map, "character": {"profile": a.profile}, "seconds": a.seconds, "seed": a.seed,
                        "player": {"name": "brain", "options": {"buffs": True, "likeness": 1.0, **({"tune": tune} if tune else {})}}})
r = Run(s).watch()
c = r.player.brain.combat
steps, shots, plain = [], [], c.take


def take(sit, option, acts):
    n, d = len(acts), option.data
    plain(sit, option, acts)
    now = r.player.now
    if d["do"] in ("step", "cross"):
        steps.append({"t": now, "do": d["do"], "side": d["side"], "px": d.get("px"), "x": sit.x, "shot": any(o.data["do"] == "shot" for o in c.opts), "gap": next((max(0.0, abs(float(sit.mob_x[j]) - sit.x_cast) - float(sit.mob_half[j])) for j in range(len(sit.mob_id)) if int(sit.mob_id[j]) == d["target"]), None),
                      "beside": sorted({o.data["do"] for o in c.opts} - {"step", "cross", "shot"})})
    for p in acts[n:]:
        if type(p).__name__ == "Play" and d["do"] == "shot":
            shots.append({"t": now, "p": p, "name": option.name, "x": d["x"], "end": d["x_end"], "side": d["side"], "target": d["target"], "jump": d["shot"].jump})


c.take = take
r.run()
q, F = r.eye.track, r.measures()["figures"]
print(f"{a.code}: seed {a.seed}, {r.seconds:.0f} s, tune {tune}, stop {r.stop}, died {r.died}; digest {r.digest()[:16]}")
print("  " + ", ".join(f"{k} {F[k]:.3g}" if isinstance(F.get(k), (int, float)) else f"{k} -" for k in ("EXP an hour", "kills an hour", "casts a minute", "touches a kill", "hits a minute", "pauses a minute")))
ms = np.array(r.player.brain.ms)
print(f"  the brain's tick: p50 {np.percentile(ms, 50):.3f} ms, p90 {np.percentile(ms, 90):.3f}, max {ms.max():.1f}")
print("  " + ", ".join(f"{k} {v}" for k, v in sorted(c.stats.items()) if "step" in k or "end" in k or "again" in k or "jump over" in k))
press, on = {}, {}
for t, role, down in q.keys:
    if down:
        on.setdefault(role, t)
    elif role in on:
        press.setdefault(role, []).append((on.pop(role), t))
for role, t in on.items():
    press.setdefault(role, []).append((t, 1e9))
T, KEY = [k.t for k in q.looks], {-1: "left", 1: "right"}
hurt = [e.t for e in r.world.events if e.what == "touch"]
rows = []
made = [k for k in shots if k["p"].handle is not None and not k["p"].handle.refused and not k["p"].handle.cancelled and k["p"].handle.casts]
off = r.player.motor.t0
for i, st in enumerate(steps):
    k = next((k for k in made if k["p"].handle.casts[0] - off > st["t"]), None)
    if k is None or (i + 1 < len(steps) and k["t"] > steps[i + 1]["t"]) or k["p"].what == "back_shot" or k["side"] == st["side"]:
        continue
    att = k["p"].handle.casts[0] - off
    up = [u for d, u in press.get(KEY[st["side"]], []) if u > st["t"] and d < att and u <= att + 0.05]
    to = [d for d, u in press.get(KEY[k["side"]], []) if st["t"] < d <= att + 0.01]
    if not up or not to:
        continue
    j = bisect.bisect_left(T, att + 0.1)                        # where it took us: the landing, or our place at the throw
    if k["jump"]:
        while j < len(T) - 1 and q.looks[j].place == "a":
            j += 1
    at = q.looks[min(j, len(T) - 1)].x if k["jump"] else q.looks[min(bisect.bisect_left(T, att), len(T) - 1)].x
    rows.append({"t": st["t"], "do": st["do"], "gap": to[-1] - up[-1], "key": att - to[-1], "all": att - up[-1], "off": (at - k["end"]) * k["side"], "name": k["name"].rsplit(" ", 1)[0],
                 "anchor": k["p"].anchor, "hit": any(st["t"] - 0.1 < h < att + 1.0 for h in hurt), "px": abs(q.looks[min(bisect.bisect_left(T, up[-1]), len(T) - 1)].x - st["x"]), "drawn": st["px"], "handed": k["t"], "up": up[-1],
                 "miss": (q.looks[min(bisect.bisect_left(T, att), len(T) - 1)].x - k["x"]) * k["side"]})
tell = lambda v: f"n {len(v):3d}  p10 50 90 " + (" ".join(f"{x:7.3f}" for x in np.percentile(v, [10, 50, 90])) + f"   {min(v):.3f} .. {max(v):.3f}" if v else "-")      # noqa: E731
print(f"  steps {len(steps)}, with a shot that turns back after them {len(rows)}")
for name, some in (("all", rows), ("foretold", [x for x in rows if x["anchor"] == "step_end"]), ("not foretold", [x for x in rows if x["anchor"] != "step_end"])):
    if some:
        for what, key in (("the walk key up -> the other one", "gap"), ("that one -> the attack key", "key"), ("the walk key up -> the attack key", "all")):
            print(f"    {name:13s}{what:36s}{tell([x[key] for x in some])}")
        for what in sorted({x["name"] for x in some}):
            v = [x for x in some if x["name"] == what and not x["hit"]]
            print(f"    {name:13s}{what + ', px past its forecast: the end':52s}{tell([x['off'] for x in v])}   at the throw {tell([x['miss'] for x in v])}")
W = sorted((d, 1 if role == "right" else -1) for role in ("left", "right") for d, _ in press.get(role, []))
turns = [t for (_, was), (t, side) in zip(W, W[1:]) if side != was]
print(f"  turns {len(turns)}, one within 0.6 s of the last {sum(b - a < 0.6 for a, b in zip(turns, turns[1:]))}")
print("  a minute: " + ", ".join(f"{w} {n / (r.seconds / 60):.2f}" for w, n in (("turns", len(turns)), ("quick turns", sum(b - a < 0.6 for a, b in zip(turns, turns[1:]))))))
for w, on in (("a shot on offer", True), ("no shot on offer", False)):              # (every step chosen, whatever came after it)
    v = [x for x in steps if x["do"] == "step" and x["shot"] is on]
    g = np.histogram([x["gap"] for x in v if x["gap"] is not None], (0, 30, 60, 100, 151))[0]
    print(f"  steps away with {w}: {len(v)} = {len(v) / (r.seconds / 60):.2f} a minute; the mob 0-30 / 30-60 / 60-100 / 100-150 px off {' / '.join(map(str, g))}; beside them on offer {dict(Counter(' + '.join(x['beside']) or 'nothing else' for x in v))}; "
          f"jumps over a mob {sum(x['do'] == 'cross' and x['shot'] is on for x in steps)}")
if a.list:
    for x in rows:
        print("   ", " ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in x.items()))
if a.save:
    pickle.dump({"rows": rows, "keys": q.keys, "looks": [tuple(x) for x in q.looks]}, open(a.save, "wb"))
r.close()
