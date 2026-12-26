"""THE SIMULATOR'S EXAM (PLAN-movement, the amendment, section 4): ten measures of a hunt by ONE set of definitions for a simulated run (tests/
arena_floors.py), a real hunt and a recording of the user - and the verdict on a real hunt beside its forecast (sim_forecast.py).

    python tools/brain/sim_exam.py read HUNT_FOLDER [--off HUNT_FOLDER] [--forecast NAME]     a real hunt beside NAME_roam.jsonl / NAME_off.jsonl
    python tools/brain/sim_exam.py user [N5]            the user's column
    python tools/brain/sim_exam.py table NAME           the forecast alone
    python tools/brain/sim_exam.py again NAME           a forecast's kept runs read again, after a change of a definition

A hunt is read from its own folder (ticks.jsonl, keys.jsonl, log.txt): no recording, no kept replay, no GPU. A simulated run is WRITTEN AS SUCH A
FOLDER (`write`) and read by the same lines: the position the tracker made of the late picture, the keys as sent, the casts by the MP, the brain's
own log lines. sim_clocks.py comes first: it says whether the two files carry the same time.

THE BOT'S OWN PLAY ONLY (`played`): the looks of Control (the user plays), of a lost scene camera, of the 3 s after the end and OF A REST (the goal
`rest` has the look: PLAN-utility step 5) are cut out and the time closed up over them.

THE MEASURES. Kills, floor changes, visits: stands of 0.15 s or more by joined ground (brain/utility/places.py); a long floor: LONG px and more.
"Already walking" (A) and "still there" (B): over every last kill in reach, read ARRIVE s after the KEY of the killing shot, the moment its star
arrives (the EXP number changes 0.50-0.61 s after that key, another value each hunt, and 0.05 s of it moved A by 0.06): a steady walk key is down
then; no walk, up or down key for 1 s more. Pauses: mv_h_features' (0.3-3 s without a shot). On N5 and in 22 past hunts the definitions are those of
the review (F:/dev/maple-corpus/work/movement-plan/review/final/exam.py), whose numbers they give.

THE RULE (never tuned): the walk through the last kill shows - A over LINE with it, LINE or under without it - AND 7 of the 10 measures lie inside
their 5-95 % range of the forecast; with other players on the map 5 of the 7 that do not need the map alone."""
import json
import pickle
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from neuro.config import Config, corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "movement-plan" / "sim"
KEYS = ["kills a minute", "casts a kill", "floor changes a minute", "changes between long floors a minute", "kills a visit of a long floor",
        "length of such a visit, s", "failed moves in 10 minutes", "A: already walking at the last kill", "B: still there 1 s after it", "pauses a minute"]
A, B = KEYS[7], KEYS[8]
ALONE = {KEYS[0], KEYS[4], KEYS[5]}             # only with the map to ourselves
ARRIVE, LONG = 0.55, 600.0
LINE, NEED = 0.50, (7, 5)
OUTSIDE = ("CONTROL", "PAUSED", "AFTER", "STOP")
MOVES = ("moves that end on the ground foretold", "ropes caught, of tries from the air", "rope tries", "moves", "the body model's flags a minute", "the delay, s",
         "up / down turned round, the longest chain", "... turns an hour")
ROWS = ("the most failures of one link", "links that failed twice", "longest stay on small steps, s", "long floors with a kill", "stuck",
        "times off the marks", "longest way home, s")


