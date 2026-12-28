"""The Buff goal in OPEN LOOP (PLAN-utility.md step 3a, B9): the real brain over the reference (REF, 80.9 minutes) with the
user's keys as ours and the user's own buffs running; where our recast would have fallen, beside where theirs fell. It
also writes the `buff` part of the brain's style file. Nothing is decoded and nothing pressed: no video, no GPU, no game.

    python tools/brain/replay_buff.py fit   [--dry]      -> styles/user.brain.json gets `buff`
    python tools/brain/replay_buff.py grade [--draws 5] [--procs 10]     -> the table, step3a/buff_grade.json
    python tools/brain/replay_buff.py arena [--seconds 1800] [--seeds 1 2 3]    -> step3a/buff_arena.json

THE USER'S CASTS are the tracker's own (track/events.Events over the capture's keys and HUD, as m1b_facts.py runs it).
A PAIR = a Haste and the Claw Booster within PAIR_S of it; its recast's moment = the first one's key-down.
fit    gap_s: the body free after a pair's first cast (its key-down + the action) -> the first tap of the second from then
       on; first: the share of pairs in the profile's order; lead_s stays as decided (0-10 s: B9's first guess, question
       5: on or before the end - the user's own recasts are late and set no lead).
grade  For each of the user's recasts (a pair with one before it; the pair before gives the end = its first key-down +
       the length), our FIRST cast asked for, in two clocks:
         "own end"   the buffs end when they really did: ours is due on or before that end. The user recasting before ours
                     was due leaves none of ours ("theirs came first").
         "at theirs" the end is put at the user's own recast: the choice of the place alone, their lateness taken out.
       and two readings of a lull:
         "no mob"    the brain's own (Buff.lull: no mob in the box, none too close)
         "their pause" the user's pause in shooting: from the end of the last cast's swing before their recast to their next
                     cast of the attack skill
       "in the lull" = our moment lies in the same unbroken lull as the user's recast (a hole of HOLE_S at most does not break it).
       A recast of theirs made in no lull at all counts against us and is listed apart: their share in a lull is the
       most any rule that waits for one can reach.
       "no lull rule" = the same drawn moment, cast at the first tick we stand, whoever is near: what the lull adds.
       Every recast is graded on `--draws` drawn leads; a row is the mean over them.
arena  the closed loop (tests/sim_bot.py `one_floor`, `live_buffs`) with the reference's facts and with the character's as it is now
       (profiles/Beeperz.toml), no buff running at the start. THE GATE: each buff up >= 95 % of the run.
THE GATE (step 3a, from step 5's row: "every recast of ours at or before its buff's end, in the lull the user's own recast
fell in on >= 70 %") is "own end" + "no mob".
"""
import argparse
import bisect
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
import numpy as np  # noqa: E402

import replay_brain as RB  # noqa: E402
import replay_combat as RC  # noqa: E402

from neuro.brain.utility import style as styles  # noqa: E402
from neuro.config import Config, corpus_root  # noqa: E402
from neuro.gamedata import load_skills  # noqa: E402
from neuro.track import facts as F  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step3a"
PAIR_S, HOLE_S = 2.0, 0.2
FIRST = {"lead_s": [0.0, 10.0]}
BACK_S = 14.0                   # a recast's window opens this long before the earlier of the end and the recast


def user_casts(name="REF") -> list:
    """[(skill, its key-down, its MP step)] of every cast of the capture, by the tracker's events."""
    from neuro.track.events import Events
    cap, cfg, sk = RB.cap_of(name), Config(), load_skills()
    reg = F.base(cfg)
    F.add_profile(reg, cap.profile, sk)
    ev = Events(cap.profile, sk, {}, reg.get("us.stance_ms"), cfg.events, facts=reg)
    keys, ki = sorted(cap.keys, key=lambda k: k["t"]), 0
    for i in range(cap.n):
        t, k0 = float(cap.T[i]), ki
        while ki < len(keys) and keys[ki]["t"] <= t:
            ki += 1
        ok = cap.place[i] >= 0 and not np.isnan(cap.me[i, 0])
        ev.update(t, keys[k0:ki], {"hp": None if cap.hp[i] is None else [cap.hp[i], cap.hp_max[i]],
                                   "mp": None if cap.mp[i] is None else [cap.mp[i], cap.mp_max[i]], "exp": cap.exp[i]},
                  tuple(cap.me[i]) if ok else None, cap.PLACES[cap.place[i]] if ok else None, (), ())
    ev.finish()
    return [(c.skill, c.t, c.t_mp) for c in ev.all_casts]


