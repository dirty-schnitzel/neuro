"""PLAN-simulator 7d C: MOBS THAT ARE THERE AND NOT TOLD TO THE BOT. The tracker's own record of a hunt or a kept replay, joined with hindsight: a mob seen here and seen again there was in between, too.
No game, no GPU; idle priority.

    python tools/sim/s7d_unseen.py SOURCE ...           shares by place, by the distance from us, by kind; how long -> s7d/unseen_SOURCE.json
    python tools/sim/s7d_unseen.py check | fit          the rule look.py has: held against recordings it was not measured on; written -> neuro/sim/data/mob_holes.json
    python tools/sim/s7d_unseen.py beside RUN ...       runs of s7d_runs.py read by the same program as the live hunts
    SOURCE: a live hunt cut down by dump_live.py (s7d/<name>.pkl), or a capture's name (t_scan.IDS; its kept replay)

TOLD   the tracker says "seen" and "live" or "hit": what Combat takes for a mob it can throw at and be touched by (situation.py `mob_ok`). A look COUNTS when the mob's middle is in the picture, 10 px inside
       its edges and under none of its windows (look.in_view), and it lives.
JOINED two tracks of one kind are one mob: the first was last told in the picture and never seen dying, the other begins at most AGAIN_S later, no farther than the kind walks in that time and 40 px, within 40 px of
       its height or on the same floor; not one that begins at a spawn point of its kind more than 1 s later (a birth). In between the mob is on the straight line."""
import json
import pickle
import sys
import zlib
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "brain"), str(ROOT)]
from h_lib import idle  # noqa: E402
from neuro.sim.look import WINDOWS  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7d")
AGAIN_S, CELL, OUT_S = 10.0, 60, 4.0
ALIVE = ("live", "hit")
MAP_OF = {"hA": 10001011}


def live(name: str) -> NS:
    rows = [r for r in pickle.loads((OUT / f"{name}.pkl").read_bytes()) if r[0] is not None and r[4] != "CONTROL"]             # (while the user played himself: not the bot's hunt)
    T = np.array([r[0] for r in rows])
    cam = np.array([r[1] or (np.nan, np.nan) for r in rows], float)
    me = np.array([(r[2][0], r[2][1]) if r[2] and r[2][0] is not None else (np.nan, np.nan) for r in rows], float)
    return NS(T=T, cam=cam, me=me, mobs=[[(m[0], m[1], m[2], m[3], m[5], m[6]) for m in r[3]] for r in rows], map=MAP_OF.get(name, 10003111), place=[r[2][2] if r[2] else None for r in rows])


def kept(name: str) -> NS:
    import mv_i0_card as I
    from capload import Cap
    from t_scan import IDS
    I._clean_cap()
    c = Cap(IDS.get(name, name))
    k = slice(0, None, 2)
    return NS(T=c.T[k], cam=np.array(c.cam, float)[k], me=np.array(c.me, float)[k], mobs=[[(m[0], m[1], m[2], m[3], m[5], m[5] in ALIVE) for m in ms] for ms in c.mobs[k]], map=int(c.stay["map"]), place=list(c.place[k]))


def simulated(name: str) -> NS:
    """A run of tools/sim/s7d_runs.py, as the bot was told it. The engine keeps a mob's number for ever; the tracker lets one go that was out of the picture for OUT_S (config Track.offscreen_s)."""
    d = pickle.loads(zlib.decompress((OUT / "runs" / f"{name}.pkl.z").read_bytes()))
    R, out, name_, mobs = d["rows"], {}, {}, []
    for r in R:
        v = []
        for m in r["mobs"]:
            if m[4] == "offscreen":
                t = out.setdefault(m[0], r["t"])
                if r["t"] - t > OUT_S:
                    name_[m[0]] = None
                    continue
            elif out.pop(m[0], None) is not None and m[0] in name_ and name_[m[0]] is None:
                name_[m[0]] = 10 ** 8 + len(mobs) * 100 + len(v)
            v.append((name_.get(m[0]) or m[0], *m[1:]))
        mobs.append(v)
    return NS(T=np.array([r["t"] for r in R]), cam=np.array([r["cam"] for r in R], float), me=np.array([(r["x"], r["y"]) if r["place"] else (np.nan, np.nan) for r in R], float),
              mobs=mobs, map=10003111, place=[r["place"] for r in R])


