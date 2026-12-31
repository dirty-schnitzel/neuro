"""THE GREEDY YARDSTICK of a rule: at each choice of another ground that today's rule makes, what every rule would have said on the very same state, and what a visit like that earns on average.

    python clear_floor_greedy.py model SEEDS [--map M] [--profile P]        the choices of the small model's hunts (clear_floor_model.py)        -> floor/said_model_<map>_<profile>.jsonl
    python clear_floor_greedy.py real SEEDS [--map M] [--profile P] [--seconds 300]    the same recorder in the simulator's own hunt, one process   -> floor/said_real_...
    python clear_floor_greedy.py same SEED                                  the recorder changes nothing: that hunt with and without it
    python clear_floor_greedy.py read [--map M] [--profile P] [--from model|real]

A line a choice: {"t", "seed", "here", "to", "q": {ground: [mobs in view there, mobs believed there, the way's s]}, "true": {ground: living mobs}, "says": {rule: its ground; null: stay}}.
THE VALUE of a choice = E[EXP of a visit to g finding n mobs] - rho x (the way + E[its seconds]); the two means from the stored hunts of clear_runs.py (visits by ground and mobs at landing, 0 .. 6), n = in view +
believed ("known") or the true number ("true"); rho = the hunts' own EXP a second. A rule's yardstick = the mean of its choices' values less today's, x the choices an hour."""
import argparse
import json
import math
import sys
from collections import defaultdict

import clear_floor_model as M
import clear_floor_rules as Q
import numpy as np

STATE = ("goal", "goal_for", "goal_x", "margin_s", "margin_u", "held", "opened", "stay", "rows", "struck", "barren", "gave_up", "just_left", "L", "opens", "at_ring", "last")


def keep(w):
    d = {k: w.__dict__[k] for k in STATE if k in w.__dict__}
    return d, list(w.lines), w.hz.rng.getstate(), w.__class__


def back(w, k):
    d, lines, rng, cls = k
    for a in STATE:
        w.__dict__.pop(a, None)
    w.__dict__.update(d)
    w.lines[:] = lines
    w.hz.rng.setstate(rng)
    w.__class__ = cls


def recorder(out, seed, rules, true):
    """A class over Where: today's answer, untouched, and what the others say to the same state."""
    from neuro.brain.utility.where import Where

    class Rec(Where):
        def choose(self, s, mobs, cycle, delay, casts_of=None):
            pre = keep(self)
            got = super().choose(s, mobs, cycle, delay, casts_of)
            here = None if s.place == "rope" else self.P.ground_of(s.floor)
            if got is None or here is None or got.own or got.tier == "back":
                return got
            to, G = int(self.P.ground[got.place]), self.P.ground
            last = self.__dict__.get("_last")
            if last is not None and last[1] == to and s.t - last[0] < 3.0:
                return got
            self._last = (s.t, to)
            post = keep(self)
            says = {}
            for r in rules:
                cls, L, tune = Q.RULES[r]
                back(self, pre)
                self.__class__, self.L, self.just_left = cls, L, self.st.get("left") if tune else None
                p = self.choose(s, mobs, cycle, delay, casts_of)
                says[r] = None if p is None else int(G[p.place])
            back(self, post)
            secs = self._least(self.ways.secs(int(s.floor), float(s.x if s.x_cast is None else s.x_cast), self.model.lag))
            b, q = self.believed(s.t), {}
            shown = {int(x) for x in s.mob_id[s.mob_live & s.mob_seen]}
            for g in sorted(set(G.tolist())):
                v = sum(1 for i, m in self.known.items() if i in shown and m.place is not None and int(G[m.place]) == g)
                dup = sum(1 for i, m in self.known.items() if i in shown and m.place is not None and int(G[m.place]) == g and self.away[m.place])
                q[g] = [v, round(max(0.0, float(b[G == g].sum()) - dup), 2), round(float(min(secs[G == g].min(), 99.0)), 2)]
            out.append({"t": round(s.t, 2), "seed": seed, "here": here, "to": to, "tier": got.tier, "q": q, "true": true(self), "says": says})
            return got
    return Rec


