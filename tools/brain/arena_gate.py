"""PLAN-utility step 2's ARENA gate: the utility brain in closed loop in the test arena (tests/arena.py: the real
brain, Door and Motor with the hands' style on a fake clock; our body by nav/sim.py's physics with the character's
facts; made-up mobs on Perion Street Corner's long floor) with THREE characters' facts - JenkinsJob2's reference, the
reference's (Beeperz with Haste and the Booster) and the final state's (Speed 140, Jump 120). No game, no GPU, nothing
pressed. The arena's EXP is never reported (stop rule 9).

    python tools/brain/arena_gate.py [--seconds 600] [--seeds 1 2 3] [--likeness 1.0] [--no-trust]

The gate's rows (tests/arena.py `report` says how each is measured):
  rhythm   the run's cast -> cast gaps against the rule's cycle with the style's own gaps for that shot's kind (the
           later of the swing's end and the landing + the gap): the median distance of all of them <= 0.03 s (each
           kind's own median beside it)
  early    a gesture's own first jump key-down that found the body in a swing or in the air: 0 (`raw` = any such key,
           `early` = by more than half a frame period + the arena's step - what the Motor can know of a landing)
  air      the casts at whose release no live mob stood in the box in front: a share <= the style's `air_share`
  back     (step 2a) the backward jump-shots' share of the casts, reported; their landings off the floor: 0
-> F:/dev/maple-corpus/work/utility-plan/step2/arena.json (`--out DIR`: elsewhere)
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from arena import Arena, final_profile  # noqa: E402

from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step2"
WHO = {"JenkinsJob2": lambda **kw: Arena("recorded/JenkinsJob2-2026-12-10", power=48, **kw),
       "the reference": lambda **kw: Arena("recorded/Beeperz-2026-12-10", power=200, active=("Haste", "Claw Booster"), **kw),
       "the final state": lambda **kw: Arena(final_profile(), power=200, active=("Haste", "Claw Booster"), **kw)}
FACTS = ("us.walk_speed", "us.air_s", "us.hop_px", "us.swing_s", "us.throw_px")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--likeness", type=float, default=1.0)
    ap.add_argument("--no-trust", action="store_true", help="a comparison: our casts in flight are not counted")
    ap.add_argument("--out", help="the output's folder (default: step 2's)")
    a = ap.parse_args()
    out = Path(a.out) if a.out else OUT
    res, ok_all = {}, True
    for who, make in WHO.items():
        for seed in a.seeds:
            t0 = time.perf_counter()
            ar = make(seed=seed, likeness=a.likeness, trust=not a.no_trust)
            r = ar.run(a.seconds).report()
            rh, j, air = r["rhythm"], r["jumps"], r["air"]
            bk = r["back"]
            ok = (rh["all"]["apart"] is not None and rh["all"]["apart"] <= 0.03 and j["early"] == 0
                  and air["share"] <= air["habit"] and bk["off_floor"] == 0)
            ok_all &= ok
            r.pop("stats", None)
            res[f"{who} seed {seed}"] = {**r, "facts": {k: ar.reg[k] for k in FACTS}, "met": ok}
            kinds = ", ".join(f"{k} {v}" for k, v in sorted(r["kinds"].items(), key=lambda kv: -kv[1]))
            each = "; ".join(f"{k}: {v['median']} against {v['target']} (n {v['n']})" for k, v in rh.items()
                             if k not in ("all", "hold") and v["n"])
            print(f"[{who}, seed {seed}] " + ", ".join(f"{k.split('.')[1]} {ar.reg[k]:g}" for k in FACTS)
                  + f"; {r['seconds']:g} s in {time.perf_counter() - t0:.0f} s; casts {r['casts']} ({kinds}); kills {r['kills']}")
            print(f"   rhythm: all {rh['all']['n']} run gaps a median {rh['all']['apart']} s from their own target "
                  f"(<= 0.03); {each}; the hold {rh['hold']['median']} against {rh['hold']['target']} (n {rh['hold']['n']})")
            print(f"   jump keys {j['keys']}, a gesture's own first {j['own']}: the body not free at {j['raw']}, early "
                  f"{j['early']} (the farthest {j['early_by_max']} s); gestures taken back at a late landing "
                  f"{r['late_landings']}")
            print(f"   casts at nothing {air['n']} = {air['share']:.3f} (the habit's {air['habit']}); the other way than "
                  f"believed {r['wrong_way']}; stuck {r['stuck']}; hits taken {r['hits_taken']}; a stop: {r['stop']}; the "
                  f"brain p50 {r['ms']['p50']} / p90 {r['ms']['p90']} ms  -> {'MET' if ok else 'MISSED'}")
            print(f"   backward jump-shots {bk['n']} = {bk['share']:.3f} of the casts (the other way than believed "
                  f"{bk['wrong_way']}); their landings {bk['landings']}, off the floor {bk['off_floor']} (any jump's "
                  f"{bk['landings_off']}); approach presses under 0.2 s {r['approach']['presses']['under_0.2']} of "
                  f"{r['approach']['presses']['n']} {r['approach']['presses']['short_why']}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "arena.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(f"ARENA, step 2: {'every row MET' if ok_all else 'a row MISSED'} -> {out / 'arena.json'}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
