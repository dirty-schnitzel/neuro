"""PLAN-movement MV-4b: shot_habit.py's grade (the open loop of the shots) on TODAY'S Combat - mv4_c_replay.py's records made again into a folder of their own; MV-4's are not touched.

    python tools/brain/mv4b_open.py        ten recordings, four at a time (about 2 minutes) -> mv4b/open/dec_<NAME>_live.pkl; prints the grade
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4b_lib as L  # noqa: E402

OUT = L.OUT / "open"


def main():
    if len(sys.argv) > 1:
        import mv4_c_replay as C
        C.OUT = OUT
        C.run(sys.argv[1], "live")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    todo, run = ["REF", "K3", "K4", "K2", "K1", "JJ2", "N5", "M1", "M2", "M3"], []
    while todo or run:
        while todo and len(run) < 4:
            run.append(subprocess.Popen([sys.executable, __file__, todo.pop(0)]))
        if run.pop(0).wait():
            return 1
    import mv4_c_fit as F
    import shot_habit as H
    F.OUT = OUT
    return H.grade(__import__("types").SimpleNamespace(style="user"))


if __name__ == "__main__":
    sys.exit(main())