def real(a, seed, record=True, seconds=None):
    from neuro.sim import measures as MS
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    from neuro.sim.world import DYING
    out = []
    r = Run(Settings.from_dict({"map": a.map, "character": {"profile": a.profile}, "seed": seed, "seconds": seconds or a.seconds, "player": {"name": "brain", "options": {"buffs": True, "likeness": 1.0}}}))
    if record:
        def true(w):
            n = defaultdict(int)
            for m in r.world.mobs.values():
                if m.phase != DYING:
                    n[w.P.ground_of(m.node)] += 1
            return dict(n)
        r.brain.combat.where.__class__ = recorder(out, seed, a.rules, true)
    r.watch().run()
    return out, r.digest(), r.measures()["figures"]["EXP an hour"], r.stop, MS


def visits_of(a):
    """{(ground, mobs at landing): [(EXP, seconds)]} of the stored hunts of today's bot, their EXP a second."""
    import pickle

    import clear_floor_real as CR
    from neuro.sim import measures as MS
    G = {n: g.id for n, g in MS.grounds(a.map).items()}
    law, tot, secs = defaultdict(list), 0.0, 0.0
    for f in sorted((CR.B[a.map, a.profile] / "runs").glob("base_*.pkl")):
        d = pickle.load(open(f, "rb"))
        _, V = CR.read(f, G)
        ks = np.array([(e[1], e[5]) for e in d["events"] if e[0] == "kill"])
        dead = {e[3]: e[1] for e in d["events"] if e[0] == "kill"}
        born = [(e[1], G.get(e[6]), dead.get(e[2], 1e9)) for e in d["events"] if e[0] == "birth"]
        tot, secs = tot + ks[:, 1].sum(), secs + 996.0
        for v in V[1:-1]:
            n = sum(1 for t0, g, t1 in born if g == v[0] and t0 <= v[1] < t1)
            law[v[0], min(n, 12)].append((float(ks[(ks[:, 0] >= v[1] - .3) & (ks[:, 0] <= v[2] + .8), 1].sum()), v[2] - v[1]))
    return law, tot / secs


def worth(law, g, n):
    """(EXP, seconds) of a visit to g with n mobs there: the mean of the visits with as many, straight between two numbers; under 8 visits: the straight line over all of that ground's."""
    lo, hi = int(math.floor(min(n, 12))), int(math.ceil(min(n, 12)))
    r = []
    for k in (lo, hi):
        v = law.get((g, k), [])
        if len(v) < 8:
            xs = np.array([(q, *z) for (h, q), zz in law.items() if h == g for z in zz])
            if len(xs) < 8:
                return None
            one = [max(0.0, float(np.polyval(np.polyfit(xs[:, 0], xs[:, c], 1), k))) for c in (1, 2)] if np.ptp(xs[:, 0]) else xs[:, 1:].mean(0).tolist()
            r.append(one)
        else:
            r.append(np.mean(v, 0).tolist())
    w = min(n, 12) - lo
    return r[0][0] * (1 - w) + r[1][0] * w, r[0][1] * (1 - w) + r[1][1] * w


