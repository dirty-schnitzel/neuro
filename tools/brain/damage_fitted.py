"""PLAN-damage step D-2's two rows of its own: THE GESTURE FITTED TO ITS TARGET (Combat's `aims` and `tap`, the
library's draw inside a span). The real brain and Motor; no game, no GPU, nothing pressed.

    python tools/brain/damage_fitted.py hands [--seeds 1 2 3] [--seconds 600]   -> .../damage/d2/hands.txt
    python tools/brain/damage_fitted.py dry                                     -> .../damage/d2/dry.txt

hands  DO THE FITTED DRAWS STILL LOOK LIKE THE USER'S HANDS? The arena's jump-shots (arena_gate's three characters)
       beside the pool they are drawn from (the style's jump-shots at that swing's tier): the two holds (`jh`, `ah`: the
       gate, an AUC of telling one from the other of 0.45-0.55; 0.5 = not at all), and reported: the chord's offset and
       the turn tap's lead - these two are MEANT to move, they are fitted to the target -, and how many of the draws
       asked with a span nobody fitted (the free draw).
dry    THE BOT'S DRY JUMP-SHOTS THAT ANOTHER OFFSET WOULD HAVE HIT: damage_offset_bot.py's rows (bot_v3.pkl) of the two live
       runs that logged their target (2b1b, 2b1b_2), no reaction, the target alive, the bot's own offset out of the
       held windows, some offset of the pool inside them: 13. The run's tick record and keys are handed to today's
       brain in open loop (damage_bot_replay.py's way: no HP meters, the mobs' nodes by the surface under them); at the
       last decision of a shot before the cast's jump key, the span `aims` gives that same shot at that same mob.
       GIVEN A SPAN THAT HOLDS THE MOB = the span's middle offset lies in a window the tracker's record of the flight
       held it in; `share` = of the pool's offsets inside the span, how many do. The gate: 10 of the 13 or more.
"""
import argparse
import bisect
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tests"), str(ROOT)]
from neuro.config import corpus_root  # noqa: E402

DAMAGE = corpus_root() / "work" / "utility-plan" / "damage"
OUT = DAMAGE / "d2"
RUNS = Path("C:/Users/Yoav/dev/neuro/runs/v2")
NAMES = {"moving": "moving jump-shot", "in place": "jump-shot in place", "backward": "backward jump-shot"}


def auc(a, b) -> float:
    a, b = np.asarray(a), np.asarray(b)
    return float((a[:, None] > b[None, :]).mean() + 0.5 * (a[:, None] == b[None, :]).mean())


def one(job):
    who, seed, seconds = job
    import arena_gate as G
    ar = G.WHO[who](seed=seed).run(seconds)
    pool = ar.lib.pool("jump_shot", float(ar.reg["us.swing_s"])).items
    return (who, [dict(p.handle.draw) for _, p in ar.plays if p.what == "jump_shot" and p.handle.draw],
            pool, ar.lib.spans, sum(1 for _, p in ar.plays if p.lead), sum(1 for _, p in ar.plays if p.off))


def hands(a) -> list:
    import arena_gate as G
    lines, ok = [], True
    with ProcessPoolExecutor(5) as ex:
        runs = list(ex.map(one, [(who, seed, a.seconds) for who in G.WHO for seed in a.seeds]))
    for who in G.WHO:
        mine = [r for r in runs if r[0] == who]
        rows, pool = [d for r in mine for d in r[1]], mine[0][2]
        for f in ("jh", "ah", "off", "lead"):
            u = [i[f] for i in pool if f in i and (f != "lead" or "wup" in i)]
            v = [d[f] for d in rows if f in d and (f != "lead" or "wup" in d)]
            x = auc(v, u)
            met = "" if f in ("off", "lead") else "  MET" if 0.45 <= x <= 0.55 else "  MISSED"
            ok &= "MISSED" not in met
            lines.append(f"{who:16} {f:4} the pool p10/50/90 {np.percentile(u, [10, 50, 90]).round(3)} (n {len(u)}) | the draws "
                         f"{np.percentile(v, [10, 50, 90]).round(3)} (n {len(v)}) AUC {x:.3f}{met}")
        asked, nobody = (sum(r[3][k] for r in mine) for k in ("asked", "nobody"))
        lines.append(f"{who:16} draws asked with a span {asked} (the offset {sum(r[5] for r in mine)}, the turn tap's lead "
                     f"{sum(r[4] for r in mine)}); nobody fitted: {nobody}")
    lines.append(f"THE HOLDS' AUC, 0.45-0.55: {'MET' if ok else 'MISSED'}")
    return lines


