"""PLAN-simulator 7c: THE MOBS' TOUCHES ON THE TWO RECORDINGS OF THE MURKY SWAMP II, hit or MISS, read as evidence T read them (t_scan.py, t_hits.py: their counts, their rules), from the replays with the
new tag reader. K3 was read before from the older replay (t/text_K3.json), which lacks our place on a third of the ground floor's looks, and only where a mob's feet were up to 20 px over ours.
No game, no graphics card.

    python tools/sim/s7c_touch.py scan K3|CF     the texts over us, off the video, one thread (minutes; it goes on where it stopped)  -> s7c/t/text_<NAME>.json
    python tools/sim/s7c_touch.py hits           whose they were, hit or MISS -> s7c/t/hits.json (t_hits.py's rows), and beside the older reading of K3

THE HITS: the falls of the HUD's HP by movement's own list (S2's `hits`: a hit in the same reading as the pet's potion is given back)."""
import json
import sys
from collections import Counter

import s7c_lib as L

import numpy as np  # noqa: E402
import t_hits as H  # noqa: E402
import t_scan as S  # noqa: E402

OUT = L.OUT / "t"
S.OUT = H.OUT = OUT
S.IDS["CF"] = L.C.CF
LEVEL = {1232: "BZ34", 1254: "BZ35"}


def scan(name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S.ctypes.windll.kernel32.SetPriorityClass(S.ctypes.c_void_p(-1), 0x40)
    S.scan(name)


def load(name: str) -> tuple:
    """t_hits.load's answer for one of the two."""
    c = H.Cap(S.IDS[name])
    text = [(e["t"], e["size"], e["violet"]) for e in json.loads((OUT / f"text_{name}.json").read_text(encoding="utf-8"))["events"]]
    hits = [(float(h["hp_t"]), float(h["size"])) for h in L.casts(name)["hits"] if h["size"] != 30]                # (30: Claw Booster's own cost)
    return np.asarray(c.T), H.filled(np.asarray(c.T), np.asarray(c.me, float), 0.3), c.mobs, hits, text, c.hp_max, True


def hits() -> None:
    was = [r for r in json.loads((L.WORK / "simulator-plan" / "t" / "hits.json").read_text(encoding="utf-8")) if r["s"] == "K3"]
    for n in ("hits", "damage", "chance", "gaps", "sources"):
        (OUT / f"{n}.json").unlink(missing_ok=True)
    for i in [i for i in S.IDS if i not in L.CAPS]:
        del S.IDS[i]
    H.L.BOT, H.PET, H.load = {}, L.CAPS, load
    H.TL.WHO["BZ35"] = (35, 35, H.TL.BZ, 15)
    H.level_of = lambda s, hmax, i: LEVEL[int(hmax[min(i, len(hmax) - 1)] or next(q for q in hmax if q))]
    sys.argv = [sys.argv[0], "--to", str(OUT)]
    H.main()
    now = [r for r in json.loads((OUT / "hits.json").read_text(encoding="utf-8")) if r["s"] == "K3"]
    for name, v in (("the older reading of K3", was), ("this one", now)):
        print(name, Counter((r["kind"], r["what"]) for r in v), "of them unread", sum(not r["text"] for r in v))
    lone = lambda a, b: [round(x["t"], 2) for x in a if not any(abs(x["t"] - y["t"]) < 0.6 for y in b)]                 # noqa: E731
    print("only in the older", lone(was, now), "| only in this", lone(now, was))


def main() -> None:
    if sys.argv[1] == "hits":
        return hits()
    if sys.argv[1] == "scan":
        return scan(sys.argv[2])
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
