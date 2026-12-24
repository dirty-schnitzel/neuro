"""PLAN-utility 2b-2, the offline pass, item `gapfall`: A LONG DRAWN GAP WITH THE WALK KEY DOWN WALKS A MOVING JUMP-SHOT
PAST THE FLOOR'S END (PLAN-damage D-2's finding: `_room` judges the take-off from the Situation's `x_off`, which reads
the hands' MEDIAN gap; the Motor draws the gap of one of the user's instances).

    python tools/brain/b2_gapfall_case.py pools  [--out FILE]                  # (a) the gaps the Motor can draw
    python tools/brain/b2_gapfall_case.py arena  [--seeds 1 .. 20] [--seconds 600] [--procs 5] [--out FILE]
    python tools/brain/b2_gapfall_case.py compare BEFORE/arena.json AFTER/arena.json [--out FILE]    # the gate's rows

`pools`: for each of the arena's three characters, at its swing's tier - the moving jump-shot's pool the Motor draws
from with the walk key down after a shot (`jump_shot`, {"walk": 1, "after": "shot"}): its own gaps (n, min, median,
p90, p99, max), the range the smoothing keeps a draw in, the brain's median (`Combat.gaps`' `move`), and what the walk
during a gap at each quantile adds to the take-off beyond `x_off` (walk speed x (gap - median)) against the style's
margin `edge_px`.

`arena`: the gate's runs (tests/arena.py, as `arena_gate.py` makes them: likeness 1, trust on) with a hook that only
reads: every moving jump-shot handed over - how the body was at the decision (free or in a swing, the walk key down or
not), the room `_room` saw (the floor's end less `x_off`, less the hop: it wants `edge_px`), the gap the Motor drew
(`Handle.gap`), where the jump key went down, the landing and the margin left to the floor's end there; the falls.
-> the text + a .json of every row.
"""
import argparse
import json
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import neuro.nav.sim as simmod  # noqa: E402
from arena import Arena, final_profile  # noqa: E402

WHO = {"JenkinsJob2": lambda **kw: Arena("recorded/JenkinsJob2-2026-12-10", power=48, **kw),
       "the reference": lambda **kw: Arena("recorded/Beeperz-2026-12-10", power=200, active=("Haste", "Claw Booster"), **kw),
       "the final state": lambda **kw: Arena(final_profile(), power=200, active=("Haste", "Claw Booster"), **kw)}


def q(v, p):
    return float(np.percentile(np.asarray(v, float), p)) if len(v) else float("nan")


def pools(out) -> None:
    lines = []

    def say(x=""):
        lines.append(x)
        print(x)

    for who, make in WHO.items():
        ar = make(seed=1)
        reg, lib, c = ar.reg, ar.lib, ar.brain.combat
        swing, v = float(reg["us.swing_s"]), float(reg["us.walk_speed"])
        lag, hop, edge = float(reg["us.takeoff_lag_s"]), float(reg["us.hop_px"]), float(c.st["edge_px"])
        from neuro.brain.utility.situation import OurFacts
        g = c.gaps(OurFacts.of(reg))
        say(f"[{who}] swing_s {swing:g}, walk_speed {v:g} px/s, takeoff_lag_s {lag:g}, hop_px {hop:g}, edge_px {edge:g}; "
            f"the brain's medians: move {g['move']:.4f}, stand {g['stand']:.4f}, lead {g['lead']:.4f}")
        for name, prefer in (("moving, the walk key down, after a shot", {"walk": 1, "after": "shot"}),
                             ("standing, after a shot", {"walk": 0, "after": "shot"})):
            p = lib.pool("jump_shot", swing, prefer)
            own = sorted(i["gap"] for i in p.items if i.get("after") == "shot" and "gap" in i)
            ctx = sorted({(i.get("walk"), i.get("after")) for i in p.items}, key=str)
            tiers = sorted({round(i["sw"], 3) for i in p.items if "sw" in i})
            say(f"   {name}: pool n {len(p.items)} (contexts {ctx}, tiers {tiers}); own gaps n {len(own)}: min "
                f"{own[0]:.4f} median {statistics.median(own):.4f} p90 {q(own, 90):.4f} p99 {q(own, 99):.4f} max "
                f"{own[-1]:.4f}; the smoothing's range {p.lo.get('gap', float('nan')):.4f}..{p.hi.get('gap', float('nan')):.4f}, "
                f"its sd {max(lib.smooth * p.spread.get('gap', 0.0), 0.003):.4f}")
            if prefer["walk"]:
                med = g["move"]
                for lab, x in (("p90", q(own, 90)), ("p95", q(own, 95)), ("p99", q(own, 99)), ("max", own[-1]),
                               ("range's top", p.hi.get("gap"))):
                    say(f"      a gap at the {lab:11s} {x:.4f} s: the walk before the take-off {v * (x - med):+6.1f} px "
                        f"past `x_off` (the margin {edge:g})")
                over = [x for x in own if v * (x - med) > edge]
                say(f"      the instances whose gap walks past the margin: {len(over)} of {len(own)} "
                    f"({', '.join(f'{x:.3f}' for x in over[:12])}{' ...' if len(over) > 12 else ''})")
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")


