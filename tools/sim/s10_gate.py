"""PLAN-simulator STEP 10'S GATE: the training seam (neuro/sim/env.py). No game, no GPU; idle priority but for the speed. Outputs: simulator-plan/s10/.

    (a) python tools/sim/s10_gate.py million [--procs 2]    a million steps of a player who does everything there is (tests/test_sim_env.py Somebody) on eight maps; then every episode again, in another process
                                                            and beside other worlds; then its keys alone, into a world nobody looks at -> million.json
    (b) python tools/sim/s10_gate.py speed [--reps 5]       steps a second in one process on the performance cores, those keys and a run of the bot's, observation included; the world alone; where the time goes;
                                                            several worlds -> a row in speed.jsonl
        python tools/sim/s10_gate.py procs [--procs 4]      ... in so many processes at once
    (c) tests/test_sim_env.py
    the grid: python tools/sim/s10_gate.py bot [CELL ...] [--seeds 40] [--procs 2]      the bot with his keys on the steps' grid: his keys through Env.step give his run again, to the last event; what
                                                            he loses by the grid, against himself without it -> bot.json;  s10_gate.py table"""
import argparse
import hashlib
import json
import multiprocessing as mp
import statistics as st
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tests"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s10")

import b_speed as SP  # noqa: E402
from b_quiet import hunting  # noqa: E402
from w_tapes import idle  # noqa: E402

BEE, BUFFS = "recorded/Beeperz-2026-12-22", ("Haste", "Claw Booster")
#           map, character, his buffs that always run, the settings' own
JOBS = {"HHG2": (10001011, "Neuralz", (), {"fill": 13}), "L1": (10003061, BEE, BUFFS, {}), "AT4": (10005063, BEE, BUFFS, {}),
        "timed: Deep Ant Tunnel I": (10005066, "Beeperz", (), {}), "larger: Ant Tunnel III": (10005062, "Beeperz", (), {}), "flying, timed: Decayed Tunnel II": (10006130, "Beeperz", (), {}),
        "levels: L Forest I": (10003020, "Neuralz", (), {}), "again after a death: Perilous Descent I": (10006090, "JenkinsJob2", (), {"again_s": 5.0})}


def settings(job, seconds=600.0):
    from neuro.sim import rules as R
    from neuro.sim.settings import Character, Settings
    from neuro.sim.sheet import Sheet
    map_id, who, buffs, kw = JOBS[job]
    exp = R.exp_to_next(Sheet(who).stats.level) - 150 if job.startswith("levels") else 0
    return Settings(map_id, Character(who, buffs=list(buffs), exp=exp), seconds=seconds, **kw)


def hexed(*parts) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p)
    return h.hexdigest()


def told(events) -> bytes:
    from neuro.sim.events import row
    return json.dumps([row(e) for e in events]).encode()


# ---- (a) --------------------------------------------------------------------------------------------------------------------
def episode(a) -> dict:
    """Played: who presses what he sees."""
    from neuro.sim.env import Env
    from test_sim_env import Somebody
    idle()
    job, seed, steps = a
    env = Env(settings(job, steps / 30))
    who, o, keys, h, c, ropes = Somebody(env, seed, drinks=seed % 3 > 0), env.reset(seed)[0], [], hashlib.sha256(), Counter(), 0
    h.update(o.tobytes())
    rope = env.index("on_rope")
    while env.why[0] is None:
        keys.append(who(o))
        o, ev, _ = env.step([keys[-1]])
        o = o[0]
        ropes += o[rope] > 0
        h.update(o.tobytes())
        c.update(e.what for e in ev[0])
    ev = env.players[0].world.events
    return {"job": job, "seed": seed, "keys": [sorted(k) for k in keys], "obs": h.hexdigest(), "events": hexed(told(ev)), "why": env.why[0], "steps": len(keys), "told": dict(c), "on ropes": int(ropes)}


