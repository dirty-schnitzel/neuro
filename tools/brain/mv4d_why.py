"""PLAN-movement MV-4d: WHAT EACH TOUCH OF THE SIMULATED BOT WAS, by the world's own truth (sim-build 3f59cf4a): counted cases for the loop's next change. No result of the game's.

    python tools/brain/mv4d_why.py --side DIR [--cell swamp] [--seeds 1-12] [--tune ...]        prints, a run; -> OUT/why_<name>.json (--name)

A TOUCH's place in our doing: `rope` hanging or within 1 s of its top; `fall` a landing from another floor (0.5 s after it with); `shot, flight` in the jump of a shot; `shot, after` standing within
0.6 s of its landing; `ground` standing in or after a ground shot's swing; `step`, `approach`, `go`: walking so by the brain's last choice; `other`.
For the shots with no touch priced, WHY the brain did not see it (the mob that touched us, at the choice):
  dead      it counted the mob dead by the stars in the air and this one, and it lived
  unseen    the mob was not in its list: born since, out of the picture, or hidden by something (or in the 0.18 s before a new one is told)
  remembered  in the list, but not seen at that look: the touches count seen mobs only
  height    in the list, not among the ones at our floor's height
  walked    foretold elsewhere: by its real place at the landing it was within 30 px of the end we meant
  ours      we came down over 30 px from the end we meant
  later     neither at the landing: it came to us after it (how long after)"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

SAME_PX = 45.0
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mv4d_runs as D  # noqa: E402


def work() -> None:
    from neuro.sim import run as X
    from neuro.sim.players import record as R
    from neuro.sim.settings import Settings
    base = D._record()

    class Rec(base):
        def __init__(self, *a):
            super().__init__(*a)
            self.know, self.hist, self.gone, self.rope = [], [], [], -9.0

        def after(self, seen, acts):
            super().after(seen, acts)
            s, c, w = self.b.situation, self.b.combat, self.w
            if w.body_now().mode == 2 or s.place == "rope":
                self.rope = w.t
            for ch in self.b.log.get("choices", ()):
                if ch["goal"] != "combat":
                    continue
                o = next((o for o in c.opts if o.name == ch["chosen"]), None)
                if o is None:
                    continue
                fly = c._flying()
                level = {int(s.mob_id[j]) for j in s.level.tolist()}
                known = {}                      # by the WORLD's number of each (a mob lost and found again has another one in the bot's list): the nearest of its kind, SAME_PX off at most
                for k, (i, x, y, kind) in enumerate(zip(s.mob_id.tolist(), s.mob_x.tolist(), s.mob_y.tolist(), s.mob_kind.tolist())):
                    d, m = min(((abs(w.x(m, w.t) - x) + abs(w.y(m, w.t) - y), m.id) for m in w.mobs.values() if m.kind.id == kind), default=(1e9, 0))
                    if d <= SAME_PX:
                        known[m] = (round(x), c._left(s, k, fly.get(int(i), 0)), round(s.speed(k)), int(i), bool(s.mob_seen[k]), int(i) in level)
                self.know.append({"t": w.t, "do": o.data["do"], "name": o.name, "touch": o.data.get("touch", 0), "end": o.data.get("x_end"), "target": o.data.get("target"), "turn": bool(o.data.get("turn")),
                                  "played": bool(acts), "known": known, "world": {m.id: (round(w.x(m, w.t) - w.body_now().x), m.v, m.hp, w.t - m.born, m.follows) for m in w.mobs.values()}, "others": [(q.name, q.data.get("touch", 0)) for q in c.opts if q is not o]})

        def event(self, e):
            if e.what == "touch":
                m, b = self.w.mobs.get(e.mob), self.w.body_now()
                self.gone.append({"t": e.t, "mob": e.mob, "hit": e.hit, "x": e.x, "mx": None if m is None else self.w.x(m, self.w.t), "v": None if m is None else m.v, "follows": bool(m and m.follows), "hp": None if m is None else m.hp,
                                  "rope": self.w.t - self.rope < 1.0, "mode": b.mode, "vx": round(b.vx)})
            super().event(e)
            if e.what == "landing" and e.node is not None:
                self.hist.append({"t": e.t, "x": e.x, "node": e.node, "after": e.after, "mobs": {m.id: self.w.x(m, self.w.t) for m in self.w.mobs.values()}})
    R.Record = Rec
    for line in sys.stdin:
        r = X.Run(Settings.from_dict(json.loads(line))).run()
        q = r.record
        killed = {}
        ct = {e.cast: e.t for e in r.world.events if e.what == "cast"}
        casts = sorted(ct.values())
        for e in r.world.events:
            if e.what == "kill":
                killed[e.mob] = e.t
        print("ROW", json.dumps({"seed": r.settings.seed, "minutes": r.seconds / 60, "touches": [judge(g, q, casts, killed) for g in q.gone]}, default=float), flush=True)
        r.close()


def judge(g, q, casts, killed) -> dict:
    t = g["t"]
    k = next((k for k in reversed(q.know) if k["t"] + 0.2 <= t and k["played"]), None)
    land = next((x for x in reversed(q.hist) if x["t"] <= t + 0.02), None)
    out = {"t": round(t, 2), "hit": g["hit"], "follows": g["follows"], "do": None if k is None else k["do"], "name": None if k is None else k["name"], "touch": 0 if k is None else k["touch"], "place": "other", "why": None}
    was = [x for x in q.hist if x["t"] <= t + 0.02][-2:]
    if g["rope"]:
        out["place"] = "rope"
    elif len(was) == 2 and was[1]["node"] != was[0]["node"] and t - was[1]["t"] < 0.5 and was[1]["after"] != "thrown":
        out["place"] = "fall"
    elif k is None:
        pass
    elif k["do"] != "shot":
        out["place"] = k["do"]
    elif "jump" in k["name"]:
        l2 = next((x for x in q.hist if x["t"] >= k["t"] + 0.45), None)
        out["place"] = "shot, flight" if l2 is None or t <= l2["t"] + 0.02 else "shot, after" if t <= l2["t"] + 0.6 else "shot, long after"
        out["after"] = None if l2 is None else round(t - l2["t"], 2)
        out["since"] = round(t - k["t"], 2)
        if not k["touch"]:
            i, half = g["mob"], q.half.get(q.w.mobs[g["mob"]].kind.id, 25.0) if g["mob"] in q.w.mobs else 40.0
            here = k["world"].get(i)
            if i not in k["known"]:
                out["why"] = "unseen: born since" if here is None else "unseen: out of the picture" if abs(here[0]) > 683 else "unseen: hidden or just born"
            elif not k["known"][i][4]:
                out["why"] = "remembered only"
            elif k["known"][i][1] - (k["target"] == k["known"][i][3]) < 1:
                out["why"] = "dead"
                out["left"] = [k["known"][i][1], k["target"] == k["known"][i][3]]
            elif not k["known"][i][5]:
                out["why"] = "height"
            else:
                mx, x = (l2["mobs"].get(i, g["mx"]), l2["x"]) if l2 is not None and l2["t"] <= t else (g["mx"], g["x"])
                end = k["end"] if k["end"] is not None else x
                out["why"] = "walked" if mx is not None and abs(mx - end) - half <= 30 else "ours" if mx is not None and abs(mx - x) - half <= 30 else "later"
        out["free"] = any(not v and not n.startswith("linger") for n, v in k["others"])
        out["turn"] = k["turn"]
    elif "ground" in k["name"] or k["name"].startswith("hold"):
        out["place"] = "ground"
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--side", type=Path, required=True)
    p.add_argument("--cell", default="swamp")
    p.add_argument("--seeds", type=D.seeds_of, default="1-12")
    p.add_argument("--tune", nargs="*", default=[])
    p.add_argument("--name", default="base")
    a = p.parse_args()
    import os
    sys.path.insert(0, str(a.side))
    os.environ["PYTHONPATH"] = str(HERE)
    from neuro.sim.experiment import pool
    tune, got, s = {k: json.loads(v) for k, _, v in (x.partition("=") for x in a.tune)}, [], D.CELLS[a.cell]
    pool([(a.cell, f"why {n}", {**s, "player": {"name": "brain", "options": {**s["player"]["options"], "tune": tune}}, "seed": n, "seconds": 600.0}) for n in a.seeds], lambda _, r: got.append(r), "mv4d_why", a.side)
    m, T = sum(r["minutes"] for r in got), [x for r in got for x in r["touches"]]
    (D.OUT / f"why_{a.name}_{a.cell}.json").write_text(json.dumps(got), encoding="utf-8")
    say = lambda head, c: print(f"{head}: " + ", ".join(f"{k} {v / m:.2f}" for k, v in c.most_common()))     # noqa: E731
    print(f"== {a.name}, {a.cell}: {len(got)} runs, {len(T) / m:.2f} touches a minute, hits {sum(x['hit'] for x in T) / m:.2f}; by a mob that follows us {sum(x['follows'] for x in T) / len(T):.0%}")
    say("where", Counter(x["place"] for x in T))
    S = [x for x in T if x["place"].startswith("shot")]
    say("the jump-shots", Counter(f"{x['place'][6:]}{', priced' if x['touch'] else ''}" for x in S))
    say("not priced, why", Counter(x["why"] for x in S if not x["touch"]))
    say("... in the flight", Counter(x["why"] for x in S if not x["touch"] and x["place"] == "shot, flight"))
    say("not priced, turning", Counter(f"{x['why']}, turn {x['turn']}" for x in S if not x["touch"]))
    say("priced, a move or shot without on offer", Counter(str(x.get("free")) for x in S if x["touch"]))


if __name__ == "__main__":
    main()