# ---------------------------------------------------------------------------------------------------- a run as a hunt's folder
def write(w, folder: Path) -> Path:
    """A finished run of the arena with several floors (its `film` was on) as a hunt's folder."""
    steps, exp, k, name = sorted(w.exp_steps), 0, 0, {"attack": "space", "jump": "shift"}
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "ticks.jsonl", "w", encoding="utf-8") as f:
        for r in w.film:
            while k < len(steps) and steps[k][0] <= r["obs"]["t"]:
                exp += steps[k][1]
                k += 1
            r["obs"]["exp_points"] = exp
            f.write(json.dumps(r) + "\n")
    (folder / "keys.jsonl").write_text("\n".join(json.dumps({"t": round(x["t"], 4), "key": name.get(x["role"], x["role"]), "down": x["down"]}) for x in w.sent),
                                       encoding="utf-8")
    (folder / "log.txt").write_text(f"0.00s map recognised: {w.graph.map_id}\n0.00s reach {float(w.reg['us.throw_px'])} px\n"
                                    + "".join(f"{t:8.2f}s {x}\n" for t, x in w.lines), encoding="utf-8")
    return folder


def _out(r: dict) -> bool:
    """This look is not the bot's own play."""
    return r.get("mode") in OUTSIDE or ((r.get("timings") or {}).get("u") or {}).get("fg") == "rest"


def played(folder: Path) -> tuple:
    """A hunt cut to the bot's own play, the time closed up -> (folder, seconds left out)."""
    rows = [json.loads(x) for x in open(folder / "ticks.jsonl", encoding="utf-8")]
    out = [_out(r) for r in rows]
    if not any(out):
        return folder, 0.0
    d = Path(tempfile.mkdtemp(prefix="exam_")) / "hunt"
    d.mkdir()
    keep, cuts, off, exp, last, was, one = [], [], 0.0, 0, None, None, 1 / 30
    for r, x in zip(rows, out):
        if x:
            continue
        o = r["obs"]
        t, e = o["t"], o.get("exp_points")
        if was is None and out[0]:
            cuts.append((-1e9, t))                                  # (the keys before the bot's first look)
        if was is not None and t - was > 0.2:                       # a hole: the time and the EXP across it are not the bot's play
            cuts.append((was, t))
            off += t - was - one
            if last is not None and e is not None:
                exp += e - last
        was = t
        if e is not None:
            last = e
            o["exp_points"] = e - exp
        o["t"] = t - off
        keep.append(json.dumps({"obs": {k: o.get(k) for k in ("t", "me_map", "mp_now", "exp_points", "mobs")}, "timings": {}}))
    ks = []
    for x in open(folder / "keys.jsonl", encoding="utf-8"):
        k = json.loads(x)
        t = k["t"]
        if any(a < t < b and k["down"] for a, b in cuts):
            continue
        k["t"] = t - sum(min(max(t - a, 0.0), b - a - one) for a, b in cuts if a > -1e8)
        ks.append(json.dumps(k))
    (d / "ticks.jsonl").write_text("\n".join(keep), encoding="utf-8")
    (d / "keys.jsonl").write_text("\n".join(ks), encoding="utf-8")
    (d / "log.txt").write_bytes((folder / "log.txt").read_bytes())
    return d, sum(b - a for a, b in cuts if a > -1e8) + sum(out[-120:]) * one * all(out[-3:])


# ---------------------------------------------------------------------------------------------------- the measures
def places(map_id: int):
    from neuro.brain.utility.places import Places
    from neuro.track.graph import Graph
    p = Places(Graph.for_map(map_id, ROOT / "assets" / "mcw", edges=False), Config().utility)
    p.cut(250.0)
    return p


def visits(t, place, node, P, long=False) -> list:
    """[[ground, from, until]]: the stands of 0.15 s or more, joined over the air between two on one ground; long: of the long floors only."""
    seq = []
    for i in range(len(t)):
        k = P.ground_of(int(node[i])) if place[i] == "s" else None
        if k is None:
            continue
        if seq and seq[-1][0] == k:
            seq[-1][2] = t[i]
        else:
            seq.append([k, t[i], t[i]])
    out = []
    for k, a, b in seq:
        if b - a < 0.15 or long and P.grounds[k].length < LONG:
            continue
        if out and out[-1][0] == k:
            out[-1][2] = b
        else:
            out.append([k, a, b])
    return out


