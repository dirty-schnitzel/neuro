"""PLAN-damage: the HOP ONTO A SURVIVING MOB, the user's against the model's (damage_fit's cached choices: `python
tools/brain/damage_fit.py` first). Where a moving jump-shot to the side the user shot was on offer and its end lies on
a surviving mob: how often they took it, how often the choice rule expects them to - today's numbers and the fit's.
"""
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_fit as D  # noqa: E402

G = {"JJ2 fit": ["JJ2:1", "JJ2:3"], "JJ2 GRADE": ["JJ2:2"], "M1 M3": ["M1", "M3"], "M2 GRADE": ["M2"],
     "REF fit": ["REF:1", "REF:2", "REF:4", "REF:5", "REF:7", "REF:8"], "REF GRADE": ["REF:3", "REF:6"]}


def main():
    data = pickle.loads((D.OUT / "recs.pkl").read_bytes())
    for name, specs in G.items():
        n = took = 0
        exp = {k: 0.0 for k in ("today 7.82/0.33", "fit 4/0.9", "4/1.2", "4/1.6")}
        for sp in specs:
            for what, rho, o, me in data[sp]:
                mv = [i for i, x in enumerate(o) if x["name"].startswith("moving") and x["touch"]["one"] >= 1]
                if not mv:
                    continue
                n += 1
                took += me in mv
                for k in exp:
                    tau, price = (float(z) for z in k.split()[-1].split("/"))
                    u = np.array([(x["gain0"] / max(rho, 1e-9) - x["secs"]) / tau - price * x["touch"]["one"]
                                  + np.log(max(x["habit"] if x["do"] == "shot" else 0.25, 1e-9)) for x in o])
                    p = np.exp(u - u.max())
                    exp[k] += (p / p.sum())[mv].sum()
        print(f"{name:10} a hop onto a surviving mob on offer {n:3}, the user took it {took:3}; expected "
              + ", ".join(f"{k}: {v:.1f}" for k, v in exp.items()))


if __name__ == "__main__":
    main()
