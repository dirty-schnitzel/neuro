"""Movement plan, measurement B: the shared data of the mv_b_* scripts - for a capture, the mobs, the spawns seen and
the deaths from the REAL mob tracker's cache (track-plan/step5/<cap>_frames.pkl + the events graded on it), with the
scene camera of every frame, so that "was this place on screen at t" can be asked for any map point.

    d = load("REF")        REF R2 R3 (Line 1 <Area 1>), M1 M2 (Ant Tunnel IV); cached in OUT/data_<name>.pkl
    d["T"], d["cam"]       frame times (s), camera (map px of the screen's left top; nan = blind)
    d["me"]                our feet, map px (nan = not seen)
    d["births"]            {id, kind, how, t (appearance ~ the first sighting - 0.12 s), t_seen, x, y, point, cand}
    d["deaths"]            {id, kind, t (first die pose), by ("us" / "another" / "unknown"), how, x, y}
    d["ends"]              id -> (t, how) of tracks that ended otherwise
    d["tr"]                id -> arrays (frame index, x, y, seen, state 0 live 1 dying 2 other)
    d["pts"]               the spawn points: index, kind, x, y, node
    d["players"]           the players' track events

    python tools/brain/mv_b_data.py            builds all and prints the counts
"""
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT / "tools" / "perc" / "track", HERE, ROOT):
    sys.path.insert(0, str(p))

STEP5 = Path("F:/dev/maple-corpus/work/track-plan/step5")
OUT = Path("F:/dev/maple-corpus/work/movement-plan/B")
CAPS = {"REF": ("20261210_103325_2#0", "events_2b1"), "R2": ("20261121_000219_2#0", "events"),
        "R3": ("20261120_235747_1#0", "events"), "M1": ("20261126_200826_2#0", "events_2b1"),
        "M2": ("20261126_202434_4#0", "events_2b1")}
LATE = 0.12                                     # the fit sees a fading mob from ~0.14 opacity on (step 3b)
ST = {"live": 0, "hit": 0, "dying": 1}
SW, PLAY_H = 1366, 700


def load(name, rebuild=False):
    f = OUT / f"data_{name}.pkl"
    if f.exists() and not rebuild:
        return pickle.loads(f.read_bytes())
    d = build(name)
    f.write_bytes(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL))
    return d


def build(name):
    import capload
    import oldpickle
    from replay_events import REC
    cap, evf = CAPS[name]
    c = capload.Cap(cap)
    base = cap.replace("#", "_")
    F = oldpickle.loads((STEP5 / f"{base}_frames.pkl").read_bytes())["frames"]
    E = oldpickle.loads((STEP5 / f"{base}_{evf}.pkl").read_bytes())
    T = np.array([f[1] for f in F])
    assert c.n == len(F) and np.allclose(c.T, T), (c.n, len(F))
    ix = {k: i for i, k in enumerate(REC)}
    tr, first = {}, {}
    for i, f in enumerate(F):
        for m in f[7]:
            v = tr.setdefault(m[0], [])
            v.append((i, m[ix["x"]], m[ix["y"]], bool(m[ix["seen"]]), ST.get(m[ix["state"]], 2)))
            if m[0] not in first and m[ix["seen"]]:
                first[m[0]] = (T[i], m[ix["x"]], m[ix["y"]])
    g = c.g
    pts = [dict(i=int(g.spawn_index[k]), kind=int(g.spawn_kind[k]), x=float(g.spawn_x[k]), y=float(g.spawn_y[k]),
                node=int(g.spawn_node[k])) for k in range(len(g.spawn_kind))]
    births, deaths, ends, players = {}, [], {}, []
    for f in F:
        for e in f[8]:
            if e["ev"] == "mob_new" and e["id"] in first:
                t0, x, y = first[e["id"]]
                births[e["id"]] = dict(id=e["id"], kind=e["kind"], how=e["how"], t_seen=t0, x=x, y=y,
                                       t=t0 - LATE if e["how"] == "faded in" else t0, point=None)
        for e in f[8]:
            if e["ev"] == "spawn_seen" and e["id"] in births:
                births[e["id"]]["point"] = e["point"]
    for e in E["events"]:
        if e["ev"] == "mob_died":
            v = tr[e["id"]]
            j = min(int(np.searchsorted([q[0] for q in v], int(np.searchsorted(T, e["t"] - 1e-6)))), len(v) - 1)
            deaths.append(dict(id=e["id"], kind=e["kind"], t=e["t"], by=e["by"], credit=e.get("credit"),
                               how=e["how"], x=v[j][1], y=v[j][2]))
        elif e["ev"] in ("mob_left", "mob_gone"):
            ends[e["id"]] = (e["t"], e["how"])
        elif e["ev"].startswith("player"):
            players.append(e)
    exp = [(e["t"], e["d"], e["cause"], e.get("of")) for e in E["events"] if e["ev"] == "exp"]
    tr = {i: tuple(np.array(z) for z in zip(*v)) for i, v in tr.items()}
    return dict(name=name, cap=cap, map=c.stay["map"], T=T, cam=c.cam, me=c.me, births=births, deaths=deaths, ends=ends,
                tr=tr, pts=pts, players=players, exp=exp, pl=c.players)


if __name__ == "__main__":
    for n in CAPS:
        d = load(n, rebuild="--rebuild" in sys.argv)
        b = d["births"].values()
        T = d["T"]
        print(n, d["cap"], f"{len(T)} frames {T[-1] - T[0]:.0f} s, max gap {np.diff(T).max():.2f}, blind "
              f"{np.isnan(d['cam'][:, 0]).sum()};", Counter(x["how"] for x in b), "traced to a point",
              sum(x["point"] is not None for x in b), "deaths", Counter((x["by"], x["how"]) for x in d["deaths"]),
              "| players", Counter(e["ev"] for e in d["players"]))
