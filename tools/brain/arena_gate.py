"""PLAN-utility step 2's gate, COMBAT ALONE ON ONE FLOOR: the utility brain in closed loop in the simulator (tests/sim_bot.py `one_floor`: the real
brain, Door and Motor with the hands' style on a fake clock; Perion Street Corner's long floor, its spawn points the only ones) with THREE characters' facts - JenkinsJob2's reference, the
reference's (Beeperz with Haste and the Booster) and the final state's (Speed 140, Jump 120). No game, no GPU, nothing
pressed.

    python tools/brain/arena_gate.py [--seconds 600] [--seeds 1 2 3] [--likeness 1.0] [--no-trust] [--procs 5]
                                     [--beside FILE] [--cut 0.25 0.15 0.25]

The gate's rows (neuro/sim/players/record.py `report` says how each is measured):
  rhythm   the run's cast -> cast gaps against the rule's cycle with the style's own gaps for that shot's kind (the
           later of the swing's end and the landing + the gap): the median distance of all of them <= 0.03 s (each
           kind's own median beside it)
  air      the casts with no mob in the star's band in front: a share <= the style's `air_share`. A mob that a star in the air will kill is a mob while it
           stands (the user, 2026-12-28)
  back     (step 2a) the backward jump-shots' share of the casts, reported; their landings off the floor: 0
  falls    (PLAN-damage D-1) no jump that lands off the floor: 0
REPORTED, NO ROW (since 2026-12-28, the new simulator; whether they get a limit of their own is PLAN-utility's to decide):
  early    a gesture's own first jump key-down that found the body in a swing or in the air (`raw` = any such key, `early` = by more than half a frame
           period + the world's grid - what the Motor can know of a landing). Until then 0: that world showed its picture with no delay
  dead     (PLAN-damage D-3) the longest wait in the dead zone (until then under 0.5 s); the steps away and the jumps over a mob
           (how far, how long held, how many with a touch before the next cast), each character's together at the end
  stuck    NOT READ HERE: 10 s of nothing with a mob known. The floor has slopes; a mob 110 px down one is out of the band, inside the reach, and the bot
           goes to it with the mover alone, which does not play here. Whole maps have the row (sim_forecast.py --mode gate)
  touches  (PLAN-damage D-1) reported a run: touches, the hits among them, touches a kill, the seconds waited in the
           dead zone. `--beside FILE`: another brain's arena.json made in the same arena - a character's touches over
           its kills, its seeds together, against that file's; with `--cut`, a share a character (JenkinsJob2, the
           reference, the final state) it must be under it by
-> F:/dev/maple-corpus/work/utility-plan/step2/arena.json (`--out DIR`: elsewhere)
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]
from neuro.config import corpus_root  # noqa: E402
import sim_bot as bot  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step2"
WHO = ("JenkinsJob2", "the reference", "the final state")
FACTS = ("us.walk_speed", "us.air_s", "us.hop_px", "us.swing_s", "us.throw_px")


def one(job):
    """One run in its own process -> (its report with the facts beside it, the seconds it took)."""
    who, seed, seconds, kw = job
    t0 = time.perf_counter()
    ar = bot.one_floor(who, seed=seed, **kw)
    r = ar.run(seconds).report()
    r.pop("stats", None)
    return {**r, "facts": {k: ar.reg[k] for k in FACTS}}, time.perf_counter() - t0


def met(r) -> bool:
    """The gate's rows on one run."""
    apart = r["rhythm"]["all"]["apart"]
    return apart is not None and apart <= 0.03 and r["air"]["share"] <= r["air"]["habit"] and r["back"]["off_floor"] == r["falls"] == 0


