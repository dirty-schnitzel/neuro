"""Movement plan, wave 2, measurement E2: the first wave's libraries for any capture name, a card one through
mv_i0_card.register (its keys moved by the card's delay). Import nothing of mv_e_* before calling `use`.

    import mv_e2_lib as Z;  E = Z.use(["REF", "K1"]);  u = E.load("K1")
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\E2")


def use(names):
    import mv_i0_card as I
    I.register(*[n for n in names if n in I.CARD])
    import mv_e_lib as E
    bad = [n for n in names if n not in E.CAPS]
    if bad:
        raise SystemExit(f"{bad}: not known to mv_e_lib nor to mv_i0_card.CARD")
    return E


def hop(u, haste):
    """a running hop on level ground, px: walk speed x air time (2 x jump speed / gravity)"""
    f = u.fh if haste else u.f
    return f["us.walk_speed"] * 2 * f["us.jump_speed"] / 2000


def falls(u):
    """every Lucky Seven MP fall as a cast -> [(the key's time as near as known, the fall's time)]: the matched press, else
    (a held key's next throws) the fall less the capture's median press -> fall"""
    import numpy as np
    pc = [p for p in u.d.press_casts() if p["fi"] is not None]
    by = {p["fi"]: p["d"] for p in pc}
    lag = float(np.median([p["fall"] - p["d"] for p in pc])) if pc else 0.1
    return [(by.get(i, c[0] - lag), c[0], i in by) for i, c in enumerate(u.d.l7)], lag


def chain(u, jk, gap=0.2):
    """the jump key's presses that end at jk, each within `gap` s of the next (a double tap) -> [first .. jk]"""
    import bisect
    i = bisect.bisect_right(u.jd, jk + 1e-6) - 1
    out = [float(jk)]
    while i > 0 and u.jd[i] - u.jd[i - 1] < gap:
        i -= 1
        out.insert(0, float(u.jd[i]))
    return out


def makers(u):
    """a double-tapped jump key: put into every step off a floor the tap that MADE it, and rebuild u.moves. mv_e_lib takes the last tap
    before the feet leave. The maker = the tap of the chain whose key -> air is nearest the capture's own median for single
    taps (drops and jumps apart: REF 0.120 and 0.085 s, single taps never over 0.16). NOT always the first: a first tap
    pressed in the air or in a swing does nothing (lag 0.3 s and more). -> [(step index, old key, new key)]"""
    import numpy as np
    T, lag, todo = u.T, {True: [], False: []}, []
    for i, x in enumerate(u.steps):
        if x["src"] < 0 or x["jk"] is None or x["kind"] not in ("jump", "drop", "grab", "catch", "fall"):
            continue
        c = chain(u, x["jk"])
        off = (T[x["a"]] + T[x["a"] + 1]) / 2
        if len(c) > 1:
            todo.append((i, c, off))
        elif x["kind"] != "fall":
            lag[bool(x["down"])].append(off - c[0])
    med = {k: float(np.median(v)) if len(v) >= 10 else None for k, v in lag.items()}
    for k, d in ((True, 0.12), (False, 0.085)):
        med[k] = d if med[k] is None else med[k]
    out = []
    for i, c, off in todo:
        x = u.steps[i]
        best = min(c, key=lambda t: abs(off - t - med[u.held(t, "down")]))
        if best != x["jk"]:
            out.append((i, x["jk"], best))
            x["jk"] = best
            x["down"] = any(u.held(t, "down") for t in (best, min(best + 0.03, x["t0"])))
            x["dir"] = (1 if u.held(best + 0.02, "right") else 0) - (1 if u.held(best + 0.02, "left") else 0)
            x["kind"], x["sub"] = u._kind(x, x["a"], x["b"])
    u._moves()
    return out


def seams(u, tol=20):
    """floors that are one ground to a player: outlines that meet within `tol` px (mv_f2_seams' geometry) AND that the user went between
    in under 0.15 s with no rope (mv_a2_lib's test) -> {node: the joined floor's node}, [pairs]"""
    g, ps = u.g, u.g.platforms
    near = set()
    for a in ps.values():
        for x, y in ((a.left, a.segs[0].y1), (a.right, a.segs[-1].y2)):
            for b in ps.values():
                if b is not a and b.left - tol <= x <= b.right + tol and abs(b.y_at(b.clamp(x)) - y) <= tol:
                    near.add((min(a.id, b.id), max(a.id, b.id)))
    went = {(min(s["src"], s["dst"]), max(s["src"], s["dst"])) for s in u.steps if s["src"] > 0 and s["dst"] > 0 and s["src"] != s["dst"]
            and s["air"] < 0.15}
    rep = {int(i): int(i) for i in ps}
    pairs = sorted(near & went)
    for a, b in pairs:
        ra, rb = rep[a], rep[b]
        rep = {k: min(ra, rb) if v in (ra, rb) else v for k, v in rep.items()}
    return rep, pairs, sorted(near), sorted(went - near)


def drops(u):
    """a drop called a jump: mv_e_lib asks that a drop never rises 12 px, but its hop is 10.5 px and the ground's bumps (Ant Tunnel IV) add
    to it. The jump key with DOWN held, a rise under 25 px (a jump's top is 77 and more) and a landing lower = a drop. -> how many"""
    import numpy as np
    n = 0
    for x in u.steps:
        if x["src"] > 0 and x["dst"] > 0 and x["kind"] == "jump" and x["down"] and x["y1"] > x["y0"] + 4 \
                and x["y0"] - np.min(u.y[x["a"]:x["b"] + 1]) < 25:
            x["kind"], x["sub"] = "drop", ""
            n += 1
    u._moves()
    return n
