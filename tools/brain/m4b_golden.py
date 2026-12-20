"""PLAN-motor M4b: the Motor's stream as it is BEFORE M4b's change, for the proof that with L = 0 and the window's
guard the Motor is today's to the digit (tests/test_motor_card.py, `test_with_no_lateness_the_motor_is_todays`).

    .venv\\Scripts\\python tools\\brain\\m4b_golden.py      -> tests/fixtures/motor_m4b_golden.json

Run once on the code before the change (2026-12-20, utility-build c6d6a7e); the test compares the code after it with
this file. Each case: tests/test_motor_check.py's simulated game, the real Motor on a fake clock and the scripted list
(seed, list): every key event the clock sent (time, key, down), every gesture's anchor / casts / end, the missed
expectations, the tick's own time at the end. Floats are written exactly (json's repr)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(1, str(ROOT))

OUT = ROOT / "tests" / "fixtures" / "motor_m4b_golden.json"


def cases():
    """(name, a Run made ready) - the test builds the same ones."""
    from neuro.config import MotorCheck
    from test_motor_check import Game, Run
    yield "seed1", Run(seed=1)
    yield "seed7", Run(seed=7)
    g = Game()
    g.unseen = (20.0, 21.0)                         # unseen a second: every key up, the part again
    yield "unseen", Run(game=g, seed=3)
    yield "back", Run(seed=5, check=MotorCheck(only=("back",)))
    g = Game()
    g.deaf_jumps = {3, 9}                           # two jump presses the game ignores: two take-offs missed
    yield "deaf", Run(game=g, seed=2)


def stream(run) -> dict:
    run.go()
    rec = run.script.record()
    return {"sent": [[e["t"], e["key"], e["down"]] for e in run.sent],
            "gestures": [[g["phase"], g["kind"], g["t"], g["end"], g["casts"], g["takeoff"]] for g in rec["gestures"]],
            "missed": [[m["what"], m["t"], m["until"]] for m in rec["missed"]],
            "confirmed": rec["confirmed"], "status": rec["status"], "tick_own": run.motor.tick_own}


def main() -> int:
    out = {name: stream(r) for name, r in cases()}
    OUT.write_text(json.dumps(out), encoding="utf-8")
    print(f"{OUT}: " + ", ".join(f"{k} {len(v['sent'])} key events, {len(v['missed'])} missed" for k, v in out.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
