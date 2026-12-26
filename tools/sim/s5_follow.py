"""PLAN-simulator STEP 5, GATE (b): HOW A MOB FOLLOWS AFTER A HIT, the engine's own mobs (neuro/sim/world.py `_follow`) in h_rule.py's comparison: each stretch after a hit of ours is
played again, the mob from where its hit pose ended, OUR REAL PATH imposed. Kept replays only: no game, no GPU; idle priority. Outputs: simulator-plan/s5/follow/.

    python tools/sim/s5_follow.py grade [--first 0] [--draws 8]     on the 11 recordings the rule was measured on (h_segs.MAIN): the gate's row
    python tools/sim/s5_follow.py fresh [--draws 20]                on recordings it was not measured on: REF, K1 (Beeperz, Line 1), H2 (the bot's hunt, Neuralz on Henesys Hunting Ground II)

THE GATE: walking to our side 4-8 s after a hit on one floor 0.80-0.96 (the recordings 0.88); the median distance from the real mob after 4 s at most 35 px (today's rule 88)."""
import argparse
import ctypes
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import h_lib  # noqa: E402
import h_rule  # noqa: E402
import h_segs  # noqa: E402
from neuro.sim import world as W  # noqa: E402
from neuro.sim.luck import Luck  # noqa: E402
from neuro.sim.settings import Character, Factors, Settings  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s5\follow")
FRESH = {"REF": "20261210_103325_2#0", "K1": "20261222_163004_card#0", "H2": "20261224_094232_card#0"}
OURS = {"H2": Path(r"F:\dev\maple-corpus\work\simulator-plan\c\casts_H2.pkl")}
HOLD = W.R.HELD_S - W.R.KNOCK_S


class Fed(W.World):
    """A world with one mob and our body where the recording had it."""
    kinds_: dict = {}

    def _move(self, t):
        self._t, self._copy = t, None
        self.body.x = self.me

    def play(self, s, seed: int) -> np.ndarray:
        """The mob's x at the stretch's frames."""
        self.reset(0)
        self.luck = Luck(seed)
        self._todo.clear()
        self.events.clear()
        self.safe_until, self.me = math.inf, float(s.mx[0])
        k = Fed.kinds_.get(s.kind)
        if k is None:
            k = Fed.kinds_[s.kind] = W.Kind(s.kind, json.loads((W.ASSETS / "mobs" / str(s.kind) / "mob.json").read_text(encoding="utf-8")), Factors(), self.settings.mobs.hop)
        self.kinds = {s.kind: k}
        self._birth((float(s.x[0]), 0.0, s.kind, self.start), 0.0)
        m = next(iter(self.mobs.values()))
        lo, hi = (float(v) for v in s.ends)
        m.lo, m.hi = (lo + 20, hi - 20) if hi - lo > 60 else ((lo + hi) / 2,) * 2
        m.lo, m.hi = min(m.lo, float(s.x[0])), max(m.hi, float(s.x[0]))
        m.x, m.since, m.v, m.phase, m.until = float(s.x[0]), -HOLD, 0.0, W.HELD, 0.0
        self._after_us(m, -W.R.HELD_S)
        out, away = np.empty(len(s.tau)), -10 ** 6
        for i, t in enumerate(s.tau):
            self.me, self.node = float(s.mx[i]), m.node if s.same[i] else away
            self.run(float(t))
            out[i] = self.x(m, float(t))
        return out


WORLD: list = []


class Engine:
    """h_rule.compare's third rule: it only carries the name."""


def play(cls, s, seed):
    if cls is not Engine:
        return PLAY(cls, s, seed)
    if not WORLD:
        WORLD.append(Fed(Settings(10003061, Character("recorded/Beeperz-2026-12-22"), fill=0)))
    return WORLD[0].play(s, seed)


PLAY = h_rule.play


def stretches(names) -> list:
    S = h_segs.allsegs(names)
    return [s for s in S if s.dur >= 1 and np.isfinite(s.ends[0]) and not (h_segs.NAMES[s.kind][2] and len(set(s.fl[s.fl > 0].tolist())) > 1)]        # (h_rule.py's own choice)


def read(name: str):
    """A recording h_lib.py does not know, prepared by its own code, kept in OUR folder."""
    import pickle
    f = OUT / f"data_{name}.pkl"
    if f.exists():
        return h_lib.NS(**pickle.loads(f.read_bytes()))
    h_lib.CAPS[name], keep, s2 = FRESH[name], h_lib.OUT, h_lib.S2
    h_lib.OUT = OUT
    if name in OURS:                            # (its casts lie elsewhere under the same name)
        h_lib.S2 = OURS[name].parent
    try:
        return h_lib.NS(**h_lib.build(name))
    finally:
        h_lib.OUT, h_lib.S2 = keep, s2


def compare(S, draws: int, first: int) -> dict:
    """h_rule.compare with the engine beside `Today` and `New` (the prototype)."""
    h_rule.play = lambda c, s, seed: play(Engine if c is h_rule.New else c, s, seed + 7919 * first)
    try:
        out, share, _ = h_rule.compare(S, draws)
    finally:
        h_rule.play = PLAY
    return {"at": out, "to our side": share}


def show(name: str, S: list, r: dict) -> None:
    print(f"== {name}: {len(S)} stretches")
    for z, q in r["at"].items():
        print(f"  after {z:2d} s, n {q['n']:4d}: from the real mob, median / p90 px: today {q['Today']['off_real_p50_90']}, engine {q['New']['off_real_p50_90']}; our distance p10-50-90: real "
              f"{q['real'][0]}-{q['real'][2]}-{q['real'][4]}, engine {q['New']['dx'][0]}-{q['New']['dx'][2]}-{q['New']['dx'][4]} (KS {q['New']['ks']}, today {q['Today']['ks']})")
    print("  walking to our side, by s after the hit:", {("engine" if k == "New" else k): v for k, v in r["to our side"].items()}, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["grade", "fresh"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--draws", type=int, default=8)
    a = ap.parse_args()
    h_lib.idle()
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    if a.what == "grade":
        S = stretches(h_segs.MAIN)
        sets = {"all": S, "on our floor throughout": [s for s in S if s.same.all()], "we left its floor": [s for s in S if not s.same.all()]}
    else:
        load = h_segs.load
        h_segs.load = lambda c: read(c) if c in FRESH else load(c)
        sets = {c: stretches([c]) for c in FRESH}
        sets["the three"] = sum(sets.values(), [])
    for name, q in sets.items():
        if q:
            out[name] = compare(q, a.draws, a.first)
            show(name, q, out[name])
    if a.what == "grade":
        share, off = out["on our floor throughout"]["to our side"]["New"]["4-8"], out["all"]["at"][4]["New"]["off_real_p50_90"][0]
        print(f"THE GATE: to our side 4-8 s after the hit, on our floor throughout, {share} (0.80-0.96) {'met' if 0.80 <= share <= 0.96 else 'MISSED'}; from the real mob after 4 s {off} px (at most 35) {'met' if off <= 35 else 'MISSED'}")
    (OUT / f"{a.what}_{a.first}.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
