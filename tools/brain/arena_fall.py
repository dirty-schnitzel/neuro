"""PLAN-utility "2b-0, the close", part g: THE TRACE OF A FALL in the test arena (tests/arena.py) - a run that left
its floor, tick by tick. Nothing is fixed here: it prints what the brain read and what the simulated body did.

    python tools/brain/arena_fall.py [--who "the final state"] [--seed 1] [--from 75.0] [--to 84.0] [--out FILE]
    python tools/brain/arena_fall.py --hops [--to 600] [--seeds 1 2 3] [--out FILE]      # how general the hole is

A row a tick from `--from`: the tick's time; our x, y, state and sideways speed as the brain was handed them; the
keys down in the simulated game; the brain's `x_cast`, its walk belief, `free_at - t` and `air_until - t`; how far
`x_cast` and our x are from the floor's end on the side we face (`_room` wants a hop + the style's margin of
`x_cast`); the option chosen and the intents handed over. Under it every key the Motor sent in the tick. The run
ends at `--to`, at the arena's stop, or when the body falls out of the map (its last tick is printed).
"""
import argparse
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


def hops(seconds: float, seeds, out) -> None:
    """`--hops`: every moving jump-shot handed over in the gate's runs - how far we walked between the decision's
    `x_cast` (what `_room` judged the floor's end from until PLAN-utility 2b-1b) and the take-off, by what the body
    did at the decision; beside it, since 2b-1b, the take-off against the Situation's `x_off` - the brain's forecast
    of it, what `_room` judges a moving hop from now (the exact trace, a gesture a row: arena_forecast.py)."""
    import json
    import statistics
    rows, lines = [], []

    def say(x):
        lines.append(x)
        print(x)

    for who, make in WHO.items():
        for seed in seeds:
            ar = make(seed=seed)
            reg = ar.reg
            hop, edge = float(reg["us.hop_px"]), float(ar.brain.combat.st["edge_px"])
            saved = (simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX)
            simmod.WALK_SPEED, simmod.JUMP_SPEED = float(reg["us.walk_speed"]), float(reg["us.jump_speed"])
            simmod.GRAVITY, simmod.JUMP_VX = float(reg["game.gravity"]), 1.0
            mine, fell = [], None
            try:
                while ar.ticks / ar.fps < seconds:
                    tk, n = ar.ticks / ar.fps, len(ar.plays)
                    try:
                        go = ar.tick()
                    except RuntimeError as e:
                        fell = (tk, str(e))
                        break
                    s = ar.brain.situation
                    for _, p in ar.plays[n:]:
                        if p.what == "jump_shot" and p.moving:
                            end = s.floor_hi if p.side > 0 else s.floor_lo
                            how = ("in the air" if s.place != "stand" else
                                   "a swing, the walk key down" if s.swing_until > tk and s.walk else
                                   "a swing, no walk key" if s.swing_until > tk else
                                   "free, the walk key down" if s.walk else "free, no walk key")
                            mine.append({"who": who, "seed": seed, "t": round(tk, 3), "side": p.side, "how": how,
                                         "x": s.x, "x_cast": s.x_cast, "room": (end - s.x_cast) * p.side,
                                         "x_off": getattr(s, "x_off", {}).get(p.side, s.x_cast)})
                    if not go:
                        break
            finally:
                simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX = saved
            lands = [x for x in ar.landings if x["what"] == "jump_shot"]
            for r in mine:
                ld = next((x for x in lands if r["t"] < x["t"] <= r["t"] + 2.5), None)
                if ld is None:
                    continue
                r["walked"] = round((ld["x"] - r["side"] * hop - r["x_cast"]) * r["side"], 1)
                r["clear"] = round(((ar.hi if r["side"] > 0 else ar.lo) - ld["x"]) * r["side"], 1)
                r["over"] = r["walked"] > edge
                # (2b-1b) against where the brain forecast the take-off - what `_room` judges the floor's end from
                r["past_off"] = round((ld["x"] - r["side"] * hop - r["x_off"]) * r["side"], 1)
            done = [r for r in mine if "walked" in r]
            rows += mine
            say(f"[{who}, seed {seed}] hop_px {hop:g}, edge_px {edge:g}, walk_speed {reg['us.walk_speed']:g}; moving "
                f"jump-shots handed over {len(mine)}, with their landing {len(done)}"
                + (f"; FELL at {fell[0]:.2f} s" if fell else ""))
            for how in sorted({r["how"] for r in done}):
                w = sorted(r["walked"] for r in done if r["how"] == how)
                say(f"   {how:28s} n {len(w):4d}: walked before the take-off, px: median {statistics.median(w):6.1f}, "
                    f"p10 {w[int(0.1 * (len(w) - 1))]:6.1f}, p90 {w[int(0.9 * (len(w) - 1))]:6.1f}, max {w[-1]:6.1f}; "
                    f"over the margin {sum(1 for x in w if x > edge)}; past the take-off's forecast (`x_off`) by more "
                    f"than the margin {sum(1 for r in done if r['how'] == how and r['past_off'] > edge)}")
            near = sorted(done, key=lambda r: r["clear"])[:3]
            say("   the landings nearest the floor's end: " + "; ".join(
                f"{r['t']} s {r['clear']:+.1f} px (room at the decision {r['room']:.1f}, walked {r['walked']:.1f}, {r['how']})"
                for r in near))
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        Path(out).with_suffix(".json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--who", default="the final state", choices=list(WHO))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--from", dest="t0", type=float, default=75.0)
    ap.add_argument("--to", dest="t1", type=float, default=600.0)
    ap.add_argument("--out")
    ap.add_argument("--hops", action="store_true", help="every moving jump-shot of the gate's nine runs: the walk "
                                                         "before its take-off against the margin (--to: the seconds)")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    a = ap.parse_args()
    if a.hops:
        return hops(a.t1, a.seeds, a.out)
    ar = WHO[a.who](seed=a.seed)
    reg, st = ar.reg, ar.brain.combat.st
    lines = []

    def say(x):
        lines.append(x)
        print(x)

    say(f"[{a.who}, seed {a.seed}] the floor {ar.lo:g}..{ar.hi:g}; walk_speed {reg['us.walk_speed']:g}, hop_px "
        f"{reg['us.hop_px']:g}, air_s {reg['us.air_s']:.4f}, swing_s {reg['us.swing_s']:g}, takeoff_lag_s "
        f"{reg['us.takeoff_lag_s']:g}, cast_lag_s {reg['us.cast_lag_s']:g}; the style's edge_px {st['edge_px']:g} "
        f"-> _room wants {reg['us.hop_px'] + st['edge_px']:g} px of floor from x_cast")
    saved = (simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX)
    simmod.WALK_SPEED, simmod.JUMP_SPEED = float(reg["us.walk_speed"]), float(reg["us.jump_speed"])
    simmod.GRAVITY, simmod.JUMP_VX = float(reg["game.gravity"]), 1.0
    n_sent = 0
    try:
        while ar.ticks / ar.fps < a.t1:
            tk = ar.ticks / ar.fps
            n_int = len(ar.intents)
            try:
                go = ar.tick()
            except RuntimeError as e:
                b = ar.sim.b
                say(f"{tk:8.3f}  {e}: x {b.x:.1f} y {b.y:.1f} vx {b.vx:g}; the keys down {sorted(ar.down)}")
                break
            if tk >= a.t0:
                s, b = ar.brain.situation, ar.sim.b
                side = s.facing or 1
                end = s.floor_hi if side > 0 else s.floor_lo
                ch = next((x["chosen"] for x in ar.brain.log.get("choices", ()) if x["goal"] == "combat"), None)
                acts = ", ".join(f"{type(x).__name__}({getattr(x, 'what', '')}{getattr(x, 'side', '')}"
                                 f"{' moving' if getattr(x, 'moving', False) else ''})" for _, x in ar.intents[n_int:])
                room = None if end is None or s.x_cast is None else (end - s.x_cast) * side
                say(f"{tk:8.3f}  x {s.x:9.1f} y {s.y:7.1f} {s.place:5s} vx {s.vx:6.1f} | down {','.join(sorted(ar.down)) or '-':17s}"
                    f" | x_cast {s.x_cast:9.1f} walk {s.walk:+d} facing {s.facing:+d} free in {max(0.0, s.free_at - tk):5.3f}"
                    f" air {max(0.0, s.air_until - tk):5.3f} | to the end: x_cast {room:7.1f}, x {(end - s.x) * side:7.1f}"
                    f" | the body now x {b.x:9.1f} {b.state} | {ch or '-'}{' -> ' + acts if acts else ''}")
                for e in ar.sent[n_sent:]:
                    say(f"            key {e['role']:6s} {'down' if e['down'] else 'up  '} at {e['t']:.4f}")
            n_sent = len(ar.sent)
            if not go:
                say(f"{tk:8.3f}  the arena stopped: {ar.stop}")
                break
    finally:
        simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX = saved
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
