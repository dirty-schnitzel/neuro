"""PLAN-card-hunt G1's live rows, read from one or more `serve --card --arduino` sessions' output folders.

    python tools/card_hunt/g1.py OUT [OUT ...] [--json FILE]

Each OUT holds `<date_time>_board.jsonl` (every command the board was told, who made it, the owner, the switches, the
board's news, the program's own lines as `say`) and the runs `<date_time>_card_<n>/` (ticks.jsonl, numbers.json with the
run's `t0_perf`, log.txt). Rows:
  never both        check_board: overlaps, stale keys, a key down after a switch before its all-up (all must be 0)
  refused, dead-man the board's own news
  held              every key hold of the user's on the board longer than 3 s, and what was down at the last command
  looks             each run's rate line
  control           per switch user -> pc1: the user's keys down at it; "standing" = the last look at which our x (the scene
                    camera's map x, else the minimap's) still moved, after the switch (moving = over 1 px between looks)
  program keys      F7-F10 lines said; key-downs of F7-F10 written to the board (must be 0)
  hook              the closing lines (longest wait, events too late)
  board lost        per loss: the last command the board took before it, and standing after that command
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))

from neuro.card.hands import check_board  # noqa: E402
from neuro.forward import KEYS  # noqa: E402

FKEYS = {KEYS[(0x41 + i, False)] for i in range(4)}            # F7 .. F10 as the firmware's codes


def runs_of(out: Path) -> list:
    got = []
    for r in sorted(out.glob("*_card_*")):
        try:
            n = json.loads((r / "numbers.json").read_text(encoding="utf-8"))
        except OSError:
            continue
        xs = []
        for line in (r / "ticks.jsonl").read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            o = d.get("obs") or {}
            x = (o.get("me_map") or [None])[0]
            if x is None:
                x = (o.get("map_pos") or [None])[0]
            if x is not None and o.get("t") is not None:
                xs.append((n["t0_perf"] + o["t"], float(x)))
        rate = [x for x in (r / "log.txt").read_text(encoding="utf-8").splitlines() if " rate: " in x]
        got.append({"run": r.name, "t0": n["t0_perf"], "looks": n.get("looks"), "xs": xs, "rate": rate[-1] if rate else ""})
    return got


def stand(xs: list, t: float, within: float = 3.0):
    """The last look in (t, t + within] at which x still moved -> its delay after t; None: no look there; (0, False):
    not moving at all after t."""
    after = [(a, x) for a, x in xs if t - 0.2 <= a <= t + within]
    if len(after) < 3:
        return None
    last, moving = None, False
    for (a0, x0), (a1, x1) in zip(after, after[1:]):
        if abs(x1 - x0) > 1.0:
            moving = True
            if a1 > t:
                last = a1
    return (round(last - t, 3) if last is not None else 0.0), moving


def session(board_path: Path, runs: list) -> dict:
    lines = [json.loads(x) for x in board_path.read_text(encoding="utf-8").splitlines()]
    chk = check_board(lines)
    xs = sorted(p for r in runs for p in r["xs"])
    held, since, long_holds, last_cmd = {}, {}, [], None
    controls, losses, fdown = [], [], 0
    for r in lines:
        op = r.get("op")
        if op is not None:
            if op == "D" and r["by"] == "user":
                held[r["a"]] = r["t"]
                fdown += r["a"] in FKEYS
            elif op == "U" and r["a"] in held:
                if r["t"] - held[r["a"]] > 3:
                    long_holds.append((r["a"], round(r["t"] - held.pop(r["a"]), 2)))
                else:
                    held.pop(r["a"])
            elif op == "R":
                for a, t0 in held.items():
                    if r["t"] - t0 > 3:
                        long_holds.append((a, round(r["t"] - t0, 2)))
                held = {}
            if r["by"] not in ("close",):
                last_cmd = r
        if r.get("board") == "deadman":
            held = {}
        if r.get("switch") == ["user", "pc1"] and r.get("why") == "control":
            controls.append({"t": r["t"], "held": sorted(held), "stand": stand(xs, r["t"])})
        if r.get("board") == "lost":
            t = last_cmd["t"] if last_cmd else r["t"]
            losses.append({"lost_at": r["t"], "last_command": t, "detected_after_s": round(r["t"] - t, 3),
                           "held": sorted(held), "stand": stand(xs, t)})
    says = [r["say"] for r in lines if "say" in r]
    return {"board": str(board_path), "never_both_ok": chk["ok"], "overlaps": len(chk["overlaps"]), "stale": len(chk["stale"]),
            "no_all_up": len(chk["no_all_up"]), "switches": chk["switches"], "downs": chk["downs"],
            "refused": sum(r.get("board") == "refused" for r in lines), "deadman": sum(r.get("board") == "deadman" for r in lines),
            "long_holds": long_holds, "held_at_last_command": sorted(held), "controls": controls, "losses": losses,
            "fkey_lines": [s for s in says if "no hunt in this program yet" in s], "fkey_downs_written": fdown,
            "closing": [s for s in says if s.startswith(("forwarded keys:", "the hook:", "arduino "))],
            "lost_said": [s for s in says if "THE BOARD IS LOST" in s],
            "runs": [{k: r[k] for k in ("run", "looks", "rate")} for r in runs]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path, nargs="+")
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args()
    got = []
    for out in a.out:
        runs = runs_of(out)
        for b in sorted(out.glob("*_board.jsonl")):
            s = session(b, [r for r in runs])
            got.append(s)
            print(f"== {b.name}")
            print(f"  never both: ok={s['never_both_ok']} (overlaps {s['overlaps']}, stale {s['stale']}, key down before the "
                  f"all-up {s['no_all_up']}); {s['switches']} switches, {s['downs']} key-downs; refused {s['refused']}, "
                  f"dead-man {s['deadman']}")
            print(f"  held over 3 s: {s['long_holds'] or 'none'}; down at the last command: {s['held_at_last_command'] or 'none'}")
            for r in s["runs"]:
                print(f"  run {r['run']}: {r['looks']} looks; {r['rate'].strip()}")
            for i, c in enumerate(s["controls"], 1):
                print(f"  control {i}: keys down {c['held']}, standing (last move after the switch, s; was moving): {c['stand']}")
            print(f"  F7-F10: {len(s['fkey_lines'])} said, {s['fkey_downs_written']} written to the board")
            for i, c in enumerate(s["losses"], 1):
                print(f"  board lost {i}: detected {c['detected_after_s']} s after its last command, keys down {c['held']}, "
                      f"standing after the last command: {c['stand']}")
            print(f"  lost said: {len(s['lost_said'])}")
            for line in s["closing"]:
                print(f"  {line}")
    if a.json:
        a.json.write_text(json.dumps(got, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
