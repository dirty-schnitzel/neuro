"""Rest plan, part c, step 0: one small pickle a capture with all that part c counts (no frames, no GPU).

    python tools/brain/rest_c_cache.py REF K1 K2 K3 K4 N5 M1 M2 M3 JJ2 SP      -> <OUT>/cache_<name>.pkl

Movement captures through mv_a2_lib.load (the worktree movement-build, read only); JJ2 and SP from amend_rests' ev_*.pkl and
capload (casts there = amend_rests' own: JJ2 with an MP fall, SP every attack press; no classes, no floor's ids merged).
Fields: T, dt, x, y, floor, pl, cl (class a frame), live / shoot / own / seen_else / players (mobs a frame), casts
[(start, t, end, floor, killed, exp)], exp [(t, points)], rests [(t0, t1, ud_s)] of >= 2 s, buffs {name: [t]}, buff_pr,
loots, S (stays), X (changes of floor), hits, levelups, chat, runs (every stretch without a play key), keys (downs).
"""
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
MV = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build")
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(MV / "tools" / "brain"), str(MV / "tools" / "nav"), str(MV)]
import numpy as np  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\rest\c")
OUT.mkdir(parents=True, exist_ok=True)


def idle():
    """This process at IDLE priority (psutil is not in the .venv)."""
    import ctypes
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    assert k.SetPriorityClass(k.GetCurrentProcess(), 0x40)


def movement(s):
    # mv_a2_lib puts its own folder first when imported
    from mv_a2_lib import load
    a = load(s)
    M = a.M
    return dict(name=s, T=a.T, dt=a.dt, x=a.x, y=a.y, floor=a.floor, pl=a.pl, cl=a.cl, places=list(a.cp.PLACES),
                live=M["live"], shoot=M["shoot"], own=M["own_live"], seen_else=M["seen_else"], players=M["players"],
                casts=[(r["start"], r["t"], r["end"], r["floor"], r["kill_t"], r["exp"]) for r in a.casts],
                exp=[tuple(z) for z in a.e.exp_steps], rests=a.rests, buffs=a.c.buff, buff_pr=a.e.buff_pr, loots=a.e.loots,
                S=[(z["node"], z["ta"], z["tb"]) for z in a.S],
                X=[{k: z.get(k) for k in ("a", "b", "t0", "t1", "kind", "with")} for z in a.X],
                hits=[(h["t_hud"], h["onset"], h["size"]) for h in a.hits], levelups=a.e.levelups, chat=a.chat,
                runs=a.e.rest_runs, keys=[(e["t"], e["key"]) for e in a.cp.keys if e["down"]], map=a.cp.stay["map"],
                hp=a.c.hp, hpmax=a.c.hpmax, mp=a.c.mp)


def other(s):
    import amend_rests as RS
    from capload import Cap, LIVE, CORPUS

    class U(pickle.Unpickler):
        def find_class(self, m, n):
            return RS.Ev if n == "Ev" else super().find_class(m, n)
    with open(Path(CORPUS) / "work" / "utility-plan" / "amend" / "rests" / f"ev_{s}.pkl", "rb") as fh:
        e = U(fh).load()
    e = e[0] if isinstance(e, tuple) else e
    e = SimpleNamespace(**e) if isinstance(e, dict) else e
    cp = Cap(e.cap)
    n = cp.n
    live = np.zeros(n)
    for i in range(0, n, 6):
        live[i:i + 6] = sum(m[5] in LIVE for m in cp.mobs[i])
    casts = [(t, t, t + 0.7, int(cp.node[min(np.searchsorted(cp.T, t), n - 1)]), None, 0.0) for t in e.casts]
    t0, t1 = float(cp.T[0]), float(cp.T[-1])
    return dict(name=s, T=cp.T, dt=np.minimum(np.append(np.diff(cp.T), 1 / 60), 0.1), x=cp.me[:, 0], y=cp.me[:, 1], floor=cp.node,
                pl=cp.place, cl=None, places=list(cp.PLACES), live=live, casts=casts, exp=[tuple(z) for z in e.exp_steps],
                rests=[(max(a, t0), min(b, t1), u) for a, b, u in e.rest_runs if b - a >= 2 and b > t0 and a < t1],
                buffs={}, buff_pr=e.buff_pr, loots=e.loots, S=[], X=[], hits=[], levelups=e.levelups, chat=[], runs=e.rest_runs,
                keys=[(k["t"], k["key"]) for k in e.keys if k["down"]], map=cp.stay["map"])


def get(s):
    return pickle.loads((OUT / f"cache_{s}.pkl").read_bytes())


if __name__ == "__main__":
    idle()
    for s in sys.argv[1:]:
        d = other(s) if s in ("JJ2", "SP") else movement(s)
        (OUT / f"cache_{s}.pkl").write_bytes(pickle.dumps(d, protocol=4))
        print(s, d["map"], f"{(d['T'][-1] - d['T'][0]) / 60:.1f} min, casts {len(d['casts'])}, EXP steps {len(d['exp'])} sum "
              f"{sum(z[1] for z in d['exp']):.0f}, rests {len(d['rests'])} = {sum(b - a for a, b, _ in d['rests']):.0f} s, buffs "
              f"{ {k: len(v) for k, v in d['buffs'].items()} }, levelups {d['levelups']}", flush=True)
