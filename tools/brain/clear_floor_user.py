"""HOW OFTEN EACH RULE NAMES THE USER'S NEXT FLOOR (information, no gate): replay_where.py's journeys, the same moments and the same memory, each rule asked once with nothing kept.

    python clear_floor_user.py CFt [K3t K1 ...]        -> floor/user_<name>.json, one capture after the other;   python clear_floor_user.py table"""
import ctypes
import inspect
import json
import sys

import clear_floor_model as M                           # (neuro from the frozen side, before replay_where names the worktree)
import clear_floor_rules as Q

RULES = ("today", "left", "path0", "thin", "left+thin", "all", "floor", "floor-seen", "floor-next", "next")
SWAMP = ("CFt", "K3t")


def says(w, c, sit, here):
    """Each rule's answer: a ground; -1: our own; None: nothing."""
    g = c.gaps(sit.f)
    mobs = [m._replace(hit=False) for m in c._counted(sit, w.in_view(sit))]
    out, cls, was = {}, w.__class__, (w.just_left, w.L)
    for r in RULES:
        k, L, tune = Q.RULES[r]
        w.__class__, w.L, w.just_left = k, L, w.st.get("left") if tune else None
        w.goal, w.goal_for, w.held, w.opens = None, set(), frozenset(), False
        # they left: our own ground is no candidate
        homes, w.home_places = w.home_places, w.P.ground != here
        try:
            p = w.choose(sit, mobs, sit.f.cycle(g["off"], g["move"]), g["move"], c._casts_of)
        finally:
            w.home_places = homes
        out[r] = None if p is None else int(w.P.ground[p.place])
    w.__class__, (w.just_left, w.L) = cls, was
    w.goal, w.goal_for, w.held = None, set(), frozenset()
    return out


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    if sys.argv[1] == "table":
        return table()
    import replay_where as RW
    src = inspect.getsource(RW.grade_one)
    a = "            rows.append(row)\n"
    assert src.count(a) == 1
    RW.__dict__["_says"] = says
    exec(src.replace(a, "            if what == 'journeys':\n                row['says'] = _says(w, c, sit, here)\n" + a), RW.__dict__)
    for s in sys.argv[1:]:
        if M.hunting():
            sys.exit("a live hunt is on")
        if s in SWAMP:
            import cf_swamp_plan
            cf_swamp_plan.where()
        J = [r for r in RW.grade_one((s, None))["rows"] if r["what"] == "journeys"]
        (M.OUT / f"user_{s}.json").write_text(json.dumps(J, default=str), encoding="utf-8")
        print(s, len(J), {r: sum(q["says"][r] == q["is"] for q in J) for r in RULES}, flush=True)


def table():
    names = [s for s in ("CFt", "K3t", "K1", "K2", "K4", "N5", "REF") if (M.OUT / f"user_{s}.json").exists()]
    J = {s: json.loads((M.OUT / f"user_{s}.json").read_text(encoding="utf-8")) for s in names}
    print(f"{'':14s}" + "".join(f"{s + ' ' + str(len(J[s])):>10s}" for s in names))
    for r in RULES:
        print(f"{r:14s}" + "".join(f"{100 * sum(q['says'][r] == q['is'] for q in J[s]) / len(J[s]):10.1f}" for s in names))


if __name__ == "__main__":
    main()
