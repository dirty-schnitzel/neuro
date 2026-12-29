"""A stored simulated hunt PLAYED AGAIN from its seed by its arm's frozen code, a stretch of it written down look by look. Nothing is edited: a repair (--fix) is a patch around the loaded classes (clear_pace_fix.py).

    python tools/brain/clear_pace_play.py BATCH ARM SEED --from 80 --to 120 [--fix NAME ...] [--until 996] [--out FILE] [--quiet]

BATCH: a folder of batches\\ (its arms.json names the side and the settings); `swamp`: likeness_swamp's as_is (its code is not kept as a side: --side DIR). Prints whether the run is the stored one (the
events up to where it was played), then a line whenever what the bot does changes: the time, our place, the goal, the mover's move and its take-off drawn, the state, the keys asked down; the brain's own
events and lines between them."""
import argparse
import ctypes
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLEAR = Path(r"F:\dev\maple-corpus\work\movement-plan\clear")


def arm_of(batch: str, arm: str, side: str | None) -> tuple:
    if batch == "swamp":
        return Path(side), {"map": 10003111, "character": {"profile": "recorded/Beeperz-2026-12-27"}, "seconds": 996.0, "player": {"name": "brain", "options": {"buffs": True, "likeness": 1.0}}}, \
            Path(r"F:\dev\maple-corpus\work\sim\likeness_swamp\runs")
    d = CLEAR / "batches" / batch
    a = json.loads((d / "arms.json").read_text(encoding="utf-8"))[arm]
    return CLEAR / "sides" / (side or a["side"]), a["settings"], d / "runs"


def load(side: Path) -> None:
    sys.path[:] = [str(side)] + [p for p in sys.path if Path(p or ".").resolve() != HERE]
    import neuro
    assert Path(neuro.__file__).resolve().is_relative_to(side.resolve()), neuro.__file__


def watch_forecasts(said: list) -> None:
    """Every "is this take-off good" of the mover, with what the forecast said, into `said`."""
    from neuro.brain.utility.mover import NAMES, Mover
    was = Mover._good

    def good(self, k, e, key=None):
        ok = was(self, k, e, key)
        late = None if key is None else round(e.t - key - self.lag - float(max(k.secs)), 2)
        said.append((self.t, f"{'yes' if ok else 'NO'} {k.kind} {k.src}>{k.dst} ground {k.ground}: ends {NAMES[e.place]} {e.node} (ground {self.ways.net.ground.get(e.node)}) x {e.x:.0f} y {e.y:.0f} "
                             f"sure {e.sure} late {late} window {k.lo:.0f}..{k.hi:.0f} side {k.side} hard {self.hard[id(k)]}"))
        return ok
    Mover._good = good


def stuck_keys(m) -> list:
    """The keys the body model holds down that the log of our keys says are up, and the other way ("-"): the middle copy's, the one the mover asks."""
    f = m.follow
    if not f.copies:
        return []
    b = f.copies[1]
    a, k = set(b.held), set(b.log.at(b.kt))
    return sorted(a - k) + sorted("-" + x for x in k - a)


