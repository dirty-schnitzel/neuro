"""PLAN-utility step 2a, beside back_grade.py: the bot's BackShot intents the cut does NOT read back as back_shot -
what the cut reads at their jump key-down instead, and the keys around it.

    python tools/brain/back_grade_lost.py [--seeds 1 2 3]

Each played BackShot's jump key-down = the least time of its jump and attack events (resynth.run_motor's `played`);
the bot's stream is cut as back_grade.py cuts it (no dither) and the gesture whose anchor is within 1 ms of it named.
Output: F:\\dev\\maple-corpus\\work\\utility-plan\\step2a\\grade\\lost.json.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import resynth as R  # noqa: E402
from back_grade import OUT  # noqa: E402
from style_fit import BACK_GRADE, cut, load  # noqa: E402
from neuro.motor import gestures as GS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    a = ap.parse_args()
    style = json.loads(Path(R.STYLE).read_text(encoding="utf-8"))
    lost, why = [], collections.Counter()
    for cap in BACK_GRADE:
        c, key_role, state = load(cap)
        t0, t1 = c.stay["t"][0], c.stay["t"][1] + 1e-6
        res = cut(c.keys, key_role, state, t0, t1)
        acts = [x for x in R.acts_of(res) if t0 <= x["t"] < t1]
        roles = GS.roles_of(c.profile)
        for s in a.seeds:
            run = R.run_motor(acts, state, style, roles, t0, t1, s)
            gs = cut(run["keys"], key_role, state, t0, t1)["gestures"]
            for (g, h) in run["handles"]:
                if g["kind"] != "back_shot":
                    continue
                pk = [e for e in h.presses]
                jd = min(e[0] for e in pk if e[4] == roles["jump"])
                m = [x for x in gs if abs(x["t"] - jd) < 0.001]
                kind = m[0]["kind"] if m else "none"
                if kind == "back_shot":
                    continue
                near = [{"t": round(e["t"] - jd, 4), "key": key_role.get(e["key"], e["key"]), "down": e["down"]}
                        for e in run["keys"] if -0.6 <= e["t"] - jd <= 0.5]
                intended = [[round(e[0] - jd, 4), round(e[1] - jd, 4) if e[1] < 1e9 else None, key_role.get(e[4], e[4])]
                            for e in pk]
                why[kind] += 1
                lost.append({"cap": cap, "seed": s, "jd": round(jd, 4), "cut_kind": kind, "user_walk": g.get("walk"),
                             "intended": intended, "stream": near,
                             "cut": {k: m[0].get(k) for k in ("off", "side", "lead", "walk")} if m else None})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lost.json").write_text(json.dumps(lost, indent=1), encoding="utf-8")
    print(dict(why), len(lost))
    for x in lost[:6]:
        print(json.dumps(x))


if __name__ == "__main__":
    main()
