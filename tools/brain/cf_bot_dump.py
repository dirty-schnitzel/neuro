"""THE BOT'S TWO LIVE HUNTS OF 2026-12-26 cut down to what the hit measurements need (cf_bot_hits.py, cf_bot_shots.py): ticks.jsonl (300 MB each) once.

    python tools/brain/cf_bot_dump.py      -> careful/bot/L1.pkl (Beeperz, Line 1), careful/bot/HH.pkl (Neuralz, Henesys Hunting Ground II)

A row a look (30 a second): t (the look's own clock, as obs.t: arrival less the card's lateness), me (map px, the tracker's `track.us`, else obs.me_map), place, node, hp, hp_max,
mp, exp, hp potion count, cam, mobs [(id, kind, x, y, half, state, seen, vx)] (the brain's own list; the last field, vx looked up in obs.mobs by id, is NOT to be used: the two trackers' ids differ), down keys, u = the brain's record
(options, choices, acts, rho, the Combat terms), n = the look's number.
"""
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\bot")
RUNS = dict(L1="20261226_104311_card_hunt_3", HH="20261226_005614_card_hunt_1")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for s, d in RUNS.items():
        rows = []
        for ln in open(ROOT / "runs" / "card_hunt" / d / "ticks.jsonl", encoding="utf-8"):
            r = json.loads(ln)
            o, tm = r["obs"], r["timings"]
            u, tr = tm.get("u") or {}, tm.get("track") or {}
            us = tr.get("us")
            v = {m["id"]: m.get("vx") for m in o.get("mobs") or []}
            pot = {k: x[2] for k, x in ((r.get("facts") or {}).get("slots") or {}).items() if x and x[0] == "item"}
            rows.append(dict(n=r["n"], mode=r["mode"], t=o["t"], me=tuple(us[:2]) if us and us[0] is not None else tuple(o["me_map"]) if o.get("me_map") else None, us=us, place=us[2] if us else None,
                             hp=o.get("hp_now"), hpm=o.get("hp_max"), mp=o.get("mp_now"), exp=o.get("exp_points"), pots=pot, cam=o.get("cam"),
                             mobs=[tuple(m) + (v.get(m[0]),) for m in tr.get("mobs") or []], omobs=[(m["id"], m["mob"], m["x"], m["y"], m["state"], m["vx"], m["platform"], m.get("unseen")) for m in o.get("mobs") or []],
                             down=tm.get("down"), held=tm.get("held"), keys=tm.get("keys"), xc=tr.get("x_cast"), off=tr.get("x_off"),
                             fg=u.get("fg"), rho=u.get("rho"), opts=u.get("options"), ch=u.get("choices"), acts=u.get("acts"), terms=((u.get("goals") or {}).get("combat") or {}).get("terms")))
        keys = [json.loads(x) for x in open(ROOT / "runs" / "card_hunt" / d / "keys.jsonl", encoding="utf-8")]
        pickle.dump(dict(rows=rows, keys=keys, run=d), open(OUT / f"{s}.pkl", "wb"))
        print(s, len(rows), rows[-1]["t"], {m: sum(r["mode"] == m for r in rows) for m in {r["mode"] for r in rows}})


if __name__ == "__main__":
    main()