def trace(r, a: float, b: float) -> list:
    """The run on to b; -> a row a look from a on."""
    out = []
    while r.goes_on(b):
        r.step()
        t = r.seconds
        if t < a:
            continue
        c, s = r.brain.combat, r.brain.situation
        w, m, body = c.where, c.way, r.world.body_now()
        p = c.pick
        out.append({"t": round(t, 2), "x": round(body.x, 1), "y": round(body.y, 1), "node": int(r.world.node or 0), "place": s.place, "told": int(s.floor or 0), "seen": bool(s.seen), "sx": None if s.x is None else round(s.x, 1),
                    "goal": None if w.goal is None else w.P.name(w.goal), "pick": None if p is None else (p.name, round(p.x), p.tier, None if p.upto is None else round(p.upto), round(p.secs, 1), round(p.gain)),
                    "way": None if m is None else (m.node, round(m.pos), round(m.upto)), "move": None if m is None else m.move, "fly": m is not None and m.fly is not None,
                    "aim": None if m is None or m.aim is None else (round(m.aim.x), getattr(m.aim, "side", None), None if getattr(m.aim, "back", None) is None else round(m.aim.back)),
                    "hard": 0 if m is None else sum(m.hard.values()), "redraws": 0 if m is None else m.redraws, "wid": id(m) if m is not None else 0, "legs": None if m is None or not m.legs else [f"{g.link.kind} {g.link.src}>{g.link.dst}" for g in m.legs],
                    "keys": sorted(r.world.down), "opts": [o.name for o in c.opts][:4], "walk": c.walk, "step": c.step is not None, "approach": None if c.approach is None else c.approach[0],
                    "gave": sorted(w.P.name(k) for k in w.gave_up), "barren": sorted((int(i), w.P.name(k)) for i, k in w.barren), "for": sorted(w.goal_for), "rows": list(w.rows[:3]), "stay": w.stay, "opened": getattr(w, "opened", None),
                    "asked": c.asked_now, "stuck": stuck_keys(w.model), "ops": c.stats["where: asked"], "free": round(max(0.0, s.free_at - s.now), 2),
                    "mobs": [(int(s.mob_id[i]), round(float(s.mob_x[i])), round(float(s.mob_y[i])), int(s.mob_node[i])) for i in range(len(s.mob_id)) if s.mob_live[i] and s.mob_seen[i]]})
    return out


def main() -> None:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batch"), ap.add_argument("arm"), ap.add_argument("seed", type=int)
    ap.add_argument("--from", dest="a", type=float, default=0.0), ap.add_argument("--to", dest="b", type=float, default=996.0)
    ap.add_argument("--fix", nargs="*", default=[]), ap.add_argument("--side"), ap.add_argument("--out"), ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    side, settings, runs = arm_of(a.batch, a.arm, a.side)
    load(side)
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    if a.fix:
        import importlib.util
        q = importlib.util.spec_from_file_location("clear_pace_fix", HERE / "clear_pace_fix.py")
        fix = importlib.util.module_from_spec(q)
        q.loader.exec_module(fix)
        for f in a.fix:
            getattr(fix, f)()
    r = Run(Settings.from_dict({**settings, "seed": a.seed}))
    said = []
    watch_forecasts(said)
    rows = trace(r, a.a, a.b)
    was = pickle.load(open(runs / f"{a.arm}_{a.seed}.pkl", "rb"))["events"]
    now = [(e.what, *e) for e in r.world.events]
    k = next((i for i, (x, y) in enumerate(zip(was, now)) if repr(x) != repr(y)), min(len(was), len(now)))
    print(f"{a.arm} {a.seed}: played to {r.seconds:.1f} s, stop {r.stop}; the stored run's events: {k} of {len(now)} the same" + (f", first other at {now[k][1]:.2f} s" if k < len(now) else ""))
    if a.out:
        Path(a.out).write_text(json.dumps({"rows": rows, "events": r.events_log, "lines": r.lines}, default=str), encoding="utf-8")
    if a.quiet:
        return
    show(rows, r.events_log + [(t, 'F ' + x) for t, x in said], r.lines, a.a)


def show(rows, events, lines, a) -> None:
    told = sorted([(t, "E " + str(x)) for t, x in events] + [(t, "L " + x) for t, x in lines], key=lambda z: z[0])
    told, was = [z for z in told if z[0] >= a], None
    for q in rows:
        while told and told[0][0] <= q["t"]:
            print(f"    {told[0][0]:8.2f} {told[0][1][:230]}")
            told.pop(0)
        k = (q["place"], q["node"], q["goal"], q["move"], q["fly"], q["keys"], q["opts"], q["aim"], q["wid"], q["stuck"])
        if k != was:
            print(f"{q['t']:8.2f} x {q['x']:7.1f} y {q['y']:6.0f} {q['place'][:2]}{q['node']:<4d} goal {q['goal']} way {q['way']} {q['move']}{'*' if q['fly'] else ''} aim {q['aim']} hard {q['hard']} rd {q['redraws']} m{q['wid'] % 9973} keys {'+'.join(q['keys'])}{' STUCK ' + '+'.join(q['stuck']) if q['stuck'] else ''} opts {q['opts']}")
        was = k


if __name__ == "__main__":
    main()
