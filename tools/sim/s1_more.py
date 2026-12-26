"""PLAN-simulator step 1, beside the gate: what the prototype world lacked, the new world against today's - buffs cast in the run, the floor taken away, flying mobs.

    python tools/sim/s1_more.py CELL [--seeds 40] [--first 0] [--seconds 300]       w_same's made-up player in both worlds -> s1/more_CELL_FIRST.jsonl, and the table

CELL: FLY = Neuralz on Ant Tunnel's 10005064 (35 of 51 points hold flying kinds); BUFF = Beeperz on Line 1 with no buff at the start, the player presses his buffs' keys now and
then; DROP = Neuralz on HHG2, the floor taken away every 10 s. `buffs`, `drops`: how many there were; `walked`: px our x moved, summed look by look (what the speed does)."""
import argparse
import json
from collections import Counter

import numpy as np

import s1_gate as S
from b_speed import CELLS
from neuro.sim.settings import Character, Drops, Settings
from neuro.sim.world import World

MORE = {"FLY": ("Neuralz", dict(map_id=10005064)), "BUFF": ("recorded/Beeperz-2026-12-22", dict(map_id=10003061, live_buffs=True)), "DROP": ("Neuralz", dict(map_id=10001011, cap=13, drops=10.0))}
NAMES = S.GATED + ("exp", "view", "buffs", "drops", "walked")


class Old(S.Old):
    def run(self, t):
        f = self.f
        f._world(t)
        if f.buffs is not None:                                 # (what `Floors.tick` does at each look)
            f.buffs.update(f.wt)
            f._body()

    def numbers(self):
        return dict(super().numbers(), buffs=len(self.f.buff_casts), drops=len(self.f.dropped))


class New(S.New):
    def __init__(self, cell, seed):
        who, kw = MORE[cell]
        s = Settings(kw["map_id"], Character(who), fill=kw.get("cap"), drops=Drops(kw.get("drops")))
        S.New.worlds.setdefault((cell, "sim"), World(s))
        super().__init__(cell, seed)

    def numbers(self):
        c = Counter(e.what for e in self.w.events)
        return dict(super().numbers(), buffs=sum(e.what == "buff" and e.until is not None for e in self.w.events), drops=c["drop"])


class Player(S.Player):
    """... who presses a buff's key now and then, 60 ms long."""
    def __init__(self, seed, buffs):
        super().__init__(seed)
        self.buffs, self.on = buffs, None

    def keys(self, t, look, holds):
        out = super().keys(t, look, holds)
        if self.on and t > self.on[1]:
            out, self.on = [(self.on[0], False), *out], None
        elif self.buffs and not self.on and self.r.random() < 0.02:
            self.on = f"buff:{self.r.choice(self.buffs)}", t + 0.06
            out = [(self.on[0], True), *out]
        return out


def one(cell, name, seed, seconds):
    ws = seed * 100 + (0 if name == "floors" else 200000)
    w = Old(cell, ws) if name == "floors" else New(cell, ws)
    p, place, view, fell, walked, was = Player(seed, ["Haste", "Claw Booster"] if cell == "BUFF" else []), Counter(), [], None, 0.0, None
    try:
        for n in range(1, int(seconds * 30) + 1):
            t = n / 30
            w.run(t)
            look = w.look()
            walked, was = walked + (0 if was is None else abs(look[0] - was)), look[0]
            if n % 30 == 0:
                view.append(w.in_view())
            place[look[2]] += 1
            for key in p.keys(t, look, True):
                w.key(t, *key)
    except RuntimeError as e:
        fell = str(e)
    return dict(w.numbers(), view=float(np.mean(view)), walked=walked, fell=fell, place={k: round(v / sum(place.values()), 4) for k, v in place.items()})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cell", choices=MORE)
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--seconds", type=float, default=300.0)
    a = ap.parse_args()
    S.idle()
    CELLS[a.cell] = MORE[a.cell]
    S.NAMES, wait, rows = NAMES, S.Free(), {"floors": {}, "sim": {}}
    with open(S.OUT / f"more_{a.cell}_{a.first}.jsonl", "w", encoding="utf-8") as f:
        for seed in range(a.first + 1, a.first + a.seeds + 1):
            for name in rows:
                wait()
                rows[name][seed, 0] = r = one(a.cell, name, seed, a.seconds)
                f.write(json.dumps({"world": name, "seed": seed, **r}) + "\n")
                f.flush()
    r = S.compare(rows["floors"], rows["sim"])
    print(a.cell, r["runs"], "runs", " | ".join(f"{q} {r[q]['today']} -> {r[q]['new']} ({r[q]['diff']:+} +- {r[q]['se']}, {r[q]['z']:+})" for q in NAMES), "| fell", r["fell"], r["place"], flush=True)


if __name__ == "__main__":
    main()
