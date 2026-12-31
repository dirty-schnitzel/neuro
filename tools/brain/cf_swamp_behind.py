"""THE MOB BEHIND US AND THE TURNING on CFt and K3t: mv4_t_behind's episodes and mv4_t_count's turns, beside the built rates (after `cf_swamp_plan.py looks`).

    python tools/brain/cf_swamp_behind.py      -> careful/swamp/behind.json, prints

A meeting = we go to one side, shots on offer only to the other; answered = a cast to that side within 1.5 s. own floor: the mob's feet within 40 px of our floor's height. Only backward = every shot on offer
is a backward jump-shot. Turns = two walk-key downs on different sides within 0.6 s."""
import json

import cf_swamp_plan as PL
import numpy as np

import inspect
import mv4_t_behind as B
import mv4_t_count as K

K.OUT = PL.SW / "t"
B.PLAY.update(CFt=21.1, K3t=28.3)
src = inspect.getsource(B.main)
a, b = src.index("names = ["), src.index("\n", src.index("names = ["))
exec(src[:a] + 'names = ["K3t", "CFt"]' + src[b:], B.__dict__)
B.main()
E = json.loads((K.OUT / "behind.json").read_text(encoding="utf-8"))
rates = json.loads((PL.W.L.ROOT / "styles" / "user.brain.json").read_text(encoding="utf-8"))["combat"]["behind"]
yes = lambda e: e["ans"] is not None and e["ans"][0] <= 1.5 and e["ans"][2] == e["side"]  # noqa: E731
print("\nbuilt rates", rates)
out = {}
for s in ("K3t", "CFt"):
    v = [e for e in E[s]["E"] if not e["only_back"]]
    own, oth = [e for e in v if abs(e["dy"]) <= 40], [e for e in v if abs(e["dy"]) > 40]
    f = lambda q: f"{sum(map(yes, q))} of {len(q)} = {100 * sum(map(yes, q)) / max(1, len(q)):.0f} %"  # noqa: E731
    bk = E[s]["B"]
    d = PL.pickle.loads((K.OUT / f"looks_{s}.pkl").read_bytes()) if hasattr(PL, "pickle") else __import__("pickle").loads((K.OUT / f"looks_{s}.pkl").read_bytes())
    ev = sorted([(p[0], k) for k in ("left", "right") for p in d["keys"][k]])
    tn = len(K.turns(ev))
    out[s] = dict(own=[sum(map(yes, own)), len(own)], other=[sum(map(yes, oth)), len(oth)], back=[sum(yes(e) and e["ans"][1] == "back" for e in bk), len(bk)], turns_h=60 * tn / B.PLAY[s])
    print(s, "own floor", f(own), "| another floor", f(oth), "| foretold by the built rates", round(sum(rates["own floor" if abs(e["dy"]) <= 40 else "another floor"] for e in v) / len(v), 2), "| only backward, shot backward", out[s]["back"], "| turns within 0.6 s an hour of play", round(out[s]["turns_h"]))
(PL.SW / "behind.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
