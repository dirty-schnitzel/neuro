"""The live hunts on The Murky Swamp II cut down for the stall measurement (stall_lib.py), every hunt by one rule (cf_live_dump.py's fields; the options shortened).

    python tools/brain/stall_dump.py H7 | H4 | H3        -> work/movement-plan/stalls/<s>.pkl
"""
import ctypes
import json
import pickle
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\stalls")
RUN = dict(H7="20261227_144410_card_hunt_7", H4="20261227_171931_card_hunt_4", H3="20261227_235214_card_hunt_3")


def main(s):
    rows, d = [], ROOT / "runs" / "card_hunt" / RUN[s]
    for ln in open(d / "ticks.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        o, tm = r["obs"], r["timings"]
        u, tr = tm.get("u") or {}, tm.get("track") or {}
        us, G = tr.get("us"), u.get("goals") or {}
        c = dict((G.get("combat") or {}).get("terms") or {})
        w = dict(c.pop("where", None) or {})
        rows.append(dict(n=r["n"], mode=r["mode"], t=o["t"], me=tuple(us[:2]) if us and us[0] is not None else tuple(o["me_map"]) if o.get("me_map") else None, us=us, place=us[2] if us else None,
                         hp=o.get("hp_now"), hpm=o.get("hp_max"), mp=o.get("mp_now"), exp=o.get("exp_points"), cam=o.get("cam"), paused=tm.get("paused"),
                         mobs=[tuple(m) for m in tr.get("mobs") or []], omobs=[(m["id"], m["mob"], m["x"], m["y"], m["state"], m["vx"], m["platform"], m.get("unseen")) for m in o.get("mobs") or []],
                         down=tm.get("down"), held=tm.get("held"), xc=tr.get("x_cast"), arrival=tm.get("arrival"), L=tm.get("L"), players=tr.get("players"),
                         fg=u.get("fg"), rho=u.get("rho"), opts=[(q["name"], q["target"], q["gain"], q["V"], q["u"], q["p"], q.get("touch"), q.get("turn"), q["secs"]) for q in u.get("options") or []],
                         ch=[(q["goal"], q["chosen"], q["target"], q["context"], [(z["name"], z["p"]) for z in q["options"]]) for q in u.get("choices") or []], acts=u.get("acts"), fired=u.get("fired"),
                         G={k: (v.get("G"), v.get("urge"), v.get("best"), (v.get("terms") or {}).get("state")) for k, v in G.items()}, terms=c, where={k: w.get(k) for k in ("goal", "off", "passing", "idle", "pick", "body", "stay")}))
    keys = [json.loads(x) for x in open(d / "keys.jsonl", encoding="utf-8")]
    pickle.dump(dict(rows=rows, keys=keys, run=RUN[s]), open(OUT / f"{s}.pkl", "wb"))
    print(s, len(rows), rows[-1]["t"], {m: sum(r["mode"] == m for r in rows) for m in {r["mode"] for r in rows}}, {f: sum(r["fg"] == f for r in rows) for f in {r["fg"] for r in rows}})


if __name__ == "__main__":
    main(sys.argv[1])