def pairs_of(casts, kept) -> list:
    """[{buff: its key-down}] of every pair, in time order; a buff cast again within PAIR_S x 2 of its pair belongs to it."""
    out = []
    for skill, t, _ in casts:
        if skill not in kept:
            continue
        if out and t - max(out[-1].values()) <= PAIR_S:
            out[-1].setdefault(skill, t)
        else:
            out.append({skill: t})
    return out


def fit(a):
    cap = RB.cap_of("REF")
    reg = cap.facts()
    casts = user_casts()
    kept = [s for s in cap.profile.skills if s.use == "buff"]
    act = {s.name: reg[f"skill.{s.name}.action_s"] for s in kept}
    order = [s.name for s in kept]
    pairs = [p for p in pairs_of(casts, act) if len(p) == 2]
    gaps, firsts = [], 0
    for p in pairs:
        (n1, t1), (n2, t2) = sorted(p.items(), key=lambda x: x[1])
        firsts += order.index(n1) < order.index(n2)
        key = next(s.key for s in kept if s.name == n2)
        free = t1 + act[n1]
        d = next((d for d, _ in cap.pr[key] if free <= d <= free + PAIR_S), None)
        if d is not None:
            gaps.append(round(d - free, 4))
    buff = {**FIRST, "gap_s": sorted(gaps), "first": round(firsts / len(pairs), 4)}
    print(f"{len(pairs)} pairs; in the profile's order {firsts}; the second's first tap after the body is free: n {len(gaps)}, "
          f"p10 / p50 / p90 {np.percentile(gaps, [10, 50, 90]).round(3).tolist()}, {gaps and min(gaps)} .. {max(gaps)}")
    lag = {n: np.percentile([m - t for s, t, m in casts if s == n], [0, 10, 50, 90, 100]).round(3).tolist() for n in act}
    print(f"key-down -> HUD step, min / p10 / p50 / p90 / max: {lag}")
    if a.dry:
        return
    p = styles.path_of("user")
    raw = p.read_bytes()
    d = json.loads(raw.decode("utf-8"))
    d["buff"] = buff
    d["fitted"]["buff"] = {"source": "REF's pairs (tools/brain/replay_buff.py fit)", "pairs": len(pairs),
                           "lead_s": "decided: on or before the end (the user, 2026-11-29), 0-10 s before it (B9)"}
    text = json.dumps(d, indent=1, ensure_ascii=False) + ("\n" if raw.endswith(b"\n") else "")
    p.write_bytes(text.replace("\n", "\r\n").encode("utf-8") if b"\r\n" in raw else text.encode("utf-8"))
    styles.load("user")


