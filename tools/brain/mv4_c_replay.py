"""PLAN-movement MV-4, measurement C, part 1: TODAY'S BRAIN OVER EVERY CAPTURE IN OPEN LOOP, one record a cast of the user.

    python tools/brain/mv4_c_replay.py [NAME ...] [--know live|start]    -> work/movement-plan/mv4/c/dec_<NAME>_<know>.pkl

The real Combat goal (replay_combat.replay: the user's keys as ours, 30 looks a second, no picture, so no `go`) over REF JJ2 M1 M2 M3
and the card captures K1-K4 N5 (mv_i0_card's corrections). THE USER'S CASTS are mv_s2_lib's on every capture (one definition: an MP
fall, its first tap), not measurement 7's; a cast whose keys are the backward jump-shot's (replay_combat.keys_rule) is `back`.
THE DECISION MOMENT is replay_combat's: 0.3 s before the gesture's first action key (the jump key's first tap, a ground shot's attack
key), 0.2 s before a held cast; the first tick at or after it.
--know  what the brain knows of the casts a kill:
  live   as in a hunt: the style's table (none: 2) until 3 kills of the kind, then the registry's fact `hits.<kind>.<skill>`, fed
         here with the user's kills as they fell (their hitting casts, mv_s2_lib's `sure`) by track/measure.casts_a_kill
  start  the style's table alone, all the capture long (a hunt whose kills are never counted)
A record: the cast (S2's fields, k = its number, prev = the cast before it), `opts` = Combat's options with every number of theirs,
the situation, `mobs` = the live mobs the brain knew [id, kind, x, y, hp, casts still needed, our stars in flight at it, on the level].
Flying kinds' tracks that do not fly (drops, the pet: S2's drop_fakes) are taken out first.
"""
import argparse
import bisect
import collections
import ctypes
import math
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parents[1]):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import mv_i0_card as I  # noqa: E402
import mv_s2_lib as L  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\c")
ALL = ("REF", "JJ2", "M1", "M2", "M3", "K1", "K2", "K3", "K4", "N5")
BUFFS = {"N5": (), "JJ2": ()}


