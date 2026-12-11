"""PLAN-motor step M2, THE GATE'S LAST ROW: REF3 re-synthesized, played through the real key clock and the board, and
the stream this PC's key hook saw judged by the fake clock's rule (E5 d, E5 e) as one seed.

    python tools/brain/m2_board.py prepare            # REF3, seed 1, on the fake clock -> the stream file, the split,
                                                      # and the two bench commands (nothing is pressed)
    python tools/brain/m2_board.py grade [RUN1 RUN2]  # the two bench runs (motor_bench.py's out names) -> the verdict

prepare: `resynth.synth("REF3", style, 1)` = the same stream as the fake clock's seed 1 (deterministic), written to
work\\motor\\m2\\board\\REF3_bot_s1.jsonl with its ticks; cut in two at the moment nearest its middle when no key is
down, so each half is one bench run of at most 5 minutes (stop rule 6) and no press is split.
The runs (the user's go; the board in this PC, Notepad in front, hands off; release-all at the end of each):
`tools/hw/motor_bench.py COM8 --stream ... --from S --seconds N --out m2_board_<i>` - every key typed as one of
F13..F24, the perception's replay running in the main thread as in a hunt.
grade: each run's hook stream (seen.jsonl) mapped back to the stream's own keys and clock
(motor_bench.back_to_stream), the two halves together = one seed, judged by m2_grade.together against REF3's user's
own range - the hand (at most 2 unusual, none beyond), the AUC, the rhythm, the two tick checks (against the
harness's ticks of seed 1); beside it the fake clock's seed 1 alone by the same rule. The board's own rows from each
run's report: written after its due time p99 <= 1.0 ms (`late`); 0 keys lost, doubled or out of order; reported: the
grid as seen (period, R on the gaps) and the share of events in one report (likeness.device).
Outputs: work\\motor\\m2\\board\\ (the stream, split.json, board.json, board.md).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
sys.path.append(str(ROOT / "tools" / "hw"))
import likeness as L  # noqa: E402
import m2_gate as MG  # noqa: E402
import m2_grade as GR  # noqa: E402
import motor_bench as MB  # noqa: E402
import resynth as R  # noqa: E402

OUT = MG.OUT.parent / "board"
G, SEED = "REF3", 1
STREAM = OUT / f"{G}_bot_s{SEED}.jsonl"
LATE_P99_MS = 1.0


def split_at(events: list) -> float:
    """The moment nearest the stream's middle when no key is down (between two events)."""
    down, best = set(), None
    mid = (events[0]["t"] + events[-1]["t"]) / 2
    for a, b in zip(events, events[1:]):
        (down.add if a["down"] else down.discard)(a["key"])
        if not down and b["t"] > a["t"]:
            t = (a["t"] + b["t"]) / 2
            if best is None or abs(t - mid) < abs(best - mid):
                best = t
    return best


def cmd_prepare(a) -> None:
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    r = R.synth(G, style, SEED)
    keys = sorted(r["keys"], key=lambda e: e["t"])
    OUT.mkdir(parents=True, exist_ok=True)
    STREAM.write_text("\n".join(json.dumps({"t": e["t"], "key": e["key"], "down": e["down"]}) for e in keys),
                      encoding="utf-8")
    (OUT / f"{G}_bot_s{SEED}_ticks.json").write_text(json.dumps(list(r["ticks"])), encoding="utf-8")
    t0, t1, cut = keys[0]["t"], keys[-1]["t"], split_at(keys)
    parts = [(0.0, cut - t0), (cut - t0, t1 - cut + 0.01)]
    (OUT / "split.json").write_text(json.dumps({"first": t0, "last": t1, "cut": cut, "parts": parts,
                                                "events": len(keys)}, indent=1), encoding="utf-8")
    print(f"{G} seed {SEED}: {len(keys)} key events, {t1 - t0:.1f} s of keys; cut at {cut - t0:.2f} s (no key down)")
    for i, (s, n) in enumerate(parts, 1):
        assert n <= MB.MAX_S, "a run over 5 minutes (stop rule 6)"
        print(f"run {i} ({n:.0f} s): .venv\\Scripts\\python tools\\hw\\motor_bench.py COM8 --stream \"{STREAM}\" "
              f"--from {s:.3f} --seconds {n:.3f} --out m2_board_{i}")


def board_rows(rep: dict) -> dict:
    w = rep.get("written_after_due_ms") or {}
    return {"late_p99_ms": w.get("p99"), "late_max_ms": w.get("max"), "lost": rep.get("lost"),
            "doubled": rep.get("doubled"), "out_of_order": (rep.get("out_of_order_one_key") or 0)
            + (rep.get("out_of_order_two_keys") or 0), "status": rep.get("status"),
            "presses": rep.get("presses_in_the_stream"), "never_taken": rep.get("presses_never_taken"),
            "flagged_injected": rep.get("flagged_injected"), "grid_seen": rep.get("grid_seen"),
            "seen_after_due_ms": rep.get("seen_after_due_ms"), "board": rep.get("board"), "motor": rep.get("motor")}


