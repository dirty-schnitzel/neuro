"""PLAN-simulator 7e: WHAT THE BOT IS TOLD AND HOW QUICK ITS HAND IS, live and simulated by the same lines. No game, no GPU.

    python tools/sim/s7e_check.py sim MAP SEEDS [--seconds 600] [--as NAME] [--no-wander]      runs of the engine in this checkout, what its bot is handed at every look -> s7e/check/MAP_NAME_SEED.pkl
    python tools/sim/s7e_check.py say MAP [NAME ...]        the live hunts of that map beside the runs of each NAME ("now"): the hand, the two lags, the MP fall, walk speeds, the jump key -> the first
                                                            look in the air, HP and MP, the potions

MAP: swamp (hunt "swamp, 52 min"), line1 ("b"), hhg2 ("a") of data/hunts.json, their settings, this checkout's own brain. The live side: s7/audit/live_<folder>.pkl (audit/extract.py).
the hand     from the look a shot was decided on (its arrival) to the first key-down after it, the body free for 0.05 s then
the MP fall  a fall of the skill's cost less the last attack key-down, by the looks' own times
walk speeds  the slope of 7 looks (0.2 s) standing on level ground, each 3 px or more on: 1, 50, 99 %
the air      card/lateness.py's own cases, live from the hunt's numbers: their spread and middle"""
import argparse
import json
import pickle
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]
S7, OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7\audit"), Path(r"F:\dev\maple-corpus\work\simulator-plan\s7e\check")
HUNTS = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build\runs\card_hunt")
MAPS = {"swamp": ("swamp, 52 min", ("20261227_171931_card_hunt_4", "20261227_144410_card_hunt_7")), "line1": ("b", ("20261226_104311_card_hunt_3",)), "hhg2": ("a", ("20261226_005614_card_hunt_1",))}
SHOTS = ("jump_shot", "ground_shot", "held_shot", "back_shot")


def simulate(name: str, seeds: list, seconds: float, label: str, wander: bool) -> None:
    from neuro.sim import look as L
    from neuro.sim.exam import hunts
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    if not wander:
        L.WANDER_S = 0.0
    q = next(q for q in hunts()["hunts"] if q["name"] == MAPS[name][0])
    OUT.mkdir(parents=True, exist_ok=True)
    for seed in seeds:
        r, rows = Run(Settings.from_dict({**q["settings"], "seed": seed, "seconds": seconds})), []
        b, n = r.player.brain, [0]
        was = r.record.after

        def after(seen, acts):
            was(seen, acts)
            u, g = seen.us, b.log.get("goals") or {}
            rows.append(dict(t=seen.t, arr=seen.arrival, us=(u["x"], u["y"], u["place"], u["facing"]) if u["seen"] else None, hp=u["hp"], mp=u["mp"], acts=b.log.get("acts"),
                             free_at=((g.get("combat") or {}).get("terms") or {}).get("free_at"), lags=(r.reg.get("us.takeoff_lag_s"), r.reg.get("us.cast_lag_s")), mode="COMBAT"))
        r.record.after = after
        r.run()
        d = dict(rows=rows, keys=[(x["t"], x["key"], x["down"]) for x in r.sent], air=list(r.player.look.late.values), stop=r.stop, late=r.late_stop, attack=r.player.roles["attack"],
                 cost=r.world.sheet.cost, drinks=[(e.t, e.role) for e in r.world.events if e.what == "drink"], seconds=r.seconds)
        (OUT / f"{name}_{label}_{seed}.pkl").write_bytes(pickle.dumps(d, 4))
        print(name, label, seed, r.seconds, r.stop, r.late_stop, flush=True)
        r.close()


def live(folder: str) -> dict:
    rows = [q for q in pickle.loads((S7 / f"live_{folder}.pkl").read_bytes()) if q["mode"] not in ("CONTROL", "PAUSED", "AFTER", "STOP")]
    for q in rows:
        q["free_at"] = (q["cterms"] or {}).get("free_at")
    keys = [(k[0], k[1], k[2]) for q in rows for k in q["keys"] or []]
    air = [j["v"] for j in json.loads((HUNTS / folder / "numbers.json").read_text(encoding="utf-8"))["late"]["jumps"] if "v" in j]
    return dict(rows=rows, keys=keys, air=air, attack="space", cost=None)


