"""PLAN-movement MV-4b: the live hunts through the card cut down once (ticks.jsonl is 330 MB for 17 minutes) and played again through the brain of a checkout in open loop.

    python tools/brain/mv4b_lib.py                 every hunt of HUNTS -> mv4b/hunts/<NAME>.pkl, a process each

A ROW a look: t; hp, hp_max, mp, mp_max, exp as read; slots {key: count} of the item keys; us [x, y, place, side faced], mobs [[id, kind, x, y, half, state, seen]] and
x_cast, x_off as the Situation took them (timings.track); u = the brain's record (fg, options, choices, acts, the Combat terms); keys = our key events since the look before.
"""
import json
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS, OUT = ROOT / "runs" / "card_hunt", Path(r"F:\dev\maple-corpus\work\movement-plan\mv4b")
HUNTS = {"A1": "20261227_094458_card_hunt_1", "A2": "20261227_094719_card_hunt_2", "A3": "20261227_095015_card_hunt_3", "A5": "20261227_100117_card_hunt_5",
         "A6": "20261227_101903_card_hunt_6", "L1": "20261226_104311_card_hunt_3", "HH": "20261226_005614_card_hunt_1"}
WHO = {"HH": ("Neuralz", 10001011, ()), "L1": ("Beeperz", 10003061, ("Haste", "Claw Booster"))}         # the others: Beeperz on Ant Tunnel IV
ANT = ("Beeperz", 10005063, ("Haste", "Claw Booster"))


def cut(name: str) -> None:
    rows = []
    for ln in open(RUNS / HUNTS[name] / "ticks.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        o, tm = r["obs"], r["timings"]
        u, tr = tm.get("u") or {}, tm.get("track") or {}
        rows.append(dict(t=o["t"], hp=o.get("hp_now"), hp_max=o.get("hp_max"), mp=o.get("mp_now"), mp_max=o.get("mp_max"), exp=o.get("exp_points"),
                         slots={k: x[2] for k, x in ((r.get("facts") or {}).get("slots") or {}).items() if x and x[0] == "item"},
                         us=tr.get("us"), mobs=tr.get("mobs") or [], x_cast=tr.get("x_cast"), x_off=tr.get("x_off"), keys=tm.get("keys") or [],
                         u=dict(fg=u.get("fg"), options=u.get("options"), choices=u.get("choices"), acts=u.get("acts"), rho=u.get("rho"),
                                terms=((u.get("goals") or {}).get("combat") or {}).get("terms"))))
    (OUT / "hunts").mkdir(parents=True, exist_ok=True)
    with open(OUT / "hunts" / f"{name}.pkl", "wb") as f:
        pickle.dump(rows, f)
    print(name, len(rows), "looks,", round(rows[-1]["t"], 1), "s", flush=True)


def load(name: str) -> list:
    with open(OUT / "hunts" / f"{name}.pkl", "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cut(sys.argv[1])
    else:                                       # (three at a time: another job may be running)
        todo, run = list(HUNTS), []
        while todo or run:
            while todo and len(run) < 3:
                run.append(subprocess.Popen([sys.executable, __file__, todo.pop(0)]))
            run.pop(0).wait()
