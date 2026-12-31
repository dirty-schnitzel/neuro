"""PLAN-utility step 2a (the backward moving jump-shot): measurement 7 (amend_shot.py) on the user's capture made
for the move, unchanged, its per-cast rows written beside step 2a's outputs (never into amend/shot/).

    python tools/brain/backshot_amend.py
    -> F:/dev/maple-corpus/work/utility-plan/step2a/BK.json (+ BK_reach.png)

BK = 20261211_231719_1#0 (Perion Street Corner, JenkinsJob2 level 14, Keen Eyes 9: R 330 px, Lucky Seven 8 MP,
the claw's attackSpeed 5, no Booster at this job).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amend_shot  # noqa: E402
from neuro.config import CORPUS  # noqa: E402

OUT = Path(CORPUS) / "work" / "utility-plan" / "step2a"
CAP = "20261211_231719_1#0"

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    amend_shot.OUT = OUT
    amend_shot.CAPS["BK"] = (CAP, 330.0, 8, 5, False)
    amend_shot.run("BK")
