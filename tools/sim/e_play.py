"""E: THE USER'S OWN PLAY IN THE PROTOTYPE (tools/sim/d_play.py's logs) beside the user's own play in the real game: the same player on the same map in both worlds. Only the
stretches of play: a hole of 8 s or more with no cast and no kill is left out on both sides (sim_exam.structure's rule for a recording of the user).

    python tools/sim/e_play.py LOG [LOG ...]
-> per log and together: minutes of play, kills and EXP an hour of play, casts a kill, hits, floor changes, by five minutes. The real side is the movement plan's (A2): K1, REF."""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

D = Path(r"F:\dev\maple-corpus\work\simulator-plan\d\play")


def read(name: str) -> dict:
    keys, ev, rows, end = [], [], [], None
    for line in open(D / name, encoding="utf-8"):
        if not line.endswith("\n"):
            break                                                   # (still being written)
        r = json.loads(line)
        if "k" in r:
            keys.append(r["k"])
        elif "e" in r:
            ev.append(r["e"])
        elif "p" in r:
            rows.append(r["p"][:5])
        elif "end" in r:
            end = r["end"]
        elif "head" in r:
            head = r["head"]
    return {"head": head, "keys": keys, "ev": ev, "rows": np.array(rows, float), "end": end}


def main():
    pool = []
    for name in sys.argv[1:]:
        d = read(name)
        t = d["rows"][:, 0] if len(d["rows"]) else np.array([0.0])
        print(f"== {name}: {d['head']['who']} on {d['head']['map']}, seed {d['head']['seed']}, world time to {t[-1] / 60:.1f} min, events {dict(Counter(e[0] for e in d['ev']))}")
        print("   first of each:", {e[0]: e for e in reversed(d["ev"])})
        print("   keys:", dict(Counter(k[2] for k in d["keys"] if k[3])), "end:", d["end"])
        pool.append(d)


if __name__ == "__main__":
    main()
