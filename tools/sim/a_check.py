"""MEASUREMENT A's check: does each variant of a_sens.py change what it says? One short run each, watched tick by tick.

    python tools/sim/a_check.py [SECONDS] [CELL]      -> a/check_<CELL>.json + the print, one line a variant

live = mobs alive, a tick; v = a walking mob's px/s / its kind's own; turn = seconds between two changes of a mob's way; held = seconds a hit mob is
held (from the hit); near = share of the live mobs that outlived a hit within 4 s that are nearer us than at the hit; seen = mobs seen; feet = our feet's
height in the picture; round = the gaps between births; look = our x in the picture handed to the brain against our x now, s behind by our speed;
walk = our own top speed on the ground."""
import json
import sys

import numpy as np

import a_sens as S


class Probe(S.Sens):
    def tick(self):
        p = self.__dict__.setdefault("pr", {k: [] for k in ("live", "v", "held", "seen", "feet", "walk", "unborn", "high", "mp", "hp", "bandlag")} | {"was": {}, "hit": {}, "born": [], "turn": []})
        ok = super().tick()
        t = self.wt
        p["live"].append(sum(m["state"] != "dying" for m in self.mobs))
        p["feet"].append(self.body.y - self.view[0][1])
        p["mp"].append(self.mp)
        p["hp"].append(self.hp)
        if self.body.mode == 0:
            p["walk"].append(abs(self.body.vx))
        p["seen"].append(sum(m.seen for m in self.looks[0][2]) if self.looks else np.nan)
        for m in self.mobs:
            i, w = m["id"], p["was"].get(m["id"])
            if w is None and t > 1:
                p["born"].append(t)
            if w and w[2] == m["state"] == "live" and w[3] == m["dir"] and m["dir"]:
                p["v"].append(abs(m["x"] - w[1]) / (t - w[0]) / float(self.reg.get(f"mob.{m['kind']}.speed")))
            if m["state"] == "hit" and (not w or w[2] != "hit"):
                p["hit"][i] = (t, abs(m["x"] - self.body.x))
            if w and w[2] == "hit" and m["state"] == "live" and i in p["hit"]:
                p["held"].append(t - p["hit"][i][0])
            y = self.nav.platforms[m["node"]].y_at(m["x"]) - m["y"]
            if y > 1:
                p["high"].append(y)
            p["was"][i] = (t, m["x"], m["state"], m["dir"])
        return ok


if __name__ == "__main__":
    S.idle()
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 150.0
    cell = sys.argv[2] if len(sys.argv) > 2 else "HHG2"
    out = {}
    q = lambda v, x=0.5: round(float(np.nanquantile(v, x)), 3) if len(v) else None      # noqa: E731
    for n in (sys.argv[3].split(',') if len(sys.argv) > 3 else S.V):
        if cell not in S.V[n][4]:
            continue
        f = S.build(cell, n, 3, secs, type("P", (Probe,), {"__init__": lambda self, *a, _v=S.V[n][1], **k: Probe.__init__(self, *a, v=_v, **k)}))
        p, s = f.pr, f.stat
        r = sorted(set(round(x, 1) for x in p["born"]))
        o = {"live": round(float(np.mean(p["live"])), 2), "v50": q(p["v"]), "held": q(p["held"]), "seen": round(float(np.nanmean(p["seen"])), 2), "feet": q(p["feet"]),
             "walk": q(p["walk"], .99), "births at": r[:8], "hops": s["hops"], "hop every s": round(s["mob_s"] / s["hops"], 1) if s["hops"] else None,
             "apex": q(p["high"], 1), "drawn": round(float(np.mean(s["drawn"])), 3), "punch": s["punch"], "other": s["other"], "hidden": s["hidden"], "min mp hp": [min(p["mp"]), min(p["hp"])],
             "touch": len(f.touches), "hit": f.hits_taken, "touch gap min": round(min(np.diff([t for t, _ in f.touches]), default=0), 2), "thrown": sum(x["what"] == "hit" for x in f.landings),
             "L": round(f.L, 4), "start": f.landings[0]["x"] if f.landings else None, "dry": sum(c["target"] is None for c in f.casts), "casts": len(f.casts), "kills": f.kills}
        out[n] = o
        print(n, json.dumps(o), flush=True)
    (S.OUT / f"check_{cell}{'_2' if len(sys.argv) > 3 else ''}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