def structure(t, place, node, atk, kills, P, drop_rest: bool) -> dict:
    """Kills and floor changes a minute, the long floors' changes and kills a visit. A kill belongs to the visit its last key was pressed in."""
    vis, atk, kv = visits(t, place, node, P), np.asarray(sorted(atk)), Counter()
    for q in kills:
        c = atk[atk <= q - 0.25]
        c = c[-1] if len(c) and q - c[-1] < 2.0 else q - 0.5
        kv[next((j for j in range(len(vis)) if c < (vis[j + 1][1] if j + 1 < len(vis) else np.inf)), len(vis) - 1)] += 1
    minutes = (t[-1] - t[0]) / 60
    if drop_rest:                                                   # a recording of the user: a stand of 8 s or more with no cast is no play
        for _, a, b in vis:
            g = np.diff(np.concatenate([[a], atk[(atk >= a) & (atk <= b)], [b]]))
            minutes -= g[g > 8].sum() / 60
    lv = []
    for j, (k, a, b) in enumerate(vis):
        if P.grounds[k].length >= LONG:
            if lv and lv[-1][0] == k:
                lv[-1][1] += kv[j]
            else:
                lv.append([k, kv[j]])
    return dict(minutes=minutes, kills=len(kills) / minutes, changes=(len(vis) - 1) / minutes, long_changes=(len(lv) - 1) / minutes,
                long_kills=float(np.mean([v[1] for v in lv])) if lv else np.nan)


def last_kills(s, DT) -> np.ndarray:
    """Per last kill in reach: [the seconds from its star's arrival until a steady walk key, ... until any walk, up or down key]."""
    def walk(i):
        for q in range(i, i + 120):
            if s.dirk[q] and (s.dirk[q:q + 8] == s.dirk[q]).all():
                return (q - i) * DT
        return 6.0
    N, kt, atk, ud, out = len(s.t), np.sort(np.asarray(s.kt)), np.asarray(s.atk, float), s.D | s.U, []
    at = lambda t: int(min(N - 1, max(0, np.searchsorted(s.t, t, "right") - 1)))         # noqa: E731
    for k, a in enumerate(kt):
        i, c = at(a), atk[(atk > a - 1.6) & (atk <= a - 0.25)]
        j = at(c[-1] + ARRIVE) if len(c) else i
        if max(i, j) + 140 >= N or s.place[i] == "r":
            continue
        if not s.inreach[i + 6:i + 16].any() or (not (k + 1 < len(kt) and kt[k + 1] < a + 1.8) and not s.inreach[i + 24:i + 34].any() and s.inreach[i + 6]):
            w = walk(j)
            out.append((w, min(w, next(((q - j) * DT for q in range(j, j + 120) if q + 2 <= len(ud) and ud[q:q + 2].all()), 6.0))))
    return np.array(out, float).reshape(-1, 2)


def measures(s, P, failed: int | None, drop_rest=False) -> dict:
    """The ten of a stream (mv_h_lib's, derived). `failed`: the mover's failed moves; None: a recording of the user."""
    import mv_h_features as F
    import mv_h_lib as MH
    t, kills = np.asarray(s.t), [k for k, _ in s.kills]
    r = structure(t, s.place, s.node, s.atk, kills, P, drop_rest)
    c, rows, lv = last_kills(s, MH.DT), F.windows(s, F.events(s)), visits(t, s.place, s.node, P)
    long, length = [], []
    for k, a, b in lv:                                              # a visit of a long floor: until the next long floor
        if P.grounds[k].length >= LONG:
            if long and long[-1][0] == k:
                long[-1][2] = b
            else:
                long.append([k, a, b])
    length = [b - a for _, a, b in long]
    v = [r["kills"], len(s.atk) / max(1, len(kills)), r["changes"], r["long_changes"], r["long_kills"], np.median(length) if length else np.nan,
         None if failed is None else 10 * failed / r["minutes"], float(np.mean(c[:, 0] == 0)) if len(c) else None,
         float(np.mean(c[:, 1] > 1)) if len(c) else None, float(np.mean([x["pauses"] for x in rows])) if rows else None]
    atk = np.asarray(s.atk, float)
    lag = [d for d in (k - atk[atk <= k - 0.25][-1] for k in kills if (atk <= k - 0.25).any()) if d < 1.6]
    return {**{k: None if x is None or not np.isfinite(x) else round(float(x), 4) for k, x in zip(KEYS, v)}, "cases": len(c), "minutes": round(float(r["minutes"]), 2),
            "exp step s after the key": round(float(np.median(lag)), 3) if lag else None}


