"""DOES THE BOT SEE THE SAME AFTER A CHANGE, AND WHAT DOES A LOOK COST: the whole Perceiver over kept stays of the bank at 30 looks a second, with
the stay's own keys handed in as the Motor hands them - the card's (neuro/card/perceiver.py) on a card stay, this PC's on a capture of this PC. The
gate of every change of perception (PLAN-utility step 7, row P); the same code played twice is the same in every look, so a difference is real.

    python tools/perc/replay/card_same.py replay OUT.pkl [STAY:FROM:TO:PROFILE ...] [--root DIR]      no stay named: STAYS below, about 5 minutes
    python tools/perc/replay/card_same.py compare BEFORE.pkl AFTER.pkl                                 -> exit code 1 when a look differs
    python tools/perc/replay/card_same.py cost OUT_DIR BEFORE_ROOT AFTER_ROOT [--rounds 3]             the ms of a look, STAYS_COST; a quiet PC, alone

STAY+STAY: one Perceiver over both, one after the other (two stays of one session on one map). FROM, TO: seconds of the session.
`--root DIR`: the code of that checkout (its neuro/ and its rig), so that two states are held against each other with this one tool.
WHAT IS HELD AGAINST EACH OTHER, look by look, as a digest of its full repr (`WHAT`): the trackers' records (us, the mobs, the players, the spawn
points), the events, the registry's facts, the fit, the drops, the HP meters, the hotkeys, the camera with our place and the HUD's numbers, the rest of the
frame's facts and of the Observation. Left out: what is measured in ms.
`obs.mobs`, the row a hunt's record keeps, is compared apart (`mobs a look`: by the simulator's exam's own rule, neuro/sim/hunt.py) - PLAN-utility
step 7 changed its source from the first tracker to the present one's confirmed records, and `rows` says whether it is them.
THE COST: `replay --time` pins the process to the performance cores at normal priority and digests nothing; `cost` runs the two roots in turns, a process a
run, and takes each look's fastest round, paired."""
import argparse
import ctypes
import dataclasses
import hashlib
import json
import pickle
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STAYS = (
    "20261230_153914_card#0:60:90:Beeperz",             # The Burnt Land I
    "20261229_174959_card#0:60:90:Beeperz",             # The Murky Swamp II
    "20261226_104310_card#0:300:330:Beeperz",           # Line 1 <Area 1>
    "20261227_100111_card#0:120:150:Beeperz",           # Ant Tunnel IV
    "20261224_094232_card#0:120:150:Neuralz",           # Henesys Hunting Ground II
    "20261222_002425_card#0+20261222_002425_card#2:0:60:Neuralz",       # ... left by a portal and come back to: the camera lost, found again, lost
    "20261210_103325_2#0:300:330:recorded/Beeperz-2026-12-10",          # a capture of this PC, Line 1 <Area 1>
)
STAYS_COST = (STAYS[1], STAYS[0], STAYS[4])
FIRST = 60                                              # looks at a stay's start that no cost counts
WHAT = ("us", "mobs", "players", "events", "ours", "spawns", "facts", "fit", "drops", "meters", "slots", "cam", "seen", "obs")
SEEN = ("tag", "tag_look", "tag_part", "hp", "mp", "exp_points", "dot", "map_pos", "platform", "rope", "scene_cam", "scene_share", "tags", "lie", "patches", "movers",
        "clouds", "pet")                                # of FrameFacts, beside the ones with a digest of their own


def plain(x, d: int = 0) -> str:
    """All of `x` as text: arrays by their bytes, objects by their fields (the map's graph left out), five levels deep."""
    import numpy as np
    if isinstance(x, (str, int, float, bool, type(None), np.generic)):
        return repr(x)
    if isinstance(x, dict):
        return "{" + ",".join(f"{plain(a)}:{plain(b, d + 1)}" for a, b in x.items()) + "}"
    if isinstance(x, np.ndarray):
        return hashlib.sha1(x.tobytes()).hexdigest()
    if isinstance(x, (list, tuple, set, frozenset)):
        return "[" + ",".join(plain(v, d + 1) for v in x) + "]"
    if d > 4:
        return type(x).__name__
    if hasattr(x, "__slots__") and not hasattr(x, "__dict__"):
        return "(" + ",".join(f"{s}={plain(getattr(x, s, None), d + 1)}" for s in x.__slots__) + ")"
    if hasattr(x, "__dict__"):
        return type(x).__name__ + "(" + ",".join(f"{a}={plain(b, d + 1)}" for a, b in vars(x).items() if a not in ("g", "graph")) + ")"
    return repr(x)


def digest(x) -> str:
    return hashlib.sha1(plain(x).encode()).hexdigest()[:12]


