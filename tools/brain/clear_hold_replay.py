"""THE STORED HUNTS OF A BATCH PLAYED AGAIN FROM THEIR KEYS (clear_gaps_replay.py, for any batch of clear_runs.py): where every mob was on every look, its HP, our speed and facing. No brain, no
Motor: nothing is decided. A run whose events differ from the stored ones is not written.

    python tools/brain/clear_hold_replay.py 10003111_Beeperz_996 1-40 [arm]      -> OUT\\replay\\<batch>\\<n>.pkl, the shape of clear_gaps_replay's (clear_gaps_lib.sim reads it)

One process, about 13 s a hunt; waits while a live hunt is on."""
import ctypes
import json
import pickle
import sys
import time
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
CLEAR = Path(r"F:\dev\maple-corpus\work\movement-plan\clear")
OUT = CLEAR / "hold"


def side_of(batch: str, arm: str) -> Path:
    return CLEAR / "sides" / json.loads((CLEAR / "batches" / batch / "arms.json").read_text(encoding="utf-8"))[arm]["side"]


def again(batch: str, n: int, arm: str) -> None:
    from types import SimpleNamespace

    from clear_runs import hunt_on
    from neuro.sim import rules as R
    from neuro.sim.settings import Settings
    from neuro.sim.world import DYING, World
    to = OUT / "replay" / batch / f"{n}.pkl"
    src = CLEAR / "batches" / batch / "runs" / f"{arm}_{n}.pkl"
    if to.exists() or not src.exists():
        return
    while (h := hunt_on()) is not None:
        print("a live hunt is on, waiting:", h, flush=True)
        time.sleep(30)
    d, t0 = pickle.load(open(src, "rb")), time.perf_counter()
    w = World(Settings.from_dict(d["settings"]))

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
    keys, k, us, mobs = d["keys"], 0, [], []
    for q in d["looks"]:
        t = q[0]
        while k < len(keys) and keys[k][0] <= t:
            w.key(*keys[k])
            k += 1
        w.run(t)
        w.t = max(w.t, t)
        s, b = w.state(), w.body_now()
        us.append((float(b.vx), int(w.facing), float(w.swing_until), str(s.us.action), float(b.x), float(b.y), s.us.place, int(w.node)))
        mobs.append(mask(t))
    a, b = [json.dumps(list(e), default=float) for e in d["events"]], [json.dumps([e.what, *e], default=float) for e in w.events]
    first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    print(f"{n}: {len(a)} stored events, {len(b)} played, the first {first} the same; {time.perf_counter() - t0:.0f} s", flush=True)
    if first < len(a) - 5:
        return
    to.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump({**d, "us": us, "mobs": mobs}, open(to, "wb"), 4)


if __name__ == "__main__":
    batch, seeds, arm = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "base"
    sys.path[:0] = [str(side_of(batch, arm))]
    sys.path.append(str(HERE))
    import neuro
    assert Path(neuro.__file__).is_relative_to(side_of(batch, arm))
    lo, _, hi = seeds.partition("-")
    for n in range(int(lo), int(hi or lo) + 1):
        again(batch, n, arm)
