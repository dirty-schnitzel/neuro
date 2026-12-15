"""Two graders' outputs (tools/hw/cardsim_graders.py, saved as text) side by side: the lines that differ.

    python tools/perc/card/gradediff.py A.txt B.txt"""
import difflib
import sys

a, b = [open(p, encoding="utf-8", errors="replace").read().splitlines() for p in sys.argv[1:3]]
for line in difflib.unified_diff(a, b, lineterm="", n=0):
    if line[:3] in ("---", "+++") or line.startswith("@@") or "ms a frame" in line or "unseen" in line:
        continue
    print(line[:300])