def look_of(per, obs) -> dict:
    """{what: digest} of one look, and its numbers `n`."""
    f, reg = per.facts, per.registry
    records = per.mob_tracker.records if per.mob_tracker is not None else None
    rest = {q.name: getattr(obs, q.name) for q in dataclasses.fields(obs) if q.name != "mobs"}
    out = {"us": digest(per.us.state()), "mobs": digest(records) if records is not None else "stopped", "players": digest(per.players.records), "events": digest(per.mob_events),
           "ours": digest(per.our_events), "spawns": digest(per.spawns.points), "facts": digest({n: reg.get(n) for n in reg.names("")}), "fit": digest(f.fit), "drops": digest(f.drops),
           "meters": digest(f.meters), "slots": digest(f.slots), "cam": digest((obs.cam, obs.scene_cam, obs.me_map, obs.map_pos, obs.hp_now, obs.mp_now, obs.exp_points)),
           "seen": digest([getattr(f, k) for k in SEEN]), "obs": digest(rest)}
    known = [m for m in records or () if m.confirmed]
    live = lambda rows, state, unseen: sum(state(m) in ("live", "hit") and (unseen(m) or 0) < 0.5 for m in rows)            # noqa: E731
    out["n"] = {"mob records": len(records or ()), "fit": len(f.fit or ()), "players": len(per.players.records), "our events": len(per.our_events),
                "in the record": live(obs.mobs, lambda m: m.get("state"), lambda m: m.get("unseen")), "camera": obs.scene_cam is not None,
                "rows": obs.scene_cam is None and not obs.mobs or [(m["id"], m["mob"], m["state"], m["x"], m["y"]) for m in obs.mobs]
                == [(m.id, m.kind, m.state, round(float(m.x), 1), round(float(m.y), 1)) for m in known]}
    return out


def replay(root: Path, out: Path, stays, timed: bool) -> None:
    w = ctypes.windll.kernel32
    w.GetCurrentProcess.restype = ctypes.c_void_p
    if timed:
        w.SetProcessAffinityMask(ctypes.c_void_p(w.GetCurrentProcess()), ctypes.c_size_t(0xFFFF))
    else:
        w.SetPriorityClass(ctypes.c_void_p(w.GetCurrentProcess()), 0x40)
    sys.path = [p for p in sys.path if not p or not Path(p).resolve().is_relative_to(ROOT)]
    for p in ("tools/perc/card", "tools/perc/replay", "tools/perc", "."):
        sys.path.insert(0, str(root / p))
    import cardperc
    import frames as rec
    import run as rig
    import neuro
    from neuro import profile
    for m in (neuro, cardperc, rec, rig):
        assert Path(m.__file__).resolve().is_relative_to(root), m.__file__
    res = {"root": str(root), "commit": commit(root), "stays": {}}
    for c in stays:
        stay, a, b, who = c.rsplit(":", 3)
        a, b = float(a), float(b)
        profile.set_active(who)
        clips, frames, keys_of = [rec.clip(q, False, "card_same", card=True) for q in stay.split("+")], [], []
        for cl in clips:
            F = [json.loads(q) for q in open(cl.run / "frames.jsonl", encoding="utf-8")]
            frames += [(cl.run, f) for f in [f for f in F if not f.get("drop") and a <= f["t"] < b][::2]]
            keys_of += [q for q in map(json.loads, open(cl.run / "keys.jsonl", encoding="utf-8")) if "key" in q and a <= q["t"] < b]
        assert len({cl.map_id for cl in clips}) == 1 and len({f["at"][0] & 1 if "at" in f else None for _, f in frames}) == 1, f"{c}: not one map, or the window moved by an odd column"
        cl, tag = clips[0], profile.active().self_tag()
        per = cardperc.build(cl.map_id, frames[0][1]["at"][0] & 1, tag) if rec.is_card(cl.run) else rig.bench_module().build(cl.map_id, self_tag=tag)[0]
        rows, i = [], 0
        for run, f in frames:
            img = rec.read(run, f"{f['n']:06d}.png")
            if img is None:
                continue
            keys = []
            while i < len(keys_of) and keys_of[i]["t"] <= f["t"]:
                keys.append({k: keys_of[i][k] for k in ("t", "key", "down")})
                i += 1
            t0 = time.perf_counter()
            obs = per.observe(img, f["t"], keys=keys)
            ms = 1000 * (time.perf_counter() - t0)
            rows.append((f["n"], None if timed else look_of(per, obs), ms, dict(per.parts)))
        res["stays"][c] = rows
        lost = 0 if timed else sum(not r[1]["n"]["camera"] for r in rows)
        print(f"{c} (map {cl.map_id}): {len(rows)} looks, {lost} without the camera{f', THE TRACKER STOPPED: {per.shadow_error}' if per.shadow_error else ''}", flush=True)
        del per
    Path(out).write_bytes(pickle.dumps(res))


