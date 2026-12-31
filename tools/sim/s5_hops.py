"""PLAN-simulator STEP 5: HOW OFTEN MOBS HOP, on the recordings and in the engine: hops a minute of a living mob in view that no star of ours has touched, and the time from one hop's start
to the next. Kept replays only: no game, no GPU; idle priority.

    python tools/sim/s5_hops.py [CAPTURE ...]          -> by kind; simulator-plan/s5/hops.json
    python tools/sim/s5_hops.py motion [CAPTURE ...]   how the mobs we have not hit go about, recorded and in the engine: walking, turning, stopping, how far they get

A hop on a recording: the mob's feet more than UP px over its own floor's line, up and down again within a second; the floor from the track. In the engine: its phase. The engine's map and
fill are the recording's, nobody plays, two hours."""
import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import c_windows as W  # noqa: E402
from neuro.sim import world as SW  # noqa: E402
from neuro.sim.settings import Character, Settings  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s5")
UP, HIT_S = 30.0, 1.0


def recorded(cap: str) -> dict:
    """{kind: [seconds watched, hops, [gaps], [hops' lengths], [heights]]}"""
    tape, out = W.Tape(cap), {}
    floors = SW.map_of(tape.map_id).terrain.floors
    for v in tape.tr.values():
        hits = [c["t"] for c in tape.blow.get(v.id, ())]
        until = min(hits) if hits else np.inf                                   # (unhit only)
        T, up = tape.T[v.f], np.full(len(v.f), np.nan)
        for k in range(len(v.f)):
            f = floors.get(int(v.n[k]))
            if f is not None and v.live[k] and T[k] < until and f.left - 5 <= v.x[k] <= f.right + 5:
                up[k] = f.y(min(max(v.x[k], f.left), f.right)) - v.y[k]
        ok = np.isfinite(up)
        if ok.sum() < 30:
            continue
        r = out.setdefault(v.kind, [0.0, 0, [], [], []])
        d = np.diff(T)
        r[0] += float(d[ok[1:] & ok[:-1] & (d < 0.1)].sum())
        high, last, k = ok & (up > UP), None, 0
        while k < len(high):
            if not high[k]:
                k += 1
                continue
            a = k
            while k < len(high) and high[k]:
                k += 1
            if k < len(high) and T[k] - T[a] < 1.0 and (a > 0 and ok[a - 1]):
                r[1] += 1
                r[3].append(float(T[k] - T[a]))
                r[4].append(float(np.nanmax(up[a:k])))
                if last is not None and np.all(ok[last:a]) and np.all(np.diff(T[last:a]) < 0.1):
                    r[2].append(float(T[a] - T[last]))
                last = a
    return out


def goes(t: np.ndarray, x: np.ndarray, v: float, r: dict) -> None:
    """How a mob goes about: x on a grid of 0.1 s, added to r."""
    if len(x) < 60:
        return
    sp = (x[3:] - x[:-3]) / 0.3 / v
    way = np.where(np.abs(sp) > 0.35, np.sign(sp), 0)
    r["looks"] = r.get("looks", 0) + len(way)
    r["walks"] = r.get("walks", 0) + int((way != 0).sum())
    w = way[way != 0]
    r["turns"] = r.get("turns", 0) + int((w[1:] != w[:-1]).sum())
    r["stops"] = r.get("stops", 0) + int(((way[1:] == 0) & (way[:-1] != 0)).sum())
    for s in (2, 5, 10):
        r.setdefault(s, []).extend((np.abs(x[10 * s:] - x[:-10 * s]) / v)[::10].tolist())


def told(r: dict) -> dict:
    """... in numbers: the share of the time it walks, how often it turns and stops, how far it gets (s of its walk; median, p90)."""
    m = r["looks"] / 600
    return {"minutes": round(m), "walks": round(r["walks"] / r["looks"], 3), "turns a minute": round(r["turns"] / m, 1), "stops a minute": round(r["stops"] / m, 1),
            **{f"after {s} s": [round(float(q), 2) for q in np.percentile(r[s], (50, 90))] for s in (2, 5, 10)}}


