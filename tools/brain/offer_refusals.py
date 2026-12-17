"""PLAN-utility step 2a, a MEASUREMENT (nothing in neuro/ changes): at each of the user's backward jump-shots (the keys
rule's kind "back", `ok` true) on the FITTED stretches, which of the Combat goal's offer conditions refused the option
that is the user's cast (row single.jump.back to the user's side) at the user's decision moment.

The real brain runs over each stretch in open loop (replay_combat.decisions); a hook keeps, at the first tick at or
after each such cast's decision moment (t_dec) and at the first tick at or after the cast itself, the Situation and
the Combat goal's state, and evaluates every condition of combat.py's `_shots` / `options` and situation.py's
`box_back` for side = the user's side r["f"], on the user's target (r["tid"]: the mob that reacted, else the nearest
in the box in front at the cast) and on every mob of box_back.

    python tools/brain/offer_refusals.py      -> F:/dev/maple-corpus/work/utility-plan/step2a/offer/offer_cases.json

SINCE PLAN-damage D-2 (2026-12-17) the jump-shots have no box in the Situation (Combat's `aims`): run this from a copy of
commit 0bf444a.
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import replay_combat as rc  # noqa: E402
from replay_brain import FIT  # noqa: E402

from neuro.brain.utility import style as styles  # noqa: E402
from neuro.brain.utility.situation import ALIVE  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step2a" / "offer"
r3 = lambda v: None if v is None else round(float(v), 1)      # noqa: E731


def evaluate(t, brain, r, mobs_state):
    """Every offer condition at this tick for the user's side and target -> a dict."""
    s, c = brain.situation, brain.combat
    side = r["f"]
    f = s.f
    out = {"t_tick": round(t, 3), "seen": s.seen, "place": s.place, "x": r3(s.x), "x_cast": r3(s.x_cast),
           "x_back": r3(s.x_back.get(side)), "floor_lo": r3(s.floor_lo), "floor_hi": r3(s.floor_hi),
           "floor_y": r3(s.floor_y), "rise_back": r3(s.rise_back), "facing": s.facing, "vx": r3(s.vx),
           "free_in": None if s.free_at is None or abs(s.free_at) == float("inf") else round(s.free_at - t, 3),
           "hop": r3(f.hop_px), "edge": c.st["edge_px"], "box": None if f.box is None else list(f.box),
           "back_shot": c.back_shot is not None, "approach": c.approach, "walk": c.walk,
           "turned": sorted(int(m) for m in c.turned), "stop": (brain.log or {}).get("stop"),
           "opts": [o.name for o in c.opts]}
    fails = []
    if (not c.shots or c.back_shot is None or not s.seen or s.x is None or s.floor_y is None or f.reach is None
            or f.box is None or not f.swing_s or s.place == "rope"):
        why = [n for n, bad in (("no back shot", c.back_shot is None), ("us not seen", not s.seen or s.x is None),
                                ("no floor", s.floor_y is None), ("on a rope", s.place == "rope")) if bad]
        fails.append("(d) no options: " + ", ".join(why or ["facts missing"]))
        if s.x is None or f.box is None or s.floor_y is None or side not in s.x_back:
            out["fails"] = fails
            return out                          # (nothing to measure the target against)
    lo, hi, ylo, yhi = f.box
    xb, xc = s.x_back.get(side), s.x_cast
    y0 = s.floor_y - s.rise_back
    # the floor behind (a)
    end = s.floor_hi if -side > 0 else s.floor_lo
    need = (f.hop_px or 0.0) + c.st["edge_px"]
    room = None if end is None else (end - xc) * -side
    out["room_behind"], out["room_need"] = r3(room), r3(need)
    room_ok = c._room(s, -side, f)
    # the box's contents and the flights
    flying = Counter(fl[1] for fl in c.flights) if c.trust else Counter()
    box = [int(j) for j in s.box_back[side]]
    out["box_back"] = [{"id": int(s.mob_id[j]), "dx_back": r3((s.mob_x[j] - xb) * side),
                        "left": c._left(s, j, flying.get(int(s.mob_id[j]), 0)), "flying": flying.get(int(s.mob_id[j]), 0)}
                       for j in box]
    usable = [b for b in out["box_back"] if b["left"] >= 1]
    # every mob of the state on that side (or near), with the box conditions it fails
    near = []
    for j in range(len(s.mob_id)):
        mx, my, half = float(s.mob_x[j]), float(s.mob_y[j]), float(s.mob_half[j])
        if not -100 <= (mx - xc) * side <= 600:
            continue
        mid = int(s.mob_id[j])
        why = []
        if not s.mob_seen[j]:
            why.append("unseen")
        if mobs_state.get(mid, {}).get("state") not in ALIVE:
            why.append(f"state {mobs_state.get(mid, {}).get('state')}")
        if not ylo <= my - y0 <= yhi:
            why.append(f"dy {my - y0:+.0f}")
        if (mx - xb) * side > hi + half:
            why.append(f"far {(mx - xb) * side:.0f}>{hi + half:.0f}")
        if (mx - xc) * side < lo - half:
            why.append("(c) behind x_cast")
        if (mx - xb) * side < lo - half:
            why.append("behind x_back")
        near.append({"id": mid, "x": r3(mx), "y": r3(my), "node": int(s.mob_node[j]), "dx_cast": r3((mx - xc) * side),
                     "dx_back": r3((mx - xb) * side), "dy": r3(my - y0), "half": r3(half), "why": why})
    out["near"] = sorted(near, key=lambda z: z["dx_cast"])
    out["floor"] = int(s.floor)
    # the target
    tid = r["tid"]
    k = next((k for k, m in enumerate(s.mob_id) if int(m) == tid), None) if tid is not None else None
    tg = {"id": tid, "present": k is not None}
    tfails = []
    if k is None:
        tfails.append("(d) target not in the state")
        # where was it in the tracker's own rows at this tick (tentative tracks are left out of the brain's)
        tg["raw"] = mobs_state.get(tid)
    else:
        mx, my, half = float(s.mob_x[k]), float(s.mob_y[k]), float(s.mob_half[k])
        tg.update({"x": r3(mx), "y": r3(my), "half": r3(half), "seen": bool(s.mob_seen[k]),
                   "live": bool(s.mob_live[k]), "hp": None if s.mob_hp[k] != s.mob_hp[k] else round(float(s.mob_hp[k]), 3),
                   "dx_cast": r3((mx - xc) * side), "dx_back": r3((mx - xb) * side), "dx_x": r3((mx - s.x) * side),
                   "dy": r3(my - y0), "far_end": r3(hi + half), "near_end": r3(lo - half),
                   "flying": flying.get(tid, 0), "left": c._left(s, k, flying.get(tid, 0))})
        if not s.mob_seen[k]:
            tfails.append("(d) target not seen this frame")
        if mobs_state.get(tid, {}).get("state") not in ALIVE:
            tfails.append(f"(d) target state {mobs_state.get(tid, {}).get('state')}")
        if not ylo <= my - y0 <= yhi:
            tfails.append(f"(b) height: dy {my - y0:+.0f} outside [{ylo}, {yhi}]")
        if (mx - xb) * side > hi + half:
            tfails.append(f"(b) far end: dx from x_back {(mx - xb) * side:.0f} > R + half {hi + half:.0f}")
        if (mx - xc) * side < lo - half:
            tfails.append(f"(c) behind x_cast: dx {(mx - xc) * side:.0f} < lo - half {lo - half:.0f}")
        if (mx - xb) * side < lo - half:
            tfails.append(f"(b) behind x_back: dx {(mx - xb) * side:.0f} < lo - half {lo - half:.0f}")
        if tg["left"] < 1:
            tfails.append(f"(d) flights: {tg['flying']} cast(s) in flight kill it")
        turn = bool(s.facing) and side != s.facing
        if turn and tid in c.turned:
            tfails.append("(d) turned already")
        if c.approach is not None and c.approach[0] == tid:
            tfails.append("(d) approach held back")
    out["target"] = tg
    # the option-level verdict, in the code's order
    if not box:
        fails.append("(b/c) box_back empty")
    if not room_ok:
        fails.append(f"(a) floor behind: room {room:.0f} < {need:.0f}")
    if box and not usable:
        fails.append("(d) flights: every mob of the box is killed by casts in flight")
    out["fails"] = fails
    out["target_fails"] = tfails
    return out