def board_met(b: dict) -> bool:
    return (b["late_p99_ms"] is not None and b["late_p99_ms"] <= LATE_P99_MS and b["lost"] == 0 and b["doubled"] == 0
            and b["out_of_order"] == 0 and b["status"] == "ok")


def cmd_grade(a) -> None:
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    ticks = json.loads((OUT / f"{G}_bot_s{SEED}_ticks.json").read_text(encoding="utf-8"))
    seen, runs = [], []
    for name in a.runs:
        d = MB.OUT / name
        rep = json.loads((d / "report.json").read_text(encoding="utf-8"))
        ev = [json.loads(s) for s in (d / "seen.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
        seen += MB.back_to_stream(ev, rep["keymap"], rep["base_t"], rep["origin"])
        runs.append({"name": name, **board_rows(rep)})
    seen.sort(key=lambda e: e["t"])
    s = R.stretch(G)
    pool = MG.pool_of(MG.load_null(), G, set())
    board = GR.together([{"keys": seen, "ticks": ticks, "refused": sum(r["never_taken"] or 0 for r in runs)}], s, G,
                        pool, None)
    fake = GR.together([R.synth(G, style, SEED)], s, G, pool, style)
    dev = L.device(seen)
    met = {**board["met"], "board": all(board_met(r) for r in runs)}
    res = {"runs": runs, "events_seen": len(seen), "events_fake": len(MB.file_keys(STREAM)), "device_seen": dev,
           "board_stream": board, "fake_seed1": fake, "met": met, "passes": all(met.values())}
    md = report(res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "board.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    (OUT / "board.md").write_text(md + "\n", encoding="utf-8")
    print(md)


def report(res: dict) -> str:
    b, f = res["board_stream"], res["fake_seed1"]
    hand = lambda t: (f"{len(t['unusual'])} unusual of {t['judged']}" + (f" ({', '.join(t['unusual'])})" if t["unusual"] else "")  # noqa: E731
                      + f"; {len(t['beyond'])} beyond" + (f" ({', '.join(t['beyond'])})" if t["beyond"] else ""))
    ok = lambda m: "met" if m else "**MISSED**"   # noqa: E731
    out = [f"## M2's board row: {G} seed {SEED} through the real clock and the board ({len(res['runs'])} runs)", "",
           "| Row | Gate | Through the board (the hook's stream) | | The fake clock, seed 1 alone |", "|---|---|---|---|---|",
           f"| the hand | at most 2 unusual, none beyond | {hand(b)} | {ok(b['met']['hand'])} | {hand(f)} |",
           f"| AUC | not above 95 % of the user's own (p95 {b['rows']['auc']['null']['p95']:.3f}) | {b['rows']['auc']['value']:.3f} "
           f"| {ok(b['met']['auc'])} | {f['rows']['auc']['value']:.3f} |",
           f"| the steady rhythm | inside the user's own | {b['rows']['rhythm']['value']:.4f} s | {ok(b['met']['rhythm'])} | "
           f"{f['rows']['rhythm']['value']:.4f} s |",
           f"| tick-phase n x R^2 | <= 4.6 | {b['tick']['nR2']:.2f} (n {b['tick']['n']}) | {ok(b['met']['tick'])} | "
           f"{f['tick']['nR2']:.2f} |",
           f"| blind | p of the sum >= 0.01 | {b['blind']['p_sum']:.2f}, {b['blind']['over3']} of {b['blind']['N']} over 3 | "
           f"{ok(b['met']['blind'])} | {f['blind']['p_sum']:.2f} |"]
    for r in res["runs"]:
        g = r["grid_seen"] or {}
        out.append(f"| {r['name']}: `late` p99 / max | p99 <= 1.0 ms | {r['late_p99_ms']} / {r['late_max_ms']} ms; lost {r['lost']}, "
                   f"doubled {r['doubled']}, out of order {r['out_of_order']}; status {r['status']} | {ok(board_met(r))} | "
                   f"grid seen (gaps) {g.get('gaps')} |")
    d = res["device_seen"]
    out += ["", f"Key events seen {res['events_seen']} (the fake clock's {res['events_fake']}); the device as seen: period "
            f"{d.get('period_ms')} ms, R on the gaps {d.get('R_gaps')}, events in one report {d.get('one_report')} "
            f"(the user's keyboard 0.8-1.1 %, an 8 ms poll 1.4-1.9 %). **{'PASSES' if res['passes'] else 'MISSED: ' + ', '.join(k for k, v in res['met'].items() if not v)}**"]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("prepare", "grade"))
    ap.add_argument("runs", nargs="*", default=["m2_board_1", "m2_board_2"])
    ap.add_argument("--style", default=str(R.STYLE))
    a = ap.parse_args()
    {"prepare": cmd_prepare, "grade": cmd_grade}[a.cmd](a)


if __name__ == "__main__":
    main()