def gate_rows(s, P, log: str) -> dict:
    """The counted rows of a live gate that are not among the ten."""
    n = Counter(re.findall(r"go: (\w+ \S+>\S+) .*planned again", log))
    atk, stay, small, floors = np.asarray(s.atk, float), 0.0, None, set()
    ground = lambda i: P.ground_of(int(s.node[i])) if s.place[i] == "s" else None        # noqa: E731
    for i in range(len(s.t)):
        g = ground(i)
        if g is None or g < 0:
            continue
        if P.grounds[g].length >= LONG:
            if small is not None:
                stay, small = max(stay, s.t[i] - small), None
        elif small is None or ((atk > small) & (atk <= s.t[i])).any():
            small = s.t[i]
    if small is not None:
        stay = max(stay, s.t[-1] - small)
    for k, _ in s.kills:
        c = atk[(atk > k - 2.0) & (atk <= k - 0.25)]
        if len(c):
            i = next((i for i in range(int(np.searchsorted(s.t, c[-1], "right")) - 1, -1, -1) if s.place[i] == "s"), None)
            g = None if i is None else ground(i)
            if g is not None and g >= 0 and P.grounds[g].length >= LONG:
                floors.add(g)
    return {ROWS[0]: max(n.values(), default=0), ROWS[1]: sum(v >= 2 for v in n.values()), ROWS[2]: round(float(stay), 1), ROWS[3]: len(floors),
            ROWS[4]: len(re.findall(r"stuck: ", log)), ROWS[5]: len(re.findall(r"off the marks: ", log)),
            ROWS[6]: max(map(float, re.findall(r"home on the marks after ([\d.]+) s", log)), default=0.0)}


def climb_turns(keys, near: float = 0.6) -> tuple:
    """(the longest chain, all of them): up after down or down after up within `near` s, one after another - a climb that cannot make up its mind."""
    v = [(e["t"], e["key"]) for e in keys if e.get("down") and e.get("key") in ("up", "down")]
    n = run = most = 0
    for (t0, a), (t1, b) in zip(v, v[1:]):
        run = run + 1 if a != b and t1 - t0 < near else 0
        n, most = n + (run > 0), max(most, run)
    return most, n


def move_rows(folder, P) -> dict:
    """What became of the mover's moves (brain/utility/mover.py's own rows in the ticks: PLAN-movement MV-3): the ground told BEFORE the key against the one
    the tracker then saw, both as joined grounds; the ropes tried from the air. {}: a hunt of the old mover."""
    moves, body, t0, t = [], None, None, None
    for line in open(Path(folder) / "ticks.jsonl", encoding="utf-8"):
        if '"body"' not in line and '"moves"' not in line:
            continue
        r = json.loads(line)
        w = (((((r.get("timings") or {}).get("u") or {}).get("goals") or {}).get("combat") or {}).get("terms") or {}).get("where") or {}
        moves += w.get("moves") or []
        body = w.get("body") or body
        t = r["obs"]["t"]
        t0 = t if t0 is None else t0
    if body is None:
        return {}
    name = lambda v: v[1] if v[1] < 0 else P.ground_of(int(v[1]))           # noqa: E731
    same = [m["got"] is not None and (bool(m["ok"]) if m["good"] else m["got"][0] == m["said"][0] and name(m["got"]) == name(m["said"])) for m in moves]
    f = Path(folder) / "keys.jsonl"
    most, turns = climb_turns(map(json.loads, open(f, encoding="utf-8"))) if f.exists() else (0, 0)
    ropes = [m["ok"] for m in moves if m["kind"] == "grab" or m["kind"] == "leap" and m["dst"] < 0]
    return dict(zip(MOVES, (round(float(np.mean(same)), 4) if same else None, round(float(np.mean(ropes)), 4) if ropes else None, len(ropes), len(moves),
                            round(60 * body["flags"] / max(1.0, t - t0), 2), body["lag"], most, round(3600 * turns / max(1.0, t - t0), 1))))


