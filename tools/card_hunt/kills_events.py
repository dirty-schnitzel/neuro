"""The tracker's events on the card recording 20261219_002407_card under three clocks (PLAN-card-hunt's measurement,
2026-12-20). Reads only; writes into OUT (never into the recording, the kept replay or step4's own events folder).

    python tools/card_hunt/kills_events.py run --delay S --tag NAME   the trackers' cache + events.py with the keys
                                                                     moved S later (== every frame at arrival - S)
    python tools/card_hunt/kills_events.py table                      the three clocks side by side -> OUT/table.json

The convention of a live run on the card (PLAN-motor "Phase 2 as it turned out", 2): keys at their written times, a
frame's time = its arrival - L. events.py only compares key times with frame times, and every frame moves by the same L,
so it is exactly the keys moved L later on the arrival clock: `--delay 0.0633`. The older clocks: 0.0887 (step 4's
Notepad delay) and 0. The cache is rebuilt per delay because track/us.py and the drop tracker read the keys too.
"""
import argparse
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(ROOT))

RUN = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")
KD = Path(r"F:\dev\maple-corpus\work\card-perception\replay\step4")
OUT = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\kills")
CAP = RUN.name


def run(delay: float, tag: str) -> None:
    import frames as rec
    import dump
    import load
    import replay_events
    import replay_mobs
    G = OUT / tag
    G.mkdir(parents=True, exist_ok=True)
    meta = json.loads((KD / CAP / "meta.json").read_text(encoding="utf-8"))
    real = rec.clip

    def clip(arg, holdout=False, tool=""):
        return rec.Clip(RUN, KD, meta["map"]) if str(arg) == CAP else real(arg, holdout, tool)
    rec.clip = clip
    dump.KEPT = CAP
    replay_mobs.OUT = replay_events.OUT = G
    replay_events.corpus_root = lambda: G
    keys = load.keys
    load.keys = lambda c: [{**k, "t": round(k["t"] + delay, 4)} for k in keys(c)]
    replay_events.cache(CAP)
    res = replay_events.run(CAP)
    print("lags", res["lags"])


def summary(tag):
    p = OUT / tag / f"{CAP}_events.pkl"
    sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
    import oldpickle
    res = oldpickle.loads(p.read_bytes())
    E = res["events"]
    H = [e for e in E if e["ev"] == "mob_hit"]
    D = [e for e in E if e["ev"] == "mob_died"]
    exp = [e for e in E if e["ev"] == "exp"]
    return {"blows": dict(Counter(e["by"] for e in H)), "killing_blows": dict(Counter(e["by"] for e in H if e["kill"])),
            "deaths_credit": dict(Counter(e.get("credit") for e in D)), "exp_steps": len(exp),
            "casts": len(res["casts"]), "lags": {k: list(v) for k, v in res["lags"].items()},
            "whole_exp_not_ours": res.get("grade_whole_not_ours")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("run", "table"))
    ap.add_argument("--delay", type=float, default=0.0633)
    ap.add_argument("--tag", default="L0633")
    a = ap.parse_args()
    if a.what == "run":
        run(a.delay, a.tag)
    else:
        t = {tag: summary(tag) for tag in ("L0633", "d0887", "d0") if (OUT / tag / f"{CAP}_events.pkl").exists()}
        (OUT / "table.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
        print(json.dumps(t, indent=1))
