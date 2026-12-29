"""The bot's 20.7-minute hunt with MV-4b on The Murky Swamp II (runs/card_hunt/20261227_144410_card_hunt_7, "SW") cut down as cf_bot_dump.py does, plus the brain's whole Combat
terms, `facts.tag`, L and arrival; and the user's two Swamp recordings on their new kept replays (CF, K3) in cf_bot_user.py's fields.

    python tools/brain/cf_live_dump.py SW          -> careful/live/SW.pkl
    python tools/brain/cf_live_dump.py CF | K3     -> careful/live/CF.pkl, K3.pkl   (one a process)
"""
import ctypes
import json
import pickle
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\live")
RUN = "20261227_144410_card_hunt_7"


def bot():
    rows = []
    for ln in open(ROOT / "runs" / "card_hunt" / RUN / "ticks.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        o, tm = r["obs"], r["timings"]
        u, tr = tm.get("u") or {}, tm.get("track") or {}
        us = tr.get("us")
        pot = {k: x[2] for k, x in ((r.get("facts") or {}).get("slots") or {}).items() if x and x[0] == "item"}
        rows.append(dict(n=r["n"], mode=r["mode"], t=o["t"], me=tuple(us[:2]) if us and us[0] is not None else tuple(o["me_map"]) if o.get("me_map") else None, us=us, place=us[2] if us else None,
                         hp=o.get("hp_now"), hpm=o.get("hp_max"), mp=o.get("mp_now"), exp=o.get("exp_points"), pots=pot, cam=o.get("cam"),
                         mobs=[tuple(m) for m in tr.get("mobs") or []], omobs=[(m["id"], m["mob"], m["x"], m["y"], m["state"], m["vx"], m["platform"], m.get("unseen")) for m in o.get("mobs") or []],
                         down=tm.get("down"), held=tm.get("held"), keys=tm.get("keys"), xc=tr.get("x_cast"), off=tr.get("x_off"), arrival=tm.get("arrival"), L=tm.get("L"), players=tr.get("players"),
                         fg=u.get("fg"), rho=u.get("rho"), opts=u.get("options"), ch=u.get("choices"), acts=u.get("acts"), fired=u.get("fired"), terms=((u.get("goals") or {}).get("combat") or {}).get("terms")))
    keys = [json.loads(x) for x in open(ROOT / "runs" / "card_hunt" / RUN / "keys.jsonl", encoding="utf-8")]
    pickle.dump(dict(rows=rows, keys=keys, run=RUN), open(OUT / "SW.pkl", "wb"))
    print(len(rows), rows[-1]["t"], {m: sum(r["mode"] == m for r in rows) for m in {r["mode"] for r in rows}})


def user(s):
    sys.path[:0] = [str(HERE), str(ROOT)]
    import cf_swamp_lib as L
    d = L.load(s + "t")
    a = d.a
    cp = a.cp
    print(s, "minutes", a.t1 / 60, "casts", len(d.casts), "kills", len(d.kills), "hits", len(a.hits), a.hits[0], d.casts[5], d.kills[3])
    out = dict(T=a.T, x=a.x, y=a.y, me=cp.me, pl=a.pl, codes=dict(ROPE=cp.ROPE, AIR=cp.AIR, STAND=cp.STAND), hp=cp.hp, hpm=cp.hp_max, exp=cp.exp, cam=cp.cam, mobs=cp.mobs, pr=cp.pr,
               casts=d.casts, kills=d.kills, hits=a.hits, play=d.play, dt=a.dt, floor=a.floor, X=a.X, cap=L.I.CARD[s + "t"], rep=a.rep, rests=getattr(a, "rests", None), root=d.root)
    pickle.dump(out, open(OUT / f"{s}.pkl", "wb"))


if __name__ == "__main__":
    bot() if sys.argv[1] == "SW" else user(sys.argv[1])
