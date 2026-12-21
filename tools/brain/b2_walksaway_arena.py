"""2b-2 offline, item `walksaway`: every approach of the arena's runs (tests/arena.py: the real brain, Door and Motor,
made-up mobs that walk about their spawn point at their kind's speed) - the walk forecast at its choice (the option's
`x_end`) against the walk made, the target's own walk meanwhile, the surviving mobs not its target whose body (the
arena's own touch rule: our feet inside it) the walk passed, the touches on us while it lasted (+0.6 s), and how
often a choice was made on a tick its walk had grown (the brain's `priced`; none before the change).

    python b2_walksaway_arena.py [--seeds 1 .. 20] [--seconds 600] [--procs 5] [--out FILE.json]
"""
import argparse
import json
import statistics as stt
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arena import Arena  # noqa: E402
from arena_gate import WHO  # noqa: E402


def one(job):
    who, seed, seconds = job
    ar = WHO[who](seed=seed)
    c = ar.brain.combat
    rows, cur = [], {}
    orig = ar._approach

    def hook(tk, x, acts, was_walk, was_ap, was_passed=frozenset(), was_priced=0):
        orig(tk, x, acts, was_walk, was_ap, was_passed, was_priced) if "was_priced" in orig.__code__.co_varnames \
            else orig(tk, x, acts, was_walk, was_ap, was_passed)
        ap = c.approach
        mobs = {m["id"]: m for m in ar.mobs}
        a = cur.get("a")
        if a is not None and (ap is None or ap[0] != a["tgt"]):
            a["t1"], a["x1"] = tk, x
            m = mobs.get(a["tgt"])
            a["tgt_x1"] = m["x"] if m else None
            rows.append(a)
            cur["a"] = a = None
        if a is None and ap is not None:
            o = next((o for o in c.opts if o.data["do"] == "approach" and o.data["target"] == ap[0]), None)
            m = mobs.get(ap[0])
            if o is not None and m is not None:
                cur["a"] = a = {"t0": tk, "x0": x, "tgt": ap[0], "side": o.data["side"], "x_end": o.data["x_end"],
                                "touch": o.data["touch"], "tgt_x0": m["x"], "passed": [], "again": 0, "grew": False}
        if a is not None:
            o = next((o for o in c.opts if o.data["do"] == "approach"), None)
            if o is not None and o.data["target"] == a["tgt"] and o.data["touch"] > a["touch"]:
                a["grew"] = True                # its walk, priced from the places as they are, reaches more than at its choice
            if o is not None and getattr(c, "priced", None) is not None and o.data["touch"] > was_priced \
                    and was_ap is not None and was_ap[0] == a["tgt"] and tk > a["t0"] \
                    and any(x["goal"] == "combat" for x in ar.brain.log.get("choices", ())):
                a["again"] += 1
            for m in ar.mobs:
                if m["id"] != a["tgt"] and m["state"] != "dying" and m["left"] >= 1 and ar._on_us(m) \
                        and m["id"] not in a["passed"]:
                    a["passed"].append(m["id"])

    ar._approach = hook
    ar.run(seconds)
    if cur.get("a") is not None:
        rows.append({**cur["a"], "t1": ar.wt, "x1": ar.sim.b.x, "tgt_x1": None})
    for a in rows:
        a["fore"] = (a["x_end"] - a["x0"]) * a["side"]
        a["walked"] = (a["x1"] - a["x0"]) * a["side"]
        a["tgt_walk"] = None if a["tgt_x1"] is None else (a["tgt_x1"] - a["tgt_x0"]) * a["side"]
        a["touched"] = sum(1 for t, _ in ar.touches if a["t0"] <= t <= a["t1"] + 0.6)
        a["who"], a["seed"] = who, seed
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 21)))
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--procs", type=int, default=5)
    ap.add_argument("--out")
    a = ap.parse_args()
    jobs = [(who, s, a.seconds) for who in WHO for s in a.seeds]
    with ProcessPoolExecutor(a.procs) as ex:
        allrows = [r for rows in ex.map(one, jobs) for r in rows]
    for who in WHO:
        rows = [r for r in allrows if r["who"] == who]
        real = [r for r in rows if r["walked"] > 5]
        q = lambda v, f: v[int(f * (len(v) - 1))] if v else None       # noqa: E731
        print(f"== {who}: approaches {len(rows)}, walked > 5 px {len(real)}")
        for k in ("fore", "walked", "tgt_walk"):
            v = sorted(r[k] for r in real if r[k] is not None)
            if v:
                print(f"   {k:8s} min {v[0]:.0f} median {stt.median(v):.0f} p90 {q(v, .9):.0f} max {v[-1]:.0f}")
        over = sorted(r["walked"] - r["fore"] for r in real)
        if over:
            print(f"   walked - forecast: min {over[0]:.0f} median {stt.median(over):.0f} p90 {q(over, .9):.0f} max {over[-1]:.0f};"
                  f" over 60 px {sum(x > 60 for x in over)}")
        print(f"   its walk grew into a surviving mob after its choice (the row's touch rose): {sum(r['grew'] for r in real)}; "
              f"of them passed one {sum(r['grew'] and bool(r['passed']) for r in real)}, touched "
              f"{sum(r['grew'] and r['touched'] > 0 for r in real)}")
        print(f"   priced with a touch {sum(r['touch'] > 0 for r in real)}; passed a surviving non-target mob "
              f"{sum(bool(r['passed']) for r in real)} (of them priced clean {sum(bool(r['passed']) and not r['touch'] for r in real)});"
              f" a touch while it lasted (+0.6 s) {sum(r['touched'] > 0 for r in real)} (touches {sum(r['touched'] for r in real)});"
              f" chosen again as its walk grew {sum(r['again'] for r in rows)} times in {sum(r['again'] > 0 for r in rows)} approaches")
        sp = sorted(abs(r["tgt_walk"]) / max(r["t1"] - r["t0"], 1e-6) for r in real if r["tgt_walk"] is not None)
        if sp:
            print(f"   the target's mean speed over the walk px/s: median {stt.median(sp):.0f} p90 {q(sp, .9):.0f} max {sp[-1]:.0f}")
    if a.out:
        Path(a.out).write_text(json.dumps(allrows, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
