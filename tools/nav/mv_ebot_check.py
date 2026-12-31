"""Measurement E (bot), step 2: is the move cutter of mv_ebot_lib right? The goto runs log every move themselves
("  jump ok 4.83s (expected 3.78); now ..."): compare kind by kind, in order, with what the ticks alone give.
Run: python tools/nav/mv_ebot_check.py [-v]
"""
import re
import sys

import mv_ebot_lib as L

tot = [0, 0, 0, 0, 0]
for run in L.runs("GOTO"):
    R = L.load(run)
    truth = []
    for line in R["log"]:
        m = re.match(r"^\s*([\d.]+)s   (\w+) (ok|FAILED.*?) ([\d.]+)s \(expected ([\d.]+)\); now (\S+) x", line)
        if m:
            truth.append((float(m[1]), m[2], m[3] == "ok", float(m[4]), float(m[5]), m[3]))
    mine = [m for tr in L.trips(R) for m in L.moves(R, tr)]
    used = set()
    for t, kind, ok, secs, exp, why in truth:
        c = [(abs(m["t1"] - t), i) for i, m in enumerate(mine) if m["kind"] == kind and i not in used]
        d, i = min(c) if c else (9, None)
        tot[0] += 1
        if d > 0.35:
            tot[4] += 1
            if "-v" in sys.argv:
                print(run, "MISSING", t, kind, why, secs)
            continue
        used.add(i)
        m = mine[i]
        tot[1] += 1
        tot[2] += m["ok"] == ok
        tot[3] += abs(m["t1"] - m["t0"] - secs) < 0.25
        if "-v" in sys.argv and (m["ok"] != ok or abs(m["t1"] - m["t0"] - secs) >= 0.25):
            print(run, t, kind, why, secs, "mine", m["ok"], round(m["t1"] - m["t0"], 2), "matched", m.get("matched"),
                  m["src"], "->", m["end_node"], m["link"])
    print(run, len(truth), "logged,", len(mine), "cut from ticks,", len(mine) - len(used), "extra")
print("logged {} found {} same outcome {} same seconds {} missing {}".format(*tot))
