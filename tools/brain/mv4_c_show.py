"""PLAN-movement MV-4, measurement C: the compact tables of forms*.json: python tools/brain/mv4_c_show.py [forms.json] [free|decided]"""
import json
import sys
from pathlib import Path

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\c")
d = json.loads((OUT / (sys.argv[1] if len(sys.argv) > 1 else "forms.json")).read_text(encoding="utf-8"))
b = json.loads((OUT / "base.json").read_text(encoding="utf-8"))
S = ["K1", "K2", "K3", "K4", "N5", "REF", "JJ2"]
for hold in sys.argv[2:] or ["free", "decided"]:
    keys = list(dict.fromkeys(k.rsplit(" ", 1)[0] for k in d if f" {hold} " in k))
    rows = [("today", {s: b[f"live {s}"] for s in S})] + [(k, {s: d[f"{k} {s}"] for s in S}) for k in keys]
    for what, f in (("miss4", lambda m: f"{m['miss4']:.3f}"), ("loss", lambda m: f"{m['loss']:.3f}"), ("spot: predicted - user", lambda m: f"{m['spot'][1] - m['spot'][0]:+.0f}"),
                    ("chain - user", lambda m: f"{m['chain'][1] - m['chain'][0]:+.0f}"), ("free - user", lambda m: f"{m['free']['spot'][1] - m['free']['spot'][0]:+.0f}" if "free" in m else "-"),
                    ("standing kinds: predicted - user", lambda m: f"{sum(m['mix'][1:4]) - sum(m['real'][1:4]):+.0f}"),
                    ("hop: expected / taken", lambda m: f"{m['hop'][2]:.0f}/{m['hop'][1]}"), ("tau", lambda m: str(m.get("tau_s"))), ("price", lambda m: str(m.get("price"))),
                    ("kappa", lambda m: str(m.get("kappa"))), ("stay", lambda m: ",".join(f"{x:.2f}" for x in m.get("b", [])[3:]))):
        print(f"\n[{hold}] {what:34s}" + "".join(f"{s:>12s}" for s in S))
        for k, r in rows:
            print(f"   {k:42s}" + "".join(f"{f(r[s]):>12s}" for s in S))
