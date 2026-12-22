"""PLAN-card-hunt step 2, gate G2's live rows, read from one program's folder (`serve --card --arduino PORT --brain utility`
OUT): board.jsonl (every command the board was told, the switches, the dashboard's commands with their sent time), the
hunts (`*_card_hunt_<n>/`: ticks.jsonl, keys.jsonl, log.txt, numbers.json) and the observing runs between them
(`*_card_<n>/`). Reads only.

    python tools/card_hunt/g2_live.py OUT [OUT2 ...] [--character Neuralz] [--json FILE]
    python tools/card_hunt/g2_live.py RUN --host --character JenkinsJob2     the x_cast row alone on a host hunt's
                                                                             folder (its frame's time = the decision's)

THE ROWS
  never both     board.jsonl -> hands.check_board: a key down while another owner's is down (overlaps), a key of the bot or
                 the user while not the owner (stale), a key down after a switch before its all-up
  Control        the switches made by Control (why "control"), in pairs; after each "off" the hunt's next brain look
  abort          per `abort` command (board.jsonl's note: the dashboard's sent time): the first all-up (R) after it ->
                 the delay; our x on every look 0.5-2.5 s after the command (the hunt's last looks, then the observing
                 run's) -> the spread (standing = under 1 px)
  a guard stop   per hunt ended by the guard: its reason, the owner after, the keys down at its last look, the key events
                 of the Motor's log after it (the first frame without the game comes a frame later); the place once
                 standing (the hunt's looks after its end, mode AFTER) against the last look's: within us.walk_speed x
                 (1.0 s + L + 0.1 s) + 20 px (M4b's bound)
  a kill         a hunt folder with no numbers.json (the process died): the same bound, from the next program's first
                 standing look (give both folders)
  x_cast         per shot the brain chose (a look whose `acts` hand Combat's shot to the Motor): the chosen option's own
                 forecast of our x at its cast (its `x`: for an in-place or a ground shot the look's x_cast, for a
                 moving jump-shot the take-off's forecast carried to the cast) against our x seen at the cast = the
                 first attack key-down after the decision (keys.jsonl; none before the next decision, else taken back:
                 left out) + at_key (us.takeoff_lag_s 0.038 less a look), between the two looks around it (both seen,
                 <= 0.1 s apart). Moving = our seen speed there over 20 px/s. -> |x - seen|: n, median, p90, max, by shot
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
SHOTS = ("jump_shot", "ground_shot", "back_shot", "held_shot")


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
    ap.add_argument("--host", action="store_true", help="OUT is one host hunt's folder: the x_cast row alone")
    a = ap.parse_args()
    from neuro import profile
    attack = profile.load(a.character).roles().get("attack")
    v = walk_speed(a.character)
    res = {"board": [], "control": [], "aborts": [], "guard": [], "kills": [], "x_cast": None, "hunts": []}
    errs = []
    for out in a.out:
        board = []
        for p in sorted(out.glob("*_board.jsonl")):     # (each program's alone: a killed one's last key has no release in
            one = jsonl(p)                              #  its file - the dead-man let go with nobody left to note it)
            board += one
            got = check_board(one)
            res["board"].append({"file": p.name, **{k: (len(got[k]) if isinstance(got[k], list) else got[k]) for k in got}})
        runs = [out] if a.host else sorted(p for p in out.iterdir() if p.is_dir())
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
            if "_card_hunt_" not in r.name and not a.host:
                continue
            n = json.loads((r / "numbers.json").read_text(encoding="utf-8")) if (r / "numbers.json").exists() else None
            log = (r / "log.txt").read_text(encoding="utf-8") if (r / "log.txt").exists() else ""
            ticks = jsonl(r / "ticks.jsonl")
            L = (n or {}).get("L")
            rate = re.findall(r"late ticks (\d+) of (\d+)", log)
            brain = [t for t in ticks if t["mode"] not in ("LATE", "CONTROL", "AFTER")]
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
                hl = [(t["obs"]["t"], (t["timings"].get("track") or {}).get("us"), t["timings"].get("arrival"))
                      for t in ticks if t["mode"] != "AFTER"]
                hl = [(t, u[0], ar) for t, u, ar in hl if u]
                last = hl[-1] if hl else None                  # (our place at the hunt's last look with us seen)
                aft = [(t["timings"].get("us") or {}).get("x") for t in ticks if t["mode"] == "AFTER"]
                aft = [x for x in aft if x is not None]
                stand = aft[-1] if aft else stand       # (a kill, a stop with us not seen after it: the next run's first)
                Lk = L if L is not None else next((t["timings"].get("L") for t in reversed(ticks)
                                                   if t["timings"].get("L")), None)
                bound = None if Lk is None else v * (1.0 + Lk + 0.1) + 20
                row = {"run": r.name, "status": (n or {}).get("status", "no numbers.json: the process died"),
                       "owner_at_end": (n or {}).get("owner_at_end"),
                       "down_at_last_look": ticks and next((t["timings"].get("down") for t in reversed(ticks)
                                                            if t["mode"] != "AFTER"), None),
                       "last_x": None if last is None else round(last[1], 1),
                       "stand_x": None if stand is None else round(stand, 1),
                       "moved_px": None if last is None or stand is None else round(abs(stand - last[1]), 1),
                       "bound_px": None if bound is None else round(bound, 1),
                       "stand_from": "the looks after the end" if aft else "the next run's first look",
                       "after_spread_px": round(max(aft[15:]) - min(aft[15:]), 1) if len(aft) > 15 else None,
                       "last_look_arrival": last[2] if last else None,
                       "key_events_after_it": [(round(k["t"], 3), k["key"], k["down"]) for k in keys
                                               if last and last[2] and k["t"] > last[2]][:12]}
                (res["kills"] if n is None else res["guard"]).append(row)
            # x_cast: each shot the brain chose, its own forecast of our x at the cast, against the cast's key
            downs, down = [], set()
            for k in jsonl(r / "keys.jsonl"):
                if k["key"] != attack:
                    continue
                if k["down"] and attack not in down:
                    downs.append(k["t"])
                (down.add if k["down"] else down.discard)(attack)
            seen = [(t["obs"]["t"], (t["timings"].get("track") or {}).get("us")) for t in ticks]
            seen = [(t, u[0]) for t, u in seen if u]
            st = np.array([q[0] for q in seen]) if seen else np.zeros(0)
            shots = []
            for t in brain:
                u = t["timings"].get("u") or {}
                acts = [x for x in u.get("acts") or () if x.get("act") in SHOTS]
                ch = next((c for c in u.get("choices") or () if c.get("goal") == "combat"), None)
                if not acts or ch is None:
                    continue
                row = next((o for o in u.get("options") or () if o.get("name") == ch.get("chosen")), None)
                if row is None or row.get("x") is None:
                    continue
                tr = t["timings"].get("track") or {}
                shots.append((t["timings"].get("arrival", t["obs"]["t"]), row["x"], ch["chosen"], tr.get("x_cast"),
                              t["obs"]["t"]))
            for i, (ta, x_f, name, xc, t_state) in enumerate(shots):
                nxt_dec = shots[i + 1][0] if i + 1 < len(shots) else 1e9
                kt = next((k for k in downs if k > ta), None)
                if kt is None or kt > nxt_dec or kt - ta > 2.0:
                    continue                    # (taken back, or another decision's cast)
                tm = kt + AT_KEY
                j = int(np.searchsorted(st, tm))
                if j == 0 or j >= len(st) or st[j] - st[j - 1] > 0.1:
                    continue
                (t1, x1), (t2, x2) = seen[j - 1], seen[j]
                x = x1 + (x2 - x1) * (tm - t1) / (t2 - t1)
                vx = (x2 - x1) / (t2 - t1)
                errs.append((abs(vx) > 20.0, abs(x_f - x), r.name, round(kt, 3), name, round(kt - t_state, 3),
                             None if xc is None else round(abs(xc - x), 2)))
    mov = [e for m, e, *_ in errs if m]
    q = (lambda v: [round(float(x), 2) for x in np.percentile(v, (50, 90, 100))]) if mov else (lambda v: None)
    by = {}
    for m, e, run, kt, name, h, exc in errs:
        by.setdefault(name.rsplit(" ", 1)[0], []).append(e)
    res["x_cast"] = {"moving_n": len(mov), "moving_p50_p90_max": q(mov),
                     "standing_n": len(errs) - len(mov), "standing_p50_p90_max": q([e for m, e, *_ in errs if not m])
                     if len(errs) > len(mov) else None,
                     "by_shot": {k: [len(v)] + [round(float(x), 2) for x in np.percentile(v, (50, 90, 100))]
                                 for k, v in by.items()},
                     "horizon_s_p50": round(float(np.median([e[5] for e in errs])), 3) if errs else None}
    print(json.dumps(res, indent=1))
    if a.json:
        a.json.write_text(json.dumps({**res, "x_cast_cases": errs}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
