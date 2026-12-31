"""fps30 measurement (60 vs 30 frames a second): every output of this folder's tools goes under FPS (a NEW folder of
the bank's work/), never into a capture's own work folder or the replay gate's cache.

    import common; common.redirect()      before importing frames / dump / load / the replay_* graders

redirect() makes tools/perc/frames.py `clip` return the same Clip with `out` = FPS/<SESSION#K> (its `keep` - the
by-eye labels - and `run` - the frames - unchanged, read only), so dump.py's kept replay goes to FPS/<cap>/<KEPT> and
cache.py's truth chains to FPS/<cap>/<KEPT>/chains.pkl. The graders' OUT folders are set by `outs(rate)`.
`STEP` (set by redirect(step=2)) makes Clip.frames() return every second frame (the frames whose index in the
capture's own frame list is even) - their own numbers n and session times t unchanged.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT, ROOT / "tools" / "perc", ROOT / "tools" / "perc" / "replay", ROOT / "tools" / "perc" / "track"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

FPS = Path(r"F:\dev\maple-corpus\work\fps30")
GRADE = os.environ.get("FPS_GRADE", "grade")   # the graders' output folder under FPS: a re-run after a code
#                                                change sets FPS_GRADE to its own name (the measurement's stays)
STEP = 1


def redirect(step: int = 1):
    global STEP
    STEP = step
    import frames as rec
    if getattr(rec, "_fps30", False):
        return
    orig_clip, orig_frames = rec.clip, rec.Clip.frames

    def clip(arg, holdout: bool = False, tool: str = ""):
        c = orig_clip(arg, holdout, tool)
        c.out = FPS / c.name
        c.out.mkdir(parents=True, exist_ok=True)
        return c

    def frames(self, t0: float = 0.0, t1: float = 1e9, every: int = 1):
        rows = orig_frames(self, 0.0, 1e9, 1)[::STEP]
        return [r for r in rows if t0 <= r[2] <= t1][::every]

    rec.clip, rec.Clip.frames, rec._fps30 = clip, frames, True
