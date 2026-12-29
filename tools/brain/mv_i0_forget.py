"""Movement plan, item 0: throw away what register() made of the hits of ONE capture (I0/lib_aligned: G/events_<s>.json and its lines
in hits_5.json), after a change of the potion rule; the next register() makes them again.

    python tools/brain/mv_i0_forget.py K4
    python tools/brain/mv_i0_forget.py K4 all delay      and its measured delay (then `mv_i0_card.py mobs K4` for the mobs' events)
    python tools/brain/mv_i0_forget.py N5 all      also its arrays, keys, rests, places and stream (after a change of its keys)
"""
import json
import sys

import mv_i0_card as I

s = sys.argv[1]
lib = I.OUT / "lib_aligned"
(lib / "G" / f"events_{s}.json").unlink(missing_ok=True)
if "all" in sys.argv:
    for f in (lib / "move" / f"{s}.npz", lib / "move" / f"{s}.json", lib / "streams" / f"{s}.pkl",
              lib / "place" / f"{I.CARD[s].replace('#', '_')}.npz", lib / "corpus" / "work" / "utility-plan" / "amend" / "rests" / f"ev_{s}.pkl"):
        f.unlink(missing_ok=True)
if "delay" in sys.argv:
    f = I.OUT / "delay.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    print("was", {k: d.pop(k) for k in list(d) if k.split()[0] == s})
    f.write_text(json.dumps(d, indent=1), encoding="utf-8")
hj = lib / "corpus" / "work" / "utility-plan" / "damage" / "hits" / "hits_5.json"
h = json.loads(hj.read_text(encoding="utf-8"))
n = len(h["hits"])
h["hits"] = [x for x in h["hits"] if x["src"] != "BZ-" + s]
tmp = hj.with_suffix(".tmp")
tmp.write_text(json.dumps(h), encoding="utf-8")
tmp.replace(hj)
print(s, "hits forgotten:", n - len(h["hits"]))