def told(d: dict) -> dict:
    R, K, out = d["rows"], d["keys"], {}
    kt = np.array([k[0] for k in K])
    v = []
    for q in R:
        for a in q["acts"] or []:
            if a.get("act") in SHOTS and q["free_at"] is not None and q["free_at"] < q["t"] - 0.05:
                i = int(np.searchsorted(kt, q["arr"]))
                while i < len(K) and not K[i][2]:
                    i += 1
                if i < len(K) and kt[i] - q["arr"] < 0.6:
                    v.append(float(kt[i] - q["arr"]))
    out["hand"] = v
    mp = [(q["t"], q["mp"][0]) for q in R if q["mp"]]
    falls = [(b[0], a[1] - b[1]) for a, b in zip(mp, mp[1:]) if a[1] > b[1]]
    cost = d["cost"] or statistics.mode([n for _, n in falls])
    down = np.array([k[0] for k in K if k[1] == d["attack"] and k[2]])
    out["MP"] = [float(t - down[j]) for t, n in falls if n == cost and (j := int(np.searchsorted(down, t)) - 1) >= 0 and t - down[j] < 0.6]
    U, v = [(q["t"], *q["us"][:3]) if q["us"] else None for q in R], []
    for i in range(len(U) - 7):
        w = U[i:i + 7]
        if any(u is None or u[3] != "stand" for u in w) or w[-1][0] - w[0][0] > 0.25:
            continue
        x, t = np.array([u[1] for u in w]), np.array([u[0] for u in w])
        if np.ptp([u[2] for u in w]) == 0 and ((np.diff(x) >= 3).all() or (np.diff(x) <= -3).all()):
            v.append(abs(float(np.polyfit(t - t[0], x, 1)[0])))
    out["walk"], out["air"] = v, d["air"]
    for k in ("hp", "mp"):
        q = [q[k][0] / q[k][1] for q in R if q[k]]
        out[k + " share"] = q
        s = [q[k][0] for q in R if q[k]]
        out[k + " rises"] = sum(b > a + 3 for a, b in zip(s, s[1:])) / (len(R) / 1800)
    return out


def pooled(ds: list) -> dict:
    q = [told(d) for d in ds]
    return {k: sum((x[k] for x in q), []) if isinstance(q[0][k], list) else float(np.mean([x[k] for x in q])) for k in q[0]}


def say(name: str, labels: list) -> dict:
    sides = {"live": pooled([live(f) for f in MAPS[name][1]])}
    for label in labels:
        ds = [pickle.loads(p.read_bytes()) for p in sorted(OUT.glob(f"{name}_{label}_*.pkl"))]
        sides[label] = pooled(ds)
        sides[label]["lags"] = [round(float(np.median([d["rows"][-1]["lags"][k] for d in ds])), 3) for k in (0, 1)]
        sides[label]["stops"] = sum(d["late"] is not None for d in ds), len(ds), sum(d["seconds"] for d in ds) / 60
    p = lambda v, q, n=3: " / ".join(f"{x:.{n}f}" for x in np.percentile(v, q)) if len(v) else "-"                      # noqa: E731
    print(f"{name}: live hunts {', '.join(MAPS[name][1])}")
    for k, s in sides.items():
        print(f"  {k:10s} hand 5/50/95 {p(s['hand'], (5, 50, 95))} (n {len(s['hand'])});  key -> MP fall 5/25/50/75/95 {p(s['MP'], (5, 25, 50, 75, 95))} (n {len(s['MP'])});  walk 1/50/99 % {p(s['walk'], (1, 50, 99), 0)};  "
              f"key -> air sd {1000 * statistics.pstdev(s['air']) if s['air'] else 0:.1f} ms, middle {1000 * statistics.median(s['air']) if s['air'] else 0:.0f} (n {len(s['air'])});  "
              f"HP {p(s['hp share'], (5, 50, 95), 2)}, MP {p(s['mp share'], (5, 50, 95), 2)}, rises a minute {s['hp rises']:.2f} / {s['mp rises']:.2f}"
              + (f";  lags {s['lags']}, lateness stops {s['stops'][0]} of {s['stops'][1]} runs, {s['stops'][2]:.0f} min" if "lags" in s else ""))
    return sides


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("sim", "say"))
    ap.add_argument("args", nargs="+")
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--as", dest="label", default="now")
    ap.add_argument("--no-wander", action="store_true")
    a = ap.parse_args()
    if a.what == "say":
        say(a.args[0], a.args[1:] or ["now"])
    else:
        lo, _, hi = a.args[1].partition("-")
        simulate(a.args[0], list(range(int(lo), int(hi or lo) + 1)), a.seconds, a.label, not a.no_wander)


if __name__ == "__main__":
    main()
