"""PLAN-movement, measurement H, task 3: other players' tracks from the kept replays. Runs the step-4b tool's own
`run` (tools/perc/track/replay_players.py: neuro/track/players.py over the kept replay's tags and bitmaps, no GPU)
on captures it was never run on, and writes the result in H's own folder (its default folder is another plan's).

    python tools/brain/mv_h_players_run.py CAP [CAP ...]     -> <H>/players/<cap>.pkl   (other maps' captures too)
"""
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "tools" / "perc" / "track"))
sys.path.append(str(ROOT / "tools" / "perc"))
sys.path.append(str(ROOT / "tools" / "model"))
import dump  # noqa: E402
import replay_players as RP  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\H\players")
WORK = Path(r"F:\dev\maple-corpus\work")

_od = dump.out_dir


def out_dir(cap, *a, **k):
    d = _od(cap, *a, **k)
    return d if (Path(d) / "rows_000.pkl").exists() else WORK / cap / "mmask"


dump.out_dir = out_dir

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for cap in sys.argv[1:]:
        a = time.perf_counter()
        try:
            res = RP.run(cap)
        except Exception as e:                      # one capture's failure is said, the others go on
            print(cap, "FAILED", repr(e), flush=True)
            continue
        p = OUT / (cap.replace("#", "_") + ".pkl")
        p.write_bytes(pickle.dumps(res, protocol=pickle.HIGHEST_PROTOCOL))
        print(cap, len(res["frames"]), "frames", dict(Counter(t["cls"] for t in res["tracks"])),
              f"{time.perf_counter() - a:.0f} s", flush=True)
