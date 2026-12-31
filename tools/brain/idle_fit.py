"""THE IDLE MOVES' PART OF THE STYLE FILE (PLAN-movement MV-4, part d): `combat.idle`, from the user's acts on Ant Tunnel IV's two platforms with nothing to
shoot on either (K4 = 20261222_230306_card#0; cut and weighed by mv4_d_acts.py and mv4_d_model.py: F:/dev/maple-corpus/work/movement-plan/mv4/d/).

    python tools/brain/idle_fit.py [--dry]      -> styles/<style>.brain.json, printed

  next      {the act before: {the act: how often it followed}}: start, pace, change, stand
  legs      [walk or hops, its length in reaches, its weight]: Kaplan-Meier's, for a leg that a mob cut short is no short leg
  middle    how often a leg that follows no other goes toward the platform's middle;  to_end: the nearest a leg came to the platform's end, reaches
  stands    [seconds, weight]
  answer_s  s from the moment a mob can be shot to the first key, the empty stretches of K4 and of A1 (20261225_092856_card#0); on the rope left out
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from neuro.brain.utility import style as styles  # noqa: E402

D = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\d")
REACH, END_PX = 400.0, 60.0                     # Beeperz's; none of 24 turns came nearer to an end than 64 px


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--style", default="user")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    p, ans = (json.loads((D / f).read_text(encoding="utf-8")) for f in ("pool.json", "answers.json"))
    v = sorted(r["key"] for r in ans if r["kind"] == "both" and r["act"] in ("walk", "hops", "stand", "change") and r["key"] is not None)
    idle = {"next": {k: {x: int(n) for x, n in p["table"][k].items() if not (k == "stand" and x == "stand")} for k in ("start", "pace", "change", "stand")},
            "legs": [[q["mode"], round(q["px"] / REACH, 4), round(q["w"], 4)] for q in p["pace"] if q["w"] > 0],
            "middle": round(p["to_mid"], 3), "to_end": END_PX / REACH, "stands": [[q["s"], round(q["w"], 4)] for q in p["stand"] if q["w"] > 0], "answer_s": v}
    path = styles.path_of(a.style)
    d = json.loads(path.read_text(encoding="utf-8"))
    d["combat"]["idle"] = idle
    d.setdefault("fitted", {})["idle"] = {"by": "tools/brain/idle_fit.py", "date": date.today().isoformat(), "on": ["K4", "A1 (the answers)"],
                                          "n": {"legs": len(p["pace"]), "stands": len(p["stand"]), "answers": len(v)}}
    styles.parse(d, path)
    print(json.dumps({k: x if k not in ("legs", "stands") else f"{len(x)} of them" for k, x in idle.items()}, indent=1))
    if not a.dry:
        path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(path, "- NOT WRITTEN (--dry)" if a.dry else "written")


if __name__ == "__main__":
    main()
