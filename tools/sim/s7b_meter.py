"""WHEN A MOB'S HP METER TELLS A CAST (PLAN-simulator, the repair 7b, A). No game, no GPU.

    python tools/sim/s7b_meter.py steps             every recording's casts with a target known by its reaction -> simulator-plan/s7b/steps.json: the key as the game takes it (the key + the recording's
                                                    own lag), the meter's steps after it, the hit pose, the fall, how far the mob was
    python tools/sim/s7b_meter.py say               ... what they say: the step from the key and before the hit pose, by distance; the share of killing casts that show one; two casts in the air at one mob
    python tools/sim/s7b_meter.py engine            the engine's own look.py told by the same lines, on runs of the bot in it -> engine.json; `say` shows them beside the recordings

    python tools/sim/s7b_meter.py unread            how often the tracker never reads a step (something lies over the meter): the casts whose mob showed its hit pose and lived, by the time after the key; on nine
                                                    recordings, and in the bot's live hunts 1, 2 and a

MEASURED ON: K4, N5, M2.  CHECKED ON: REF, K1, K2, K3, M1, M3, JJ2, H1, H2 (chosen before the numbers were read: one card recording, one of Neuralz, one of before the patch).
`unread` IS WRONG, about nine times too high (2026-12-27, docs/plans/simulator/step-7-unnoticed-hits.md): it takes no step before LEAST_S for one, and it keeps casts whose mob was not told. look.py's UNREAD is no longer its."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7b")
MEASURED, FRESH = ("K4", "N5", "M2"), ("REF", "K1", "K2", "K3", "M1", "M3", "JJ2", "H1", "H2")
LOOK_S = 1.5                                # after the key
ALONE_S, WHOLE_S = 0.9, 0.9                 # no other cast at that mob this near; a step later than this is not its own
LEAST_S, LATEST_S = 0.3, 0.75               # of a step after the key is taken: a killing cast's own would be from the one on; the cast's before it is told by the other


def rows_of(casts: list, told: dict) -> list:
    """casts: [{"t", "tg" its target, "d", "held", "kills"}]; told: {mob: [(when, its meter's share or None, its state)]}. -> a row a cast: the meter's steps, the hit pose and the fall, s after the key."""
    at, out = {}, []
    for c in casts:
        at.setdefault(c["tg"], []).append(c["t"])
    for c in casts:
        t0 = c["t"]
        v = [x for x in told.get(c["tg"], ()) if t0 - 0.05 <= x[0] <= t0 + LOOK_S]
        if not v:
            continue
        others = [round(t - t0, 3) for t in at[c["tg"]] if t != t0 and abs(t - t0) < LOOK_S]
        st = [(round(t - t0, 4), x, b) for (_, x, _), (t, b, _) in zip(v, v[1:]) if b is not None and b != x]
        out.append({"t": round(t0, 3), "held": c["held"], "kills": c["kills"], "d": c["d"], "others": others, "steps": st, "seen": round(sum(s in ("live", "hit") for _, _, s in v) / len(v), 2),
                    "pose": next((round(t - t0, 4) for t, _, s in v if t > t0 + 0.15 and s == "hit"), None), "fell": next((round(t - t0, 4) for t, _, s in v if s == "dying"), None)})
    return out


def steps(a) -> None:
    import c_windows as W
    import s5_gate
    OUT.mkdir(exist_ok=True)
    out = {}
    for cap in a.names or MEASURED + FRESH:
        q, told = W.Tape(cap), {}
        for t, ms in zip(q.T, q.cp.mobs):
            for m in ms:
                told.setdefault(q.rid(m[0]), []).append((float(t), m[6] if len(m) > 6 else None, m[5]))
        casts = [{"t": c["t"], "tg": c["tg"], "d": abs(c["tdx"]), "held": bool(c.get("held")), "kills": c["how"] == "kill"} for c in q.casts
                 if not c["dry"] and c["how"] in ("kill", "react") and c["tg"] is not None and c.get("tdx") is not None]
        out[cap] = {"lag": s5_gate.lag_of(cap), "rows": rows_of(casts, told)}
        print(cap, len(out[cap]["rows"]), flush=True)
    (OUT / "steps.json").write_text(json.dumps(out), encoding="utf-8")


def unread(a) -> None:
    import c_windows as W
    import s5_gate
    import s7b_casts as C
    from neuro.sim import rules as R
    rows, by = [], (0.65, 0.8, 1.0, 1.8, 2.5)
    for cap in a.names or ("K4", "N5", "M2", "K3", "M1", "M3", "JJ2", "H2", "REF"):
        q, told, at, mine = W.Tape(cap), {}, {}, []
        for t, ms in zip(q.T, q.cp.mobs):
            for m in ms:
                told.setdefault(q.rid(m[0]), []).append((float(t), m[6] if len(m) > 6 else None, m[5]))
        for c in q.casts:
            if c["tg"] is not None and not c["dry"]:
                at.setdefault(c["tg"], []).append(c["t"])
        for c in q.casts:
            if c["dry"] or c["how"] != "react" or c["tg"] not in told or any(c["t"] - 1.0 < t < c["t"] - 0.01 for t in at[c["tg"]]):
                continue
            t0, then = c["t"] + s5_gate.lag_of(cap), next((t for t in at[c["tg"]] if t > c["t"] + 0.01), None)
            end = 3.0 if then is None else min(3.0, then - c["t"] + LEAST_S)                      # (until the next cast's step can come)
            v = [x for x in told[c["tg"]] if -0.1 <= x[0] - t0 <= end]
            if any(s == "hit" and 0.25 < t - t0 < 1.0 for t, _, s in v):
                step = next((t - t0 for (_, x, _), (t, b, _) in zip(v, v[1:]) if b is not None and b != x and t - t0 > LEAST_S), 9.0)
                mine.append((step, min(end, v[-1][0] - t0)))
        rows += mine
        print(f"  {cap:4s}", _late(mine, by), flush=True)
    print("  all ", _late(rows, by))
    rows = []
    for name in ("1", "2", "a"):
        q = C.hunt(name)
        lag, casts = C.lag_of(q), np.array([c["t"] for c in q.casts])
        for r in C.judged(q):
            for m in (m for m in r["near"] if m["d"] > -20):
                t, first = r["t"] + lag, R.star_lands(abs(m["d"]), q.now.swing, q.sheet.flight)[0]
                did = q.turns.get(m["mob"], ())
                if any(w == "hit" and abs(x - t - first) < 0.13 for x, w in did) and not any(w == "dying" and -0.3 < x - t < 1.2 for x, w in did):
                    then = casts[casts > r["t"] + 0.01]
                    end = min(3.0, then[0] - r["t"] + 0.33) if len(then) else 3.0
                    rows.append((next((x - t for x, w in did if w == "meter" and LEAST_S < x - t < max(end, 0.7)), 9.0), max(end, 0.7)))
    n = sum(s > e for s, e in rows)
    print(f"  the live hunts 1, 2, a: {len(rows)} such casts, no step read before the next cast's could come {n} = {100 * n / len(rows):.1f} %")


def _late(rows, by) -> str:
    v = np.array(rows, float).reshape(-1, 2)
    return f"{len(v):4d} casts; not read " + "  ".join(f"{u} s after the key {100 * np.mean(v[v[:, 1] >= u, 0] > u):.1f} % of {int(np.sum(v[:, 1] >= u))}" for u in by if np.any(v[:, 1] >= u))


CELLS = {"Beeperz, Ant Tunnel IV": (10005063, "Beeperz", None, {"buffs": True}), "Neuralz, Henesys HG II": (10001011, "Neuralz", 13, {}), "JenkinsJob2, Perion": (10004040, "JenkinsJob2", None, {})}


class Watch:
    """The bot's picture of the mobs, 60 times a second, with no delay: what look.py tells of a world (its `eye.track`)."""

    def __init__(self, look):
        self.look, self.n, self.told = look, 0, {}

    @property
    def due(self) -> float:
        return self.n / 60

    def take(self, eye) -> None:
        self.n += 1
        view = self.look.view()
        for m in (self.look._mob(q, eye.t, view) for q in eye.w.state().mobs):
            self.told.setdefault(m.id, []).append((eye.t, m.hp, m.state))

    def key(self, *a) -> None:
        """ """


def engine(a) -> None:
    """Two hunts of the bot a cell, ten minutes each, in this engine."""
    from neuro.sim.run import Run
    from neuro.sim.settings import Character, Player, Settings
    out = {}
    for name, (map_id, who, fill, options) in CELLS.items():
        rows = []
        for seed in (71, 72):
            r = Run(Settings(map_id, Character(who), fill=fill, seed=seed, player=Player("brain", options)))
            r.eye.track = w = Watch(r.player.look)
            r.run(600.0)
            ev = r.world.events
            hit, kill = {e.cast: e for e in ev if e.what == "target"}, {e.cast for e in ev if e.what == "kill"}
            struck = {e.cast for e in ev if e.what == "star" and not e.missed}
            rows += rows_of([{"t": e.t, "tg": hit[e.cast].mob, "d": hit[e.cast].distance, "held": e.held, "kills": e.cast in kill} for e in ev if e.what == "cast" and e.cast in struck], w.told)
            lag = r.world.lag
            r.close()
        out[name] = {"lag": lag, "rows": rows}
        print(name, len(rows), flush=True)
    (OUT / "engine.json").write_text(json.dumps(out), encoding="utf-8")


def _of(v) -> str:
    return f"n {len(v):4d}  p10 {np.percentile(v, 10):+.3f}  p25 {np.percentile(v, 25):+.3f}  median {np.median(v):+.3f}  p75 {np.percentile(v, 75):+.3f}  p90 {np.percentile(v, 90):+.3f}" if len(v) else "n    0"


def _first(q: dict, r: dict) -> float | None:
    """The meter's first step after a cast, s after the game took its key."""
    return next((s[0] - q["lag"] for s in r["steps"] if 0.15 < s[0] - q["lag"] < WHOLE_S), None)


def say(a) -> None:
    """The step by recording; all of them by distance; the casts that kill; two in the air at one mob."""
    d, e = (json.loads((OUT / f).read_text(encoding="utf-8")) if (OUT / f).exists() else {} for f in ("steps.json", "engine.json"))
    for name, d, caps in (("MEASURED ON", d, MEASURED), ("CHECKED ON", d, FRESH), ("THE ENGINE, read by the same lines", e, tuple(e))):
        print(name)
        every, pairs, falls = [], {}, []
        for cap in caps:
            q = d[cap]
            clean = [r for r in q["rows"] if r["seen"] > 0.8 and not r["held"]]
            alone = [r for r in clean if not any(abs(t) < ALONE_S for t in r["others"])]
            lives = [r for r in alone if not r["kills"] and (r["fell"] is None or r["fell"] > WHOLE_S)]
            got = [(_first(q, r), r) for r in lives]
            every += [(t, r["d"], t + q["lag"] - r["pose"] if r["pose"] else None) for t, r in got if t is not None]
            n = [sum(sum(0.15 < s[0] - q["lag"] < WHOLE_S for s in r["steps"]) == k for r in lives) for k in (0, 1)]
            dead = [r for r in q["rows"] if r["kills"] and r["fell"] is not None and not r["held"]]
            mine = [r for r in dead if any(max(LEAST_S, max((t + LATEST_S for t in r["others"] if t < 0), default=0.0)) < s[0] - q["lag"] and s[0] < r["fell"] - 1e-6 for s in r["steps"])]
            falls.append((len(dead), len(mine)))
            by_t = {r["t"]: r for r in clean}
            for r in clean:
                after = [t for t in r["others"] if 0 < t < ALONE_S]
                r2 = after and next((by_t[t] for t in by_t if abs(t - r["t"] - after[0]) < 0.0015), None)
                if r2:
                    was = "the second kills" if r2["kills"] else "both leave it alive"
                    n1, n2 = _first(q, r) is not None and _first(q, r) < after[0] + LEAST_S, _first(q, r2) is not None and (r2["fell"] is None or _first(q, r2) + q["lag"] < r2["fell"] - 1e-6)
                    pairs.setdefault(was, []).append((n1, n2))
            print(f"  {cap:24s} the step after the key is taken: {_of([t for t, _ in got if t is not None])}; it lives: no step {n[0]}, one {n[1]}, more {len(lives) - sum(n)}; it kills: {len(dead)}, a step of its own {len(mine)}")
        t, far = np.array([x[0] for x in every]), np.array([x[1] for x in every])
        print(f"  all of them {_of(t)}; {np.polyfit(far, t, 1)[0] * 1000:+.2f} ms a px\n    less the hit pose {_of([x[2] for x in every if x[2] is not None])}")
        for lo, hi in ((0, 80), (80, 160), (160, 240), (240, 320), (320, 450)):
            k = (far >= lo) & (far < hi)
            if k.any():
                print(f"    {lo:3d}-{hi:3d} px: {_of(t[k])}   less the hit pose, median {np.median([x[2] for x, z in zip(every, k) if z and x[2] is not None]):+.3f}")
        k, n = (sum(x[i] for x in falls) for i in (1, 0))
        print(f"  casts that kill: {n}, no step of their own on {n - k} = {100 * (1 - k / max(1, n)):.1f} %")
        for was, v in pairs.items():
            print(f"  two casts within {ALONE_S} s at one mob, {was}: {len(v)}; the first's step before the second's could be {sum(a for a, _ in v)}, the second's own {sum(b for _, b in v)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["steps", "say", "engine", "unread"])
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    {"steps": steps, "say": say, "engine": engine, "unread": unread}[a.what](a)


if __name__ == "__main__":
    main()
