"""PLAN-utility 2b-1 (the box at close range, measured): shared pieces of the close_*.py measurements. Reads only;
writes nothing itself. No GPU.

THE RECORDING: CAP = 20261213_101643_2#0 (Perion Street Corner, 6.46 min, JenkinsJob2 level 14, the user shooting
single mobs from set distances; labels thief, jump-shot-distance). Its kept replay: CORPUS/work/CAP/track (dump.py with
JenkinsJob2's tag picture, the one of 20261210_001917_1#0). No recorded profile names CAP, so `patch()` makes
profile.recorded(CAP) = profiles/recorded/JenkinsJob2-2026-12-11.toml (level 14, Keen Eyes 9: the same state as the
12-11 / 12-12 frozen files; the stay's own file says Rogue level 14). capload's compact-array cache is turned off
(BRAIN_NOCACHE: it would write under amend/), and replay_events' outputs are sent to OUT (never track-plan/step5).

OUT = CORPUS/work/utility-plan/step2b1.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
os.environ["BRAIN_NOCACHE"] = "1"

from neuro.config import corpus_root  # noqa: E402

CAP = "20261213_101643_2#0"
OUT = corpus_root() / "work" / "utility-plan" / "step2b1"
PROFILE = ROOT / "profiles" / "recorded" / "JenkinsJob2-2026-12-11.toml"
_done = []


def patch():
    """profile.recorded(CAP) -> the 12-11 frozen JenkinsJob2 (the module's text); replay_events' OUT -> OUT."""
    if _done:
        return
    from neuro import profile
    prof = profile.load(PROFILE)
    orig = profile.recorded

    def recorded(cap):
        return prof if str(cap) == CAP else orig(cap)
    profile.recorded = recorded
    import replay_events as RE
    RE.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    _done.append(1)


def registry():
    """The recorded character's facts + the map's mob kinds (body boxes, names, levels)."""
    patch()
    import json
    from neuro.track import facts as reg_
    from neuro.track.kinds import kinds
    from neuro import profile
    f = reg_.base()
    reg_.add_profile(f, profile.load(PROFILE))
    m = json.loads((ROOT / "assets" / "mcw" / "maps" / "10004040" / "map.json").read_text(encoding="utf-8"))
    mobs = {}
    for s in m.get("mobs") or []:
        p = ROOT / "assets" / "mcw" / "mobs" / str(s["id"]) / "mob.json"
        if s["id"] not in mobs and p.exists():
            mobs[s["id"]] = json.loads(p.read_text(encoding="utf-8"))
    kinds(mobs, [], f)
    return f


def body(reg, kind):
    """(lt, top, rb, 0) of the kind's body box (registry `mob.<kind>.body_box`, as the Situation reads it)."""
    b = reg.get(f"mob.{int(kind)}.body_box")
    return tuple(float(v) for v in b) if b else (-20.0, -40.0, 20.0, 0.0)


def gap(x, mx, b):
    lo, hi = mx + b[0], mx + b[2]
    return 0.0 if lo <= x <= hi else (lo - x if x < lo else x - hi)