def bot_run(run):
    """A live run's tick record and keys through today's brain in open loop (damage_bot_replay.py's way: no HP meters, the
    mobs' nodes by the surface under them) -> after every tick (t, the tick's record, the Combat goal, the Situation)."""
    from arena import Arena
    ar = Arena("JenkinsJob2", power=48, humanize=False)     # (its registry, graph and brain: the run's character and map)
    ar.reg.put("us.takeoff_lag_s", 0.025, "s", "the run's (damage_offset_bot.py)")
    b, g, c = ar.brain, ar.graph, ar.brain.combat
    c.live = False
    ids = [int(n) for n, k in g.index.items() if k < len(g.left)]

    def node(x, y):
        best = min(((abs(float(g.surface_y([n], [x])[0]) - y), n) for n in ids
                    if g.left[g.index[n]] <= x <= g.right[g.index[n]]), default=(99, 0))
        return best[1] if best[0] < 30 else 0
    keys = sorted((json.loads(x) for x in open(RUNS / run / "keys.jsonl", encoding="utf-8")), key=lambda e: e["t"])
    kt, k, last, floor = [e["t"] for e in keys], 0, None, 0
    for line in open(RUNS / run / "ticks.jsonl", encoding="utf-8"):
        d = json.loads(line)
        t, tr = d["obs"]["t"], (d.get("timings") or {}).get("track")
        k1 = bisect.bisect_right(kt, t)
        ks, k = keys[k:k1], k1
        if not tr or not tr.get("us"):
            continue
        x, y, place, face = tr["us"]
        vx = 0.0 if last is None or t - last[0] > 0.2 else (x - last[1]) / (t - last[0])
        last = (t, x)
        if place == "stand":
            floor = node(x, y) or floor
        o = d["obs"]
        us = {"seen": True, "x": x, "y": y, "place": place, "node": floor, "from_node": floor, "facing": face, "vx": vx,
              "hp": [o["hp_now"], o["hp_max"]], "mp": [o["mp_now"], o["mp_max"]], "exp": o["exp_points"], "slots": {}}
        ms = [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=node(m[2], m[3]), state=m[5], seen=m[6], hp=None,
                              confirmed=True) for m in tr["mobs"]]
        b.step(t, us, ms, [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in ks], [])
        yield t, d, c, b.situation


def dry(a) -> list:
    from arena import Arena
    cases = [r for r in pickle.load(open(DAMAGE / "offset" / "bot_v3.pkl", "rb")) if not r["presumed"]
             and r["run"] != "utility_step2b1" and r["reacted"] is False and r["alive"] and not r["own_held"] and r["pool_any"]]
    lines, good = [], 0
    for run in ("utility_step2b1b", "utility_step2b1b_2"):
        mine = sorted((r for r in cases if r["run"] == run), key=lambda r: r["tj"])
        found: dict = {}
        for t, d, c, s in bot_run(run):
            if not any(ch["goal"] == "combat" and "shot" in ch["chosen"] for ch in ((d["timings"].get("u") or {}).get("choices") or ())):
                continue
            for n, r in enumerate(mine):
                if 0.0 <= r["tj"] - t <= 1.0:
                    js = c.aims(s).get((NAMES[r["kind"]], r["f"]), ())
                    row = c._offsets(s.f)
                    at = row[0][r["kind"] == "backward", int(s.walk == r["f"]) if r["kind"] == "moving" else 0,
                                "shot" if s.t < s.free_at else None]
                    found[n] = (t, next((x for x in js if int(s.mob_id[x.i]) == r["target"]), None), row[1][at][:row[3][at]],
                                [(int(s.mob_id[x.i]), round(x.lo, 3), round(x.hi, 3)) for x in js])
        for n, r in enumerate(mine):
            t, aim, pool, js = found.get(n, (None, None, None, ()))
            inside = lambda v: any(lo - 1e-9 <= v <= hi + 1e-9 for lo, hi in r["windows"])     # noqa: E731
            s = f"{run[12:]:7} {r['t']:7.2f} {r['kind']:9} {r['tg_name']:10} d {r['d_c']:+6.0f} v {r['v']:+5.0f} its offset {r['off']:.3f}; held " \
                f"{[(round(float(x), 3), round(float(z), 3)) for x, z in r['windows']]}: "
            if aim is None:
                lines.append(s + ("no decision on record" if t is None else f"NOT OFFERED at {t:.2f} (offered there: {js})"))
                continue
            span = [v for v in pool if aim.lo - 1e-9 <= v <= aim.hi + 1e-9]
            mid = span[len(span) // 2]
            good += inside(mid)
            lines.append(s + f"at {t:.2f} the span {aim.lo:.3f}-{aim.hi:.3f}, its middle {mid:.3f} {'HELD' if inside(mid) else 'out'}, share "
                             f"{np.mean([inside(v) for v in span]):.2f} (the whole pool {np.mean([inside(v) for v in pool]):.2f})")
    lines.append(f"GIVEN A SPAN THAT HOLDS THE MOB: {good} of {len(cases)}  {'MET' if good >= 10 else 'MISSED'} (>= 10)")
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("hands", "dry"))
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--seconds", type=float, default=600.0)
    a = ap.parse_args()
    lines = {"hands": hands, "dry": dry}[a.what](a)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.what}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
