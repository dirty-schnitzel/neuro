"""PLAN-utility step 5 (Rest), measurement H: one capture -> a small pickle with all the stops' questions need. Decodes nothing.

    python tools/brain/rest_h_load.py K1            # -> <rest\\h>\\cap_K1.pkl (one process a capture, idle priority)

Beeperz's and Neuralz's captures and JJ2 go through mv_a2_lib.A2 (the movement plan's; read there for every definition); SP (the
spearman) has no such data: Cap + amend_rests' ev_SP.pkl, casts = attack presses 0.3 s apart or more, reach 150 px.
`stops` = every run of 2 s or more with no play key in amend_rests' rest_runs, the chat ones too (marked).
"""
import ctypes
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
K32 = ctypes.windll.kernel32
K32.GetCurrentProcess.restype = ctypes.c_void_p
assert K32.SetPriorityClass(ctypes.c_void_p(K32.GetCurrentProcess()), 0x40)      # idle
MB = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build")
for p in (MB, MB / "tools" / "perc" / "track", MB / "tools" / "perc", MB / "tools" / "nav", MB / "tools" / "brain"):
    sys.path.insert(0, str(p))
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\rest\h")


def f(v):
    return np.array([np.nan if x is None else float(x) for x in v], np.float32)


def main(s):
    import mv_a2_lib as A2L
    import mv_a_lib as AL
    d = dict(name=s)
    if s == "SP":
        import amend_rests
        from capload import Cap
        A2L.I.register()
        cp = Cap("20261121_000219_2#0")
        with open(amend_rests.OUT / "ev_SP.pkl", "rb") as fh:
            e = AL._U(fh).load()
        e = e[0] if isinstance(e, tuple) else e
        e = AL.SimpleNamespace(**e) if isinstance(e, dict) else e
        T, x, y, pl, nd = cp.T, cp.me[:, 0], cp.me[:, 1], cp.place, cp.node
        floor = np.zeros(cp.n, int)
        last = 0
        for i in range(cp.n):
            if pl[i] == cp.STAND:
                last = nd[i]
            floor[i] = last
        casts, t0 = [], -9
        for t in e.casts:
            if t - t0 >= 0.3:
                casts.append(t)
                t0 = t
        d.update(reach=150, casts=casts, kills=[(t, v) for t, v in e.exp_steps], hits=[], buffs={}, players=None, moving=None,
                 rests=e.rest_runs, levelups=e.levelups, cap="20261121_000219_2#0", kept=cp.kept)
        rep = {int(i): int(i) for i in cp.g.ids if i > 0}
    else:
        if s == "JJ2":
            AL.CAPS["JJ2"] = "20261210_001917_1#0"
            AL.R = 300.0
        a = A2L.load(s)
        cp, e = a.cp, a.e
        T, x, y, pl, nd, floor = a.T, a.x, a.y, a.pl, a.nd, a.floor
        d.update(reach={"N5": 250, "JJ2": 300}.get(s, 400), casts=[r["t"] for r in a.casts], kills=[(k["t"], k["exp"]) for k in a.kills],
                 hits=[(h["t_hud"], h["size"]) for h in a.hits], buffs=a.c.buff, players=a.M["players"].astype(np.float32),
                 moving=a.M["moving"].astype(np.float32), rests=e.rest_runs, levelups=e.levelups, cap=AL.CAPS[s], kept=cp.kept,
                 a_rests=a.rests, X=[{k: v[k] for k in ("a", "b", "t0", "t1", "ropes", "kind")} for v in a.X], cl=a.cl)
        rep = a.rep
        with open(Path(AL.CORPUS) / "work" / "utility-plan" / "amend" / "rests" / f"ev_{s}.pkl", "rb") as fh:
            raw = AL._U(fh).load()                       # A2 cut the chat's runs out of e.rest_runs: all of them again
        raw = raw[0] if isinstance(raw, tuple) else raw
        d["rests"] = raw["rest_runs"] if isinstance(raw, dict) else raw.rest_runs
    g = cp.g
    live = [[(m[0], m[1], float(m[2]), float(m[3]), rep.get(int(m[4] or 0), int(m[4] or 0)), m[5]) for m in cp.mobs[i]]
            for i in range(0, cp.n, 6)]
    if s == "SP":                                        # its kept replay is older than the shadow tracker: step 5's cache of it
        import oldpickle
        F = oldpickle.loads(Path(r"F:\dev\maple-corpus\work\track-plan\step5\20261121_000219_2_0_frames.pkl").read_bytes())["frames"]
        assert len(F) == cp.n and np.allclose([q[1] for q in F], cp.T)
        out = {int(i): tuple(np.asarray(v, float) for v in g.outline(int(i))[:2]) for i in g.ids if i > 0}

        def node(x, y):
            return next((i for i, (ox, oy) in out.items() if ox.min() - 5 <= x <= ox.max() + 5 and abs(np.interp(x, ox, oy) - y) <= 15), 0)
        live = [[(m[0], m[1], m[4], m[5], node(m[4], m[5]), m[3]) for m in F[i][7]] for i in range(0, cp.n, 6)]
    d.update(T=T, x=np.asarray(x, np.float32), y=np.asarray(y, np.float32), pl=pl, nd=nd, floor=floor, hp=f(cp.hp), mp=f(cp.mp),
             hpm=f(cp.hp_max), mpm=f(cp.mp_max), exp=f(cp.exp), cam=cp.cam, mobs6=live, keys=cp.keys, pr=cp.pr, map=cp.stay["map"],
             mpos=[(i, p) for i, p in enumerate(cp.mpos) if p is not None][::1],
             ropes=[(-1 - k, float(g.rope_x[k]), float(g.rope_top[k]), float(g.rope_bottom[k])) for k in range(len(g.rope_x))],
             outl={int(i): tuple(np.asarray(v, float) for v in g.outline(int(i))[:2]) for i in g.ids if i > 0}, rep=rep,
             P=dict(STAND=cp.STAND, AIR=cp.AIR, ROPE=cp.ROPE), dir=str(cp.dir), chat=A2L.CHAT.get(s, []))
    if s == "M3":        # the stay starts 30.2 s into its session and amend_rests' grid is as long as the stay: its last 30 s are missing
        last = max(k["t"] for k in cp.keys)
        d["rests"] = [z for z in d["rests"] if z[1] > T[0]] + [(last, float(T[-1]), 0.0)]
    cur = Path(cp.dir) / "frames.jsonl"                  # the mouse on the host captures: px moved since the frame before
    q = [json.loads(v) for v in open(cur, encoding="utf-8")]
    q = {round(v["t"], 4): v.get("cur") for v in q if not v.get("drop")}
    xy = np.array([q.get(round(float(t), 4)) or (np.nan, np.nan) for t in T], float)
    d["mouse"] = np.nan_to_num(np.append(0, np.hypot(*np.diff(xy, axis=0).T))).astype(np.float32)
    d["mouse_out"] = np.isnan(xy[:, 0]) if np.isfinite(xy).any() else None
    with open(OUT / f"cap_{s}.pkl", "wb") as fh:
        pickle.dump(d, fh, protocol=pickle.HIGHEST_PROTOCOL)
    r = [z for z in d["rests"] if z[1] - z[0] >= 2]
    print(s, "stops", len(r), round(sum(z[1] - z[0] for z in r)), "s; a.rests", len(d.get("a_rests", [])), "T", T[0], T[-1])


if __name__ == "__main__":
    main(sys.argv[1])
