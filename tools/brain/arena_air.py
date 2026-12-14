"""PLAN-utility "2b-0, the close", part h: THE ARENA'S CASTS AT NOTHING UNDER THE BAND, traced - nothing is fixed.
The arena's simulated game (tests/arena.py) judges a throw by the star's band from our x and feet where it takes the
attack key; the brain offered that shot by the same band from where it FORECAST the key would find us (`x_cast`, the
jump's rise at the hands' median chord offset). For every cast of the gate's runs this compares the two.

    python tools/brain/arena_air.py [--seconds 600] [--seeds 1 2 3] [--out FILE]

A cast = the last shot handed over before it (its option's target; the forecast of our x for that shot - `x_cast`, a
moving jump-shot's `x_move` since PLAN-utility 2b-1b, a backward one's `x_back`; the forecast rise; "a turn" = the
shot had to turn first). At the
moment the game takes the key: our x, our feet above the floor, the target's place. A cast at nothing (no mob in the
band) gets ONE cause, the first that holds:
  its mob gone        the target dying or dead by then (our star in flight killed it)
  held                the held key's next cast (no decision of its own)
  another shape       the target outside the band sideways or up and down EVEN from the forecast's own place and
                      rise with the mob where it stood at the decision (the offer was not the band's)
  facing the other way   the simulated body faced the other side than the shot's
  the mob walked      inside the band from the forecast's place with the mob as it stood at the decision; outside
                      with the mob where it is now
  the floor's height at x_cast   inside from `x_cast` at the height the brain took (the floor's at our x at the
                      decision, less the rise); outside at the floor's own height at `x_cast` (a slope between)
  the rise            inside with our x as it is and the forecast's rise; outside at the rise as it is
  our x               inside at the forecast's x with the rise as it is; outside at our x as it is
  both                inside only with both the forecast's x and its rise
and, beside it, WHERE the target is against the band as it is (behind us, nearer than the start, past the reach,
under it, over it). The errors: our x at the key less the forecast's, px toward the side shot; the rise as it is
less the forecast's.
"""
import argparse
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import neuro.nav.sim as simmod  # noqa: E402
from arena import Arena, final_profile  # noqa: E402

WHO = {"JenkinsJob2": lambda **kw: Arena("recorded/JenkinsJob2-2026-12-10", power=48, **kw),
       "the reference": lambda **kw: Arena("recorded/Beeperz-2026-12-10", power=200, active=("Haste", "Claw Booster"), **kw),
       "the final state": lambda **kw: Arena(final_profile(), power=200, active=("Haste", "Claw Booster"), **kw)}


def inside(band, body, d, feet):
    """(in the band, where it is if not) - a body `d` px in front (its centre), its feet `feet` px lower than ours."""
    x0, x1, up, half, widen = band
    left, top, right = body
    lo, hi = d + left, d + right
    if hi < x0:
        return False, "behind us" if d < 0 else "nearer than the start"
    if lo > x1:
        return False, "past the reach"
    h = half + widen * (min(hi, x1) - x0)
    if feet + top > -up + h:
        return False, "under it"
    if feet < -up - h:
        return False, "over it"
    return True, ""


