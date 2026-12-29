"""The six live hunts on The Murky Swamp II made after MV-4c and MV-4f (2026-12-28 / 29, the stronger claw), cut down as stall_dump.py does it: leave/N1.pkl .. N6.pkl.
clear_leave_lib.py reads them; the time the user had the keys (CONTROL) or the camera was lost is not play."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stall_dump as D  # noqa: E402

W = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees")
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\leave")
RUN = dict(N1=("facing-fix", "20261228_224013_card_hunt_1"), N2=("facing-fix", "20261228_230634_card_hunt_1"), N3=("facing-fix", "20261228_231841_card_hunt_2"),
           N4=("movement-build", "20261228_235323_card_hunt_3"), N5=("movement-build", "20261229_002217_card_hunt_1"), N6=("movement-build", "20261229_002853_card_hunt_2"))
if __name__ == "__main__":
    D.OUT = OUT
    for s, (w, r) in RUN.items():
        D.ROOT, D.RUN = W / w, {s: r}
        D.main(s)