def one(job):
    who, seed, seconds = job
    t0 = time.perf_counter()
    ar = WHO[who](seed=seed)
    reg, c = ar.reg, ar.brain.combat
    hop, edge = float(reg["us.hop_px"]), float(c.st["edge_px"])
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
                    free_in = max(0.0, s.free_at - tk)
                    mine.append({"who": who, "seed": seed, "t": round(tk, 3), "side": p.side, "walk": s.walk,
                                 "down": s.walk == p.side, "free_in": round(free_in, 4), "place": s.place,
                                 "x": round(s.x, 1), "x_off": round(s.x_off.get(p.side, s.x_cast), 1),
                                 "end": end, "room": round((end - s.x_off.get(p.side, s.x_cast)) * p.side - hop, 1),
                                 "p": p})
            if not go:
                break
    finally:
        simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX = saved
    lands = [x for x in ar.landings if x["what"] == "jump_shot"]
    jumps = [e for e in ar.sent if e["role"] == "jump" and e["down"]]
    g_move = c.gaps(ar.brain.situation.f)["move"]
    v = float(reg["us.walk_speed"])
    for r in mine:
        p = r.pop("p")
        h = p.handle
        r["gap"] = None if h is None or h.gap is None else round(h.gap, 4)
        r["span"] = None if getattr(p, "gap", None) is None else [round(float(x), 4) for x in p.gap]
        r["refused"] = bool(h is None or h.refused or h.cancelled)
        if r["refused"] or h.t is None:
            continue
        # this gesture's own jump key (its anchor), and the landing before the next jump key
        k = next((n for n, e in enumerate(jumps) if e["t"] >= h.t - 0.002), None)
        if k is None or jumps[k]["t"] > h.t + 0.05:
            continue
        jk = jumps[k]
        nxt = jumps[k + 1]["t"] if k + 1 < len(jumps) else float("inf")
        ld = next((x for x in lands if jk["t"] < x["t"] <= min(nxt, jk["t"] + 2.0)), None)
        if ld is None:
            continue
        if r["down"] and r["free_in"] > 0 and r["gap"] is not None:
            # the take-off forecast with the gap the hands drew instead of their median
            r["x_off_drawn"] = round(r["x_off"] + r["side"] * v * (r["gap"] - g_move), 1)
        r["jump_t"] = round(jk["t"] - r["t"], 4)
        r["x_jump"] = round(jk["x"], 1)
        r["x_land"] = ld["x"]
        r["floor"] = ld["floor"]
        r["margin"] = round((r["end"] - ld["x"]) * r["side"], 1)
        r["past_off"] = round((ld["x"] - r["side"] * hop - r["x_off"]) * r["side"], 1)
        if "x_off_drawn" in r:
            r["past_drawn"] = round((ld["x"] - r["side"] * hop - r["x_off_drawn"]) * r["side"], 1)
    rep = {"who": who, "seed": seed, "fell": fell, "falls": sum(1 for x in ar.landings if x["what"] != "hit" and not x["floor"]),
           "hop": hop, "edge": edge, "walk_speed": float(reg["us.walk_speed"])}
    return rep, mine, time.perf_counter() - t0


