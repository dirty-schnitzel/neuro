"""WHICH MOBS IN THE STAR'S BAND ARE HIT (PLAN-simulator, the repair 7b, B): its edges by the mob's body, and what hides a mob in it. No game, no GPU; idle priority; kept replays and stored casts.

    python tools/sim/s7b_poses.py CAPTURE ...       first: the picture each mob stood in, out of the kept replays
    python tools/sim/s7b_band.py read [CAPTURE ...] every throw of eleven recordings (its MP fell) with every mob near the band where he and the mobs were when the game took the key (the key + the recording's
                                                    lag) -> simulator-plan/s7b/near.json. Two sets of edges for each: its standing body's, as the engine had it, and its picture's
    python tools/sim/s7b_band.py bodies             casts with one mob alone near the band: the share hit by how far inside each edge it was, by the one body and by the other
    python tools/sim/s7b_band.py hidden             casts whose nearest mob is in the band: the share hit, by what lies across the way from his hand to the top of its body; and where the hand and the way's
                                                    end lie best, on two halves of the recordings apart
    python tools/sim/s7b_band.py fresh              the same on casts it was not read from: PLAN-damage's (six runs of the bot and three recordings of his on Perion Street Corner, outcomes by the numbers
                                                    drawn), and the bot's live hunts 1, 2, a and b by their own files

NOT COUNTED: a mob under 1 s old, one that an earlier cast has killed, one within our fist's reach from the ground."""
import argparse
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7b")
SLOPE = Path(r"F:\dev\maple-corpus\work\utility-plan\damage\slope")
CAPS = ("REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3", "N5", "JJ2", "H2")
HALVES = ("K1", "K2", "K3", "M3"), ("REF", "K4", "M1", "M2", "N5", "H2", "JJ2")
HAND = 28.0                                 # px over our feet: the band's own centre line
INSIDE = 4.0                                # px inside every edge: in the band for sure


def edges(d: float, box: tuple, feet: float, facing: int, band: tuple) -> list:
    """How far inside the band a mob's body is, px (under 0: outside): over its lower edge, under its upper one, before its far end, past its start."""
    left, top, right, low = box if len(box) == 4 else (*box, 0.0)
    x0, x1, up, half, widen = band
    lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
    h = half + widen * max(0.0, min(hi, x1) - x0)
    return [round(v, 1) for v in (-up + h - (feet + top), (feet + low) + up + h, x1 - lo, hi - x0)]


def grounds(map_id: int) -> np.ndarray:
    from neuro.sim.world import map_of
    return map_of(map_id).grounds


def across(g: np.ndarray, ax: float, ay: float, bx: float, by: float) -> str:
    """What lies across the way from (ax, ay) to (bx, by): "a floor, going down" through it; "a floor, going up"; "nothing"."""
    if abs(bx - ax) < 1.0:
        return "nothing"
    x1, y1, x2, y2 = g
    lo, hi = np.maximum(x1, min(ax, bx)), np.minimum(x2, max(ax, bx))
    s, f = (y2 - y1) / (x2 - x1), (by - ay) / (bx - ax)
    a, b = (lo, hi) if bx > ax else (hi, lo)
    under = lambda x: ay + f * (x - ax) - y1 - s * (x - x1)                                          # noqa: E731
    u, v, on = under(a), under(b), lo < hi
    return "a floor, going down" if np.any(on & (u <= 0) & (v > 0)) else "a floor, going up" if np.any(on & (u > 0) & (v <= 0)) else "nothing"


# ---- the recordings ---------------------------------------------------------------------------------------------------------
def read(a) -> None:
    import c_windows as W
    from s5_doomed import REACH, kind
    import s7b_casts as C
    W.k_.SetPriorityClass(W.ctypes.c_void_p(W.k_.GetCurrentProcess()), 0x40)
    out = {}
    for cap in a.names or CAPS:
        tape = W.Tape(cap)
        r, T, band, rows = tape.r, tape.T, (65.0, REACH.get(cap, 400.0), 28.0, 12.25, 0.25), []
        poses = pickle.loads((OUT / f"poses_{cap}.pkl").read_bytes())
        killed = {k["mob"]: tape.casts[k["cast"]]["t"] for k in tape.kills if k["mob"] is not None and k["cast"] is not None}
        for c in tape.casts:
            i = min(int(np.searchsorted(T, c["t"] + r.lag, "right")) - 1, len(T) - 1)
            if r.place[i] < 0 or not np.isfinite(r.x[i]):
                continue
            ux, uy, f, near = float(r.x[i]), float(r.y[i] - r.off), c["f"], []
            for m in tape.cp.mobs[i]:
                k = tape.rid(m[0])
                if k not in tape.tr or m[5] not in ("live", "hit") or killed.get(k, 1e18) < c["t"] - 0.05:
                    continue
                v, d, dy = tape.tr[k], (m[2] - ux) * f, m[3] - uy
                if not -20 < d < 560 or abs(dy) > 200 or c["t"] + r.lag - v.t0 < 1.0:
                    continue
                q, stands = poses.get(i, {}).get(m[0]), (*kind(v.kind).box, 0.0)
                body = C.body_of(v.kind, *q) if q else None
                near.append({"mob": k, "kind": v.kind, "d": round(d, 1), "dy": round(dy, 1), "standing": edges(d, stands, dy, f, band), "its picture's": edges(d, body or stands, dy, f, band),
                             "top": (body or stands)[1], "low": (body or stands)[3]})
            rows.append({"t": round(c["t"], 3), "air": bool(r.place[i] != W.STAND), "f": f, "us": [ux, uy], "near": near, "hit": c["tg"] if c["how"] in ("kill", "react") and not c["dry"] else None})
        out[cap] = {"map": tape.map_id, "rows": rows}
        print(cap, len(rows), flush=True)
    (OUT / "near.json").write_text(json.dumps(out), encoding="utf-8")