def run(who, seed, seconds):
    ar = WHO[who](seed=seed)
    reg = ar.reg
    band = tuple(reg["us.throw_band"])
    c = ar.brain.combat
    plays, takes = [], {}
    real = ar._in_band

    def spy(facing):
        me, rec = ar.sim.b, ar.casts[-1]
        takes[id(rec)] = {"x": me.x, "y": me.y, "rise": ar._floor_y(me.x) - me.y, "t": ar.wt,
                          "mobs": {m["id"]: (m["x"], m["state"]) for m in ar.mobs}}
        return real(facing)
    ar._in_band = spy
    saved = (simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX)
    simmod.WALK_SPEED, simmod.JUMP_SPEED = float(reg["us.walk_speed"]), float(reg["us.jump_speed"])
    simmod.GRAVITY, simmod.JUMP_VX = float(reg["game.gravity"]), 1.0
    try:
        while ar.ticks / ar.fps < seconds:
            tk, n = ar.ticks / ar.fps, len(ar.plays)
            go = ar.tick()
            s = ar.brain.situation
            for _, p in ar.plays[n:]:
                ch = next((x["chosen"] for x in ar.brain.log.get("choices", ()) if x["goal"] == "combat"), None)
                o = next((o for o in c.opts if o.name == ch and o.data.get("do") == "shot"), None)
                if o is None:
                    continue
                sh, side = o.data["shot"], o.data["side"]
                mx = next((m["x"] for m in ar.mobs if m["id"] == o.data["target"]), None)
                plays.append({"t": tk, "what": p.what, "name": sh.name, "side": side, "target": o.data["target"],
                              "x": (s.x_back.get(side, s.x_cast) if sh.back else
                                    getattr(s, "x_move", {}).get(side, s.x_cast) if sh.moving else
                                    getattr(s, "x_turn", {}).get("jump" if sh.jump else "ground", s.x_cast)
                                    if o.data.get("turn") and not sh.held else s.x_cast),
                              "turn": bool(o.data.get("turn")), "mob_x": mx,
                              "rise": s.rise_back if sh.back else s.rise if sh.jump else 0.0,
                              "floor_y": s.floor_y})
            if not go:
                break
    finally:
        simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX = saved
    body = {m["id"]: m["body"] for m in ar.mobs}
    out = []
    for rec in ar.casts:
        tkn = takes.get(id(rec))
        p = next((p for p in reversed(plays) if p["t"] <= rec["t"] + 1e-6), None)
        if tkn is None or p is None:
            continue
        row = {"who": who, "seed": seed, "t": round(rec["t"], 3), "name": p["name"] + (", a turn" if p["turn"] else ""),
               "held": rec["held"],
               "hit": rec["target"] is not None, "cause": None, "where": None}
        out.append(row)
        if rec["target"] is not None:
            now = tkn["mobs"].get(rec["target"])
            if not rec["held"] and p["target"] in tkn["mobs"]:
                row["dx"] = (tkn["x"] - p["x"]) * p["side"]
                row["drise"] = tkn["rise"] - p["rise"]
            continue
        now = tkn["mobs"].get(p["target"])
        if rec["held"]:
            row["cause"] = "held"
            continue
        if now is None or now[1] == "dying" or p["mob_x"] is None:
            row["cause"] = "its mob gone"
            continue
        side = p["side"]
        if rec["facing"] != side:
            row["cause"] = "facing the other way"
            continue
        bb = body.get(p["target"]) or (-31.0, -51.0, 31.0)
        b = bb if side > 0 else (-bb[2], bb[1], -bb[0])
        fy = ar._floor_y

        def at(mob_x, x, y):                    # the target at `mob_x` against the band from (x, our feet's y)
            return inside(band, b, (mob_x - x) * side, fy(mob_x) - y)

        row["dx"], row["drise"] = (tkn["x"] - p["x"]) * side, tkn["rise"] - p["rise"]
        row["mob_dx"] = (now[0] - p["mob_x"]) * side
        row["where"] = at(now[0], tkn["x"], tkn["y"])[1]
        y_plan = p["floor_y"] - p["rise"]       # the brain's own: the floor's height at our x then, less the rise
        row["cause"] = ("another shape" if not at(p["mob_x"], p["x"], y_plan)[0] else
                        "the mob walked" if not at(now[0], p["x"], y_plan)[0] else
                        "the floor's height at x_cast" if not at(now[0], p["x"], fy(p["x"]) - p["rise"])[0] else
                        "the rise" if at(now[0], tkn["x"], fy(tkn["x"]) - p["rise"])[0] else
                        "our x" if at(now[0], p["x"], fy(p["x"]) - tkn["rise"])[0] else "both")
    return out, ar


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--out")
    a = ap.parse_args()
    lines = []

    def say(x):
        lines.append(x)
        print(x)

    def spread(v):
        v = sorted(v)
        return (f"median {statistics.median(v):+.1f} (p10 {v[int(0.1 * (len(v) - 1))]:+.1f}, p90 "
                f"{v[int(0.9 * (len(v) - 1))]:+.1f}, min {v[0]:+.1f}, max {v[-1]:+.1f})") if v else "-"

    every = []
    for who in WHO:
        rows = []
        for seed in a.seeds:
            r, ar = run(who, seed, a.seconds)
            rows += r
            air = [x for x in r if not x["hit"]]
            say(f"[{who}, seed {seed}] casts {len(r)}, at nothing {len(air)} = {len(air) / max(len(r), 1):.3f}: "
                + ", ".join(f"{k} {v}" for k, v in Counter(x["cause"] for x in air).most_common()))
        every += rows
        air = [x for x in rows if not x["hit"]]
        say(f"  {who}, the {len(a.seeds)} runs: casts {len(rows)}, at nothing {len(air)}")
        for cause, n in Counter(x["cause"] for x in air).most_common():
            mine = [x for x in air if x["cause"] == cause]
            say(f"    {cause:15s} {n:4d}  by the shot: " + ", ".join(f"{k} {v}" for k, v in Counter(x["name"] for x in mine).most_common())
                + (" | the target against the band as it is: " + ", ".join(f"{k} {v}" for k, v in Counter(x["where"] for x in mine).most_common())
                   if all(x["where"] is not None for x in mine) else ""))
            if all(x.get("dx") is not None for x in mine):
                say(f"                         our x at the key less the forecast's, px toward the side: {spread([x['dx'] for x in mine])}")
                say(f"                         the rise less the forecast's, px: {spread([x['drise'] for x in mine])}")
                say(f"                         the mob's walk since the decision, px away from us: {spread([x['mob_dx'] for x in mine])}")
        hits = [x for x in rows if x["hit"] and x.get("dx") is not None]
        for name in sorted({x["name"] for x in hits}):
            mine = [x for x in hits if x["name"] == name]
            say(f"    the casts that hit, {name} (n {len(mine)}): our x less the forecast's {spread([x['dx'] for x in mine])}; "
                f"the rise less the forecast's {spread([x['drise'] for x in mine])}")
    if a.out:
        import json
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(every, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