def load(name: str) -> NS:
    if (OUT / "runs" / f"{name}.pkl.z").exists():
        return simulated(name)
    return live(name) if (OUT / f"{name}.pkl").exists() else kept(name)


def tracks(d) -> tuple:
    """-> {id: looks, x, y, told of a mob joined}, how many joints."""
    from neuro.sim.world import map_of
    w, tr = map_of(d.map), {}
    for i, ms in enumerate(d.mobs):
        for m in ms:
            v = tr.setdefault(m[0], NS(kind=m[1], i=[], x=[], y=[], told=[], dead=None))
            if m[4] == "dying" and v.dead is None:
                v.dead = i
            v.i.append(i), v.x.append(m[2]), v.y.append(m[3]), v.told.append(bool(m[5]) and m[4] in ALIVE)
    tr = {k: v for k, v in tr.items() if sum(v.told) >= 4}
    for v in tr.values():
        v.first = next(k for k, q in enumerate(v.told) if q)
        v.last = max(k for k, q in enumerate(v.told) if q)
    speed = {k: (float(f["info"].get("speed") or 0) + 100) * 1.25 for k, f in w.files.items()}
    line = lambda x, y: min(((abs(f.y(x) - y), n) for n, f in w.terrain.floors.items() if f.left - 5 <= x <= f.right + 5), default=(99, 0))[1]                              # noqa: E731
    heads = sorted(tr, key=lambda k: tr[k].i[tr[k].first])
    taken, n = set(), 0
    root = {}
    for a in sorted(tr, key=lambda k: tr[k].i[tr[k].last]):
        v = tr[a]
        if v.dead is not None or not np.isfinite(d.cam[v.i[v.last]][0]):
            continue
        ia, xa, ya = v.i[v.last], v.x[v.last], v.y[v.last]
        if not 25 < xa - d.cam[ia][0] < 1341:
            continue
        best = None
        for b in heads:
            u = tr[b]
            ib = u.i[u.first]
            dt = d.T[ib] - d.T[ia]
            if dt <= 0 or b in taken or b == a or u.kind != v.kind:
                continue
            if dt > AGAIN_S:
                break
            xb, yb = u.x[u.first], u.y[u.first]
            if abs(xb - xa) > speed.get(u.kind, 125.0) * dt + 40 or abs(yb - ya) > 40 and line(xa, ya) != line(xb, yb):
                continue
            if dt > 1.0 and any(k == u.kind and abs(px - xb) < 12 and abs(py - yb) < 40 for px, py, k, _ in w.points):
                continue
            best = b
            break
        if best is not None:
            taken.add(best)
            root[best] = a
            n += 1
    out = {}
    for k, v in tr.items():
        r = k
        while r in root:
            r = root[r]
        q = out.setdefault(r, NS(kind=v.kind, i=[], x=[], y=[], dead=None, held=set()))
        q.held.update(v.i)                              # (the looks it was in the record at all, seen or remembered)
        t = [j for j, z in enumerate(v.told) if z]
        q.i += [v.i[j] for j in t]
        q.x += [v.x[j] for j in t]
        q.y += [v.y[j] for j in t]
        q.dead = v.dead if v.dead is not None else q.dead
    for q in out.values():
        o = np.argsort(q.i)
        q.i, q.x, q.y = np.array(q.i)[o], np.array(q.x)[o], np.array(q.y)[o]
    return out, n


