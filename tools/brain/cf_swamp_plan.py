"""THE PLAN'S OWN TOOLS ON CFt AND K3t (the code of today against the careful recording), extended from outside; one capture and one job a process.

    python tools/brain/cf_swamp_plan.py rows  CFt        mv_r2_lib's bundle + mv_r2_choice's rows (the journeys)       -> swamp/R2
    python tools/brain/cf_swamp_plan.py where CFt        replay_where.grade_one: the brain's choice of place, open loop -> swamp/where_CFt.json
    python tools/brain/cf_swamp_plan.py casts CFt        mv4_c_replay.run: Combat over the capture, a record a cast     -> swamp/c/dec_CFt_live.pkl
    python tools/brain/cf_swamp_plan.py looks CFt        mv4_t_looks.run (after casts)                                  -> swamp/t/looks_CFt.pkl
    python tools/brain/cf_swamp_plan.py links CFt        replay_links links + prices + takeoff                          -> swamp/links_CFt.json
    python tools/brain/cf_swamp_plan.py body  CFt        replay_body all                                                -> swamp/body_CFt.json
"""
import json
import sys
from pathlib import Path

import cf_swamp_lib as W

SW = W.SW
R2 = SW / "R2"
for _d in (R2, SW / "c", SW / "t"):
    _d.mkdir(exist_ok=True)


def r2():
    import mv_r2_lib as L
    L.OUT = R2
    W.extend("mv_r2_lib")
    return L


def where():
    import replay_where as RW
    r2()
    RW.R2, RW.OUT = R2, SW
    return RW


def main(what, s):
    if what == "rows":
        r2()
        import mv_r2_choice as C
        C.main_ = None
        sys.argv = ["x", s]
        C.main()
        import mv_r2_loop as O
        O.OUT = R2
        O.main([s])
    elif what == "where":
        RW = where()
        (R2 / "policies.json").write_text("{}", encoding="utf-8")
        r = RW.grade_one((s, None))
        t = RW.table(r)
        (SW / f"where_{s}.json").write_text(json.dumps(dict(table=t, **r), default=str), encoding="utf-8")
        print(json.dumps(t, indent=1), "c", r["c"], "r", r["r"])
    elif what == "casts":
        import mv4_c_replay as C
        C.OUT = SW / "c"
        C.run(s, "live")
    elif what == "looks":
        import mv4_c_replay as C
        import mv4_t_count as K
        import mv4_t_looks as Q
        C.OUT, K.OUT = SW / "c", SW / "t"
        Q.run(s)
    elif what == "links":
        sys.path.insert(0, str(W.L.ROOT / "tools" / "nav"))
        import replay_links as RL
        RL.main(["all", s, "--list", "--out", str(SW / f"links_{s}.json")])
    elif what == "body":
        sys.path.insert(0, str(W.L.ROOT / "tools" / "nav"))
        import replay_body as RB
        RB.main(["all", s, "--list", "--out", str(SW / f"body_{s}.json")])


if __name__ == "__main__":
    main(*sys.argv[1:3])