def summary(reps, rows, say) -> None:
    for who in WHO:
        rs = [r for r in rows if r["who"] == who and "margin" in r]
        rp = [r for r in reps if r["who"] == who]
        if not rp:
            continue
        edge = rp[0]["edge"]
        say(f"== {who}: hop_px {rp[0]['hop']:g}, walk_speed {rp[0]['walk_speed']:g}, edge_px {edge:g}; runs {len(rp)}, "
            f"falls {sum(r['falls'] for r in rp)}, out of the map {[r['seed'] for r in rp if r['fell']]}")
        say(f"   moving jump-shots handed over {sum(1 for r in rows if r['who'] == who)}, with their landing {len(rs)}")
        if not rs:
            continue
        m = sorted(r["margin"] for r in rs)
        say(f"   the margin left to the floor's end at the landing, px: n {len(m)} min {m[0]:.1f} p1 {q(m, 1):.1f} "
            f"p5 {q(m, 5):.1f} median {statistics.median(m):.1f}; within 20 px {sum(1 for x in m if x < 20)}, "
            f"past the end {sum(1 for x in m if x < 0)}")
        for lab, sel in (("free, the walk key down", lambda r: r["down"] and r["free_in"] == 0),
                         ("busy (anchor free), the walk key down", lambda r: r["down"] and r["free_in"] > 0),
                         ("the walk key not down", lambda r: not r["down"])):
            sub = [r for r in rs if sel(r)]
            if not sub:
                continue
            po = sorted(r["past_off"] for r in sub)
            gp = sorted(r["gap"] for r in sub if r["gap"] is not None)
            say(f"   {lab:38s} n {len(sub):4d}: take-off past `x_off`, px: min {po[0]:+.1f} median "
                f"{statistics.median(po):+.1f} p99 {q(po, 99):+.1f} max {po[-1]:+.1f}; over the margin "
                f"{sum(1 for x in po if x > edge)}; gaps drawn median {statistics.median(gp) if gp else float('nan'):.3f} "
                f"max {gp[-1] if gp else float('nan'):.3f}")
            pd = sorted(r["past_drawn"] for r in sub if "past_drawn" in r)
            if pd:
                say(f"   {'':38s}          ... against the forecast with the gap drawn: min {pd[0]:+.1f} median "
                    f"{statistics.median(pd):+.1f} p99 {q(pd, 99):+.1f} max {pd[-1]:+.1f}")
        spans = [r for r in rows if r["who"] == who and r.get("span")]
        say(f"   a gap span handed with the Play (the floor's end near): {len(spans)}"
            + (f"; their upper ends min {min(r['span'][1] for r in spans):.3f} median "
               f"{statistics.median(r['span'][1] for r in spans):.3f}; the gaps drawn inside {sum(1 for r in spans if r['gap'] is not None and r['gap'] <= r['span'][1] + 1e-9)}"
               if spans else ""))
        near =sorted(rs, key=lambda r: r["margin"])[:5]
        say("   the landings nearest the end: " + "; ".join(
            f"seed {r['seed']} {r['t']} s margin {r['margin']:+.1f} (room {r['room']:.1f}, past x_off {r['past_off']:+.1f}, "
            f"gap {r['gap']}, down {r['down']}, free_in {r['free_in']})" for r in near))
        tight = [r for r in rs if r["room"] < edge + 40 and r["down"]]
        if tight:
            say(f"   with the walk key down and room under margin + 40 px at the decision: n {len(tight)}; their margins at "
                f"the landing min {min(r['margin'] for r in tight):.1f} median {statistics.median(r['margin'] for r in tight):.1f}")


def arena(seeds, seconds, procs, out) -> None:
    lines = []

    def say(x=""):
        lines.append(x)
        print(x)

    jobs = [(who, seed, seconds) for who in WHO for seed in seeds]
    t0 = time.perf_counter()
    reps, rows = [], []
    with ProcessPoolExecutor(procs) as ex:
        for rep, mine, dt in ex.map(one, jobs):
            reps.append(rep)
            rows += mine
    say(f"{len(jobs)} runs of {seconds:g} s in {time.perf_counter() - t0:.0f} s")
    summary(reps, rows, say)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        Path(out).with_suffix(".json").write_text(json.dumps({"runs": reps, "rows": rows}, indent=0), encoding="utf-8")


def compare(before, after, out) -> None:
    """Two `arena_gate.py` outputs (arena.json) side by side, a character a block: the gate's rows over the seeds."""
    b, a = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (before, after))
    lines = []
    for who in WHO:
        lines.append(f"== {who}")
        for lab, d in (("before", b), ("after ", a)):
            rs = {int(k.rsplit(" ", 1)[1]): r for k, r in d.items() if k.startswith(who + " seed ")}
            apart = [r["rhythm"]["all"]["apart"] for r in rs.values()]
            walk = [r["rhythm"].get("jump-shot, a walk key down", {}).get("median") for r in rs.values()]
            stand = [r["rhythm"].get("jump-shot, standing", {}).get("median") for r in rs.values()]
            mv = sum(r["kinds"].get("moving jump-shot", 0) for r in rs.values())
            lines.append(
                f"  {lab} touches {sum(r['touches'] for r in rs.values())}/{sum(r['kills'] for r in rs.values())} = "
                f"{sum(r['touches'] for r in rs.values()) / max(1, sum(r['kills'] for r in rs.values())):.3f}; early "
                f"{sum(r['jumps']['early'] for r in rs.values())}; falls {sum(r['falls'] for r in rs.values())}; stuck "
                f"{sum(r['stuck'] for r in rs.values())}; rhythm apart median {statistics.median(apart):.4f} max {max(apart):.4f} "
                f"(seeds 1-5: {', '.join(f'{rs[k]['rhythm']['all']['apart']:.4f}' for k in sorted(rs)[:5])}); run medians a walk key "
                f"down {statistics.median(x for x in walk if x):.4f} standing {statistics.median(x for x in stand if x):.4f}; "
                f"casts at nothing <= {max(r['air']['share'] for r in rs.values()):.3f}; moving jump-shots {mv}; late landings "
                f"taken back {sum(r['late_landings'] for r in rs.values())}; met {sum(bool(r['met']) for r in rs.values())} of {len(rs)}")
    print("\n".join(lines))
    if out:
        Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("pools", "arena", "compare"))
    ap.add_argument("files", nargs="*", help="compare: BEFORE.json AFTER.json")
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 21)))
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--procs", type=int, default=5)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.what == "pools":
        pools(a.out)
    elif a.what == "compare":
        compare(a.files[0], a.files[1], a.out)
    else:
        arena(a.seeds, a.seconds, a.procs, a.out)


if __name__ == "__main__":
    main()
