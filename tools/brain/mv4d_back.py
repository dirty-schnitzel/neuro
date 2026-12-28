"""PLAN-movement MV-4d c: WHY NO STEP AWAY, case by case. At every choice after which we were hit though the shot was priced with a touch (mv4d_cause.py's), of both live hunts, the real Combat
goal is asked on the hunt's own looks (open loop) what stood against `_steps` on either side.

    python tools/brain/mv4d_back.py [H7|H3]         -> OUT/back_<HUNT>.json; prints

A side's answer: offered (the step was on the live list too, or only here) | stepped (one was made and no cast since: never twice) | no mob to step from on the other side | a mob on that
side within the reach (with a shot on offer: the user's 0 of 24) | no place with a shot at the mob within `step_max_px` or the floor ends before the drawn step
ROOM = the floor goes on 110 px or more on that side and no living body is within 150 px of us there, walked on 0.6 s (cf_live_case.py's)"""
import bisect
import json
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import mv4b_lib as L  # noqa: E402
import mv4b_stars as M  # noqa: E402
import mv4d_cause as K  # noqa: E402

L.WHO.update({h: ("Beeperz", 10003111, ("Haste", "Claw Booster")) for h in K.HUNTS})


def goal(h):
    from replay_combat import hands_lib
    from neuro.brain.utility import Utility
    from neuro.brain.utility import style as styles
    from neuro.config import Config
    from neuro.humanize import Humanizer
    c0, look, under = M.goal(h, ROOT)
    b = Utility(Config(), c0.registry, c0.profile, styles.load("user"), Humanizer(0.0, 1), 10003111, look.graph, 1.0, hands=hands_lib())
    b.combat.live = False
    return b, under


def replay(h, times, ask):
    """The hunt's looks through the brain; `ask(c, s, row)` at each of `times`."""
    R, hits, casts = K.load(h)
    b, under = goal(h)
    c, hurt = b.combat, {}
    log = (L.RUNS / K.HUNTS[h][0] / "log.txt").read_text(encoding="utf-8", errors="replace")
    for a, i in re.findall(r"cast at ([\d.]+) s: [^\n]*? at mob (\d+) -> hit", log):
        hurt.setdefault(int(i), []).append(float(a) + 0.5)
    left = lambda i, kind, t: None if not (n := sum(a <= t for a in hurt.get(i, ()))) else max(0.05, 1.0 - n / (c._casts_of(kind) or 2.0))       # noqa: E731
    keys = sorted((json.loads(x) for x in open(L.RUNS / K.HUNTS[h][0] / "keys.jsonl", encoding="utf-8")), key=lambda e: e["t"])
    keys = [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in keys]
    kt, k, floor, was, out, times = [e["t"] for e in keys], 0, 0, None, [], set(times)
    for r in R:
        t, us = r["t"], r["us"]
        k1 = bisect.bisect_right(kt, t)
        now, k = keys[k:k1], k1
        if us and us[0] is not None:
            node = under(us[0], us[1])
            floor = node if us[2] == "stand" else floor or node
            vx = 0.0 if was is None or t - was[0] > 0.2 else (us[0] - was[1]) / max(t - was[0], 1e-3)
            was = (t, us[0])
            state = {"seen": True, "x": us[0], "y": us[1], "place": us[2], "node": node, "from_node": floor, "facing": us[3], "vx": vx, "vy": 0.0, "hp": None, "mp": None, "exp": None, "slots": {}}
        else:
            state = {"seen": False, "slots": {}}
        ms = [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=under(m[2], m[3]), state=m[5], seen=m[6], hp=left(m[0], m[1], t), confirmed=True, vx=m[7]) for m in r["mobs"]]
        b.step(t, state, ms, now, [])
        if t in times and b.situation is not None and b.situation.x_cast is not None:
            out.append(ask(c, b.situation, r))
    return out


def why(c, s, stepped, shot=True):
    """{side: what stands against a step there}"""
    f, cfg, out = s.f, c.cfg, {}
    near = c._survivors(s, c._flying())
    close = [(j, mx) for j, mx, *_ in near if abs(mx - s.x_cast) - float(s.mob_half[j]) <= cfg.step_near_px]
    for side in (-1, 1):
        end = s.floor_hi if side > 0 else s.floor_lo
        floor = 999.0 if end is None else (end - s.x_cast) * side
        body = min((float((s.mob_x[j] + s.speed(j) * 0.6 - s.x_cast) * side - s.mob_half[j]) for j in s.level if (s.mob_x[j] - s.x_cast) * side >= 0), default=999.0)
        m = next((j for j, mx in close if (mx - s.x_cast) * side <= 0), None)
        other = [j for j in s.level if 0 < (float(s.mob_x[j]) - s.x_cast) * side <= f.reach]
        on = None if m is None else c._place(s, m, side, s.x_cast + side * c.step_px)
        w = "stepped" if stepped else "no mob to step from" if m is None else "a mob on that side within the reach" if shot and other else "no place with a shot, or the floor ends" if on is None else "offered"
        out[side] = {"why": w, "floor": round(floor), "body": round(body), "room": floor >= 110 and body >= 150}
    return out


def main():
    for h in sys.argv[1:] or list(K.HUNTS):
        R, _, _ = K.load(h)
        C = [q for q in json.loads((K.OUT / f"cause_{h}.json").read_text(encoding="utf-8")) if q.get("touch") and "shot" in q["name"]]
        picks = [(r["t"], x["chosen"]) for r in R for x in r["ch"] or () if x.get("goal") == "combat" and x.get("chosen")]
        _, _, casts = K.load(h)
        ct = [a[0] for a in casts]

        def stepped(t):
            j = max((p for p in picks if p[0] < t and p[1].startswith(("step", "cross"))), default=None)
            return j is not None and not any(j[0] < a <= t for a in ct)
        got = {}
        replay(h, [q["t"] for q in C], lambda c, s, r: got.__setitem__(r["t"], (why(c, s, stepped(r["t"])), round(s.x_cast), [(int(s.mob_id[j]), round(float(s.mob_x[j]) - s.x_cast), round(s.speed(j))) for j in s.level])))
        n, room = Counter(), Counter()
        print(f"\n== {h}: {len(C)} hits after a shot priced with a touch")
        for q in C:
            if q["t"] not in got:
                print("   not replayed", q["t"])
                continue
            w, x, mobs = got[q["t"]]
            live = [o[0] for o in q["opts"] if o[0].startswith(("step", "cross"))]
            say = {("left" if k < 0 else "right"): v["why"] + (" ROOM" if v["room"] else "") for k, v in w.items()}
            best = next((x for x in ("offered", "a mob on that side within the reach", "stepped", "no place with a shot, or the floor ends") if any(v["why"] == x for v in w.values())), "no mob to step from")
            n[f"{best}{' (on the live list)' if live else ''}"] += 1
            r = [v["why"] for v in w.values() if v["room"]]
            room["room on a side: " + " / ".join(sorted(r)) if r else "no room on either side"] += 1
            q.update(sides=say, level=mobs)
            print(f"   {q['hit']:7.1f} {q['name'] + (' TURN' if q['turn'] else ''):32} p {q['p']:.2f} | others {[(o[0], o[1]) for o in q['opts'] if o[0] != q['name']]} | {say} | mobs of our height, dx, v {mobs}"[:420])
        print("   ", dict(n.most_common()))
        print("   ", dict(room.most_common()))
        (K.OUT / f"back_{h}.json").write_text(json.dumps(C, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
