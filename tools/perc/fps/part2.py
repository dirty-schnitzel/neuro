"""fps30 part 2: the new tracker (neuro/track/) and its events over one kept replay of fps30/<CAP>/<RATE>, graded by
the plan's own graders (tools/perc/track/replay_*.py, unchanged, imported) with every output redirected under
F:/dev/maple-corpus/work/fps30/grade/<RATE>/step3|step4a|step4b|step5|step5b/ (never the bank's track-plan folders).

    python tools/perc/fps/part2.py CAP RATE [--what mobs,events,drops,players,ranged]

RATE = r60 | r30 | r60b (the kept replay's folder name). What runs:
  mobs     replay_mobs.cmd_run: the mob tracker + spawn points over the kept replay, graded against the hindsight
           truth built from THIS kept replay (cache.chains -> fps30/<CAP>/<RATE>/chains.pkl); gate_lines printed.
           (cross-rate grading against the 60 truth: grade_cross.py)
  events   replay_events.cache + run (the meters: the kept replay's own FrameFacts.meters - the old reader's
           read_<cap>.pkl is NOT used, so 60 and 30 come from the same Perceiver)
  drops    replay_drops.run + gate_lines
  players  replay_players run, cover, us (L1's us needs labels: grade_labels.py)
  ranged   replay_ranged.measure (the assassin)
"""
import argparse
import pickle
import sys
from pathlib import Path

import common


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("rate")
    ap.add_argument("--what", default="mobs,events,drops,players,ranged")
    a = ap.parse_args()
    what = a.what.split(",")
    common.redirect(step=1)
    import dump
    dump.KEPT = a.rate
    g = common.FPS / common.GRADE / a.rate
    g.mkdir(parents=True, exist_ok=True)
    import renumber
    renumber.apply()                    # players numbered by call, as live (renumber.py): both rates alike
    import replay_mobs
    replay_mobs.OUT = g / "step3"
    if "mobs" in what:
        replay_mobs.cmd_run([a.cap], None, False, None)
        rs = replay_mobs.load_res([a.cap])
        print("GATE (kept replay, own truth):")
        print(replay_mobs.gate_lines(rs), flush=True)
    import replay_events as RE
    RE.OUT = g / "step5"
    RE.corpus_root = lambda: Path(r"F:\dev\maple-corpus\work\fps30\no-such-root")   # no old meter reads
    if "events" in what or ("ranged" in what and not RE.path(a.cap, "frames").exists()):
        RE.cache(a.cap)
    if "events" in what:
        RE.run(a.cap)
    if "drops" in what:
        import replay_drops as RD
        RD.OUT = g / "step4a"
        RD.OUT.mkdir(parents=True, exist_ok=True)
        res = RD.run(a.cap, False)
        RD.out_path(a.cap, False, None).write_bytes(pickle.dumps(res, protocol=pickle.HIGHEST_PROTOCOL))
        try:                            # (its printout fails on a capture with no drop ended in it: the run is kept)
            RD.cmd_numbers([a.cap], False, None)
        except ValueError as e:
            print(f"replay_drops numbers: {e}", flush=True)
    if "players" in what:
        import replay_players as RP
        RP.OUT = g / "step4b"
        RP.OUT.mkdir(parents=True, exist_ok=True)
        RP.cmd_run([a.cap], False)
        RP.cmd_cover(a.cap)
    if "ranged" in what and a.cap.startswith("20261126_"):
        import replay_ranged as RR
        RR.OUT = g / "step5b"
        RR.OUT.mkdir(parents=True, exist_ok=True)
        RR.measure(a.cap)
    sys.stdout.flush()


if __name__ == "__main__":
    main()
