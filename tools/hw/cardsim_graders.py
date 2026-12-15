"""PLAN-card-perception step 2 (first cut): the trackers' own graders on a kept replay - the exact one (`track`) or a
card-sim dump (cardsim_dump.py NAME) - with every output redirected into CORPUS/work/card-sim/graders/NAME/.

    python tools/hw/cardsim_graders.py CAP NAME [--only mobs,drops,events] [--truth track | NAME]

--truth: the kept replay whose hindsight truth grades the mobs (default `track`, the plan's; a card-sim dump NAME =
the exact replay made by today's code on the same section - replays are comparable only from the same code).

  mobs    tools/perc/track/replay_mobs.run (track/mobs.py + us + players + spawns, the HP meters = the dump's own
          FrameFacts.meters) on NAME's rows and bitmaps, then replay_mobs.grade against the hindsight truth of the
          EXACT kept replay (`track`'s ticks and chains: the truth is the exact run's, the graded rows the card's),
          plus replay_mobs.gate_lines (PLAN-tracker step 3's gate rows)
  drops   replay_drops.run (track/drops.py with its own mob tracker) + replay_drops.gate_lines (step 4a's gate rows)
  events  replay_events.cache + run (events.py over the trackers; the meters = FrameFacts.meters of NAME): the casts,
          the HUD steps' causes, the hits, the credit, hits per kill, corpse, overlap (step 5 / 5b's report)
The truth chains are cached in card-sim/graders/truth_<cap>_chains.pkl (cache.path redirected: nothing is written
into a kept replay). Nothing here reads a frame or the GPU.
"""
import argparse
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cardsim_dump import SIM, kept_dir  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("name")
    ap.add_argument("--only", default="mobs,drops,events")
    ap.add_argument("--truth", default="track")
    ap.add_argument("--character", default=None, help="the events' profile (default: replay_events.CHAR, else JenkinsJob)")
    a = ap.parse_args()
    only = set(a.only.split(","))
    cap, name = a.cap, a.name
    capf = cap.replace("#", "_")
    G = SIM / "graders" / name
    G.mkdir(parents=True, exist_ok=True)
    import cache
    import dump
    import proto_mobs as P
    import replay_drops
    import replay_events
    import replay_mobs
    import score as S
    truth_p = SIM / "graders" / (f"truth_{capf}_chains.pkl" if a.truth == "track" else f"truth_{capf}_{a.truth}_chains.pkl")
    truth_kept = "track" if a.truth == "track" else str(kept_dir(a.truth, cap))
    cache.path = lambda c: truth_p
    replay_mobs.OUT = replay_drops.OUT = replay_events.OUT = G
    if a.character:
        replay_events.CHAR[cap] = a.character
    replay_events.corpus_root = lambda: SIM          # no meter/read_<cap>.pkl there: the dump's own FrameFacts.meters
    kept = "track" if name == "track" else str(kept_dir(name, cap))
    dump.KEPT = kept
    if "mobs" in only:
        meters = {r["n"]: r["facts"].get("meters") for r in dump.rows(cap)}
        res = replay_mobs.run(cap, meters=meters)
        dump.KEPT = truth_kept                       # the truth: the exact kept replay's
        gr = replay_mobs.grade(cap, res)
        dump.KEPT = kept
        res.pop("trk")
        res.update(gr)
        res["cap"] = cap
        (G / f"mobs_{capf}.pkl").write_bytes(pickle.dumps(res, protocol=pickle.HIGHEST_PROTOCOL))
        print(f"==== MOBS ({name}, graded against the truth of {a.truth})")
        print(replay_mobs.report([res], f"{cap} [{name}]"))
        print("GATE rows (PLAN-tracker step 3):")
        print(replay_mobs.gate_lines([res]), flush=True)
    if "drops" in only:
        rd = replay_drops.run(cap)
        (G / f"drops_{capf}.pkl").write_bytes(pickle.dumps(rd, protocol=pickle.HIGHEST_PROTOCOL))
        print(f"==== DROPS ({name})")
        print(replay_drops.gate_lines([rd]), flush=True)
    if "events" in only:
        print(f"==== EVENTS ({name})")
        replay_events.cache(cap)
        replay_events.run(cap)
    print("graders done", flush=True)


if __name__ == "__main__":
    main()