def a_kill(res, who) -> tuple:
    """(touches, kills) of a character, its seeds together."""
    rows = [r for k, r in res.items() if k.startswith(who + " seed ")]
    return sum(r["touches"] for r in rows), sum(r["kills"] for r in rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--likeness", type=float, default=1.0)
    ap.add_argument("--no-trust", action="store_true", help="a comparison: our casts in flight are not counted")
    ap.add_argument("--out", help="the output's folder (default: step 2's)")
    ap.add_argument("--procs", type=int, default=min(5, os.cpu_count() or 1))
    ap.add_argument("--beside", help="another brain's arena.json, made in the same arena: touches a kill beside it")
    ap.add_argument("--cut", type=float, nargs=3, help="... the share each character must be under it by")
    a = ap.parse_args()
    out = Path(a.out) if a.out else OUT
    jobs = [(who, seed, a.seconds, {"likeness": a.likeness, "trust": not a.no_trust}) for who in WHO for seed in a.seeds]
    with ProcessPoolExecutor(a.procs) as ex:
        runs = dict(zip([j[:2] for j in jobs], ex.map(one, jobs)))
    res, ok_all = {}, True
    for who in WHO:
        for seed in a.seeds:
            r, took = runs[who, seed]
            rh, j, air = r["rhythm"], r["jumps"], r["air"]
            bk = r["back"]
            ok = met(r)
            ok_all &= ok
            res[f"{who} seed {seed}"] = {**r, "met": ok}
            kinds = ", ".join(f"{k} {v}" for k, v in sorted(r["kinds"].items(), key=lambda kv: -kv[1]))
            each = "; ".join(f"{k}: {v['median']} against {v['target']} (n {v['n']})" for k, v in rh.items()
                             if k not in ("all", "hold") and v["n"])
            print(f"[{who}, seed {seed}] " + ", ".join(f"{k.split('.')[1]} {r['facts'][k]:g}" for k in FACTS)
                  + f"; {r['seconds']:g} s in {took:.0f} s; casts {r['casts']} ({kinds}); kills {r['kills']}")
            print(f"   rhythm: all {rh['all']['n']} run gaps a median {rh['all']['apart']} s from their own target "
                  f"(<= 0.03); {each}; the hold {rh['hold']['median']} against {rh['hold']['target']} (n {rh['hold']['n']})")
            print(f"   jump keys {j['keys']}, a gesture's own first {j['own']}: the body not free at {j['raw']}, early "
                  f"{j['early']} (the farthest {j['early_by_max']} s; in a hit's flight {j['knocked']}); gestures taken back at a late landing "
                  f"{r['late_landings']}")
            print(f"   casts at nothing {air['n']} = {air['share']:.3f} (the habit's {air['habit']}); the other way than "
                  f"believed {r['wrong_way']}; at a mob a star in the air kills {air['passed']}, no miss; hits taken {r['hits_taken']}; a stop: {r['stop']}; the "
                  f"brain p50 {r['ms']['p50']} / p90 {r['ms']['p90']} ms  -> {'MET' if ok else 'MISSED'}")
            print(f"   backward jump-shots {bk['n']} = {bk['share']:.3f} of the casts (the other way than believed "
                  f"{bk['wrong_way']}); their landings {bk['landings']}, off the floor {bk['off_floor']} (any jump's "
                  f"{bk['landings_off']}); approach presses under 0.2 s {r['approach']['presses']['under_0.2']} of "
                  f"{r['approach']['presses']['n']} {r['approach']['presses']['short_why']}")
            d = r["dead"]
            print(f"   touches {r['touches']} = {r['touches_a_kill']} a kill, hits {r['hits_taken']}; waited in the dead zone "
                  f"{d['s']} s (the longest {d['longest']}); falls {r['falls']}" + (f" ({r['fell']})" if r["fell"] else ""))
            q = r["steps"]
            print(f"   steps away {q['n']} ({q['went_on']} went on walking; px {q['px']}, held {q['hold']}, the key inside the swing {q['in_swing']}; touched "
                  f"{q['touched'][0]}), jumps over a mob {q['crossings']} (clear by {q['clear']}; touched {q['touched'][1]})")
    print("touches a kill, the seeds together:")
    old = json.loads(Path(a.beside).read_text(encoding="utf-8")) if a.beside else None
    for n, who in enumerate(WHO):
        t, k = a_kill(res, who)
        line = f"   {who:16} {t} in {k} = {t / max(k, 1):.3f}"
        if old is not None:
            t0, k0 = a_kill(old, who)
            less = 1.0 - (t / max(k, 1)) / (t0 / max(k0, 1))
            line += f" beside {t0} in {k0} = {t0 / max(k0, 1):.3f}: {100 * less:.1f} % fewer"
            if a.cut:
                ok_all &= less >= a.cut[n]
                line += f" (>= {100 * a.cut[n]:g} %)  {'MET' if less >= a.cut[n] else 'MISSED'}"
        rows = [r for k, r in res.items() if k.startswith(who + " seed ")]
        line += (f"; falls {sum(r['falls'] for r in rows)}, the longest dead wait {max(r['dead']['longest'] for r in rows)} s, "
                 f"casts at nothing <= {max(r['air']['share'] for r in rows):.3f}, steps {sum(r['steps']['n'] for r in rows)}, jumps over "
                 f"{sum(r['steps']['crossings'] for r in rows)}")
        print(line)
    out.mkdir(parents=True, exist_ok=True)
    (out / "arena.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(f"ARENA: {'every row MET' if ok_all else 'a row MISSED'} -> {out / 'arena.json'}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