def run(s, know):
    import replay_brain
    import replay_combat as RC
    from neuro.brain.utility import style as styles
    from neuro.config import Events
    from neuro.track.measure import casts_a_kill
    if s in I.CARD:
        I.register(s)
        replay_brain.CAPS[s] = I.CARD[s]
    else:
        I.register()
    cp = replay_brain.cap_of(s)
    cp.stay["map"] = int(cp.stay["map"])
    plain = cp.facts
    cp.facts = lambda active=BUFFS.get(s, ("Haste", "Claw Booster")): plain(active=active)
    W = cp.walk_presses()
    wd = [w[0] for w in W]
    cp.walk_t, cp.walk_side = wd, [1 if w[2] == "right" else -1 for w in W]
    d = L.load(s, need_a=False)
    fakes = L.drop_fakes(cp, d.info["KD"])
    jump, attack = (cp.profile.roles()[r] for r in ("jump", "attack"))
    jt = sorted(x[0] for x in cp.pr.get(jump, []))
    todo = []
    for k, c in enumerate(d.casts):
        r = {a: c.get(a) for a in ("t", "x", "gy", "f", "kind", "floor", "ok", "tg", "how", "tkind", "band", "first", "moving", "walk", "slip", "kill",
                                   "dx_j", "tdx", "need", "n200", "nR", "sw", "dry", "over", "by")}
        r.update(s=s, k=k, prev=k - 1 if k else None, out=any(a <= c["t"] < b for a, b in L.OUTSIDE.get(s, ())))
        tj = None
        if c["kind"] in ("jump", "place", "move"):
            j = bisect.bisect_right(jt, c["t"] + 0.06) - 1
            if j >= 0 and c["t"] - jt[j] <= 0.55:
                while j and jt[j] - jt[j - 1] < 0.2 and c["t"] - jt[j - 1] <= 0.55:
                    j -= 1
                tj = jt[j]
                if c["kind"] != "move" and RC.keys_rule(W, wd, tj, c["t"]):
                    r["kind"], r["kind_s2"] = "back", c["kind"]
        r["tj"] = tj
        r["t_dec"] = c["t"] - RC.LEAD_S if c["kind"] == "held" else (tj if tj is not None else c["t"]) - RC.BACK_S
        todo.append(r)
    order = sorted(todo, key=lambda r: r["t_dec"])
    kills = sorted((k["td"], int(k["ekind"]), int(k["sure"])) for k in d.kills if k["mob"] is not None and k["chain"] and k["ekind"] is not None and k["sure"])
    style, ev = styles.load("user"), Events()
    st = {"n": 0, "k": 0, "win": {}}
    skill = next(k.name for k in cp.profile.skills if k.key == attack and k.use == "single")

    def on_tick(t, brain):
        c, sit = brain.combat, brain.situation
        while know == "live" and st["k"] < len(kills) and kills[st["k"]][0] <= t:
            _, kind, n = kills[st["k"]]
            st["k"] += 1
            w = st["win"].setdefault(kind, collections.deque(maxlen=ev.hits_window))
            w.append(n)
            if len(w) >= ev.hits_first:
                brain.registry.measured(f"hits.{kind}.{skill}", casts_a_kill(w, ev.hits_rank, ev.hits_window), "replayed", t, len(w), "casts a kill")
        while st["n"] < len(order) and order[st["n"]]["t_dec"] <= t:
            r = order[st["n"]]
            st["n"] += 1
            if t - r["t_dec"] > 0.2:
                continue
            r["seen"], r["place"], r["rho"], r["facing"] = sit.seen, sit.place, sit.rho, sit.facing
            r["sit"] = dict(t=t, x=sit.x, y=sit.y, x_cast=getattr(sit, "x_cast", None), floor=sit.floor, floor_y=sit.floor_y, lo=sit.floor_lo, hi=sit.floor_hi,
                            moving=sit.moving, walk=sit.walk, free=sit.free_at - t, reach=sit.f.reach, hop=sit.f.hop_px, speed=sit.f.walk_speed, swing=sit.f.swing_s)
            r["opts"] = []
            for o in c.opts:
                q = dict(name=o.name, secs=o.secs, gain=o.gain, habit=o.habit, V=o.V, u=o.u, p=o.p)
                q.update({a: o.data.get(a) for a in ("do", "side", "target", "turn", "gain0", "touch", "kind_habit", "side_habit", "ctx", "x", "x_end")})
                q["row"] = o.data["shot"].row if o.data["do"] == "shot" else None
                r["opts"].append(q)
            r["stepping"] = c.step is not None
            r["mobs"], r["K"] = [], {}
            if sit.seen and sit.x is not None and len(sit.mob_id):
                fly, lev = c._flying(), set(sit.level.tolist())
                for i in range(len(sit.mob_id)):
                    kind = int(sit.mob_kind[i])
                    if kind not in r["K"]:
                        v = brain.registry.get(f"hits.{kind}.{skill}")
                        r["K"][kind] = (v, "run") if v is not None else (style.casts_a_kill(cp.profile.name, kind), "style")
                    if not sit.mob_live[i]:
                        continue
                    n = int(fly.get(int(sit.mob_id[i]), 0))
                    r["mobs"].append((int(sit.mob_id[i]), kind, float(sit.mob_x[i]), float(sit.mob_y[i]), float(sit.mob_hp[i]), c._left(sit, i, n), n, i in lev))

    t0 = time.perf_counter()
    brain = RC.replay(s, style, RC.hands_lib(), on_tick)
    got = [r for r in todo if "opts" in r]
    out = dict(s=s, know=know, recs=todo, K={i: c for i, c in brain.registry.items() if str(i).startswith("hits.")} if hasattr(brain.registry, "items") else {},
               ticks=len(brain.ms), fakes=fakes, names={i: (v["name"], v["exp"]) for i, v in d.info["KD"].items()})
    (OUT / f"dec_{s}_{know}.pkl").write_bytes(pickle.dumps(out, protocol=pickle.HIGHEST_PROTOCOL))
    mine = [r for r in got if r["ok"] and r["kind"] in RCROWS]
    off = sum(any(o["do"] == "shot" and o["row"] == RCROWS[r["kind"]] and o["side"] == r["f"] for o in r["opts"]) for r in mine)
    print(f"{s} {know}: {len(brain.ms)} ticks in {time.perf_counter() - t0:.0f} s; casts {len(todo)}, with a tick {len(got)}, of a kind {len(mine)}, own shot offered "
          f"{off} = {off / max(1, len(mine)):.1%}; any shot {sum(any(o['do'] == 'shot' for o in r['opts']) for r in mine) / max(1, len(mine)):.1%}; "
          f"kinds {dict(collections.Counter(r['kind'] for r in todo))}", flush=True)


RCROWS = {"jump": "single.jump.moving", "place": "single.jump.place", "back": "single.jump.back", "ground": "single.ground", "held": "single.hold"}

if __name__ == "__main__":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", default=list(ALL))
    ap.add_argument("--know", nargs="+", default=["live"])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if len(a.names) * len(a.know) == 1:
        run(a.names[0], a.know[0])
    else:                                       # (one process a capture: mv_i0_card registers once a process) one after the other
        import subprocess
        for w in a.know:
            for s in a.names:
                subprocess.run([sys.executable, __file__, s, "--know", w], check=False)