def run_spec(spec, style, hands):
    name = spec.partition(":")[0]
    cp = rc.cap_of(name)
    pre = [r for r in rc.user_casts(spec) if r["ok"] and r["kind"] == "back"]
    want = sorted([(r["t_dec"], "dec", n) for n, r in enumerate(pre)] + [(r["t"], "cast", n) for n, r in enumerate(pre)])
    got = {}
    nxt = [0]
    orig = rc.replay

    def replay(spec_, style_, hands_, on_tick, likeness=1.0, fps=30, seed=1):
        def tick(t, brain):
            i = cp.at(t)
            ms = {m[0]: {"x": r3(m[2]), "y": r3(m[3]), "state": m[5]} for m in cp.mobs[i]}
            while nxt[0] < len(want) and want[0 + nxt[0]][0] <= t:
                tw, what, n = want[nxt[0]]
                nxt[0] += 1
                if t - tw > 0.2:
                    got[(what, n)] = {"cut": True, "t_tick": round(t, 3)}
                    continue
                got[(what, n)] = evaluate(t, brain, pre[n], ms)
            on_tick(t, brain)
        return orig(spec_, style_, hands_, tick, likeness, fps, seed)

    rc.replay = replay
    try:
        casts, info = rc.decisions(spec, style, hands)
    finally:
        rc.replay = orig
    rows = []
    for r in casts:
        if not (r["ok"] and r["kind"] == "back"):
            continue
        n = next(n for n, p in enumerate(pre) if abs(p["t"] - r["t"]) < 1e-9)
        mine = rc.user_option(r)
        rows.append({"spec": spec, "t": round(r["t"], 3), "tj": r["tj"], "t_dec": round(r["t_dec"], 3), "f": r["f"],
                     "f_dec": r["f_dec"], "kind7": r["kind7"], "flight": r.get("flight"), "tid": r["tid"],
                     "tdx": r["tdx"], "scope": r["scope"], "front": r["front"], "back": r["back"],
                     "has_opts": "opts" in r, "offered": mine is not None,
                     "choice": r.get("choice"), "dec": got.get(("dec", n)), "cast": got.get(("cast", n))})
    print(f"{spec}: {len(rows)} backward casts, offered {sum(x['offered'] for x in rows)}; {info['took_s']} s", flush=True)
    return rows


def main():
    style = styles.load("user")
    hands = rc.hands_lib()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for spec in FIT:
        rows += run_spec(spec, style, hands)
    (OUT / "offer_cases.json").write_text(json.dumps(rows, indent=1, default=str), encoding="utf-8")
    print(f"{len(rows)} casts, offered {sum(x['offered'] for x in rows)} -> {OUT / 'offer_cases.json'}")


if __name__ == "__main__":
    main()