def motion(caps) -> None:
    for cap in caps:
        tape, R_, E_ = W.Tape(cap), {}, {}
        files = SW.map_of(tape.map_id).files
        for v in tape.tr.values():
            hits = [c["t"] for c in tape.blow.get(v.id, ())]
            ok = v.live & (tape.T[v.f] < (min(hits) if hits else np.inf))
            T, x = tape.T[v.f][ok], v.x[ok]
            if v.kind in files and len(T) > 10:
                cut = np.flatnonzero(np.diff(T) > 0.1) + 1
                for a, b in zip([0, *cut], [*cut, len(T)]):
                    t = np.arange(T[a], T[b - 1], 0.1)
                    goes(t, np.interp(t, T[a:b], x[a:b]), SW.R.mob_speed(files[v.kind]["info"], False), R_.setdefault(v.kind, {}))
        w, X = SW.World(Settings(tape.map_id, Character("Neuralz"))), {}
        w.safe_until = 1e9
        for i in range(36000):
            w.run(i / 10)
            for m in w.mobs.values():
                X.setdefault(m.id, (m.kind, []))[1].append(w.x(m, w.t))
        for k, x in X.values():
            for a in range(0, len(x) - 60, 150):                                # (cut as short as a recording's stretches are)
                goes(None, np.array(x[a:a + 150]), k.v, E_.setdefault(k.id, {}))
        for k in sorted(R_):
            if R_[k].get("looks", 0) > 6000 and k in E_:
                print(cap, files[k]["name"], "\n   recorded", told(R_[k]), "\n   engine  ", told(E_[k]), flush=True)


def engine(map_id: int, fill: int | None, seconds: float = 7200.0) -> dict:
    s = Settings(map_id, Character("Neuralz"), fill=fill)
    s.mobs.hop = True
    w, out, was = SW.World(s), {}, {}
    w.safe_until = 1e9
    for i in range(int(seconds * 10)):
        t = i / 10
        w.run(t)
        for m in w.mobs.values():
            w.x(m, t)
            r = out.setdefault(m.kind.id, [0.0, 0, []])
            r[0] += 0.1
            if m.phase == SW.HOP and was.get(m.id) != m.since:                  # (a hop straight out of the last one too)
                if m.id in was:
                    r[2].append(m.since - was[m.id])
                r[1] += 1
                was[m.id] = m.since
    return out


def main():
    W.k_.SetPriorityClass(W.ctypes.c_void_p(W.k_.GetCurrentProcess()), 0x40)
    if sys.argv[1:2] == ["motion"]:
        return motion(sys.argv[2:] or ("REF", "K1", "K4", "N5"))
    out, done = {}, {}
    for cap in sys.argv[1:] or ("REF", "K1", "K4", "M1", "M2", "N5", "H2"):
        r = recorded(cap)
        map_id = W.Tape(cap).map_id
        e = done.setdefault(map_id, None) or engine(map_id, None)
        done[map_id] = e
        for k, (secs, n, gaps, long, high) in sorted(r.items()):
            hops = bool(SW.map_of(map_id).files.get(k, {}).get("frames", {}).get("jump"))
            if secs < 60 or k not in e:
                continue
            q = lambda v: [round(float(x), 2) for x in np.percentile(v, (10, 50, 90))] if len(v) > 9 else None       # noqa: E731
            se = np.sqrt(max(n, 1)) / secs * 60
            row = {"jump picture": hops, "minutes": round(secs / 60, 1), "hops": n, "a minute": round(n / secs * 60, 2), "+-": round(float(se), 2), "engine": round(e[k][1] / e[k][0] * 60, 2),
                   "gaps": q(gaps), "engine's": q(e[k][2]), "over 30 px, s": q(long), "height": q(high)}
            out[f"{cap} {k}"] = row
            print(cap, k, SW.map_of(map_id).files[k]["name"], row, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "hops.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
