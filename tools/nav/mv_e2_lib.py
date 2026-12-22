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
