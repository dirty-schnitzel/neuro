"""Movement plan, measurement F question 3: what the graph's seconds would be with a price that follows the flight.
Fitted on REF, graded on M1-M3. Reads E/moves.json.      python tools/nav/mv_f_price.py   # -> F/price.json

jump / drop / fall: a constant (the median of the user's seconds over the game's own flight, on REF) + that flight
(gravity 2000, cap 670, the character's jump speed); rope_up from a jump: a constant (jump key to grab + rope top to
standing) + the climb from 78 px over the floor (REF's median) to the rope's top at the character's climb speed.
"""
import json
import numpy as np
from mv_e_lib import CAPS, OUT, L, load
q, qs = L.q, L.qs
R = [r for r in json.loads((OUT / "E" / "moves.json").read_text(encoding="utf-8")) if r["rest"] < 2]
g = {c: load(c).g for c in CAPS}


def base(r):
    if r["group"] == "rope_up":
        if not r["kind"].startswith("rope:jump") or len(r["ropes"]) != 1:
            return None
        return max(0.0, r["y0"] - 78 - g[r["cap"]].ropes[-1 - r["ropes"][0]].top) / r["climb_v"]
    return r["ideal"] if r["group"] in ("jump_up", "jump_across", "jump_off", "drop", "fall") else None


out = {}
for k in ("jump_up", "jump_across", "jump_off", "drop", "fall", "rope_up"):
    v = [(r["cap"] == "REF", r["secs"] - base(r)) for r in R if r["group"] == k and base(r) is not None]
    c = float(np.median([d for ref, d in v if ref]))
    for nm, ref in (("REF (fitted)", True), ("M1-M3 (graded)", False)):
        e = [c - d for rf, d in v if rf == ref]
        if e:
            out[f"{k} {nm}"] = dict(const=c, err=q(e), mae=float(np.mean(np.abs(e))), med=float(np.median(np.abs(e))))
            print(k, nm, "constant %.3f" % c, "error", qs(q(e)).replace("np.float64", ""), "median |error| %.3f, mean %.3f" % (out[f"{k} {nm}"]["med"], out[f"{k} {nm}"]["mae"]))
(OUT / "F" / "price.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item()), encoding="utf-8")
