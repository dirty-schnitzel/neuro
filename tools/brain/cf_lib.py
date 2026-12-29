"""The "careful" recording CF (20261226_233516_card#0) loaded the way K3 is, and K3 beside it, through mv_i0_card - which is not edited.
IMPORT THIS FIRST, before any other mv_* / amend_* / capload module (they bind paths at import).

    import cf_lib as L
    d = L.load("CF")        # or "K3": mv_s2_lib's capture: d.casts, d.kills, d.hits, d.jumps, d.play, d.info
                            #          d.a = mv_a2_lib.A2 (d.a.T, .x, .y, .pl, .floor, .S stays, .X floor changes, .cl classes, .M, .hits)
                            #          d.a.cp = capload.Cap (mobs, cam, hp, node), d.a.c = amend_move_lib.C (l7, hpch, jumps(), swing)
    b = L.mobs("CF")        # mv_b_data's dict: births, deaths, tracks tr, spawn points pts
    L.frame("CF", t)        # the picture at time t (BGR), from the lossless video
    u = L.moves("CF")       # mv_e_lib's moves (tools/nav): the steps, ropes, jumps

    python tools/brain/cf_lib.py mobs CF         the mob tracker + its events (CPU, minutes); then `players CF`
    python tools/brain/cf_lib.py check           the preparation of CF beside K3's -> careful/prep_check.json

Every file goes to careful/prep (K3's prepared files were COPIED there from I0, so the older folders are never written). The keys
are on REF's delay (mv_i0_card's align=True): a key's time + 0.082 s = the frame that shows it. Idle priority, one process.
"""
import ctypes
import json
import pickle
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT / "tools" / "perc", ROOT / "tools" / "nav", ROOT / "tools" / "perc" / "track", HERE, ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
CAREFUL = Path(r"F:\dev\maple-corpus\work\movement-plan\careful")
PREP = CAREFUL / "prep"
CF = "20261226_233516_card#0"
GROUND = 17                                   # the half blind ground: nodes 17 + 60, one floor, id 17
LIGATOR, NECKI = 29, 18

import capload  # noqa: E402
import mv_i0_card as I  # noqa: E402

capload.CACHE = PREP / "cache"
I.CARD["CF"] = CF
I.OUT, I.LIB, I.STEP = PREP, PREP / "lib", PREP / "lib"
NAME = {v: k for k, v in I.CARD.items()}

from neuro import profile  # noqa: E402

_rec = profile.recorded
# CF is named by no recorded profile (that file is frozen): it is read against the nearest one, checked in `check`
profile.recorded = lambda cap: _rec("20261225_094537_card#0") if cap == CF else _rec(cap)

import mv_a2_lib as A2  # noqa: E402
import mv_s2_lib as S2  # noqa: E402

for p in (PREP / "A2", PREP / "S2", PREP / "players"):
    p.mkdir(parents=True, exist_ok=True)
A2.OUT, S2.OUT = PREP / "A2", PREP / "S2"
A2.HIDDEN["CF"] = A2.HIDDEN["K3"]
_stays = A2.AL.A._stays


def _joined(self):
    """The ground's two nodes 17 + 60 are one floor, id 17, as on K3: A2 joins two nodes only where we were seen walking over the seam
    in under 0.15 s, which CF never shows (grass over our tag) - without this CF's ground would be 60 and K3's 17."""
    _stays(self)
    if self.s == "CF" and self.rep.get(60) == 60 and getattr(self, "seams", False):
        self.X.append(dict(a=17, b=60, s=0.0, ropes=[]))          # read by A2._stays' own loop, which joins them and comes here again


A2.AL.A._stays = _joined


def extend(*mods):
    """The per-capture tables of other scripts (GROUND, KINDS, BLIND, HALF_BLIND, HIDDEN, FAMILY): CF gets K3's entry"""
    import importlib
    out = []
    for m in mods:
        m = importlib.import_module(m)
        for k in ("GROUND", "KINDS", "BLIND", "HALF_BLIND", "HIDDEN", "FAMILY"):
            v = getattr(m, k, None)
            if isinstance(v, dict) and "K3" in v:
                v.setdefault("CF", v["K3"])
        out.append(m)
    return out if len(out) > 1 else out[0]


def load(s, rebuild=False):
    return S2.load(s, rebuild=rebuild)


def mobs(s):
    I.register(s)
    _, B = I.steps5()
    return B.load(s)


def moves(s):
    import mv_e2_lib as Z
    return Z.use([s]).load(s)


_run = {}


def frame(s, t):
    """The picture nearest to time t"""
    import numpy as np
    import frames as F
    from keys_anatomy import stay_dir
    I.allow_card_clips()
    if s not in _run:
        _run[s] = (stay_dir(I.CARD[s])[0], capload.Cap(I.CARD[s]).T)
    run, T = _run[s]
    return F.picture(run, f"{int(np.argmin(np.abs(T - t))):06d}.png")


def check():
    import collections
    import numpy as np
    out = {}
    for s in ("K3", "CF"):
        d = load(s)
        a, cp, c = d.a, d.a.cp, d.a.c
        nan = np.isnan(cp.me[:, 0])
        hm = [x for x in cp.hp_max if x]
        r = dict(minutes=round(a.t1 / 60, 2), delay=I.delay(s), split=json.loads((PREP / "delay.json").read_text(encoding="utf-8")).get(s + " split"),
                 jumps=json.loads((PREP / "delay.json").read_text(encoding="utf-8")).get(s + " jumps"),
                 hp_max=collections.Counter(cp.hp_max).most_common(4), mp_max=collections.Counter(cp.mp_max).most_common(4),
                 hp_unread=sum(x is None for x in cp.hp) / cp.n, position_missing=float(nan.mean()),
                 missing_ground=float(nan[a.floor == GROUND].mean()), missing_raised=float(nan[a.floor != GROUND].mean()),
                 gaps_over_50ms=int((np.diff(cp.T) > 0.05).sum()), casts=len(d.casts), kills=len(d.kills), how=d.info["how"],
                 fit=d.info["fit"], fakes=d.info["fakes"], links=d.info["links"], tracks=d.info["flytracks"],
                 kill_without_mob=sum(k["mob"] is None for k in d.kills), exp=collections.Counter(k["exp"] for k in d.kills).most_common(8),
                 l7=collections.Counter(z[2] for z in c.l7).most_common(5), hpch=collections.Counter(z[2] for z in c.hpch if z[2] > 0).most_common(8),
                 healed={k: (v if k == "refill" else len(v)) for k, v in c.healed.items()}, keys={k: len(v) for k, v in cp.pr.items()})
        out[s] = r
        print(s, json.dumps(r, default=str, indent=0).replace("\n", " "))
    (CAREFUL / "prep_check.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    what, names = sys.argv[1], sys.argv[2:]
    if what == "check":
        check()
    for n in names:
        if what == "mobs":
            I.mobs(n)
        elif what == "players":
            I.players(n)
