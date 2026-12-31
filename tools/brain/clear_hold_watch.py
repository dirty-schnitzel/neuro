"""WHY THE BOT'S HOLD ENDS, seen from inside: a stored simulated hunt's first 300 s run again with the frozen brain and everything written down that has to do with a planted key. It decides nothing:
what it asks of Combat beside the hunt is asked with the dice put back, and the events must be the stored ones to the last (it says so).

    python tools/brain/clear_hold_watch.py 10003111_Beeperz_996 7 [300]        -> OUT\\watch\\<batch>_<seed>.pkl: {"looks": [...], "events", "keys", "same"}
    python tools/brain/clear_hold_watch.py most 10003111_Beeperz_996           the seeds by how many holds they have in their first 300 s

A look (kept while a held shot is Combat's last play and its last cast's swing runs, and for the choice after it): t, now, L, free_at, swing_until, key_until (the plan's key-up, None: up),
planted, planned, done, side, target, choices, acts (with `ok` of a `keep`), and `as_if`: the options had the key still been down - [(name, target, gain, secs, V, habit, p, touch, ctx)]."""
import ctypes
import json
import pickle
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
import clear_hold_replay as R0  # noqa: E402


def held_presses(d, until: float) -> int:
    casts = [(e[1], e[3]) for e in d["events"] if e[0] == "cast" and e[1] < until]
    return sum(b and not a for (_, a), (_, b) in zip(casts, casts[1:]))


def most(batch: str) -> list:
    out = []
    for f in sorted((R0.CLEAR / "batches" / batch / "runs").glob("base_*.pkl")):
        out.append((held_presses(pickle.load(open(f, "rb")), 300.0), int(f.stem.split("_")[1])))
    return sorted(out, reverse=True)


def watch(batch: str, seed: int, seconds: float) -> None:
    from neuro.brain.utility import value
    from neuro.brain.utility.tiers import utilities
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    d = pickle.load(open(R0.CLEAR / "batches" / batch / "runs" / f"base_{seed}.pkl", "rb"))
    r = Run(Settings.from_dict(d["settings"]))
    r.watch()
    b, c, door, looks = r.brain, r.brain.combat, r.player.door, []
    tiers = b.tiers
    now = {}
    real_options, real_do, real_plant, real_take = c.options, door.do, c._plant, c.take

    def as_if(s, opts, hit=None):
        """Tier 2's own shares, had the key been down: the shots with the hold on offer, and what else is on offer now."""
        import copy
        kept = c.hz.rng.getstate(), copy.deepcopy(c.met), copy.copy(c.stats), list(c.lines), list(c.events)
        o = c._shots(s, "g", c.last.side)
        o += [x for x in opts if x.data["do"] != "shot"]
        c.hz.rng.setstate(kept[0])
        c.met, c.stats, c.lines, c.events = kept[1], kept[2], kept[3], kept[4]
        import math
        V = [(x, value.net(x.gain, x.secs, s.rho)) for x in o]
        was = [(x, x.V) for x in o]
        for x, v in V:
            x.V = v
        u = utilities(o, c.style.tau(c.name, s.rho), c.style.kappa(c.name), c.likeness) if o else []
        for x, v in was:
            x.V = v
        e = [math.exp(q - max(u)) for q in u]
        return [(x.name, x.data.get("target"), round(float(x.gain), 2), round(float(x.secs), 3), round(float(v), 2), round(float(x.habit), 4), round(w / sum(e), 4), x.data.get("touch"), x.data.get("ctx"))
                for (x, v), w in zip(V, e)]

    def options(s):
        out = real_options(s)
        p = c.last
        now.clear()
        now["s"] = s
        if p is not None and p.what == "held_shot" and s.seen and s.x is not None and c.run is not None:
            now["watch"] = True
            now["planted"] = c._planted(s)
            if c._ground_run(s) and s.place == "stand":
                now["as_if"] = as_if(s, out)
                j = [int(k) for k in s.box_floor[p.side]]
                fly = c._flying()
                now["box"] = [(int(s.mob_id[k]), int(s.mob_kind[k]), round(float(s.mob_x[k] - s.x), 1), c._left(s, k, 0), fly.get(int(s.mob_id[k]), 0)) for k in j]
                now["punch"] = bool(c._punches(s, p.side))
        return out

    def do(acts, s):
        real_do(acts, s)
        now["acts"] = [{**a.as_dict(), **({"ok": a.ok} if hasattr(a, "ok") else {})} for a in acts]

    def plant(s, o):
        got = real_plant(s, o)
        now["plant"] = got
        return got

    c.options, door.do, c._plant = options, do, plant
    since = 0.0
    while r.goes_on(seconds):
        now.clear()
        r.step()
        s = now.get("s")
        if s is None:
            continue
        if now.get("watch"):
            since = s.t
        ch = [q for q in tiers.log["choices"] if q["goal"] == "combat"]
        if not (now.get("watch") and s.t < c.run[0] + 2.5 or "plant" in now):
            continue
        p = c.last
        looks.append(dict(t=s.t, now=s.now, L=s.late, free_at=s.free_at, swing_until=s.swing_until, place=s.place, x=s.x, y=s.y, rho=s.rho, facing=s.facing, planted=now.get("planted"), planned=c.hold_planned, done=c.hold_done,
                          run=c.run, side=p.side, what=p.what, key_until=p.key_until, drawn=c.drawn, choices=ch, acts=now.get("acts") or [], as_if=now.get("as_if"), box=now.get("box"), punch=now.get("punch"),
                          plant=now.get("plant"), state=(tiers.log["goals"].get("combat") or {}).get("terms", {}).get("state"), fg=tiers.log["fg"],
                          rows=[(q["name"], q["target"], q["V"], q["habit"], q["p"], q.get("touch")) for q in tiers.log["options"]]))
    a = [json.dumps(list(e), default=float) for e in d["events"] if e[1] < seconds - 1]
    z = [json.dumps([e.what, *e], default=float) for e in r.world.events]
    same = sum(x == y for x, y in zip(a, z))
    print(f"{batch} {seed}: {len(a)} stored events to {seconds - 1:.0f} s, {same} of them the same; looks kept {len(looks)}; holds {held_presses(d, seconds)}", flush=True)
    to = R0.OUT / "watch" / f"{batch}_{seed}.pkl"
    to.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump({"looks": looks, "events": [(e.what, *e) for e in r.world.events], "keys": r.eye.track.keys, "same": same == len(a)}, open(to, "wb"), 4)
    r.close()


if __name__ == "__main__":
    if sys.argv[1] == "most":
        print(most(sys.argv[2])[:12])
    else:
        side = R0.side_of(sys.argv[1], "base")
        sys.path[:0] = [str(side)]
        import neuro
        assert Path(neuro.__file__).is_relative_to(side)
        from clear_runs import hunt_on
        assert hunt_on() is None, "a live hunt is on"
        watch(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 300.0)