def window(job) -> list:
    """The brain over [t0, t1] of REF with the buffs' ends given -> [(t, the lull, our casts asked)] a tick."""
    t0, t1, ends, seed = job
    cp = RB.cap_of("REF")
    if not hasattr(cp, "walk_t"):
        W = cp.walk_presses()
        cp.walk_t, cp.walk_side = [w[0] for w in W], [1 if w[2] == "right" else -1 for w in W]
    build = RB.registry_of

    def registry(c):                            # (both run nearly always on REF: the reach and the walk with them)
        r = build(c)
        F.add_profile(r, c.profile, active=tuple(ends))
        return r
    out = []

    class Told(RC.Utility):
        def step(self, t, us, mobs, keys, events, buffs_until=None, expect=None):
            return super().step(t, us, mobs, keys, events, {n: e for n, e in ends.items() if e > t}, expect)

    def on_tick(t, b):
        s = b.situation
        quiet = bool(s.seen and s.x is not None and s.x_cast is not None and s.f.band is not None and b.buff.lull(s))
        out.append((t, quiet, s.seen and s.place == "stand", b.buff.lead, [x["role"].split(":", 1)[1] for x in b.log["acts"] if x["act"] == "buff"]))
    saved = RC.Utility, RC.registry_of, RC.intervals, RC.Humanizer
    RC.Utility, RC.registry_of, RC.intervals = Told, registry, lambda spec: [(t0, t1)]
    RC.Humanizer = lambda _, k: saved[3](0.25, k)           # (the lead is drawn, as live)
    try:
        import neuro.brain.utility.buff as B
        first = B.Buff._follow

        def told(self, s):                      # the hunt is long under way: the ends are known from the first tick
            for n, e in ends.items():
                self.until.setdefault(n, e)
            first(self, s)
        B.Buff._follow = told
        try:
            RC.replay("REF", styles.load("user"), RC.hands_lib(), on_tick, seed=seed)
        finally:
            B.Buff._follow = first
    finally:
        RC.Utility, RC.registry_of, RC.intervals, RC.Humanizer = saved
    return out