def looks(d, q) -> tuple:
    """Every look from its first to its last sighting: the look, x, y, was it told, does the look count."""
    full = np.arange(q.i[0], q.i[-1] + 1)
    x, y = np.interp(full, q.i, q.x), np.interp(full, q.i, q.y)
    told = np.zeros(len(full), bool)
    told[q.i - q.i[0]] = True
    cx, cy = x - d.cam[full, 0], y - 20 - d.cam[full, 1]
    counts = np.isfinite(cx) & (cx >= 10) & (cx < 1356) & (cy >= 0) & (cy < 700)
    for a, b, e, f in WINDOWS:
        counts &= ~((cx >= a) & (cx < e) & (cy >= b) & (cy < f))
    return full, x, y, told, counts


US_PX, MOB_PX, LEVEL_PX = 30.0, 35.0, 25.0


def spans(d, full, lost, c) -> list:
    """The holes [(from, to)], without the ones no tracker was at work in: longer than AGAIN_S, or a gap between two looks."""
    e, out = np.flatnonzero(np.diff(np.r_[0, lost.astype(int), 0])), []
    for a, b in zip(e[::2], e[1::2]):
        if d.T[full[b - 1]] - d.T[full[a]] > AGAIN_S or np.any(np.diff(d.T[full[max(0, a - 1):b + 1]]) > 0.5):
            c[a:b] = lost[a:b] = False
        else:
            out.append((a, b))
    return out


def situations(name: str) -> dict:
    """By situation ("us" on it, another "mob" on it, or nothing: ""), cell and kind: the looks at which it was told or a hole began, the looks lost, and the holes [how long, after how long the tracker
    forgot it (None: it did not)]."""
    d = load(name)
    tr, _ = tracks(d)
    fps = 1 / float(np.median(np.diff(d.T)))
    at = defaultdict(list)                              # look -> [(mob, x, y)] of the told ones
    Q = []
    for k, q in tr.items():
        if len(q.i) >= 8:
            full, x, y, told, c = looks(d, q)
            lost = c & ~told
            Q.append((k, q, full, x, y, told, c, spans(d, full, lost, c)))
            for i, a, b in zip(full[c], x[c], y[c]):
                at[int(i)].append((k, a, b))
    out = defaultdict(lambda: [0, 0, []])
    for k, q, full, x, y, told, c, holes in Q:
        begin = {a: b for a, b in holes}
        inside = np.zeros(len(full), bool)
        for a, b in holes:
            inside[a + 1:b] = True
        for j in np.flatnonzero(c & ~inside):
            i = int(full[j])
            ux, uy = d.me[i]
            if abs(x[j] - ux) < US_PX and abs(y[j] - uy) < 60:
                w = "us"
            else:
                w = "mob" if any(o != k and abs(a - x[j]) < MOB_PX and abs(b - y[j]) < LEVEL_PX for o, a, b in at[i]) else ""
            v = out[f"{w}|{int(x[j] // CELL)},{int(y[j] // CELL)}|{q.kind}"]
            v[0] += 1
            if j in begin:
                b = begin[j]
                n = next((m for m in range(j, b) if int(full[m]) not in q.held), None)
                v[1] += b - j
                v[2].append([round(float(d.T[full[b - 1]] - d.T[full[j]] + 1 / fps), 2), None if n is None else round(float(d.T[full[n]] - d.T[full[j]]), 2)])
    return dict(out)


