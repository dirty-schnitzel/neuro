"""fps30: the measured values of neuro/track/measure.py (our walk / climb / jump, each mob kind's speed factor) over
one kept replay of fps30 at one rate - tools/perc/track/replay_facts.py `run`, unchanged, with its outputs under
FPS/<GRADE>/<RATE>/step6 and the mobs taken from that rate's step-3 run (part2.py's FPS/<GRADE>/<RATE>/step3).

    python tools/perc/fps/facts_rate.py CAP RATE [--character NAME]

For the two measure.py items of the report's Part 3: a mob-speed run ends at a 0.05 s break in the sightings
(MobSpeed.sample), and a jump's take-off is "the look before the first one in the air" (SelfMeasure).
"""
import argparse
import pickle

import common


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("rate")
    ap.add_argument("--character", default=None)
    a = ap.parse_args()
    common.redirect(step=1)
    import dump
    dump.KEPT = a.rate
    import replay_facts as RF
    import replay_mobs
    g = common.FPS / common.GRADE / a.rate
    RF.OUT = g / "step6"
    res = pickle.loads((g / "step3" / f"{a.cap.replace('#', '_')}.pkl").read_bytes())
    replay_mobs.run = lambda cap: res
    RF.cmd_run(a.cap, a.character, True, None)


if __name__ == "__main__":
    main()
