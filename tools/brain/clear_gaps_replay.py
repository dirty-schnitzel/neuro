"""A STORED SIMULATED HUNT PLAYED AGAIN FROM ITS KEYS, for what its pickle did not keep: where every mob was on every look (30 a second), its HP, our speed, facing and swing. No brain and no
Motor are loaded and nothing is decided: the stored keys go into the world at their stored times ("same seed, same settings, same keys: the same run", neuro/sim/world.py). It says how many of the
stored events came out the same; a run whose events differ is not written.

    python tools/brain/clear_gaps_replay.py user | 1-40        (one process, about 15 s a hunt; waits while a live hunt is on)
-> OUT\\replay\\<name>.pkl: {"events", "looks", "keys", "lines", "facts" as stored; "us": [(vx, facing, swing_until, action, x, y, place, floor stood on last)], "mobs": a list a look of (id, x, y, node, v, hp, doomed, mask)}
`doomed`: its HP are gone by the casts under way. `mask`: could a throw reach it if its key were taken at this look, by the world's own test (the star's band, the lip, a floor between): bits
1 / 2 from where our feet are, to the left / the right; 4 / 8 with our feet 15-75 px higher somewhere (a jump-shot from here, straight up)."""
import ctypes
import json
import pickle
import sys
import time
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\gaps")
SIDE = OUT.parent / "sides" / "9870de023747"                # (the frozen copy of commit 32a7f6ae: the engine and the brain the stored runs were made with)
FROM = Path(r"F:\dev\maple-corpus\work\sim\likeness_swamp")
sys.path[:0] = [str(SIDE)]
sys.path.append(str(HERE))


def again(name: str) -> None:
    from clear_runs import hunt_on
    from types import SimpleNamespace

    from neuro.sim import rules as R
    from neuro.sim.settings import Character, Settings
    from neuro.sim.world import DYING, World
    while (h := hunt_on()) is not None:
        print("a live hunt is on, waiting:", h, flush=True)
        time.sleep(30)
    d = pickle.load(open(FROM / ("user.pkl" if name == "user" else f"runs/as_is_{name}.pkl"), "rb"))
    w = World(Settings(map=10003111, character=Character("recorded/Beeperz-2026-12-27"), seed=1 if name == "user" else int(name)))

    def mask(t: float) -> list:
        b, real, out = w.body_now(), w.body, []
        for m in w.mobs.values():
            if m.phase == DYING:
                continue
            x, y, bits = w.x(m, t), w.y(m, t), 0
            if abs(x - b.x) < 460 and abs(y - b.y) < 260 and w.node in w.map.terrain.floors:
                body = w._body(m, t)
                try:
                    for up in (0.0, 15.0, 30.0, 45.0, 60.0, 75.0):
                        w.body = SimpleNamespace(x=b.x, y=b.y - up)
                        for side, bit in ((-1, 1), (1, 2)):
                            if up and bits & bit * 4:
                                continue
                            if R.in_band((x - b.x) * side, body, y - b.y + up, side, w.now.band) and not w._behind_lip(m, t) and not w._behind_floor(m, t, y + body[1]):
                                bits |= bit * 4 if up else bit
                finally:
                    w.body = real
            out.append((m.id, round(x, 1), round(y, 1), m.node, round(m.v, 1), m.hp, w._doomed(m), bits))
        return out
    keys, k, us, mobs, t0 = d["keys"], 0, [], [], time.perf_counter()
    for q in d["looks"]:
        t = q[0]
        while k < len(keys) and keys[k][0] <= t:
            w.key(*keys[k])
            k += 1
        w.run(t)
        w.t = max(w.t, t)
        s = w.state()
        b = w.body_now()
        us.append((float(b.vx), int(w.facing), float(w.swing_until), str(s.us.action), float(b.x), float(b.y), s.us.place, int(w.node)))
        mobs.append(mask(t))
    a, b = [json.dumps(list(e), default=float) for e in d["events"]], [json.dumps([e.what, *e], default=float) for e in w.events]
    same = sum(x == y for x, y in zip(a, b))
    first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    print(f"{name}: {len(a)} stored events, {len(b)} played, the first {first} the same{'' if first >= len(a) - 5 else ' STORED ' + a[first] + ' PLAYED ' + b[first]}; "
          f"look places off {max(abs(q[1] - u[4]) + abs(q[2] - u[5]) for q, u in zip(d['looks'], us)):.2f} px at most; {time.perf_counter() - t0:.0f} s", flush=True)
    if first < len(a) - 5:
        return
    (OUT / "replay").mkdir(parents=True, exist_ok=True)
    pickle.dump({**d, "us": us, "mobs": mobs}, open(OUT / "replay" / f"{name}.pkl", "wb"), 4)
    del same


if __name__ == "__main__":
    for a in sys.argv[1:]:
        lo, _, hi = a.partition("-")
        for n in [a] if a == "user" else range(int(lo), int(hi or lo) + 1):
            again(str(n))
