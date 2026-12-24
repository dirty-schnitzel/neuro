"""Rest brief, part S (safe places): one light, picklable record a capture, from the movement plan's loader. No GPU, no video.

    python tools/brain/rest_s_lib.py [K1 ...]     makes the caches -> rest/s/cache/<name>.pkl
    from rest_s_lib import load, OUT;  d = load("K1")

d: T, x, y (our feet, map px, gaps under 1 s bridged), ok (the feet were read), pl (0 stand 1 air 3 rope, -1 unknown), nd (node),
hp, mp, hpmax, cam, mobs [(id, kind, x, y, node, state, hp)] a frame, pr (key presses), hpch / mpch (mid, shown at, size,
frame; the pet's hidden hits given back by mv_i0_card.healed), hits (one dict a hit: t = the HP fall shown, onset, size),
rests, chat, players {id: [(t, x, y, place, node)]}. SP and JJ2 come through capload.Cap alone.
"""
import ctypes
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
MV = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build")
for p in (MV, MV / "tools" / "perc" / "track", MV / "tools" / "nav", MV / "tools" / "brain", HERE):
    if str(p) in sys.path:
        sys.path.remove(str(p))
    sys.path.insert(0, str(p))
WORK = Path(r"F:\dev\maple-corpus\work")
OUT = WORK / "utility-plan" / "rest" / "s"
CACHE = OUT / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
MCW = Path(r"C:\Users\Yoav\dev\neuro\assets\mcw")
SCENE = Path(r"C:\Users\Yoav\dev\neuro\assets\scene")
IDS = {"REF": "20261210_103325_2#0", "K1": "20261222_163004_card#0", "K2": "20261222_173034_card#0",
       "K3": "20261222_205124_card#0", "K4": "20261222_230306_card#0", "N5": "20261222_235309_card#0",
       "JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
       "M3": "20261127_235920_1#2", "SP": "20261121_000219_2#0"}
NAMES = list(IDS)
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)             # idle priority


def make(s):
    if s in ("SP", "JJ2"):
        import capload
        c = capload.Cap(IDS[s])
        T, hp = c.T, np.array([np.nan if v is None else v for v in c.hp], float)
        mp = np.array([np.nan if v is None else v for v in c.mp], float)

        def ch(v):
            ok = ~np.isnan(v)
            k = np.nonzero(ok[1:] & ok[:-1] & (np.diff(np.nan_to_num(v)) != 0))[0] + 1
            return [((T[i - 1] + T[i]) / 2, T[i], float(v[i] - v[i - 1]), int(i)) for i in k]
        hpch, mpch = ch(hp), ch(mp)
        x, y = c.me[:, 0].copy(), c.me[:, 1].copy()
        hits = [dict(t=float(z[1]), onset=None, size=-z[2]) for z in hpch if z[2] < 0]
        rests, players, chat = [], {}, []
        pl, nd = c.place, c.node
        ok = ~np.isnan(x)
    else:
        import mv_a2_lib as M
        import mv_i0_players as IP
        a = M.load(s)
        c = a.cp
        T, x, y, ok, pl, nd = a.T, a.x, a.y, a.ok, a.pl, c.node
        hp, mp = a.c.hp, a.c.mp
        hpch, mpch = a.c.hpch, a.c.mpch
        hits = [dict(t=h["t_hud"], onset=h["onset"], size=abs(h["size"]), toucher=h.get("toucher")) for h in a.hits]
        rests, chat = a.rests, a.chat
        M.players(s, T)
        players = IP.others(s)[1]
    d = dict(s=s, cap=IDS[s], map=c.stay["map"], T=T, x=x, y=y, ok=ok, pl=pl, nd=nd, hp=hp, mp=mp,
             hpmax=np.array([np.nan if v is None else v for v in c.hp_max], float), cam=c.cam, mobs=c.mobs,
             pr={k: v for k, v in c.pr.items()}, hpch=hpch, mpch=mpch, hits=hits, rests=rests, chat=chat, players=players,
             events=c.events)
    (CACHE / f"{s}.pkl").write_bytes(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL))
    return d


def load(s):
    f = CACHE / f"{s}.pkl"
    return pickle.loads(f.read_bytes()) if f.exists() else make(s)


def names():
    return {int(p.parent.name): json.loads(p.read_text(encoding="utf-8"))["name"] for p in (MCW / "mobs").glob("*/mob.json")}


if __name__ == "__main__":
    for s in sys.argv[1:] or NAMES:
        d = make(s)
        print(s, d["map"], len(d["T"]), round(d["T"][-1] - d["T"][0]), "s hits", len(d["hits"]), "onset",
              sum(h["onset"] is not None for h in d["hits"]), "falls", sum(z[2] < 0 for z in d["hpch"]), "rests", len(d["rests"]),
              "players", len(d["players"]), "rope s", round(float((d["pl"] == 3).sum() / 60)), "keys 4:", len(d["pr"].get("4", [])), flush=True)
