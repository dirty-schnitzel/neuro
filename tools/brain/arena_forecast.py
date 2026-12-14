"""PLAN-utility 2b-1b: THE BRAIN'S FORECAST OF OUR X AGAINST THE ARENA'S BODY, shot by shot - nothing is fixed here.
For every shot handed to the Motor in the gate's runs (tests/arena.py): where the brain forecast the game would take
its attack key (`x_cast`; a moving jump-shot's `x_move[side]`, a backward one's `x_back[side]`, and - the sixth change -
`x_turn` of a jump-shot in place or a ground shot that must TURN first: named ", a turn") and - a moving
jump-shot - where its hop would take off (`x_off[side]`: what `_room` judges the floor's end from), against where the
simulated body really was at those two moments (the gesture's own jump key-down + `us.takeoff_lag_s`; its first
cast's key-down + `us.takeoff_lag_s`). A Situation without `x_move` / `x_off` (the code before 2b-1b) or without `x_turn` (before
its continuation) is read by its `x_cast`.

    python tools/brain/arena_forecast.py [--seconds 600] [--seeds 1 2 3] [--out FILE]

The rows: by the shot's kind and by what the body did at the decision (in the air / a swing / free, the walk key of
the shot's side down or not); the error = the body's x less the forecast's, px toward the side shot (+ = further on
than forecast): median, p10, p90, min, max, and the count past the style's `edge_px` (the margin `_room` adds).
"""
import argparse
import bisect
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import neuro.nav.sim as simmod  # noqa: E402
from arena import Arena, final_profile  # noqa: E402

WHO = {"JenkinsJob2": lambda **kw: Arena("recorded/JenkinsJob2-2026-12-10", power=48, **kw),
       "the reference": lambda **kw: Arena("recorded/Beeperz-2026-12-10", power=200, active=("Haste", "Claw Booster"), **kw),
       "the final state": lambda **kw: Arena(final_profile(), power=200, active=("Haste", "Claw Booster"), **kw)}


def run(who, seed, seconds):
    ar = WHO[who](seed=seed)
    reg = ar.reg
    lag = float(reg["us.takeoff_lag_s"])
    jk, ak = ar.roles["jump"], ar.roles["attack"]
    ts, xs = [], []
    world = ar._world

    def spy(until):                             # the body's x at every tick's two world steps and at every key
        world(until)
        ts.append(ar.wt)
        xs.append(ar.sim.b.x)
    ar._world = spy

    def x_at(t):
        k = bisect.bisect_left(ts, t - 1e-9)
        return xs[min(k, len(xs) - 1)] if xs else None

    rows = []
    saved = (simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX)
    simmod.WALK_SPEED, simmod.JUMP_SPEED = float(reg["us.walk_speed"]), float(reg["us.jump_speed"])
    simmod.GRAVITY, simmod.JUMP_VX = float(reg["game.gravity"]), 1.0
    try:
        while ar.ticks / ar.fps < seconds:
            tk, n = ar.ticks / ar.fps, len(ar.plays)
            try:
                go = ar.tick()
            except RuntimeError:
                break
            s = ar.brain.situation
            for _, p in ar.plays[n:]:
                if p.what not in ("jump_shot", "back_shot", "ground_shot", "held_shot") or p.handle is None or p.handle.refused:
                    continue
                side = p.side
                name = ("backward jump-shot" if p.what == "back_shot" else "ground shot" if p.what != "jump_shot" else
                        "moving jump-shot" if p.moving else "jump-shot in place")
                turn = bool(s.facing) and side != s.facing and p.what != "back_shot"
                name += ", a turn" if turn else ""
                body = ("in the air" if s.place != "stand" else "a swing" if s.swing_until > tk else "free")
                key = "its walk key down" if s.walk == side else "the other walk key down" if s.walk else "no walk key"
                x_key = (s.x_back.get(side, s.x_cast) if p.what == "back_shot" else
                         getattr(s, "x_move", {}).get(side, s.x_cast) if p.moving else
                         getattr(s, "x_turn", {}).get("jump" if p.what == "jump_shot" else "ground", s.x_cast) if turn
                         else s.x_cast)
                x_off = getattr(s, "x_off", {}).get(side, s.x_cast) if p.moving else None
                end = s.floor_hi if side > 0 else s.floor_lo
                rows.append({"who": who, "seed": seed, "t": round(tk, 3), "name": name, "side": side,
                             "how": f"{body}, {key}", "x": s.x, "x_key": x_key, "x_off": x_off, "h": p.handle,
                             "room": None if end is None or x_off is None else (end - x_off) * side})
            if not go:
                break
    finally:
        simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX = saved
    out = []
    for r in rows:
        h = r.pop("h")
        if h.cancelled or not h.casts:
            continue
        downs = sorted(e[0] for e in h.presses if e[4] == jk)
        t_cast = min(h.casts)
        if t_cast + lag > ts[-1]:
            continue
        r["key_err"] = round((x_at(t_cast + lag) - r["x_key"]) * r["side"], 1)
        if r["x_off"] is not None and downs:
            r["off_err"] = round((x_at(downs[0] + lag) - r["x_off"]) * r["side"], 1)
            r["wait"] = round(downs[0] - r["t"], 3)
        out.append(r)
    return out, ar


