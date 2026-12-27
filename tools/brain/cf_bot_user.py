"""The user's recordings on the bot's two maps, cut down to the same fields as cf_bot_dump.py's: K1 (Beeperz, Line 1 <Area 1>, 20261222_163004_card#0) and N5 (Neuralz, Henesys
Hunting Ground II, 20261222_235309_card#0). Read through mv_s2_lib as it stands (every cached file exists: nothing is written in the older folders).

    python tools/brain/cf_bot_user.py K1 | N5       -> careful/bot/<s>.pkl     (one capture a process)
"""
import ctypes
import pickle
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\bot")


def main(s):
    import mv_s2_lib as S2
    d = S2.load(s)
    a = d.a
    cp = a.cp
    print(s, "minutes", a.t1 / 60, "casts", len(d.casts), "kills", len(d.kills), "hits", len(a.hits), [(round(h["t_hud"], 2), h["size"]) for h in a.hits], d.info)
    out = dict(T=a.T, x=a.x, y=a.y, me=cp.me, pl=a.pl, nd=a.nd, raw_nd=getattr(cp, "node", None), codes=dict(ROPE=cp.ROPE, AIR=cp.AIR, STAND=cp.STAND), hp=cp.hp, hpm=cp.hp_max, exp=cp.exp, cam=cp.cam, mobs=cp.mobs, pr=cp.pr,
               casts=d.casts, kills=d.kills, hits=a.hits, play=d.play, dt=a.dt, floor=a.floor, X=a.X, cap=S2.I.CARD[s], rep=a.rep)
    OUT.mkdir(parents=True, exist_ok=True)
    pickle.dump(out, open(OUT / f"{s}.pkl", "wb"))


if __name__ == "__main__":
    main(sys.argv[1])