def near() -> dict:
    return json.loads((OUT / "near.json").read_text(encoding="utf-8"))


def fist(r: dict) -> bool:
    return not r["air"] and any(-11 <= m["d"] <= 92 for m in r["near"])


def bodies(a) -> None:
    d, cuts = near(), (-20, -10, -5, 0, 5, 10, 20, 400)
    for name, caps in (("K1 K2 K3 M3", HALVES[0]), ("the seven others", HALVES[1])):
        for body in ("standing", "its picture's"):
            print(f"{name}: hit, of the casts with one mob alone near the band, by how far inside (px) - {body} body")
            for j, edge in enumerate(("lower edge", "upper edge", "far end", "start")):
                v = []
                for r in (r for c in caps for r in d[c]["rows"]):
                    q = [m for m in r["near"] if min(m[body]) >= -20]
                    if len(q) != 1 or fist(r) or r["hit"] not in (None, q[0]["mob"]):
                        continue
                    e = q[0][body]
                    if int(np.argmin(e)) == j and sorted(e)[1] >= 20:
                        v.append((e[j], r["hit"] is not None))
                print(f"    {edge:11s}" + "  ".join(f"{lo}..{hi}: {sum(h for e, h in v if lo <= e < hi)}/{sum(lo <= e < hi for e, _ in v)}" for lo, hi in zip(cuts, cuts[1:])))


def nearest(r: dict, body: str = "its picture's"):
    q = [m for m in r["near"] if min(m[body]) >= INSIDE]
    return min(q, key=lambda m: abs(m["d"])) if q and not fist(r) else None


def hidden(a) -> None:
    d = near()
    for name, caps in (("K1 K2 K3 M3", HALVES[0]), ("the seven others", HALVES[1])):
        n, rows = Counter(), []
        for g, r in ((grounds(d[c]["map"]), r) for c in caps for r in d[c]["rows"]):
            m = nearest(r)
            if m:
                rows.append((g, r, m))
                (ux, uy), hit = r["us"], r["hit"] == m["mob"]
                by = uy + m["dy"] + m["top"]
                n["its top higher than his hand" if by <= uy - HAND else "lower", across(g, ux, uy - HAND, ux + m["d"] * r["f"], by), hit] += 1
        print(name)
        for w in sorted({k[:2] for k in n}):
            print(f"    {w[0]:28s}, across the way {w[1]:20s}: hit {n[(*w, True)]:5d}, not hit {n[(*w, False)]:4d}")
        print("    the way's end, a share of the body under its top; not hit / hit of the casts with a floor across, going down")
        for hand in (18, 23, 28, 33, 38):
            out = []
            for share in (-0.2, -0.1, 0.0, 0.1, 0.2, 0.35, 0.5):
                k = Counter()
                for g, r, m in rows:
                    (ux, uy), by = r["us"], r["us"][1] + m["dy"] + m["top"] + share * (m["low"] - m["top"])
                    if by > uy - hand and across(g, ux, uy - hand, ux + m["d"] * r["f"], by) == "a floor, going down":
                        k[r["hit"] == m["mob"]] += 1
                out.append(f"{share:+.2f}: {k[False]:2d} / {k[True]:2d}")
            print(f"      his hand {hand} px over his feet   " + "   ".join(out))


def fresh(a) -> None:
    import s7b_casts as C
    n = defaultdict(Counter)
    for f in ("v3", "d5"):
        for c in pickle.loads((SLOPE / f / "casts.pkl").read_bytes()):
            if c["src"] == "pairs" or c["outcome"] not in ("hit", "over", "hit-trk") or c["snap"].get(0.017, (None,))[0] is None:
                continue
            ux, uy, mobs = c["snap"][0.017]
            q, band = [], (65.0, float(c["R"]), 28.0, 12.25, 0.25)
            for i, k, x, y, *state in mobs:
                e = edges((x - ux) * c["f"], C._box(k), y - uy, c["f"], band)
                if min(e) >= 0 and (not state or state[0] in ("live", "hit")):
                    q.append((abs(x - ux), i, k, x, y))
            if q:
                _, i, k, x, y = min(q)
                by = y + C._box(k)[1]
                n["PLAN-damage's, " + c["src"]]["lower" if by > uy - HAND else "its top higher than his hand", across(grounds(c["map"]), ux, uy - HAND, x, by), c["outcome"] != "over" and c.get("hit_mob") == i] += 1
    for name in ("1", "2", "a", "b"):
        h = C.hunt(name)
        for r in C.judged(h):
            m = next((m for m in sorted(r["near"], key=lambda m: m["d"]) if min(m["edges"]) >= 0), None)
            if m is not None and not (r["place"] == "stand" and any(-11 <= m["d"] <= 92 for m in r["near"])):
                n[f"hunt {name}"]["lower" if m["y"] + m["body"][1] > r["us"][1] - HAND else "its top higher than his hand", m["across"], m["reacts"]] += 1
    for who, k in n.items():
        print(who)
        for w in sorted({x[:2] for x in k}):
            print(f"    {w[0]:28s}, across the way {w[1]:20s}: hit {k[(*w, True)]:5d}, not hit {k[(*w, False)]:4d}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["read", "bodies", "hidden", "fresh"])
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    {"read": read, "bodies": bodies, "hidden": hidden, "fresh": fresh}[a.what](a)


if __name__ == "__main__":
    main()