def hunt(folder, reach: float = 250.0) -> dict:
    """The ten and the counted rows of a hunt's folder. `reach`: the character's (a simulated run's folder says its own)."""
    import mv_h_lib as MH
    whole = Path(folder).resolve()
    folder, left = played(whole)
    log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
    P = places(int(re.search(r"map (?:recognised: )?(\d{6,9})", log)[1]))
    m = re.search(r"reach ([\d.]+) px", log)
    keep = MH.CACHE, MH.RUNS, MH._mp_casts
    MH.CACHE, MH.RUNS = Path(tempfile.mkdtemp()), folder.parent
    MH.BOT["exam"] = (folder.name, "utility", "claw", float(m[1]) if m else reach)

    def casts(T, mp, pr, cost):                                     # the skill's own cost: the commonest fall of MP in this run
        q = [x for x in mp if x is not None]
        f = [a - b for a, b in zip(q, q[1:]) if 4 <= a - b <= 60]
        return keep[2](T, mp, pr, max(set(f), key=f.count) if f else cost)
    MH._mp_casts = casts
    try:
        s = MH.bot("exam")
        return {**measures(s, P, len(re.findall(r"go: .*planned again", log))), **gate_rows(s, P, log), **move_rows(whole, P), "s left out": round(left, 1)}
    finally:
        shutil.rmtree(MH.CACHE, ignore_errors=True)
        MH.CACHE, MH.RUNS, MH._mp_casts = keep
        if folder.parent.name.startswith("exam_"):
            shutil.rmtree(folder.parent, ignore_errors=True)


def simulated(w, keep: Path | None = None) -> dict:
    """A finished run of the arena read as a hunt's folder; `keep`: zipped there (sim_clocks.py, `again`)."""
    d = Path(tempfile.mkdtemp(prefix="simulated_"))
    try:
        write(w, d / "hunt")
        if keep:
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.make_archive(str(keep), "zip", d / "hunt")
        return hunt(d / "hunt")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def user(name="N5") -> dict:
    import mv_h_lib as MH
    s = MH.derive(pickle.loads((corpus_root() / "work" / "movement-plan" / "H2" / "streams" / f"{name}_aligned.pkl").read_bytes()))
    return measures(s, places(int(s.map)), None, drop_rest=True)


# ---------------------------------------------------------------------------------------------------- beside a forecast
def forecast(name: str) -> list | None:
    f = OUT / f"{name}.jsonl"
    return [json.loads(x)["exam"] for x in open(f, encoding="utf-8")] if f.exists() else None


def span(rows, k) -> tuple:
    return tuple(np.percentile([x[k] for x in rows if x[k] is not None], [5, 50, 95]))


def shows(on: dict, off: dict | None) -> bool:
    """The walk through the last kill shows."""
    return on[A] is not None and on[A] > LINE and (off is None or off[A] is not None and off[A] <= LINE)


def verdict(on: dict, off: dict | None, rows, alone=True) -> tuple:
    """-> (the walk shows, how many measures are inside, how many count)"""
    K = [k for k in KEYS if alone or k not in ALONE]
    return shows(on, off), sum(on[k] is not None and span(rows, k)[0] - 1e-9 <= on[k] <= span(rows, k)[2] + 1e-9 for k in K), len(K)


