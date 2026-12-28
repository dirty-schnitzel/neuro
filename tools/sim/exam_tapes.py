"""THE EXAM'S TAPES (neuro/sim/exam.py, players/tape.py): what it needs of a recording, written down once from its kept replay and the measured casts, so that the exam reads nothing else.
No game, no GPU.

    python tools/sim/exam_tapes.py [CAPTURE ... | follow]       -> <corpus>/work/sim/exam/tapes/<CAPTURE>.pkl, nine of them (150 MB in all, a minute); follow.pkl: what mobs did after a hit
    python tools/sim/exam_tapes.py K3 CF                        the two of 7c (s7c_lib.py: the replays with the new tag reader), each with follow_<CAPTURE>.pkl of its own; never beside the nine in one call

Again only when a tape itself changes: another recording, the tracker's replays or the casts read anew, or a rule of our body (neuro/nav/body.py: `bodies` is where it had us at each window's start).
The recording is read by c_windows.Tape (the capture's keys on the picture's clock, the joined tracks, the casts of PLAN-movement's measurement S2); H1 from the hunt's own log (c_h1.py)."""
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import c_windows as W  # noqa: E402
from neuro.config import corpus_root  # noqa: E402
from neuro.nav.body import Body  # noqa: E402
from neuro.sim.players.tape import LONG, Tape  # noqa: E402

OUT = corpus_root() / "work" / "sim" / "exam" / "tapes"
CAPS = ("REF", "K1", "K4", "M1", "M2", "N5", "JJ2", "H2", "H1")
SWAMP = ("K3", "CF")                       # (s7c_lib.py binds the libraries to other folders, so they are not read in one process with the nine)
EVERY = {"REF": 10.0}                       # s between two windows; else 5
CAST = ("t", "sw", "tg", "how", "tkind", "tdx", "tdy", "kind")


def steps(f, a: float, b: float, by: float = 0.25) -> list:
    """[(from when, f's value)] of a function that changes in steps, each change found to a microsecond."""
    out = [(a, f(a))]
    for t in np.arange(a + by, b + by, by):
        if f(float(t)) != out[-1][1]:
            lo, hi = float(t) - by, float(t)
            while hi - lo > 1e-6:
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if f(mid) == out[-1][1] else (lo, mid)
            out.append((hi, f(hi)))
    return out


def deaths(q) -> list:
    """Every death seen, ours or not, with its place (c_supply.py's rule)."""
    out, T, r = [], q.T, q.r

    def where(v, t):
        i = min(int(np.searchsorted(v.f, np.searchsorted(T, t))), len(v.f) - 1)
        return dict(id=v.id, td=t, x=float(v.x[i]), y=float(v.y[i]), kind=v.kind)
    for k in q.kills:
        v = q.tr.get(k["mob"])
        kind = k.get("kind") or k.get("ekind")
        if v is not None and v.died is not None:
            out.append({**where(v, v.died), "ours": True})
        elif kind:
            i = min(int(np.searchsorted(T, k["t"])), len(T) - 1)
            while i > 0 and not np.isfinite(r.x[i]):
                i -= 1
            out.append(dict(id=None, td=k["t"] + 0.3, x=float(r.x[i]), y=float(r.y[i]), kind=int(kind), ours=True))
    return out + [{**where(q.tr[i], t), "ours": False} for i, t in q.foreign.items()]


