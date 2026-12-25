"""W: L1, brain on the new world without the `hits` fact, seed 6: 29 kills in 300 s where the others have 99-139. Where is it, and what does it do?   python tools/sim/w_stuck.py"""
from w_same import *

idle()
OnNew.facts = False
f = floors("L1", 6 + 2000, OnNew)
f.put("L1", STEPS["w16"], 6 + 2000)
last, n = 0, 0
while f.ticks / 30 < 300 and f.tick():
    if f.ticks % 300 == 0:
        w, b, s = f.nw, f.nw.body, f.brain.situation
        g = f.brain.log.get("goals", {}).get("combat", {}).get("terms", {})
        print(round(w.t), "kills", w.kills, "at", round(b.x), round(b.y), "mode", b.mode, "node", b.node, "thinks", s.place, s.floor, "state", g.get("state"), "keys down", sorted(w.down), "sent", len(f.sent) - n, "in view", w.in_view(),
              "hidden", f.hidden, f.hides, "facts", f.brain.combat.stats["stuck"], flush=True)
        n = len(f.sent)
print([x for x in f.lines if 55 < x[0] < 110][:30])
