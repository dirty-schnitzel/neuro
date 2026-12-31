"""WHAT MAKES A MOVE FAIL LIVE AND NOT IN THE ENGINE (PLAN-simulator, the repair 7b, C). Kept replays and the hunts' own files: no game, no GPU; idle priority.

    python tools/sim/s7b_moves.py jumps [CAPTURE ...]       a jump key -> the take-off, by the parabola of every level jump (nav/body.Delay): how far one jump is from its recording's median
    python tools/sim/s7b_moves.py drops [CAPTURE ...]       the same for a drop (down + jump), by the hop it begins with, and how far a walk still goes in it
    python tools/sim/s7b_moves.py drift [CAPTURE ...]       flights with no sideways speed (drops; jumps from a stand) with a walk key down all the way: how fast the body goes sideways all the same
    python tools/sim/s7b_moves.py stand [CAPTURE ...]       up pressed on the ground near a rope: how far off it was when the key took effect, and whether it was taken
    python tools/sim/s7b_moves.py hunts                     every move of the bot in the live hunts a and b that its log tells (MV-3's record), and of the engine's runs: foretold against seen"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
CAPS = ("REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3", "N5", "JJ2", "H2")
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7b")


def recs(names):
    import c_windows as W
    W.k_.SetPriorityClass(W.ctypes.c_void_p(W.k_.GetCurrentProcess()), 0x40)
    for cap in names or CAPS:
        yield cap, W.RB.Rec(cap, W.Rules())


def down_at(r, role: str, t: float) -> bool:
    """Is the key down at t (the recording's key clock)? r.log.by: when it went down and up, turn about."""
    e = [x for x in r.log.by.get(role, ()) if x[0] <= t]
    return bool(e) and bool(e[-1][1])


def told(v, what: str) -> None:
    v = np.array(v, float)
    print(f"    {what}: n {len(v)}" + ("" if not len(v) else "  p2 / 10 / 25 / 50 / 75 / 90 / 98  " + " ".join(f"{x:+.1f}" for x in np.percentile(v, (2, 10, 25, 50, 75, 90, 98)))), flush=True)


def jumps(a) -> None:
    from neuro.nav.body import Delay
    every = []
    for cap, r in recs(a.names):
        d, v = Delay(0.0), []
        for t, on in r.log.by.get("jump", ()):
            if on:
                i, j = np.searchsorted(r.T, (t - 0.1, t + 1.1))
                got = d.jump(t, [(float(r.T[k]), float(r.x[k]), float(r.y[k]), int(r.place[k]), int(r.node[k])) for k in range(i, j) if r.place[k] >= 0])
                if got is not None:
                    v.append(got)
        v = 1000 * (np.array(v) - np.median(v))
        every.append(v)
        told(v, f"{cap}, ms from its median")
    told(np.concatenate(every), "all, ms")


def drift(a) -> None:
    from neuro.nav.body import AIR, STAND
    for held in (True, False):
        rows = {"a drop": [], "a jump from a stand": []}
        for cap, r in recs(a.names):
            T, lag = r.T, r.lag
            i = 1
            while i < len(T):
                if not (r.place[i] == AIR and r.place[i - 1] == STAND):
                    i += 1
                    continue
                j = i
                while j < len(T) and r.place[j] == AIR:
                    j += 1
                ok = j < len(T) and r.place[j] == STAND and 0.35 < T[j] - T[i] < 1.5 and np.isfinite(r.x[i - 1:j + 1]).all() and np.diff(T[i - 1:j + 1]).max() < 0.05
                if ok:
                    a0, b0 = T[i] + 0.05, T[j] - 0.03
                    ts = np.arange(a0 - lag - 0.05, b0 - lag, 0.02)
                    way = 1 if all(down_at(r, "right", t) and not down_at(r, "left", t) for t in ts) else -1 if all(down_at(r, "left", t) and not down_at(r, "right", t) for t in ts) else 0
                    none = not any(down_at(r, "right", t) or down_at(r, "left", t) for t in ts)
                    k = (T >= a0) & (T <= b0)
                    if (way if held else none) and k.sum() >= 8:
                        v, e = np.polyfit(T[k], r.x[k], 1)[0], np.abs(np.diff(r.x[k])).max()
                        if abs(v) < 40 and e < 4:                                    # (no jump with speed, no throw)
                            what = "a drop" if r.y[j] > r.y[i - 1] + 25 and any(down_at(r, "down", t) for t in ts[:3]) else "a jump from a stand"
                            rows[what].append(v * (way or 1))
                i = j
        print("a walk key down all the way" if held else "no walk key down")
        for what, v in rows.items():
            told(v, what + ", px/s the key's way")


def drops(a) -> None:
    from neuro.nav.body import AIR, STAND
    late, slid, by = [], [], {}
    for cap, r in recs(a.names):
        T, g, v0 = r.T, r.gravity, np.sqrt(2 * r.gravity * r.cfg.drop_hop_px)
        mine = []
        for t, on in r.log.by.get("jump", ()):
            if not on or not down_at(r, "down", t + 0.01):
                continue
            i = int(np.searchsorted(T, t + r.lag - 0.05))
            j = next((k for k in range(i, min(len(T) - 1, i + 15)) if r.place[k] == AIR and r.place[k - 1] == STAND), None)
            if j is None or j < 8:
                continue
            k = np.arange(j - 6, j + 16)
            if k[-1] >= len(T) or not np.isfinite(r.x[k]).all() or np.diff(T[k]).max() > 0.05 or r.y[k[-1]] < r.y[j - 1] + 12 or (r.place[k[7:]] != AIR).any():
                continue
            floor = float(np.median(r.y[j - 6:j]))
            y = lambda t0: floor - np.where(T[k] > t0, v0 * (T[k] - t0) - g * (T[k] - t0) ** 2 / 2, 0.0)                     # noqa: E731
            err, t0 = min((float(np.sqrt(np.mean((y(q) - r.y[k]) ** 2))), float(q)) for q in np.arange(T[j] - 0.06, T[j] + 0.03, 0.001))
            if err > 1.5:
                continue
            before = (T >= t0 - 0.12) & (T <= t0 - 0.02)
            speed = float(np.polyfit(T[before], r.x[before], 1)[0]) if before.sum() > 2 else 0.0
            mine.append((1000 * (t0 - t - r.lag), speed))
            if abs(speed) > 80:
                w = np.sign(speed)
                e = (T >= t0 + 0.05) & (T <= t0 + 0.12)
                slid.append((float(np.mean(r.x[e])) - float(np.interp(t + r.lag, T, r.x)) - w * 0.085 * 8.9) * w)
        late += mine
        by[cap] = [m[0] for m in mine]
        told(by[cap], f"{cap}: down + jump -> off the floor, ms after the key and the recording's own delay of a jump")
    told([x for x, _ in late], "all, ms")
    told([x for x, v in late if abs(v) > 80], "... walking, ms")
    told([x for x, v in late if abs(v) < 20], "... standing, ms")
    told(slid, "walking: how far he still goes after that delay, px")


def stand(a) -> None:
    from neuro.nav.body import ROPE, STAND
    rows = []
    for cap, r in recs(a.names):
        T, c = r.T, r.cfg
        for t, on in r.log.by.get("up", ()):
            if not on or not down_at(r, "up", t + 0.08):
                continue
            k = int(np.searchsorted(T, t + r.lag, "right")) - 1
            if k < 3 or k + 20 >= len(T) or r.place[k] != STAND or not np.isfinite(r.x[k - 3:k + 1]).all() or down_at(r, "jump", t + 0.1) or down_at(r, "jump", t - 0.05):
                continue
            y = r.y[k] - r.off
            for q in r.map.ropes:
                d = q.x - r.x[k]
                if abs(d) < 45 and q.top <= y - c.rope_up_px <= q.bottom and y > q.top + 6:
                    v = (r.x[k] - r.x[k - 3]) / (T[k] - T[k - 3])
                    rows.append((cap, round(t, 2), abs(d), v * (1 if d >= 0 else -1), bool(np.any(r.place[k:k + 12] == ROPE))))
    v = np.array([(d, s, ok) for _, _, d, s, ok in rows], float)
    print(f"up on the ground within 45 px of a rope: {len(v)}; taken within 0.2 s, by how far off it was when the key took effect")
    for what, k in (("to it, or standing", v[:, 1] > -20), ("walking away from it", v[:, 1] <= -20)):
        print("    " + what + ": " + "  ".join(f"{lo}-{hi} px {int(v[k & (v[:, 0] >= lo) & (v[:, 0] < hi), 2].sum())}/{int((k & (v[:, 0] >= lo) & (v[:, 0] < hi)).sum())}" for lo, hi in ((0, 6), (6, 10), (10, 14), (14, 16), (16, 18), (18, 20), (20, 22), (22, 24), (24, 28), (28, 45))))


def hunts(a) -> None:
    import pickle

    import s7b_live as V
    for name in ("a", "b"):
        for who, hs in (("live", [V.live(name)]), ("the engine", [pickle.loads(p.read_bytes()) for p in sorted((OUT / f"runs_{name}{a.tag}").glob("*.pkl"))])):
            rows, minutes = {}, 0.0
            for h in hs:
                T = np.array(h.T)
                minutes += (T[-1] - T[0]) / 60

                def at(t, h=h, T=T):
                    i = int(np.searchsorted(T, t, "right")) - 1
                    p, q = h.tag[i], h.tag[min(len(T) - 1, i + 1)]
                    if p is None or q is None or not 0 < T[min(len(T) - 1, i + 1)] - T[i] < 0.05:
                        return None
                    w = (t - T[i]) / (T[i + 1] - T[i])
                    return p[0] + w * (q[0] - p[0])
                for _, m in h.moves:
                    i, j = np.searchsorted(T, (m["key"] - 0.3, m["over"] + 0.6))
                    hp = [x for x in h.hp[i:j] if x is not None]
                    q = rows.setdefault(m["kind"], [0, 0, 0, []])
                    q[0] += 1
                    q[1] += not m["ok"]
                    if any(x > y for x, y in zip(hp, hp[1:])):
                        q[2] += not m["ok"]
                    elif m["kind"] in ("jump", "drop") and abs(m["v"]) > 60 and (x := at(m["said"][4] - 0.05)) is not None:
                        q[3].append((x + (m["v"] * 0.05 if m["kind"] == "jump" else 0.0) - m["said"][2]) * np.sign(m["v"]))
            bad = sum(q[1] for q in rows.values())
            print(f"hunt {name}, {who}: {sum(q[0] for q in rows.values())} moves in {minutes:.0f} minutes, {bad} failed = {10 * bad / max(1e-9, minutes):.2f} in 10 minutes")
            for k, (n, bad, hurt, v) in rows.items():
                print(f"    {k:5s} {n:4d}, failed {bad}, {hurt} of them with a fall of our HP")
                if v:
                    told(v, "      where it comes down less the foretold, px the way it goes")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["jumps", "drops", "drift", "stand", "hunts"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--tag", default="", help="of the engine's runs (s7b_casts.py runs): runs_<hunt><tag>")
    a = ap.parse_args()
    {"jumps": jumps, "drops": drops, "drift": drift, "stand": stand, "hunts": hunts}[a.what](a)


if __name__ == "__main__":
    main()