def flat(q) -> Tape:
    """c_windows.Tape -> the exam's."""
    r, T = q.r, q.T
    ev = [e for v in getattr(q.cp, "events", ()) for e in (v if isinstance(v, (list, tuple)) else [v]) if isinstance(e, dict) and e.get("ev") == "mob_new" and e.get("how") == "faded in"]
    keep = [a for a in Body.__slots__ if a not in ("map", "log", "c", "motion", "lag")]
    bodies = {}
    for t0 in np.arange(T[0] + 4.0, T[-1] - LONG - 2, EVERY.get(q.name, 5.0)):
        b = q.follow(float(t0))
        bodies[float(t0)] = None if b is None else {a: getattr(b, a) for a in keep}
    tracks = {i: SimpleNamespace(id=v.id, kind=v.kind, f=v.f.astype(np.int32), x=v.x, y=v.y, n=v.n, live=v.live, lf=v.lf.astype(np.int32), t0=v.t0, t1=v.t1, died=v.died) for i, v in q.tr.items()}
    return Tape(name=q.name, map_id=q.map_id, T=T, w=q.w, cam=np.array(q.cp.cam, float), lag=float(r.lag), place=np.asarray(r.place), node=np.asarray(r.node), x=np.asarray(r.x, float), y=np.asarray(r.y, float) - r.off,
                keys=[tuple(k) for k in q.keys], holds=[tuple(h) for h in r.log.holds], motions=steps(r.motion, float(T[0]), float(T[-1])), swings=steps(lambda t: float(q.c.swing(t)), float(T[0]) - 1, float(T[-1])),
                buffs=list(q.buffs), plain=list(q.plain), left_out=[tuple(x) for x in q.left_out], casts=[{k: c.get(k) for k in CAST} for c in q.casts], real=list(q.real),
                steps=sorted((float(k["t"]), float(k["exp"])) for k in q.kills), hits=[float(h["t"]) for h in q.hits], tracks=tracks, foreign=dict(q.foreign), last=dict(q.last),
                faded={q.rid(e["id"]) for e in ev}, dies=deaths(q), bodies=bodies)


def follow() -> None:
    """follow.pkl: the stretches after a hit the mob outlived, as s5_follow.py grades them; no video, no replay (h/data_*.pkl)."""
    import s5_follow as F
    import h_segs
    keep = ("cap", "kind", "tau", "x", "mx", "same", "ends", "vw", "dur")
    load, out = h_segs.load, {"the eleven recordings it was measured on": F.stretches(h_segs.MAIN)}
    h_segs.load = lambda c: F.read(c)
    out["REF, K1 and hunt 2, never used"] = F.stretches(list(F.FRESH))
    h_segs.load = load
    (OUT / "follow.pkl").write_bytes(pickle.dumps({k: [SimpleNamespace(**{a: getattr(s, a) for a in keep}) for s in v] for k, v in out.items()}, protocol=4))
    print("follow", {k: len(v) for k, v in out.items()}, (OUT / "follow.pkl").stat().st_size >> 20, "MB", flush=True)


def kept(S) -> list:
    return [SimpleNamespace(**{a: getattr(s, a) for a in ("cap", "kind", "tau", "x", "mx", "same", "ends", "vw", "dur")}) for s in S]


def swamp(caps) -> None:
    """The two of 7c: their casts first, then what the mobs did after a hit, by follow()'s own choice of stretches."""
    import s7c_lib as L
    W.S2 = L.S2.OUT
    for s in caps:
        L.casts(s)
    import h_lib
    import s5_follow as F
    h_lib.OUT, h_lib.S2 = L.OUT / "follow", L.S2.OUT
    h_lib.OUT.mkdir(exist_ok=True)
    for s in caps:
        h_lib.CAPS[s] = L.I.CARD[s]
        S = kept(F.stretches([s]))
        (OUT / f"follow_{s}.pkl").write_bytes(pickle.dumps(S, protocol=4))
        print("follow", s, len(S), "stretches", flush=True)


def main(caps) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if two := [c for c in caps if c in SWAMP]:
        if len(two) < len(caps):
            sys.exit(f"{', '.join(two)}: by themselves, not beside the nine")
        swamp(two)
    if not caps or "follow" in caps:
        follow()
    for s in [c for c in caps if c != "follow"] if caps else CAPS:
        q = flat(W.Tape(s))
        if s in SWAMP:                      # (the touches read off it, hit or MISS: s7c_touch.py)
            q.touched = sorted(float(r["t"]) for r in json.loads((OUT.parents[2] / "simulator-plan" / "s7c" / "t" / "hits.json").read_text(encoding="utf-8")) if r["s"] == s)
        d = {k: v for k, v in q.__dict__.items() if k not in ("kt", "ct", "order", "blow", "_jumps")}
        (OUT / f"{s}.pkl").write_bytes(pickle.dumps(d, protocol=4))
        print(s, len(q.keys), "keys,", len(q.casts), "casts,", len(q.real), "kills,", len(q.tracks), "tracks,", len(q.bodies), "windows,", len(q.motions), "speeds,", len(q.swings), "swings,",
              (OUT / f"{s}.pkl").stat().st_size >> 20, "MB", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