def read(a):
    f = M.OUT / f"said_{a.source}_{a.map}_{a.profile.replace('/', '-')}.jsonl"
    D = list({(d["seed"], d["t"], d["to"]): d for d in map(json.loads, f.read_text().splitlines())}.values())
    law, rho = visits_of(a)
    seeds = sorted({d["seed"] for d in D})
    hours = len(seeds) * D[0].get("seconds", 996.0) / 3600
    print(f"{f.name}: {len(D)} choices of {len(seeds)} hunts, {len(D) / hours:.0f} an hour; rho {rho:.2f}")
    memo = {}

    def value(d, g, kind):
        v, b, way = d["q"][str(g)]
        n = v + b if kind == "known" else d["true"].get(str(g), 0)
        n = round(n * 4) / 4
        if (g, n) not in memo:
            memo[g, n] = worth(law, g, n)
        w = memo[g, n]
        return None if w is None else w[0] - rho * (way + w[1])
    rules = list(D[0]["says"])
    print(f"{'rule':16s}{'otherwise %':>12s}{'back %':>8s}{'mobs there':>11s}{'the way s':>10s}   the yardstick, % of the EXP, by what was known / by the true mobs")
    rng = np.random.default_rng(1)
    for r in ["today", *rules, "best known", "best true"]:
        other = mobs = way = bk = 0
        G = {k: defaultdict(float) for k in ("known", "true")}
        last = {}
        for d in D:
            if r == "today":
                g = d["to"]
            elif r.startswith("best"):
                kind = r.split()[1]
                c = {int(x): value(d, int(x), kind) for x in d["q"] if d["q"][x][2] < 90 and int(x) != d["here"]}
                c = {x: v for x, v in c.items() if v is not None}
                g = max(c, key=c.get)
            else:
                g = d["says"][r]
                g = d["here"] if g is None else g
            other += g != d["to"]
            mobs += d["true"].get(str(g), 0)
            way += d["q"][str(g)][2]
            prev = last.get(d["seed"])
            bk += prev is not None and prev == g
            last[d["seed"]] = d["here"]
            for k in G:
                x, y = value(d, g, k), value(d, d["to"], k)
                G[k][d["seed"]] += 0.0 if x is None or y is None else x - y
        txt = []
        for k in G:
            v = np.array([G[k][s] for s in seeds])
            m = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(1000)]
            q = 100 / (rho * D[0].get("seconds", 996.0))
            txt.append(f"{v.mean() * q:+6.2f} [{np.percentile(m, 2.5) * q:+.2f}, {np.percentile(m, 97.5) * q:+.2f}]")
        n = len(D)
        print(f"{r:16s}{100 * other / n:12.1f}{100 * bk / n:8.1f}{mobs / n:11.2f}{way / n:10.2f}   " + "   ".join(txt))


def main():
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("model", "real", "same", "read"))
    p.add_argument("seeds", nargs="?", default="1-10")
    p.add_argument("--map", type=int, default=10003111)
    p.add_argument("--profile", default="recorded/Beeperz-2026-12-27")
    p.add_argument("--seconds", type=float, default=0.0)
    p.add_argument("--from", dest="source", default="model")
    p.add_argument("--rules", default="left,ring,finish,path0,thin,left+thin,all,floor,floor-seen,floor-next,next")
    a = p.parse_args()
    a.rules = [r for r in a.rules.split(",") if r != "ring" or a.map == 10003111]
    a.seconds = a.seconds or (300.0 if a.what in ("real", "same") else 996.0)
    if a.what == "read":
        return read(a)
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        if M.hunting():
            sys.exit("a live hunt is on")
        if a.what == "same":
            (o, d1, e1, *_), (_, d2, e2, *_) = real(a, seed), real(a, seed, False)
            print(f"seed {seed}: with the recorder {d1[:16]} {e1:.0f}, without {d2[:16]} {e2:.0f}: {'the same hunt' if d1 == d2 else 'NOT THE SAME'}; {len(o)} choices")
            continue
        if a.what == "real":
            out = real(a, seed)[0]
        else:
            out = []
            h = M.make("today", a.map, a.profile, seed, a.seconds)
            h.where.__class__ = recorder(out, seed, a.rules, lambda w, h=h: h.true())
            h.run()
        with open(M.OUT / f"said_{a.what}_{a.map}_{a.profile.replace('/', '-')}.jsonl", "a") as f:
            f.writelines(json.dumps({**d, "seconds": a.seconds}) + "\n" for d in out)
        print(seed, len(out), flush=True)


if __name__ == "__main__":
    main()
