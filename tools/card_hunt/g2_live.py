"""PLAN-card-hunt step 2, gate G2's live rows, read from one program's folder (`serve --card --arduino PORT --brain utility`
OUT): board.jsonl (every command the board was told, the switches, the dashboard's commands with their sent time), the
hunts (`*_card_hunt_<n>/`: ticks.jsonl, keys.jsonl, log.txt, numbers.json) and the observing runs between them
(`*_card_<n>/`). Reads only.

    python tools/card_hunt/g2_live.py OUT [OUT2 ...] [--character Neuralz] [--json FILE]

THE ROWS
  never both     board.jsonl -> hands.check_board: a key down while another owner's is down (overlaps), a key of the bot or
                 the user while not the owner (stale), a key down after a switch before its all-up
  Control        the switches made by Control (why "control"), in pairs; after each "off" the hunt's next brain look
  abort          per `abort` command (board.jsonl's note: the dashboard's sent time): the first all-up (R) after it ->
                 the delay; our x on every look 0.5-2.5 s after the command (the hunt's last looks, then the observing
                 run's) -> the spread (standing = under 1 px)
  a guard stop   per hunt ended by the guard: its reason; the keys of the Motor's log after the last look; the owner after;
                 the place once standing in the next run's looks against the last look's: within us.walk_speed x (1.0 s
                 + L + 0.1 s) + 20 px (M4b's bound)
  a kill         a hunt folder with no numbers.json (the process died): the same bound, from the next program's first
                 standing look (give both folders)
  x_cast         per attack key-down of the bot (the first down of a press, keys.jsonl) in a brain look's hunt: the
                 decision look = the last brain look whose frame arrived before the key; moving = in the air or a walk key
                 down there; seen = our x between the two looks around key + at_key (us.takeoff_lag_s 0.038 less a
                 look; both seen, <= 0.1 s apart) -> |x_cast - seen|: n, median, p90, max
  late ticks     the hunt's pacer line
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro.card.hands import check_board  # noqa: E402

AT_KEY = max(0.0, 0.038 - 1 / 30)


def jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def walk_speed(character: str) -> float:
    from neuro import profile
    from neuro.config import Config
    from neuro.track import facts as F
    reg = F.base(Config())
    F.add_profile(reg, profile.load(character))
    return float(reg.get("us.walk_speed") or 150.0)


def looks_of(run: Path) -> list:
    """(perf time of the look's state, x, place, mode) of a run's ticks with us seen; a hunt's from `track.us`, an
    observing run's from the observation's own place (none: skipped)."""
    n = json.loads((run / "numbers.json").read_text(encoding="utf-8")) if (run / "numbers.json").exists() else {}
    t0 = n.get("t0_perf")
    out = []
    for r in jsonl(run / "ticks.jsonl"):
        tm = r.get("timings") or {}
        us = (tm.get("track") or {}).get("us")
        x = us[0] if us else (tm.get("us") or {}).get("x")
        if x is None:
            o = r.get("obs") or {}
            x = (o.get("me_map") or [None])[0] if o.get("me_map") else None
        if x is not None and t0 is not None:
            out.append((t0 + r["obs"]["t"] + (tm.get("L") or 0.0), x, us[2] if us else None, r["mode"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="+", type=Path)
    ap.add_argument("--character", default="Neuralz")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    from neuro import profile
    attack = profile.load(a.character).roles().get("attack")
    v = walk_speed(a.character)
    res = {"board": [], "control": [], "aborts": [], "guard": [], "kills": [], "x_cast": None, "hunts": []}
    errs = []
    for out in a.out:
        board = []
        for p in sorted(out.glob("*_board.jsonl")):
            board += jsonl(p)
        got = check_board(board)
        res["board"].append({k: (len(got[k]) if isinstance(got[k], list) else got[k]) for k in got})
        runs = sorted(p for p in out.iterdir() if p.is_dir())
        looks = {r: looks_of(r) for r in runs}
        alls = sorted(r["t"] for r in board if r.get("op") == "R")
        for c in [r for r in board if r.get("command") == "abort"]:
            nxt = next((t for t in alls if t >= c["sent"] - 0.01), None)
            xs = [x for r in runs for (t, x, *_) in looks[r] if c["sent"] + 0.5 <= t <= c["sent"] + 2.5]
            res["aborts"].append({"sent": c["sent"], "all_up_s": None if nxt is None else round(nxt - c["sent"], 4),
                                  "looks": len(xs), "spread_px": round(max(xs) - min(xs), 1) if xs else None})
        sw = [r for r in board if "switch" in r]
        res["control"].append({"switches": len([r for r in sw if r.get("why") == "control"]),
                               "by_command": len([r for r in board if r.get("command") == "control"])})
        for i, r in enumerate(runs):
            if "_card_hunt_" not in r.name:
                continue
            n = json.loads((r / "numbers.json").read_text(encoding="utf-8")) if (r / "numbers.json").exists() else None
            log = (r / "log.txt").read_text(encoding="utf-8") if (r / "log.txt").exists() else ""
            ticks = jsonl(r / "ticks.jsonl")
            L = (n or {}).get("L")
            rate = re.findall(r"late ticks (\d+) of (\d+)", log)
            brain = [t for t in ticks if t["mode"] not in ("LATE", "CONTROL")]
            h = {"run": r.name, "status": (n or {}).get("status"), "L": L, "controls": (n or {}).get("controls"),
                 "looks": len(ticks), "brain_looks": len(brain), "late_ticks": rate[-1] if rate else None,
                 "polls": (n or {}).get("polls")}
            res["hunts"].append(h)
            nxt_looks = next((looks[q] for q in runs[i + 1:] if "_card_hunt_" not in q.name), [])
            last = looks[r][-1] if looks[r] else None
            stand = next((x for (t, x, place, mode) in nxt_looks), None)
            bound = None if L is None else v * (1.0 + L + 0.1) + 20
            if n is None or (n.get("status") or "").startswith("stopped by the guard"):
                keys = jsonl(r / "keys.jsonl")
                after = [k for k in keys if last is not None and k["t"] + n.get("t0_perf", 0) > last[0]] if n else []
                row = {"run": r.name, "status": (n or {}).get("status", "no numbers.json: the process died"),
                       "last_x": None if last is None else round(last[1], 1),
                       "next_x": None if stand is None else round(stand, 1),
                       "moved_px": None if last is None or stand is None else round(abs(stand - last[1]), 1),
                       "bound_px": None if bound is None else round(bound, 1),
                       "keys_after_last_look": [(round(k["t"], 3), k["key"], k["down"]) for k in after][:10]}
                (res["kills"] if n is None else res["guard"]).append(row)
            # x_cast
            first, down = [], set()
            for k in jsonl(r / "keys.jsonl"):
                if k["key"] != attack:
                    continue
                if k["down"] and attack not in down:
                    first.append(k["t"])
                (down.add if k["down"] else down.discard)(attack)
            seen = [(t["obs"]["t"], (t["timings"].get("track") or {}).get("us")) for t in ticks]
            seen = [(t, u[0]) for t, u in seen if u]
            st = np.array([s[0] for s in seen]) if seen else np.zeros(0)
            for kt in first:
                dec = [t for t in brain if t["timings"].get("arrival", 1e9) <= kt]
                if not dec:
                    continue
                d = dec[-1]
                tr = d["timings"].get("track") or {}
                us, xc = tr.get("us"), tr.get("x_cast")
                if not us or xc is None:
                    continue
                moving = us[2] == "air" or bool({"left", "right"} & set(d["timings"].get("down") or []))
                tm = kt + AT_KEY
                j = int(np.searchsorted(st, tm))
                if j == 0 or j >= len(st) or st[j] - st[j - 1] > 0.1:
                    continue
                (t1, x1), (t2, x2) = seen[j - 1], seen[j]
                x = x1 + (x2 - x1) * (tm - t1) / (t2 - t1)
                errs.append((moving, abs(xc - x), r.name, round(kt, 3)))
    mov = [e for m, e, *_ in errs if m]
    q = (lambda v: [round(float(x), 2) for x in np.percentile(v, (50, 90, 100))]) if mov else (lambda v: None)
    res["x_cast"] = {"moving_n": len(mov), "moving_p50_p90_max": q(mov),
                     "standing_n": len(errs) - len(mov), "standing_p50_p90_max": q([e for m, e, *_ in errs if not m])
                     if len(errs) > len(mov) else None}
    print(json.dumps(res, indent=1))
    if a.json:
        a.json.write_text(json.dumps({**res, "x_cast_cases": errs}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
