"""The deaths of 20261219_002407_card whose credit is not `ours`, with the groups (kills_cases.py) of their blows, and
the three clocks' table. -> OUT/table.json, OUT/<tag>/deaths.json
    python tools/card_hunt/kills_deaths.py
"""
import json, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(ROOT))
import oldpickle
OUT = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\kills")
CAP = "20261219_002407_card"
INV = (313.62, 510.09)          # the inventory window on screen: `i` 313.62 .. Esc 510.09 (arrival clock + L)
tab = {}
for tag in ("L0633", "d0887", "d0"):
    res = oldpickle.loads((OUT / tag / f"{CAP}_events.pkl").read_bytes())
    E = res["events"]
    H = [e for e in E if e["ev"] == "mob_hit"]
    D = [e for e in E if e["ev"] == "mob_died"]
    tab[tag] = {"blows": dict(Counter(e["by"] for e in H)), "killing_blows": dict(Counter(e["by"] for e in H if e["kill"])),
                "death_credit": dict(Counter(e["credit"] for e in D)), "deaths": len(D),
                "casts": len(res["casts"]), "run_lags": {k: list(v) for k, v in res["lags"].items()},
                "inventory_window_blows": dict(Counter(e["by"] for e in H if INV[0] <= e["t"] <= INV[1] and e["kind"] == 9))}
(OUT / "table.json").write_text(json.dumps(tab, indent=1), encoding="utf-8")
print(json.dumps(tab, indent=1))
c = json.loads((OUT / "L0633" / "cases.json").read_text(encoding="utf-8"))["cases"]
res = oldpickle.loads((OUT / "L0633" / f"{CAP}_events.pkl").read_bytes())
out = []
for d in [e for e in res["events"] if e["ev"] == "mob_died" and e["credit"] != "ours"]:
    g = [x["group"][0] for x in c if x["id"] == d["id"]]
    out.append({"t": d["t"], "id": d["id"], "kind": d["kind"], "credit": d["credit"], "by": d["by"], "hits": d["hits"], "groups": "".join(g)})
    print(round(d["t"], 2), d["id"], d["kind"], d["credit"], d["by"], d["hits"], "".join(g))
(OUT / "L0633" / "deaths.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