def grade(a):
    casts = user_casts()
    reg = RB.cap_of("REF").facts()
    kept = {s.name: reg[f"skill.{s.name}.time_s"] for s in RB.cap_of("REF").profile.skills if s.use == "buff"}
    attack = [t for s, t, _ in casts if s not in kept]
    pairs = pairs_of(casts, kept)
    recs, jobs = [], []
    for p, q in zip(pairs, pairs[1:]):
        tu = min(q.values())
        ends = {n: p.get(n, min(p.values())) + secs for n, secs in kept.items()}
        real, end = min(ends.values()), None
        for clock in ("own end", "at theirs"):
            e = ends if clock == "own end" else {n: v - real + tu for n, v in ends.items()}
            end = min(e.values())
            for k in range(a.draws):
                recs.append({"clock": clock, "tu": tu, "end": end, "since": tu - min(p.values()), "draw": k})
                jobs.append((min(end, tu) - BACK_S, max(end, tu) + 4.0, e, 100 * len(jobs) + k))
    with ProcessPoolExecutor(a.procs) as ex:
        runs = list(ex.map(window, jobs))
    for r, ticks in zip(recs, runs):
        T = [x[0] for x in ticks]
        lulls = []                              # the unbroken lulls of the window
        for t, quiet, *_ in ticks:
            if quiet and lulls and t - lulls[-1][1] <= HOLE_S:
                lulls[-1][1] = t
            elif quiet:
                lulls.append([t, t])
        ours = next((t for t, *_, asked in ticks if asked), None)
        lead = next((x for _, _, _, x, _ in ticks if x is not None), 0.0)
        plain = next((t for t, _, stand, *_ in ticks if stand and t >= r["end"] - lead), None)
        if r["clock"] == "own end" and r["tu"] < r["end"]:      # theirs came first: their cast moved the end
            ours, plain = (x if x is not None and x <= r["tu"] else None for x in (ours, plain))
        k = bisect.bisect_left(attack, r["tu"])
        pause = (attack[k - 1] + 0.6 if k else 0.0, attack[k] if k < len(attack) else 1e9)
        mine = next((x for x in lulls if x[0] - 0.05 <= r["tu"] <= x[1] + 0.05), None)
        r.update(plain=bool(plain is not None and mine and mine[0] - 0.05 <= plain <= mine[1] + 0.05))
        r.update(ours=ours, ticks=len(T), user_in_lull=mine is not None, lead=None if ours is None else round(r["end"] - ours, 2),
                 no_mob=bool(ours is not None and mine and mine[0] - 0.05 <= ours <= mine[1] + 0.05),
                 their_pause=bool(ours is not None and pause[0] <= ours <= pause[1]), pause=round(pause[1] - pause[0], 1))
    res = {}
    for clock in ("own end", "at theirs"):
        v = [r for r in recs if r["clock"] == clock]
        n = len(v)
        lead = [r["lead"] for r in v if r["ours"] is not None]
        res[clock] = {"n": n, "plain": sum(r["plain"] for r in v), "theirs_first": sum(r["ours"] is None for r in v), "user_in_a_lull": sum(r["user_in_lull"] for r in v),
                      "no_mob": sum(r["no_mob"] for r in v), "their_pause": sum(r["their_pause"] for r in v),
                      "late_over_1.5": sum(x < -1.5 for x in lead), "lead": np.percentile(lead, [0, 10, 50, 90, 100]).round(2).tolist()}
        x = res[clock]
        print(f"[{clock}] {n} = {n // a.draws} recasts x {a.draws} draws; the user's came before ours was cast "
              f"{x['theirs_first'] / n:.2f}; the user's own fell in a lull (no mob) {x['user_in_a_lull'] / n:.2f}; no lull rule "
              f"{x['plain'] / n:.2f}; OURS IN THEIR LULL: no mob {x['no_mob']} = {x['no_mob'] / n:.2f}, their pause in "
              f"shooting {x['their_pause']} = {x['their_pause'] / n:.2f}; our lead before the end min / p10 / p50 / p90 / max "
              f"{x['lead']}, over 1.5 s late {x['late_over_1.5']}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "buff_grade.json").write_text(json.dumps({"table": res, "recasts": recs}, indent=1), encoding="utf-8")
    met = res["own end"]["no_mob"] / res["own end"]["n"] >= 0.70
    print(f"THE GATE's row (own end, no mob, >= 0.70): {'MET' if met else 'MISSED'} -> {OUT / 'buff_grade.json'}")
    return 0 if met else 1


def arena_one(job):
    who, seed, seconds = job
    sys.path.insert(0, str(ROOT / "tests"))
    import sim_bot as bot
    a = bot.one_floor(who, live_buffs=True, seed=seed).run(seconds)
    r = a.report()
    return {"who": who, "seed": seed, "stop": a.stop, "held": sorted(a.motor.held()),
            **{k: r[k] for k in ("buffs", "casts", "kills", "early", "falls", "stuck") if k in r}}


def arena(a):
    jobs = [(w, s, a.seconds) for w in ("recorded/Beeperz-2026-12-10", "Beeperz") for s in a.seeds]
    with ProcessPoolExecutor(min(a.procs, len(jobs))) as ex:
        rows = list(ex.map(arena_one, jobs))
    for r in rows:
        b = r["buffs"]
        print(f"[{r['who']} seed {r['seed']}] up {b['up']}; latest {b['late_max']} s after an end; leads "
              f"{min(b['leads'], default=None)} .. {max(b['leads'], default=None)}; pairs {b['pairs']}; taps a cast {b['taps']}; "
              f"asked {b['asked']}, urgent {b['urgent']}, unconfirmed {b['unconfirmed']}, with a mob in the box and not urgent "
              f"{b['with_a_mob_in_the_box']}; stop {r['stop']}; " + ", ".join(f"{k} {r[k]}" for k in ("early", "falls", "stuck") if k in r))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "buff_arena.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    met = all(len(r["buffs"]["up"]) == 2 and all(v["share"] >= 0.95 for v in r["buffs"]["up"].values()) for r in rows)
    print(f"THE GATE's row (each buff up >= 95 %, every run): {'MET' if met else 'MISSED'} -> {OUT / 'buff_arena.json'}")
    return 0 if met else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fit")
    p.add_argument("--dry", action="store_true")
    p = sub.add_parser("grade")
    p.add_argument("--draws", type=int, default=5)
    p.add_argument("--procs", type=int, default=10)
    p = sub.add_parser("arena")
    p.add_argument("--seconds", type=float, default=1800.0)
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    p.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    return {"fit": fit, "grade": grade, "arena": arena}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