def again(rows) -> list:
    """Its keys once more: beside other worlds that do something else, and into a world nobody looks at."""
    from neuro.sim.env import Env
    from neuro.sim.look import HANDS_S
    from neuro.sim.world import World
    idle()
    out = []
    for r in rows:
        s, keys = settings(r["job"], r["steps"] / 30 + 1), [frozenset(k) for k in r["keys"]]
        env, h = Env(s, worlds=2), hashlib.sha256()
        h.update(env.reset(r["seed"])[0].tobytes())
        for i, k in enumerate(keys):
            h.update(env.step([k, keys[i // 2]])[0][0].tobytes())
        w, down = World(s).reset(r["seed"]), frozenset()
        for n, k in enumerate(keys):
            for role in env.roles:
                if role in down and role not in k:
                    w.key(n / 30 + HANDS_S, role, False)
            for role in env.roles:
                if role in k and role not in down:
                    w.key(n / 30 + HANDS_S, role, True)
            down = k
        w.run(len(keys) / 30)
        out.append({"obs": h.hexdigest() == r["obs"], "events": hexed(told(env.players[0].world.events)) == r["events"], "unseen": hexed(told(w.events)) == r["events"]})
    return out


def million(a) -> None:
    n, jobs = 0, []
    per = a.steps // (len(JOBS) * a.seeds)
    jobs = [(j, s, per) for s in range(1, a.seeds + 1) for j in JOBS]
    t = time.time()
    with mp.get_context("spawn").Pool(a.procs, maxtasksperchild=4) as pool:
        rows = pool.map(episode, jobs, chunksize=1)
        # (an episode that a death ended is short: more of the same, on other seeds, until it is a million)
        n, seed = sum(r["steps"] for r in rows), a.seeds
        while n < a.steps:
            more = pool.map(episode, [(j, seed + 1 + k, per) for k in range(2) for j in JOBS], chunksize=1)
            rows, seed, n = rows + more, seed + 2, n + sum(r["steps"] for r in more)
        same = sum(pool.map(again, [rows[i::16][::-1] for i in range(16)], chunksize=1), [])
    c, by = Counter(), {}
    for r in rows:
        c.update(r["told"])
        q = by.setdefault(r["job"], Counter())
        q.update({"episodes": 1, "steps": r["steps"], "on ropes": r["on ropes"], r["why"]: 1, **{k: r["told"].get(k, 0) for k in ("kill", "death", "level", "buff", "touch", "drink")}})
    out = {"steps": n, "episodes": len(rows), "why": dict(Counter(r["why"] for r in rows)), "told": dict(c), "by map": {k: dict(v) for k, v in by.items()},
           "the same again": {k: sum(x[k] for x in same) for k in ("obs", "events", "unseen")}, "of": len(same), "seconds": round(time.time() - t), "procs": a.procs}
    print(json.dumps(out, indent=1))
    (OUT / "million.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


# ---- (b) --------------------------------------------------------------------------------------------------------------------
def bots(cell: str, seconds: float, seed: int = 2001) -> list:
    """The sets of keys of a run of the bot on the steps' grid in this engine, kept on disk. (In another one they are pressed blindly: he dies.)"""
    from neuro.sim.exam import fingerprint
    p = OUT / f"keys_{cell}_{seed}_{int(seconds)}_{fingerprint()}.json"
    if not p.exists():
        p.write_text(json.dumps([sorted(k) for k in gridded(cell, seed, seconds)[1]]), encoding="utf-8")
    return [frozenset(k) for k in json.loads(p.read_text(encoding="utf-8"))]


ENDED = [0]


def timed(env, keys, seed) -> float:
    """us of a core a step of one world. One that ends begins anew at once (a world that has ended costs nothing); `ENDED` counts them."""
    env.reset(seed)
    sets = [[k] * env.worlds for k in keys]
    t = time.perf_counter()
    for k in sets:
        done = env.step(k)[2]
        if done.any():
            env.reset(only=done.nonzero()[0].tolist())
            ENDED[0] += int(done.sum())
    return (time.perf_counter() - t) * 1e6 / len(keys) / env.worlds


def lives(s, keys, seed) -> bool:
    try:
        alone(s, keys, seed)
    except SystemExit:
        return False
    return True


def alone(s, keys, seed) -> float:
    from neuro.sim.look import HANDS_S
    from neuro.sim.world import World
    w, down, sent = World(s).reset(seed), frozenset(), []
    for n, k in enumerate(keys):
        sent.append([(n / 30 + HANDS_S, r, False) for r in down - k] + [(n / 30 + HANDS_S, r, True) for r in k - down])
        down = k
    t = time.perf_counter()
    for n, q in enumerate(sent):
        for k in q:
            w.key(*k)
        w.run((n + 1) / 30)
        if w.dead < 1e9:
            raise SystemExit("he died: these keys measure nothing")
    return (time.perf_counter() - t) * 1e6 / len(keys)


def parts(env, keys, seed) -> dict:
    """Where a step's time goes, each part less the parts in it, us (measuring costs about a tenth more)."""
    import neuro.sim.env as E
    import neuro.sim.look as L
    import neuro.sim.world as W
    from neuro.card.lateness import Lateness
    took, stack, kept, pc = Counter(), [], [], time.perf_counter

    def wrap(cls, name, tag):
        f = getattr(cls, name)
        kept.append((cls, name, cls.__dict__.get(name)))

        def g(*a, **k):
            t = pc()
            stack.append(0.0)
            try:
                return f(*a, **k)
            finally:
                d, inner = pc() - t, stack.pop()
                took[tag] += d - inner
                if stack:
                    stack[-1] += d
        setattr(cls, name, g)
    for q in ((W.World, "run", "the world"), (W.World, "key", "the world"), (W.World, "body_now", "our body between two moments"), (L.Eye, "run", "the camera"), (E.Sight, "take", "the picture: the mobs"),
              (E.Sight, "_us", "the picture: us"), (E.Look, "arrive", "the late picture, the lateness"), (E.Look, "tell", "the late picture, the lateness"), (Lateness, "look", "the late picture, the lateness"),
              (E.Alone, "update", "our place by the tracker"), (E.One, "place", "our place by the tracker"), (E.Alone, "_velocity", "our place by the tracker"), (E.Watcher, "tell", "the numbers"),
              (E.Env, "_write", "the array"), (E.Env, "step", "the step itself"), (E.Player, "step", "the step itself")):
        wrap(*q)
    timed(env, keys, seed)
    for cls, name, f in reversed(kept):
        setattr(cls, name, f) if f is not None else delattr(cls, name)
    return {k: round(v * 1e6 / len(keys), 1) for k, v in took.most_common()}


def who_lives(s, seeds, keys) -> tuple:
    """The first seed whose player lives through all his keys, and they."""
    for i in seeds:
        k = keys(i)
        if len(k) == 9000 and lives(s, k, i):
            return i, k
    raise SystemExit("nobody lives through his keys")


def speed(a) -> None:
    from neuro.sim.env import Env
    from test_sim_env import pressed
    if hunting():
        sys.exit("a live run is on: no speed is measured")
    sets, rows = {}, {}
    for cell in a.cells or SP.CELLS:
        s = settings(cell, 1e6)
        env = Env(s)
        n = 9000
        sets[cell] = s, {"anybody": who_lives(s, range(7, 40), lambda i: pressed(env, i, n)), "the bot": who_lives(s, range(2001, 2020), lambda i: bots(cell, n / 30, i))}
    SP.pin()
    load = SP.busy(3.0)
    for rep in range(a.reps):
        if hunting():
            sys.exit("a live run has begun: no speed is measured beside it")
        for cell, (s, keys) in sets.items():
            for who, (seed, k) in keys.items():
                q = rows.setdefault((cell, who), {"step": [], "world": []})
                q["world"].append(alone(s, k, seed))
                q["step"].append(timed(Env(s), k, seed))
    for (cell, who), q in rows.items():
        ENDED[0] = 0
        v, w, (s, keys) = sorted(q["step"]), sorted(q["world"]), sets[cell]
        seed, keys = keys[who]
        x = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "keys": who, "seed": seed, "steps/s": round(1e6 / v[len(v) // 2]), "least": round(1e6 / v[-1]), "most": round(1e6 / v[0]), "us a step": round(v[len(v) // 2], 1),
             "the world alone": round(w[len(w) // 2], 1), "n": len(v), "steps": len(keys), "load before": load, "load after": SP.busy(), "ended": ENDED[0], "note": a.note}
        if who == "anybody":
            x["parts"] = parts(Env(s), keys, seed)
            x["worlds"] = {n: round(1e6 / min(timed(Env(s, worlds=n), keys[:9000 // n], seed) for _ in range(3))) for n in (1, 4, 16, 64)}
            env, t = Env(s), time.perf_counter()
            for i in range(200):
                env.reset(i)
            x["reset ms"] = round((time.perf_counter() - t) * 5, 2)
        print(json.dumps(x), flush=True)
        with open(OUT / "speed.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(x) + "\n")


def beside(a) -> float:
    cell, i, gate = a
    from neuro.sim.env import Env
    from test_sim_env import pressed
    SP.pin()
    s = settings(cell, 1e6)
    env = Env(s)
    keys = pressed(env, 7, 9000)
    while time.time() < gate:                                   # (all begin at once)
        time.sleep(0.01)
    t = time.time()
    v = [timed(env, keys, 7 + i) for _ in range(4)]
    return 4 * 9000 / (time.time() - t), ENDED[0]


def procs(a) -> None:
    if hunting():
        sys.exit("a live run is on: no speed is measured")
    for cell in a.cells or SP.CELLS:
        load = SP.busy(2.0)
        with mp.get_context("spawn").Pool(a.procs) as pool:
            gate = time.time() + 12
            v = pool.map(beside, [(cell, i, gate) for i in range(a.procs)], chunksize=1)
        x = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "procs": a.procs, "steps/s together": round(sum(q for q, _ in v)), "each": [round(q) for q, _ in v], "ended": sum(n for _, n in v), "load before": load, "note": a.note}
        print(json.dumps(x), flush=True)
        with open(OUT / "speed.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(x) + "\n")


# ---- the bot on the grid ----------------------------------------------------------------------------------------------------
def gridded(cell, seed, seconds, on=True) -> tuple:
    """A run of the bot whose keys change only where a step begins: what he pressed since the last one counts as down for a step, also when he has let go of it already. -> (the run, the steps' sets,
    how many key-downs, how many of them the grid swallowed: let go and pressed again within a step)"""
    from neuro.sim import run as RN
    from neuro.sim.look import HANDS_S
    from neuro.sim.players.brain import Brain
    s = settings(cell, seconds)
    s.seed = seed
    s.player.name = "brain"

    class Gridded(Brain):
        def __init__(self, *x, **k):
            self.want, self.fresh, self.is_down, self.g, self.sets, self.n_down, self.lost = set(), set(), frozenset(), 0, [], 0, 0
            super().__init__(*x, **k)
            w = self.w.sheet
            self.order = ("left", "right", "up", "down", "jump", "attack", *w.potions, *(f"buff:{b}" for b in w.buffs), *(("hide",) if w.hide else ()))

        def _send(self, key, up):
            role = self.role_of[key]
            self._run(self.now)
            if not up:
                self.n_down += 1
                self.lost += role in self.is_down and role not in self.want          # (let go and pressed again since the last step began: one long press)
                self.fresh.add(role)
            (self.want.discard if up else self.want.add)(role)

        def _run(self, t):
            while (at := self.g / 30 + HANDS_S) <= t:
                k = frozenset(r for r in self.order if r in self.want or r in self.fresh)
                for down in (False, True):
                    for r in self.order:
                        if (r in k) != (r in self.is_down) and (r in k) == down:
                            super()._run(at)
                            self.eye.key(at, r, down)
                            self._told()
                self.sets.append(k)
                self.fresh, self.is_down, self.g = set(), k, self.g + 1
            super()._run(t)
    was = RN.player_of
    if on:
        RN.player_of = lambda eye, settings, record=None: Gridded(eye, settings.seed, settings.player.options, record)
    try:
        r = RN.Run(s)
        r.run()
    finally:
        RN.player_of = was
    p = r.player
    r.close()
    return r, (p.sets if on else None), getattr(p, "n_down", 0), getattr(p, "lost", 0)


def through(cell, seed, seconds, sets):
    from neuro.sim.env import Env
    env, k = Env(settings(cell, seconds)), None
    env.reset(seed)
    path = []
    for k in sets[:int(seconds * 30)]:
        env.step([k])
        b = env.players[0].world.body_now()
        path.append((b.x, b.y))
    return env.players[0].world, path


def bot_one(a) -> dict:
    idle()
    cell, seed, seconds = a
    row = {"cell": cell, "seed": seed}

    def figures(w):
        c = Counter(e.what for e in w.events if e.t <= seconds)
        return {"kills": c["kill"], "exp": sum(e.exp for e in w.events if e.what == "kill" and e.t <= seconds), "casts": c["cast"], "touches": c["touch"], "hits": sum(e.what == "touch" and e.hit for e in w.events),
                "deaths": c["death"]}
    r, *_ = gridded(cell, seed, seconds, on=False)
    row["free"], row["free stop"] = figures(r.world), r.stop
    r2, sets, n, lost = gridded(cell, seed, seconds)
    row["grid"], row["grid stop"], row["downs"], row["lost"] = figures(r2.world), r2.stop, n, lost
    w, _ = through(cell, seed, seconds, sets)
    end = min(len(sets), int(seconds * 30)) / 30 - 0.05
    row["same events"] = told([e for e in r2.world.events if e.t <= end]) == told([e for e in w.events if e.t <= end])
    # his free keys, moved to the grid afterwards and pressed blindly: how long that stays the same run
    from neuro.sim.look import HANDS_S, Eye
    from neuro.sim.world import World
    s = settings(cell, seconds)
    order, want, fresh, blind, i, sent = r.world.sheet, set(), set(), [], 0, [(x["t"], x["role"], x["down"]) for x in r.sent]
    for g in range(int(seconds * 30)):
        while i < len(sent) and sent[i][0] <= g / 30 + HANDS_S:
            _, role, down = sent[i]
            (want.add if down else want.discard)(role)
            if down:
                fresh.add(role)
            i += 1
        blind.append(frozenset(want | fresh) & frozenset(("left", "right", "up", "down", "jump", "attack", *order.potions)))
        fresh = set()
    w, path = through(cell, seed, seconds, blind)
    q, i, off = Eye(World(s).reset(seed)), 0, None
    for g, (x, y) in enumerate(path):
        while i < len(sent) and sent[i][0] <= (g + 1) / 30:
            q.key(*sent[i])
            i += 1
        q.run((g + 1) / 30)
        b = q.w.body_now()
        if off is None and (abs(b.x - x) > 30 or abs(b.y - y) > 60):
            off = (g + 1) / 30
    row["blind"], row["blind off after"] = figures(w), off
    return row


def bot(a) -> None:
    jobs = [(c, s, a.seconds) for s in range(a.first, a.first + a.seeds) for c in a.cells or SP.CELLS]
    p = OUT / "bot.jsonl"                                       # (runs already there are kept: a batch that was stopped goes on)
    have = {(r["cell"], r["seed"], r["seconds"]) for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())} if p.exists() else set()
    jobs = [j for j in jobs if j not in have]
    with mp.get_context("spawn").Pool(min(a.procs, 2) if hunting() else a.procs) as pool, open(p, "a", encoding="utf-8") as f:
        for r in pool.imap_unordered(bot_one, jobs, chunksize=1):
            f.write(json.dumps({**r, "seconds": a.seconds}) + "\n")
            f.flush()
    table(a)


def table(a) -> None:
    rows = [json.loads(x) for x in (OUT / "bot.jsonl").read_text(encoding="utf-8").splitlines()]
    out = {}
    for cell in SP.CELLS:
        q = [r for r in rows if r["cell"] == cell]
        if not q:
            continue
        x = out[cell] = {"runs": len(q), "the same through Env.step": sum(r["same events"] for r in q), "key-downs": sum(r["downs"] for r in q), "swallowed": sum(r["lost"] for r in q),
                         "stopped": [sum(r[k] is not None for r in q) for k in ("free stop", "grid stop")]}
        for k in ("kills", "exp", "casts", "touches", "hits"):
            f, g = [r["free"][k] for r in q], [r["grid"][k] for r in q]
            d = [b - c for c, b in zip(f, g)]
            se = st.stdev(d) / len(d) ** 0.5 if len(d) > 1 else 0.0
            if not sum(f):
                continue
            x[k] = f"{st.mean(f):.2f} -> {st.mean(g):.2f}: {100 * st.mean(d) / st.mean(f):+.1f} % +- {100 * se / st.mean(f):.1f}; blind {st.mean(r['blind'][k] for r in q):.2f}"
        off = sorted(r["blind off after"] or r["seconds"] for r in q)
        x["blind: elsewhere after, s"] = [round(off[int(len(off) * v)], 1) for v in (0.05, 0.5, 0.95)]
    print(json.dumps(out, indent=1))
    (OUT / "bot.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("million", "speed", "procs", "bot", "table"))
    ap.add_argument("cells", nargs="*")
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--steps", type=int, default=1_000_000)
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    globals()[a.what](a)
