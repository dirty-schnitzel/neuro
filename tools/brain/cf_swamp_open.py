"""ONE LIST INSTEAD OF TWO TIERS, IN THE BRAIN'S OWN CODE (neuro/brain/utility/where.py is not changed: `patch` compiles `Where.choose` again with one line read differently):
a believed place competes with the seen ones at the habit's weights (a mob in view is worth 1.7 s of travel, no more); today it is asked only when no seen one is left.

    python tools/brain/cf_swamp_open.py NAME today|open|left [marks]     replay_where.grade_one on one capture -> swamp/open/<NAME>_<mode>[_marks].json, prints
    python tools/brain/cf_swamp_open.py table

`left` = one list only where no seen mob is left on our own ground, else the two tiers as today. `+N` after a mode = a place of our own ground is worth N seconds of travel more. A number after either (open0.5) = `least`.
CFt / K3t on the new replays, the others on the plan's own (R2's rows and bundles, read only)."""
import inspect
import json
import sys
import textwrap
from pathlib import Path

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\swamp\open")
LINE = "one = self.L <= 0.0"


def patch(least=0.0, own=False, tiers=False, stay_s=0.0):
    """`least`: a believed place under this many mobs does not compete with a seen one; `own`: only when no seen mob is left on the ground we stand on (we would leave it anyway)"""
    from neuro.brain.utility import where as W
    if getattr(W, "patched", None) == (least, own, tiers, stay_s):
        return
    W.patched = (least, own, tiers, stay_s)
    src = textwrap.dedent(inspect.getsource(W.Where.choose))
    assert src.count(LINE) == 1
    if stay_s:                                      # a place of the ground we stand on is worth so many seconds of travel more
        b = '    by = "where" if'
        assert src.count(b) == 1
        src = src.replace(b, f"    habit = habit + {stay_s} * (P.ground[cand] == (-1 if here is None else here))\n{b}")
    src = src.replace(LINE, LINE if tiers else "one = not (here is not None and (seen[P.ground == here] > 0).any())" if own else "one = True")
    a = "only = believed > 0 if not one else (believed > 0) & (seen == 0)"
    assert src.count(a) == 1
    if least:
        src = src.replace(a, f"believed = np.where(believed >= {least}, believed, 0.0) if seen.any() else believed; {a}")
    ns = dict(W.__dict__)
    exec(src, ns)
    W.Where.choose = ns["choose"]


def main(s, mode, marks=None):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if s in ("CFt", "K3t"):
        import cf_swamp_plan as PL
        RW = PL.where()
    else:
        import replay_where as RW
    from replay_where import calm
    calm()
    if mode != "today":
        base, _, stay = mode.partition("+")
        patch(float(base.strip("openlftday") or 0), base.startswith("left"), base.startswith("today"), float(stay or 0))
    r = RW.grade_one((s, RW.MARKS[s] if marks else None))
    t = RW.table(r)
    OUT.mkdir(exist_ok=True)
    (OUT / f"{s}_{mode}{'_marks' if marks else ''}.json").write_text(json.dumps(dict(table=t, rows=r["rows"]), default=str), encoding="utf-8")
    print(s, mode, marks or "", {k: {a: b for a, b in v.items() if a != "R"} for k, v in t.items()}, flush=True)


def table():
    """By capture and mode, at the moments that count: JOURNEYS the next floor named right; LEFT EARLY = the user's next cast came from the same floor 1.5 s or more after this
    cast's end and the brain would go elsewhere (sooner than 0.6 s = the target's star is in flight: no shot on offer for an instant, not a choice); WENT = he left, and it goes there"""
    import pickle

    import numpy as np
    R2 = {"CFt": OUT.parent / "R2", "K3t": OUT.parent / "R2"}
    tot = {}
    for s in ("K3t", "CFt", "K1", "K2", "K4", "N5", "K4_marks"):
        c = pickle.loads((R2.get(s, Path(r"F:\dev\maple-corpus\work\movement-plan\R2")) / f"bundle_{s[:3].rstrip('_')}.pkl").read_bytes()).casts
        ct = np.array([min(x["end"], y["start"]) for x, y in zip(c, c[1:])])
        for m in ("today", "open", "open+1", "open+2", "open+3", "open+5", "open0.7+2", "today+2"):
            f = OUT / (f"{s}_{m}.json" if "_" not in s else f"K4_{m}_marks.json")
            if not f.exists():
                continue
            R = json.loads(f.read_text(encoding="utf-8"))["rows"]
            ok = lambda r: r["order"][:1] == [r["is"]]  # noqa: E731
            J = [ok(r) for r in R if r["what"] == "journeys"]
            G = [ok(r) for r in R if r["what"] == "cast ends" and not r["stays"]]
            E = []
            for r in R:
                if r["what"] == "cast ends" and r["stays"]:
                    k = int(np.argmin(abs(ct - r["t"])))
                    if c[k + 1]["start"] - r["t"] > 1.5:
                        E.append(not ok(r))
            print(f"{s:9}{m:10} journeys {sum(J):3} of {len(J):3} = {100 * np.mean(J):5.1f} %   he waits or walks 1.5 s+ and stays: it leaves {sum(E):3} of {len(E):3} = {100 * np.mean(E):4.1f} %   he goes: it goes there {sum(G):3} of {len(G):3} = {100 * np.mean(G):4.1f} %")


if __name__ == "__main__":
    table() if sys.argv[1] == "table" else main(*sys.argv[1:4])
