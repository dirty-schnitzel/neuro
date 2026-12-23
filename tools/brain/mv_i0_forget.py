"""Movement plan, item 0: throw away what register() made of the hits of ONE capture (I0/lib_aligned: G/events_<s>.json and its lines
in hits_5.json), after a change of the potion rule; the next register() makes them again.

    python tools/brain/mv_i0_forget.py K4
"""
import json
import sys

import mv_i0_card as I

s = sys.argv[1]
lib = I.OUT / "lib_aligned"
(lib / "G" / f"events_{s}.json").unlink(missing_ok=True)
hj = lib / "corpus" / "work" / "utility-plan" / "damage" / "hits" / "hits_5.json"
h = json.loads(hj.read_text(encoding="utf-8"))
n = len(h["hits"])
h["hits"] = [x for x in h["hits"] if x["src"] != "BZ-" + s]
tmp = hj.with_suffix(".tmp")
tmp.write_text(json.dumps(h), encoding="utf-8")
tmp.replace(hj)
print(s, "hits forgotten:", n - len(h["hits"]))