def measure(name: str) -> dict:
    d = load(name)
    tr, n = tracks(d)
    cells, gaps, near, kinds, over = defaultdict(lambda: [0, 0]), [], defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), 0
    for q in tr.values():
        if len(q.i) < 8:
            continue
        full, x, y, told, c = looks(d, q)
        lost = c & ~told
        holes = spans(d, full, lost, c)
        kinds[q.kind][0] += int(c.sum())
        kinds[q.kind][1] += int(lost.sum())
        for a, b, z in zip((x[c] // CELL).astype(int), (y[c] // CELL).astype(int), ~told[c]):
            cells[a, b][0] += 1
            cells[a, b][1] += int(z)
        dx, dy = np.abs(x - d.me[full, 0]), np.abs(y - d.me[full, 1])
        for a, b in ((0, 25), (25, 60), (60, 150), (150, 400), (400, 1400)):
            k = c & (dx >= a) & (dx < b) & (dy < 60)
            near[f"{a}-{b}"][0] += int(k.sum())
            near[f"{a}-{b}"][1] += int((k & ~told).sum())
        for a, b in holes:
            gaps.append([round(float(d.T[full[a]]), 2), round(float(d.T[full[b - 1]] - d.T[full[a]]) + 1 / 30, 2), round(float(x[a])), round(float(y[a])), int(q.kind), round(float(dx[a])) if np.isfinite(dx[a]) else None])
    looks_, lost = sum(v[0] for v in kinds.values()), sum(v[1] for v in kinds.values())
    out = dict(name=name, minutes=round(float(d.T[-1] - d.T[0]) / 60, 1), looks=looks_, lost=lost, joined=n, kinds={k: v for k, v in kinds.items()}, near=dict(near), cells={f"{a},{b}": v for (a, b), v in cells.items()}, gaps=gaps)
    (OUT / f"unseen_{name}.json").write_text(json.dumps(out), encoding="utf-8")
    return out


# ---- the rule: where a hole begins, how often, how long (simulator-plan/s7d/rules_C.txt, written before the check) ----------
MAPS = {"10003111": (("K3", "20261226_233516_card#0", "h7"), ("h52",)), "10001011": (("N5", "hA"), ("H2",))}
LOOKS, HOLES, SHARE, OWN = 60, 4, 0.10, 500


def pooled(names) -> dict:
    out = defaultdict(lambda: [0, 0, []])
    for n in names:
        for k, v in situations(n).items():
            out[k] = [out[k][0] + v[0], out[k][1] + v[1], out[k][2] + v[2]]
    return dict(out)


def split(S: dict, covered: set) -> dict:
    """{"cells": {cell: ..}, "us", "mob", "": ..}: a covered cell comes first."""
    out = {"cells": {}, "us": [0, 0, []], "mob": [0, 0, []], "": [0, 0, []]}
    for k, v in S.items():
        w, cell, _ = k.split("|")
        q = out["cells"].setdefault(cell, [0, 0, []]) if cell in covered else out[w]
        q[0], q[1], q[2] = q[0] + v[0], q[1] + v[1], q[2] + v[2]
    return out


def fit(names) -> tuple:
    """-> (split() of the pooled recordings, {kind: split() of its own}, the covered cells)."""
    S, cells = pooled(names), defaultdict(lambda: [0, 0, 0])
    for k, v in S.items():
        q = cells[k.split("|")[1]]
        q[0], q[1], q[2] = q[0] + v[0], q[1] + v[1], q[2] + len(v[2])
    covered = {c for c, (n, lost, holes) in cells.items() if n + lost >= LOOKS and holes >= HOLES and lost >= SHARE * (n + lost)}
    return split(S, covered), by_kind(S, covered), covered


def by_kind(S: dict, covered: set) -> dict:
    return {int(i): split({k: v for k, v in S.items() if k.endswith(f"|{i}")}, covered) for i in sorted({k.split("|")[2] for k in S}, key=int)}


def rows_of(F: dict, K: dict) -> dict:
    """{kind: {"cells": {cell: [looks, holes]}, "us", "mob", "else"}}: its own where it was seen on OWN looks, else everybody's; "0": a kind no recording holds."""
    out = {}
    for i, q in {0: F, **K}.items():
        own = lambda v, all_: [v[0], v[2]] if v[0] + v[1] >= OWN else [all_[0], all_[2]]                                       # noqa: E731
        cells, his = {}, [sum((x[k] for x in q["cells"].values()), [] if k == 2 else 0) for k in range(3)]
        for c, v in sorted(F["cells"].items()):
            mine = q["cells"].get(c, [0, 0, []])        # (the kind's own cell; seen there too seldom: all its covered cells; seen in them too seldom: everybody's cell)
            cells[c] = [v[0], v[2]] if not i or his[0] + his[1] < OWN else [mine[0], mine[2]] if mine[0] + mine[1] >= LOOKS else [his[0], his[2]]
        out[str(i)] = {"cells": cells, "us": own(q["us"], F["us"]), "mob": own(q["mob"], F["mob"]), "else": own(q[""], F[""])}
    return out


def foretold(rows: dict, S: dict, covered: set, kind=None) -> tuple:
    """-> (the share lost in S, the one the rows foretell for S's own looks)."""
    seconds = lambda q: sum(h[0] * 30 for h in q[1])                                                # noqa: E731
    looks_ = lost = say = 0.0
    for k, v in S.items():
        w, cell, i = k.split("|")
        if kind is not None and int(i) != kind:
            continue
        r = rows.get(i, rows["0"])
        q = r["cells"][cell] if cell in covered else r[w or "else"]
        n = v[0] + v[1]
        looks_, lost, say = looks_ + n, lost + v[1], say + n * seconds(q) / max(1.0, q[0] + seconds(q))
    return lost / max(1.0, looks_), say / max(1.0, looks_), looks_


def rule(what: str) -> None:
    """fit: -> neuro/sim/data/mob_holes.json; check: the fitted numbers beside the other recording's."""
    share = lambda v: v[1] / max(1, v[0] + v[1])                                                    # noqa: E731
    begun = lambda v: 30 * len(v[2]) / max(1, v[0])                                                 # noqa: E731
    out = {}
    for m, (fits, checks) in MAPS.items():
        F, K, covered = fit(fits)
        rows = rows_of(F, K)
        if m == "10003111":                             # (Henesys Hunting Ground II missed (d): not built)
            out[m] = rows
        every = [sum(v[i] for v in F["cells"].values()) for i in (0, 1)]
        print(f"map {m}, fitted on {', '.join(fits)}: {len(covered)} covered cells: {', '.join(f'{c} {share(v):.2f}' for c, v in sorted(F['cells'].items(), key=lambda q: -share(q[1])))}")
        if what != "check":
            continue
        for name in checks:
            S = pooled([name])
            C = split(S, covered)
            both = [sum(v[i] for v in C["cells"].values()) for i in (0, 1)]
            rest = share([sum(C[w][i] for w in ("us", "mob", "")) for i in (0, 1)])
            print(f"  {name}: (a) the covered cells lost {share(both):.3f} (fitted {share(every):.3f}), elsewhere {rest:.3f}; holes begun a second (b) " + "; ".join(
                f"{w or 'else'} {begun(C[w]):.3f} of {len(C[w][2])} (fitted {begun(F[w]):.3f}), {np.mean([h[0] for h in C[w][2]] or [0]):.2f} s long ({np.mean([h[0] for h in F[w][2]] or [0]):.2f})" for w in ("us", "mob", "")))
            print("      (c) lost in all {:.4f}, foretold {:.4f}".format(*foretold(rows, S, covered)))
            for i in K:
                a, b, n = foretold(rows, S, covered, i)
                if n >= 2000:
                    print(f"      (d) kind {i}: lost {a:.4f}, foretold {b:.4f} ({n:.0f} looks)")
    if what == "fit":
        f = ROOT / "neuro" / "sim" / "data" / "mob_holes.json"
        for m, kinds in json.loads(f.read_text(encoding="utf-8")).items():      # (`falls` was measured by another tool: s7/unnoticed/vis.py, falls.py)
            for i, q in kinds.items() if m in out else ():
                if "falls" in q and i in out[m]:
                    out[m][i]["falls"] = q["falls"]
        f.write_text(json.dumps({"what": WHAT, **out}, separators=(",", ":")), encoding="utf-8", newline="\n")
        print(f, f.stat().st_size >> 10, "KB")


def beside(names) -> None:
    """The simulated bot's own record read by the same program as the live ones': the runs s7d_runs.py kept, together, by situation."""
    F = set(json.loads((ROOT / "neuro/sim/data/mob_holes.json").read_text(encoding="utf-8"))["10003111"]["0"]["cells"])
    for who, v in (("live, 20261227_171931", ["h52"]), ("live, 20261227_144410", ["h7"]), (f"simulated, {len(names)} runs", names)):
        S = pooled(v)
        C = split(S, F)
        both = [sum(q[i] for q in C["cells"].values()) for i in (0, 1)]
        say = lambda q: f"{100 * q[1] / max(1, q[0] + q[1]):.1f} % of {q[0] + q[1]}"                 # noqa: E731
        near = [sum(q[i] for q in (*C["cells"].values(), C["us"], C["mob"], C[""])) for i in (0, 1)]
        kinds_ = {i: say([sum(z[k] for z in (*q["cells"].values(), q["us"], q["mob"], q[""])) for k in (0, 1)]) for i, q in by_kind(S, F).items()}
        print(f"  {who}: lost in all {say(near)}; covered cells {say(both)}, on us {say(C['us'])}, on another mob {say(C['mob'])}, else {say(C[''])}; by kind {kinds_}")


WHAT = ("Where a mob that is there is not told to the bot (look.py): map -> the client's mob id (0: any other) -> looks at which one was told or a hole began, and the holes begun there [s, after how many s the tracker forgot it; null: it "
        "remembered it all the time]. cells: the ones of 60 px that cover a mob (grass, a portal's light); us: within 30 px of us, 60 px in height; mob: another within 35 px, 25 px in height; else: anywhere "
        "else. Made by tools/sim/s7d_unseen.py fit from K3, CF and the bot's hunt 20261227_144410 (The Murky "
        "Swamp II); checked on 20261227_171931. falls: how often the FALL of a mob of that kind told until then is lost for good, in a covered cell and elsewhere, and after how many s it is forgotten: "
        "measured on 20261227_171931 (28 of 253 Jr. Necki), checked on 20261227_144410 (13 of 112); all other kinds 9 of some 2,120: none (PLAN-simulator, step-7-unnoticed-hits). (Henesys Hunting Ground II, from N5 and hunt a, did not pass its check on hunt 2: not here)")


def main(names) -> None:
    idle()
    if names[0] in ("fit", "check"):
        return rule(names[0])
    if names[0] == "beside":
        return beside(names[1:])
    for name in names:
        r = measure(name)
        g = np.array([q[1] for q in r["gaps"]] or [0.0])
        print(f"{name}: {r['minutes']} min, {r['looks']} looks at mobs in the picture, {100 * r['lost'] / r['looks']:.2f} % not told; {r['joined']} tracks joined; {len(r['gaps'])} holes, "
              f"{len(r['gaps']) / r['minutes']:.1f} a minute, p50 / p90 / longest {np.percentile(g, 50):.2f} / {np.percentile(g, 90):.2f} / {g.max():.2f} s; of 0.2 s and more: {(g >= 0.2).sum()}")
        print("    by kind", {k: f"{100 * b / max(1, a):.2f} % of {a}" for k, (a, b) in r["kinds"].items()})
        print("    by px from us (within 60 px of our height)", {k: f"{100 * b / max(1, a):.1f} % of {a}" for k, (a, b) in r["near"].items()})
        top = sorted(r["cells"].items(), key=lambda q: -q[1][1])[:9]
        print("    most lost at", ", ".join(f"{k}: {b}/{a} = {b / a:.2f}" for k, (a, b) in top), f"= {100 * sum(v[1] for _, v in top) / max(1, r['lost']):.0f} % of all")


if __name__ == "__main__":
    main(sys.argv[1:])
