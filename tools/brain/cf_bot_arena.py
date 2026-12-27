"""TODAY'S CODE at the touch price of MV-4 (1.376 s) against the one the live hunts of 2026-12-26 ran with (4.8 s), nothing else changed: where the travelling jump-shots land, on
the one-floor arena (tests/arena.py; its three characters as in arena_gate.py). The share of the landings with the feet under 30 px from a mob that is still alive 0.95 s after the
cast's key, the touches and hits. One process, idle priority, no GPU, no game.

    python tools/brain/cf_bot_arena.py [seconds] [seeds]      -> careful/bot/arena.json
"""
import ctypes
import json
import sys
import time
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "brain"), str(ROOT), str(ROOT / "tests")]
import numpy as np
import arena_gate as AG

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\bot")


def one(who, seed, seconds, ts, tau):
    ar = AG.WHO[who](seed=seed)
    c = ar.brain.combat
    c.st = dict(c.st, touch_s=ts)
    st = ar.brain.style
    object.__setattr__(st, "choice", {**st.choice, "combat": {**st.choice["combat"], "tau_s": tau}})
    snaps, dead = [], {}
    old = ar._world

    def world(until):
        old(until)
        snaps.append((ar.wt, float(ar.sim.b.x), [(m["id"], m["x"], m["half"], m["state"]) for m in ar.mobs]))
        for m in ar.mobs:
            if m["state"] == "dying":
                dead.setdefault(m["id"], ar.wt)
    ar._world = world
    ar.run(seconds)
    T = np.array([s[0] for s in snaps])
    ct = np.array([x["t"] for x in ar.casts])
    land = np.array([x["t"] for x in ar.landings])
    n = near = tn = tall = 0
    tt = np.array([t for t, _ in ar.touches])
    for t in ct:
        k = np.searchsorted(land, t + 0.1)
        if k >= len(land) or land[k] - t > 0.75:
            continue
        i0, i1 = np.searchsorted(T, t - 0.05), min(len(T) - 1, np.searchsorted(T, land[k]))
        i0 = max(0, i0)
        if abs(snaps[i1][1] - snaps[i0][1]) < 0.35 * float(ar.reg["us.hop_px"]):
            continue
        n += 1
        g = min((max(0.0, abs(m[1] - snaps[i1][1]) - m[2]) for m in snaps[i1][2] if m[3] != "dying" and dead.get(m[0], 1e9) > t + 0.95), default=999)
        near += g < 30
        touched = bool(((tt > t + 0.05) & (tt < land[k] + 0.3)).any())
        tn += touched and g < 30
        tall += touched
    return dict(who=who, seed=seed, ts=ts, tau=tau, casts=len(ct), travelling=n, near=int(near), touched_near=int(tn), touched=int(tall), touches=len(tt), hits=ar.hits_taken, kills=ar.kills, stop=ar.stop, s=ar.seconds)


def main():
    seconds, seeds = float(sys.argv[1]), int(sys.argv[2])
    R = []
    t0 = time.time()
    for who in AG.WHO:
        for ts, tau in ((1.3762, 2.9469), (4.8, 2.9469), (4.8, 4.0)):
            for seed in range(1, seeds + 1):
                R.append(one(who, seed, seconds, ts, tau))
            v = [r for r in R if r["who"] == who and r["ts"] == ts and r["tau"] == tau]
            S = lambda k: sum(r[k] for r in v)  # noqa: E731
            sh = [r["near"] / max(1, r["travelling"]) for r in v]
            print(f"{who:16} touch {ts} tau {v[0]['tau']:.2f}: casts {S('casts')}, travelling {S('travelling')} ({S('travelling') / S('casts'):.0%}), landing under 30 px of a surviving mob {S('near')} = {S('near') / S('travelling'):.1%} (runs {min(sh):.0%}-{max(sh):.0%}); touches in / just after them {S('touched')}"
                  f"; all touches {S('touches')} = {S('touches') / S('kills'):.3f} a kill; hits {S('hits')} = {S('hits') / S('s') * 3600:.0f}/h; kills {S('kills') / S('s') * 60:.1f}/min   [{time.time() - t0:.0f} s]", flush=True)
    (OUT / "arena.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