def spread(v):
    v = sorted(v)
    return (f"median {statistics.median(v):+6.1f}, p10 {v[int(0.1 * (len(v) - 1))]:+6.1f}, p90 "
            f"{v[int(0.9 * (len(v) - 1))]:+6.1f}, min {v[0]:+6.1f}, max {v[-1]:+6.1f}") if v else "-"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--out")
    a = ap.parse_args()
    lines, every = [], []

    def say(x):
        lines.append(x)
        print(x)

    for who in WHO:
        rows, edge = [], 30.0
        for seed in a.seeds:
            r, ar = run(who, seed, a.seconds)
            rows += r
            edge = float(ar.brain.combat.st["edge_px"])
        every += rows
        say(f"[{who}] shots with their cast {len(rows)}; the style's edge_px {edge:g}")
        for name in ("moving jump-shot", "moving jump-shot, a turn", "jump-shot in place", "jump-shot in place, a turn",
                     "backward jump-shot", "ground shot", "ground shot, a turn"):
            mine = [r for r in rows if r["name"] == name]
            if not mine:
                continue
            say(f"  {name} (n {len(mine)}): where the attack key is taken, the body less the forecast: "
                f"{spread([r['key_err'] for r in mine])}")
            for how in sorted({r["how"] for r in mine}):
                m = [r for r in mine if r["how"] == how]
                say(f"      {how:38s} n {len(m):4d}  at the key: {spread([r['key_err'] for r in m])}")
                offs = [r["off_err"] for r in m if "off_err" in r]
                if offs:
                    say(f"      {'':38s}         the take-off: {spread(offs)}; past the margin "
                        f"{sum(1 for x in offs if x > edge)}")
            offs = [r["off_err"] for r in mine if "off_err" in r]
            if offs:
                say(f"      THE TAKE-OFF, all: {spread(offs)}; past the margin ({edge:g} px) {sum(1 for x in offs if x > edge)} "
                    f"of {len(offs)}")
    for name in ("jump-shot in place, a turn", "ground shot, a turn"):       # the sixth change's row, all characters
        v = [r["key_err"] for r in every if r["name"] == name]
        say(f"ALL: {name} (n {len(v)}): at the key {spread(v)}; more than 15 px past the forecast: "
            f"{sum(1 for x in v if x > 15)}")
    offs = [r for r in every if "off_err" in r]
    say(f"ALL: moving jump-shots {len(offs)}, the take-off past the forecast by more than the margin: "
        f"{sum(1 for r in offs if r['off_err'] > 30.0)}; within 10 px of the key's forecast: "
        f"{sum(1 for r in every if abs(r['key_err']) <= 10)} of {len(every)} shots")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(every, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
