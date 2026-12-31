"""PLAN-simulator 7d A: WHICH WAY A HIT THROWS US (docs/game_rules.md B2). The hits read off the recordings (t/hits.json: evidence T) against our own motion and the mob's, both from the kept replays.
No game, no GPU; idle priority. The rule and its test were written before the check: simulator-plan/s7d/rules_A.txt.

    python tools/sim/s7d_side.py fit            the eight recordings it is measured on: by the difference of the two speeds, by what the mob did; what decides when there is no difference
    python tools/sim/s7d_side.py check          four recordings it was not (K2, A1, A2, CLOSE): the rule beside "away from the mob's middle" (the bot's older hunts: swamp_hits/side_bot.py)
                                                 -> s7d/side_fit.json, side_check.json: a row a throw"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools" / "brain"), str(HERE.parents[1])]
from h_lib import idle  # noqa: E402

WORK = Path(r"F:\dev\maple-corpus\work\simulator-plan")
FIT, CHECK = ("K3", "K4", "M1", "M2", "N5", "JJ2", "REF", "K1"), ("K2", "A1", "A2", "CLOSE")
THR = 20.0
sign = lambda v: int(v > 0) - int(v < 0)                                                            # noqa: E731


def half(kind: int) -> float:
    q = json.loads((HERE.parents[1] / "assets/mcw/mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))["frames"]
    f = (q.get("stand") or q.get("move") or q.get("fly"))[0]
    return (f["rb"][0] - f["lt"][0]) / 2


def throws(cap: str) -> tuple:
    """-> [a row a throw], how many hits gave none."""
    import mv_i0_card as I
    from capload import Cap
    from t_scan import IDS
    I._clean_cap()
    c, rows, none = Cap(IDS[cap]), [], defaultdict(int)
    T, ok = c.T, np.isfinite(c.me[:, 0])
    x = np.interp(T, T[ok], c.me[ok, 0])
    near = np.interp(T, T[ok], T[ok]) - T                                   # (0 where our place is known)
    y = np.interp(T, T[ok], c.me[ok, 1])
    at = lambda t: int(np.clip(np.searchsorted(T, t), 0, len(T) - 1))       # noqa: E731
    for h in json.loads((WORK / "t" / "hits.json").read_text(encoding="utf-8")):
        if h["s"] != cap or h["what"] != "hit" or not h["text"]:
            continue
        t = h["t"]
        i = at(t)
        if c.place[i] in ("rope", 3) or c.place[at(t - 0.05)] in ("rope", 3) or c.place[i] == getattr(c, "ROPE", 3):
            none["on a rope"] += 1
            continue
        if t + 0.3 > T[-1] or t < 0.5 or not ok[at(t - 0.12):at(t + 0.25)].mean() > 0.7:
            none["our place"] += 1
            continue
        v1 = (x[at(t + 0.22)] - x[at(t + 0.08)]) / 0.14
        v0 = (x[at(t - 0.02)] - x[at(t - 0.12)]) / 0.10
        if abs(v1) < 40:
            none["no clear throw"] += 1
            continue
        best = None
        for m in c.mobs[at(t - 0.02)]:
            if m[5] in ("live", "hit", "tentative") and (not isinstance(h["kind"], int) or m[1] == h["kind"]):
                dx, dy = m[2] - x[i], m[3] - y[i]
                gap = max(0.0, abs(dx) - half(m[1]))
                if gap <= 14 and -62 <= dy <= 75 and (best is None or (gap, abs(dx)) < best[0]):
                    best = ((gap, abs(dx)), m)
        if best is None:
            none["no mob"] += 1
            continue
        m = best[1]
        before = [(T[j], q[2], q[5]) for j in range(at(t - 0.25), at(t - 0.01)) for q in c.mobs[j] if q[0] == m[0]]
        if len(before) < 4:
            none["no mob"] += 1
            continue
        late = [q for q in before if q[0] >= t - 0.14] or before
        mv = float(np.polyfit([q[0] for q in late], [q[1] for q in late], 1)[0]) if len(late) >= 3 else (before[-1][1] - before[0][1]) / max(1e-3, before[-1][0] - before[0][0])
        rows.append(dict(cap=cap, t=round(t, 2), way=sign(v1), v=round(v1), us=round(float(v0)), mob=round(mv), dx=round(float(m[2] - x[i]), 1), hit=m[5] == "hit", kind=int(m[1]), id=int(m[0])))
    return rows, dict(none)


def against(r, thr=THR) -> int:
    d = r["us"] - r["mob"]
    return -sign(d) if abs(d) >= thr else -sign(r["dx"]) or 1


def away(r) -> int:
    return -sign(r["dx"]) or 1


def told(name: str, v: list) -> None:
    if v:
        n = len(v)
        print(f"    {name:44s} n {n:4d}   against the difference {sum(against(r) == r['way'] for r in v):4d} = {np.mean([against(r) == r['way'] for r in v]):.2f}"
              f"   away from the middle {sum(away(r) == r['way'] for r in v):4d} = {np.mean([away(r) == r['way'] for r in v]):.2f}")


def main(what: str) -> None:
    idle()
    rows = []
    for cap in FIT if what == "fit" else CHECK:
        q, none = throws(cap)
        rows += q
        told(f"{cap}, without {none}", q)
    (WORK / "s7d" / f"side_{what}.json").write_text(json.dumps(rows, default=float), encoding="utf-8")
    told("ALL", rows)
    told("... where the two differ", [r for r in rows if against(r) != away(r)])
    if what == "fit":
        d = lambda r: abs(r["us"] - r["mob"])                                                       # noqa: E731
        for a, b in ((0, 10), (10, 20), (20, 30), (30, 45), (45, 70), (70, 110), (110, 999)):
            v = [r for r in rows if a <= d(r) < b]
            if v:
                print(f"    the difference {a:3d}-{b:3d} px/s: n {len(v):3d}, against it {np.mean([-sign(r['us'] - r['mob']) == r['way'] for r in v]):.2f}, away from the middle {np.mean([away(r) == r['way'] for r in v]):.2f}")
    told("we stand (under 30 px/s), it walks", [r for r in rows if abs(r["us"]) < 30 and abs(r["mob"]) >= 30])
    told("we move, it stands", [r for r in rows if abs(r["us"]) >= 30 and abs(r["mob"]) < 30])
    told("both move", [r for r in rows if abs(r["us"]) >= 30 and abs(r["mob"]) >= 30])
    told("neither", [r for r in rows if abs(r["us"]) < 30 and abs(r["mob"]) < 30])
    told("it is in its hit pose", [r for r in rows if r["hit"]])
    told("... and it slides (30 px/s and more)", [r for r in rows if r["hit"] and abs(r["mob"]) >= 30])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "check")