def report(on: dict, off: dict | None, FON, FOFF) -> str:
    """The table and the verdict."""
    say = lambda r, k: f"{span(r, k)[1]:.2f} [{span(r, k)[0]:.2f}-{span(r, k)[2]:.2f}]"      # noqa: E731
    out = [f"{'':40s}{'forecast [5-95 %]':>24s}{'this hunt':>12s}{'':10s}" + (f"{'off: forecast':>24s}{'off: hunt':>12s}" if off else "")]
    for k in KEYS:
        lo, _, hi = span(FON, k)
        x = on[k]
        line = f"{k:40s}{say(FON, k):>24s}{'-' if x is None else f'{x:.2f}':>12s}{'' if x is None else '  inside' if lo - 1e-9 <= x <= hi + 1e-9 else '  OUTSIDE':10s}"
        if off:
            line += f"{say(FOFF, k) if FOFF else '-':>24s}{'-' if off[k] is None else f'{off[k]:.2f}':>12s}"
        out.append(line)
    for h, x in (("this hunt", on), ("off", off)):
        if x:
            out.append(f"{h}: " + ", ".join(f"{k} {x[k]}" for k in ("minutes", "s left out", "cases", *ROWS, *MOVES, "exp step s after the key") if k in x))
    c, n, m = verdict(on, off, FON)
    n2, m2 = verdict(on, off, FON, False)[1:]
    out.append(f"the walk through the last kill shows: {c}{'' if off else ' (no --off given: hunt 2 only)'} | inside: {n} of {m} (with other players on the map {n2} of {m2})")
    length = float(np.median([x["minutes"] for x in FON]))
    if abs(on["minutes"] - length) > 0.1 * length:
        out.append(f"NO VERDICT: this hunt has {on['minutes']:.1f} minutes of play, the forecast's runs {length:.1f}: make a forecast of its length first "
                   f"(sim_forecast.py --seconds {60 * on['minutes']:.0f}), then read again")
    else:
        out.append(f"VERDICT: with the map to ourselves the simulator {'PASSES' if c and n >= NEED[0] else 'FAILS'} (needs {NEED[0]} of {m}); with other players on it, it "
                   f"{'PASSES' if c and n2 >= NEED[1] else 'FAILS'} (needs {NEED[1]} of {m2})")
    return "\n".join(out)


def main(argv):
    what = argv[0] if argv else ""
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d         # noqa: E731
    if what == "user":
        print(json.dumps(user(*argv[1:2]), indent=1))
    elif what == "again":
        for f in sorted(OUT.glob(f"{argv[1]}*.jsonl")):
            rows = [json.loads(x) for x in open(f, encoding="utf-8")]
            for r in rows:
                z = OUT / "runs" / f"{f.stem}_{r['seed']}.zip"
                if "exam" in r and z.exists():
                    d = Path(tempfile.mkdtemp(prefix="simulated_"))
                    shutil.unpack_archive(z, d / "hunt")
                    r["exam"] = hunt(d / "hunt")
                    shutil.rmtree(d, ignore_errors=True)
            f.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            print(f.name, len(rows), "rows")
    elif what in ("read", "table"):
        name = arg("--forecast") or argv[1]
        FON, FOFF = forecast(f"{name}_roam"), forecast(f"{arg('--forecast-off', name)}_off")
        if FON is None:
            sys.exit(f"no {OUT / (name + '_roam.jsonl')}: sim_forecast.py {name} first")
        if what == "read":
            print(report(hunt(argv[1]), hunt(arg("--off")) if arg("--off") else None, FON, FOFF))
        else:
            for k in KEYS:
                print(f"   {k:40s} " + " | ".join("{1:.2f} [{0:.2f}-{2:.2f}]".format(*span(r, k)) for r in (FON, FOFF) if r))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