def commit(root: Path) -> str:
    g = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True, text=True).stdout.strip()                     # noqa: E731
    return g("rev-parse", "--short=8", "HEAD") + (" with changes" if g("status", "--porcelain", "-uno", "--", "neuro", "tools") else "")


def compare(before: Path, after: Path) -> int:
    A, B = (pickle.loads(Path(p).read_bytes()) for p in (before, after))
    print(f"{A['commit']} against {B['commit']}")
    bad = 0
    for c, a in A["stays"].items():
        b = B["stays"].get(c)
        if b is None or [r[0] for r in a] != [r[0] for r in b]:
            print(f"{c}: NOT THE SAME FRAMES")
            bad += 1
            continue
        d = {k: [i for i, (x, y) in enumerate(zip(a, b)) if x[1][k] != y[1][k]] for k in WHAT}
        n = lambda R, k: sum(r[1]["n"][k] for r in R)                                                                      # noqa: E731
        differ = sorted({i for v in d.values() for i in v})
        bad += len(differ)
        print(f"{c}: {len(a)} looks, {len(differ)} differ" + (f", the first at frame {a[differ[0]][0]}: { {k: len(v) for k, v in d.items() if v} }" if differ else "")
              + f" | without the camera {len(a) - n(a, 'camera')}; sums: " + ", ".join(f"{k} {n(a, k)}" for k in ("mob records", "fit", "players", "our events"))
              + f" | obs.mobs: mobs a look {n(a, 'in the record') / len(a):.3f} -> {n(b, 'in the record') / len(b):.3f} (x {n(b, 'in the record') / max(1, n(a, 'in the record')):.3f});"
              + f" the tracker's confirmed records in {n(a, 'rows')} -> {n(b, 'rows')} looks")
    print("THE SAME IN EVERY LOOK" if not bad else f"{bad} LOOKS DIFFER")
    return 1 if bad else 0


def cost(folder: Path, before: Path, after: Path, rounds: int) -> None:
    import numpy as np
    folder.mkdir(parents=True, exist_ok=True)
    R = {"before": [], "after": []}
    for i in range(rounds):
        for w, root in (("before", before), ("after", after)):
            p = folder / f"cost_{w}_{i + 1}.pkl"
            subprocess.run([sys.executable, __file__, "replay", str(p), *STAYS_COST, "--root", str(root), "--time"], check=True, stdout=subprocess.DEVNULL)
            R[w].append(pickle.loads(p.read_bytes()))
    print(f"{R['before'][0]['commit']} against {R['after'][0]['commit']}: the ms of a look, each look's fastest of {rounds} rounds, the first {FIRST} of a stay left out")
    pc = lambda v: f"mean {np.mean(v):.2f}, p50 / p90 / p99 " + " / ".join(f"{x:.2f}" for x in np.percentile(v, [50, 90, 99]))       # noqa: E731
    for c in STAYS_COST:
        ms = {w: np.array([[r[2] for r in q["stays"][c][FIRST:]] for q in R[w]]) for w in R}
        best = {w: v.min(0) for w, v in ms.items()}
        d = best["after"] - best["before"]
        print(f"{c}: {len(d)} looks | before {pc(best['before'])} | after {pc(best['after'])} | paired: mean {d.mean():+.2f}, p10 / p50 / p90 "
              + " / ".join(f"{x:+.2f}" for x in np.percentile(d, [10, 50, 90])) + " | the rounds' p50 "
              + ", ".join(f"{w} {[round(float(np.median(v)), 2) for v in ms[w]]}" for w in ms))
        parts = {w: {k: np.mean([r[3].get(k, 0.0) for q in R[w] for r in q["stays"][c][FIRST:]]) for k in {k for r in R[w][0]["stays"][c] for k in r[3]}} for w in R}
        names = sorted(set(parts["before"]) | set(parts["after"]), key=lambda k: -abs(parts["after"].get(k, 0) - parts["before"].get(k, 0)))[:8]
        print("    the parts that moved most (mean ms): " + ", ".join(f"{k} {parts['before'].get(k, 0):.2f} -> {parts['after'].get(k, 0):.2f}" for k in names))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("replay")
    r.add_argument("out", type=Path)
    r.add_argument("stays", nargs="*")
    r.add_argument("--root", type=Path, default=ROOT)
    r.add_argument("--time", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("before", type=Path)
    c.add_argument("after", type=Path)
    s = sub.add_parser("cost")
    s.add_argument("folder", type=Path)
    s.add_argument("before", type=Path)
    s.add_argument("after", type=Path)
    s.add_argument("--rounds", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "compare":
        return compare(a.before, a.after)
    if a.cmd == "cost":
        cost(a.folder, a.before.resolve(), a.after.resolve(), a.rounds)
        return 0
    replay(a.root.resolve(), a.out, a.stays or STAYS, a.time)
    return 0


if __name__ == "__main__":
    sys.exit(main())
