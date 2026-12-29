"""PLAN-simulator 7c: THE USER'S TWO RECORDINGS ON THE MURKY SWAMP II FOR THE EXAM, K3 (20261222_205124_card#0) and CF (20261226_233516_card#0), read from the replays with the new tag reader (`track_tag`:
the grass there hides the name tag; the older replays lack our place on a third of the ground floor's looks). IMPORT IT BEFORE c_windows' Tape or any tools/brain library: they bind their folders at import.

    import s7c_lib as L;  L.casts("CF")         movement measurement S2's casts, kills and hits of it, made anew from that replay -> s7c/prep/S2/casts_CF.pkl
    python tools/sim/s7c_lib.py                 both, a process each -> s7c/prep (3 minutes), and what they hold beside the ones made of the older replays
    python tools/sim/s7c_lib.py census          the mobs on the whole map (tools/brain/mob_census.py's count, on movement's own mob tracks of them) -> s7c/census.json

Everything goes to simulator-plan/s7c/prep; movement-plan's folders are only read (the players' tracks and the hotkeys' readings are copied: the tag plays no part in them). K3 is read with its own recorded
profile; CF is named by none (frozen files), so with Beeperz-2026-12-25's, as tools/brain/cf_lib.py does: the same claw, skills and keys but for the pet's Meat, now on `insert`."""
import json
import os
import pickle
import shutil
import subprocess
import sys
from pathlib import Path

os.environ["BRAIN_KEPT"] = "track_tag"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / p) for p in ("tests", "tools/nav", "tools/brain", "")]
import cf_lib as C  # noqa: E402
from cf_lib import A2, I, S2, capload  # noqa: E402

WORK = Path(r"F:\dev\maple-corpus\work")
OUT = WORK / "simulator-plan" / "s7c"
PREP, WAS = OUT / "prep", WORK / "movement-plan" / "careful" / "prep"
CAPS = ("K3", "CF")

capload.CACHE = PREP / "cache"
I.OUT, I.LIB, I.STEP = PREP, PREP / "lib", PREP / "lib"
A2.OUT, S2.OUT = PREP / "A2", PREP / "S2"
for p in (A2.OUT, S2.OUT, PREP / "players", PREP / "lib"):
    p.mkdir(parents=True, exist_ok=True)
for n in [f"players/{I.CARD[s].replace('#', '_')}.pkl" for s in CAPS] + [f"slots_{s}.pkl" for s in CAPS]:
    if not (PREP / n).exists():
        shutil.copyfile(WAS / n, PREP / n)


def casts(s: str) -> dict:
    f = S2.OUT / f"casts_{s}.pkl"
    if not f.exists():
        S2.load(s)
    return pickle.loads(f.read_bytes())


def said(d: dict) -> dict:
    from collections import Counter
    return {"casts": len(d["casts"]), "how": dict(Counter(c["how"] for c in d["casts"])), "kind": dict(Counter(c["kind"] for c in d["casts"])), "kills": len(d["kills"]),
            "kills with their mob": sum(k["mob"] is not None for k in d["kills"]), "EXP": dict(Counter(k["exp"] for k in d["kills"]).most_common(4)), "hits on us": len(d["hits"])}


def census() -> None:
    """mob_census.count on both, the fill beside it."""
    capload.CACHE, I.OUT, I.LIB, I.STEP = WAS / "cache", WAS, WAS / "lib", WAS / "lib"
    os.environ["BRAIN_KEPT"] = "track"
    import mob_census as M
    out = {}
    for s in CAPS:
        out[s] = M.count(C.mobs(s))
        print(s, json.dumps(out[s]), flush=True)
    (OUT / "census.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["census"]:
        census()
    elif sys.argv[1:]:
        s = sys.argv[1]
        new, old = casts(s), pickle.loads((WAS / "S2" / f"casts_{s}.pkl").read_bytes())
        kept = json.loads((PREP / "delay.json").read_text(encoding="utf-8"))
        print(s, "delay", kept[s], "jumps", kept[s + " jumps"], "| new", said(new), "| old", said(old), flush=True)
    else:
        if any([p.wait() for p in [subprocess.Popen([sys.executable, __file__, s]) for s in CAPS]]):
            sys.exit("one failed")
