"""MV-4, agent T: the count "left / right turned round within 0.6 s", written down once.

A TURN = two CONSECUTIVE walk-key downs (left or right; a down of the same side between them breaks the pair) on different sides,
the second's down less than `near` (0.6 s) after the first's down (sim_exam.climb_turns' rule with left / right for up / down).
CHAIN = turns one after another with no pair between that is none. Rate = turns / the hours from the hunt's first key to its last (a bot hunt)
or the capture's length. Prints the count for the two hunts and the captures and which rate matches MV-3's.

    python tools/brain/mv4_t_count.py
"""
import ctypes
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\t")
HUNTS = {"L1": ROOT / "runs/card_hunt/20261226_104311_card_hunt_3", "HH": ROOT / "runs/card_hunt/20261226_005614_card_hunt_1"}


def idle():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)


def downs(rows):
    """[(t, side)] of the walk keys' downs. rows: (t, key, down)."""
    out, held = [], set()
    for t, k, d in rows:
        if k not in ("left", "right"):
            continue
        if d and k not in held:                 # (a repeat of a key that is down is no press)
            out.append((t, k))
        (held.add if d else held.discard)(k)
    return out


def turns(v, near=0.6):
    """indices i: v[i] -> v[i + 1] is a turn."""
    return [i for i in range(len(v) - 1) if v[i][1] != v[i + 1][1] and v[i + 1][0] - v[i][0] < near]


def chains(ix):
    """lengths (in turns) of the runs of consecutive turns."""
    out, last = [], None
    for i in ix:
        if last is not None and i == last + 1:
            out[-1] += 1
        else:
            out.append(1)
        last = i
    return out


def hunt_keys(name):
    return [(r["t"], r["key"], r["down"]) for r in map(json.loads, open(HUNTS[name] / "keys.jsonl", encoding="utf-8"))]


if __name__ == "__main__":
    idle()
    from collections import Counter
    for n in HUNTS:
        k = hunt_keys(n)
        v = downs(k)
        ix = turns(v)
        h = (k[-1][0] - k[0][0]) / 3600
        print(n, "downs", len(v), "turns", len(ix), "per h", round(len(ix) / h, 1), "hours", round(h, 4), "chains", sorted(Counter(chains(ix)).items()))
    sys.path.insert(0, str(HERE))
    import mv_i0_card as I
    for s in sys.argv[1:]:
        if s != "REF":
            I.register(s, align=False)
        import capload
        from amend_move_lib import CAPS
        print(s, CAPS.get(s))
