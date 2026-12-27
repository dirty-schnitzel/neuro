"""The two Swamp recordings on their NEW kept replays (`track_tag`: our place known behind the grass), under names of their own: CFt (the careful one) and K3t.
IMPORT THIS FIRST, as cf_lib (docstring there): load / mobs / moves / frame / extend with "CFt" / "K3t". Every file in careful/swamp/prep.

    python tools/brain/cf_swamp_lib.py mobs CFt      the mob tracker over the new replay + its events (CPU, minutes)
    python tools/brain/cf_swamp_lib.py check         CFt / K3t: position known, ground against raised, casts, kills, hits, floor changes; beside CF / K3's prep_check.json
"""
import os
import shutil
import sys
from pathlib import Path

os.environ["BRAIN_KEPT"] = "track_tag"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cf_lib as L  # noqa: E402

SW = L.CAREFUL / "swamp"
PREP = SW / "prep"
BASE = {"CFt": "CF", "K3t": "K3"}
I, A2, S2, capload = L.I, L.A2, L.S2, L.capload
for _t, _b in BASE.items():
    I.CARD[_t] = I.CARD.pop(_b)
    A2.HIDDEN[_t] = 60
for _p in ("A2", "S2", "players", "lib"):
    (PREP / _p).mkdir(parents=True, exist_ok=True)
    pass
capload.CACHE = PREP / "cache"
I.OUT, I.LIB, I.STEP = PREP, PREP / "lib", PREP / "lib"
A2.OUT, S2.OUT = PREP / "A2", PREP / "S2"
for _t, _b in BASE.items():                       # the hotkey slots do not depend on our place: the first replay's
    if not (PREP / f"slots_{_t}.pkl").exists():
        shutil.copyfile(L.PREP / f"slots_{_b}.pkl", PREP / f"slots_{_t}.pkl")
import dump  # noqa: E402

dump.KEPT = "track_tag"
L.CAREFUL = SW                                    # cf_hits reads touch_<name>.json here (copies: the damage numbers do not depend on our place)
_st = L._stays


def _joined(self):
    _st(self)
    if self.s in BASE and self.rep.get(60) == 60 and getattr(self, "seams", False):
        self.X.append(dict(a=17, b=60, s=0.0, ropes=[]))


A2.AL.A._stays = _joined
GROUND, LIGATOR, NECKI = L.GROUND, L.LIGATOR, L.NECKI
FLOORS = (17, 50, 96, 47, 37, 43)


def extend(*mods):
    """cf_lib.extend for these names; mods already imported"""
    import importlib
    out = []
    for m in mods:
        m = importlib.import_module(m)
        for k in ("GROUND", "KINDS", "BLIND", "HALF_BLIND", "HIDDEN", "FAMILY", "PLAIN"):
            v = getattr(m, k, None)
            if isinstance(v, dict) and "K3" in v:
                v.setdefault("K3t", v["K3"])
                if k != "PLAIN":
                    v.setdefault("CFt", v["K3"])
        out.append(m)
    return out if len(out) > 1 else out[0]


load, mobs, moves, frame = L.load, L.mobs, L.moves, L.frame


def check():
    import json
    import collections
    import numpy as np
    out = {}
    for s in ("K3t", "CFt"):
        d = load(s)
        a, cp = d.a, d.a.cp
        nan = np.isnan(cp.me[:, 0])
        g = a.floor == GROUND
        r = dict(minutes=round(a.t1 / 60, 2), delay=I.delay(s), kept=cp.kept, missing=float(nan.mean()), missing_ground=float(nan[g].mean()),
                 missing_raised=float(nan[~g].mean()), casts=len(d.casts), kills=len(d.kills), hits=len(d.hits), floor_changes=len(a.X),
                 kill_without_mob=sum(k["mob"] is None for k in d.kills), info={k: d.info[k] for k in ("how", "fit", "fakes", "links", "flytracks") if k in d.info},
                 exp=collections.Counter(k["exp"] for k in d.kills).most_common(6))
        out[s] = r
        print(s, json.dumps(r, default=str))
    (SW / "check.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check()
    for n in sys.argv[2:]:
        {"mobs": I.mobs, "players": I.players}[sys.argv[1]](n)
