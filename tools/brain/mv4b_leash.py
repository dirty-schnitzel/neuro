"""PLAN-movement MV-4b part 5: OFF THE MARKED FLOORS, HOW LONG THE USER STILL SHOOTS - platform mode on Ant Tunnel IV, K4 and A1 (tools/brain/mv_a2_lib.py's floors and casts).

    python tools/brain/mv4b_leash.py        prints; -> mv4b/leash.json
    python tools/brain/mv4b_leash.py fit    ... and the brain style's `combat.leash`: the last cast of every outing begun by a fall (FALL_PX and more down, or a cast in the
                                            step) in which they shot; `leash_left`: the median of the way home they still had then, s
    python tools/brain/mv4b_leash.py sim    THE BUILT LEASH in closed loop: Beeperz on Ant Tunnel IV on the user's two platforms (tests/arena_floors.py), a throw over our floor's
                                            right end every 60 s at home (all five of the live hunts' falls were so), another hunter's 15 kills a minute off the marks as on K4, 10 minutes x
                                            8 seeds, the leash as built and as before; how long we were away each time, and how long the way home alone was foretold

An OUTING: from the first look standing on a floor that is no home floor to the first look standing on one again (as Combat counts `off the marks`; rests and the chat cut out). `fell`: the
step off home was no rope and no drop and landed lower, begun by a cast in the 0.8 s before it or with no jump key at all. For each: its length, the casts from its start on, s: the last one
= how long after the fall they still shoot; the longest gap between two; the kills.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4b_lib as L  # noqa: E402


FALL_PX = 300


def fit(got) -> None:
    from datetime import date
    v = sorted(o["casts"][-1] - o["rest"] * (o["casts"][-1] > o["secs"]) for *_, out in got for o in out if (o["dy"] >= FALL_PX or not o["jump"]) and o["casts"])
    p = HERE.parents[1] / "styles" / "user.brain.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["combat"]["leash"] = [round(x, 1) for x in v]
    d["combat"]["leash_left"] = round(float(np.median([o["secs"] - (o["casts"][-1] - o["rest"] * (o["casts"][-1] > o["secs"])) for *_, out in got for o in out
                                                       if (o["dy"] >= FALL_PX or not o["jump"]) and o["casts"]])), 1)
    d["fitted"]["leash"] = {"by": "tools/brain/mv4b_leash.py fit", "date": date.today().isoformat(), "on": ["K4", "A1"], "n": {"falls with a shot": len(v)}}
    p.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print("leash", d["combat"]["leash"], "left", d["combat"]["leash_left"], "->", p)


def one(job) -> dict:
    seed, own = job
    sys.path[:0] = [str(HERE.parents[1] / "tests"), str(HERE.parents[1])]
    from arena_floors import Floors
    from neuro.nav.body import AIR

    class World(Floors):
        next_other, next_throw = 0.0, 30.0

        def _world(self, until):
            b = self.sim.b
            if self.wt >= self.next_throw and b.state == "ground" and self.brain.combat.where.home(self.node):
                f = self.body.map.floors[self.body.node]
                self.next_throw = self.wt + 60.0
                self.body.put(AIR, f.right + 8.0, f.y(f.right) - 12.0)
                self.body.vx = 90.0
            super()._world(until)

        def _mobs_step(self, t, dt):            # another hunter off the marks (sim_movers.py's)
            super()._mobs_step(t, dt)
            if t >= self.next_other:
                self.next_other = t + self.rng.uniform(0.5, 1.5) * 4.0
                home, (x0, y0, x1, y1) = self.brain.combat.where.home, self.picture()[0]
                far = [m for m in self.mobs if m["state"] == "live" and not home(m["node"]) and not (x0 <= m["x"] < x1 and y0 <= m["y"] < y1)]
                if far:
                    m = self.rng.choice(far)
                    m["state"], m["died"], self.deaths_since = "dying", t, self.deaths_since + 1
                    self._later(t + 0.6, lambda: self.mobs.remove(m))
    f = World("recorded/Beeperz-2026-12-22", map_id=10005063, seed=seed, marks=frozenset({194, 231}), active=("Haste", "Claw Booster"), tune={"utility.leash_own": own})
    f.run(600.0)
    r = f.floors()
    return {"seed": seed, "own": own, "away": r["away"], "stuck": r["stuck"], "stop": r["stop"], "down": f.let_go(), "wrong": r["wrong_n"], "kills": r["kills"], "touches": r["touches"]}


def sim() -> None:
    with ProcessPoolExecutor(4) as ex:
        got = list(ex.map(one, [(s, own) for s in range(1, 9) for own in (True, False)]))
    for own in (True, False):
        v = [r for r in got if r["own"] == own]
        a = [(x[1], x[3]) for r in v for x in r["away"] if x[1] is not None]
        secs, over = np.array([x for x, _ in a]), [(x, w) for x, w in a if x > 29.2]
        print(f"the leash {'as built (the user: 9-25 s)' if own else 'as before (36-44 s)'}: {len(a)} times off the marks, away p50 / p90 / max {np.percentile(secs, 50):.1f} / {np.percentile(secs, 90):.1f} / "
              f"{secs.max():.1f} s; over 29.2 s {len(over)}, of them by more than the way's own seconds {sum(x - w > 29.2 for x, w in over)} {over[:6]}; stuck {sum(r['stuck'] for r in v)}, a key down at the end "
              f"{sum(bool(r['down']) for r in v)}, stops {[r['stop'] for r in v if r['stop']]}, gone off the marks by choice {sum(r['wrong'] for r in v)}; kills {sum(r['kills'] for r in v)}, touches {sum(r['touches'] for r in v)}")
    (L.OUT / "leash_sim.json").write_text(json.dumps(got, default=str), encoding="utf-8")


def outings(s) -> tuple:
    import mv_i0_card as I
    if s not in ("K4",):
        I.register(s)
    from mv_a2_empty import E
    e = E(s)
    a, T = e.a, e.a.T
    st = (a.pl == a.cp.STAND) if hasattr(a.cp, "STAND") else a.place == "stand"
    home = np.isin(a.floor, e.home) & st
    off = st & ~np.isin(a.floor, e.home) & (a.floor > 0)
    out, i, n = [], 0, len(T)
    was = False
    ks = [c["t"] for c in a.casts]
    kills = [k["t"] for k in a.kills]
    while i < n:
        if home[i]:
            was = True
        if off[i] and was:
            j = i
            while j < n and not home[j]:
                j += 1
            t0, t1 = float(T[i]), float(T[min(j, n - 1)])
            rest = float(np.sum(a.dt[i:j][a.cl[i:j] == "rest"]))
            c = [round(x - t0, 1) for x in ks if t0 <= x <= t1]
            last = i
            while last and not home[last]:
                last -= 1
            jumps = [p[0] for p in a.cp.pr.get(a.cp.profile.roles()["jump"], []) if T[last] - 0.4 <= p[0] <= T[last] + 0.15]
            downs = [p for p in a.cp.pr.get("down", []) if p[0] <= T[last] + 0.1 and p[1] >= T[last] - 0.1]
            out.append(dict(t=round(t0, 1), secs=round(t1 - t0 - rest, 1), rest=round(rest, 1), casts=c, kills=sum(t0 <= x <= t1 + 0.8 for x in kills),
                            dy=round(float(a.me[i, 1] - a.me[last, 1])) if hasattr(a, "me") else round(float(a.cp.me[i, 1] - a.cp.me[last, 1])), jump=bool(jumps), down=bool(downs),
                            cast_before=any(T[last] - 0.8 <= x <= T[last] + 0.6 for x in ks), floors=list(dict.fromkeys(int(f) for f in a.floor[i:j] if f > 0))))
            i, was = j, False
            continue
        i += 1
    return s, [int(x) for x in e.home], float(T[-1] - T[0]) / 60, out


if __name__ == "__main__":
    if sys.argv[1:] == ["sim"]:
        sim()
        sys.exit()
    with ProcessPoolExecutor(2) as ex:
        got = list(ex.map(outings, ("K4", "A1")))
    for s, home, mins, out in got:
        print(f"== {s}: home {home}, {mins:.1f} min, {len(out)} outings")
        for o in out:
            print("  ", o)
    (L.OUT / "leash.json").write_text(json.dumps(got), encoding="utf-8")
    if sys.argv[1:] == ["fit"]:
        fit(got)
