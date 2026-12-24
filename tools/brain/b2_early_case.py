"""2b-2's offline pass, item `early`: a jump key pressed before the landing. Runs the arena (a character, seeds) with
the Motor and the Door watched, and for every gesture's own first jump key-down (the arena gate's `early` row's keys)
names the jump before it: its key-down, the take-off and the landing the arena's body made (x, y), the Motor's
forecast of that landing (`expect.air_until`) when the gesture was handed over and when its key went down, and what
the take-off's confirm did (the air time the Door gave, whether it was taken).

    python tools/brain/b2_early_case.py [--who "the final state"] [--seconds 600] [--near 0.3] [--out DIR] SEED ...

-> DIR/case.json (every key near a landing) and the text on stdout: each early key in full, then over all seeds the
distribution of (the jump key-down - the landing) for keys pressed within `--near` s of a landing.
"""
import argparse
import json
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tools" / "brain")]
from arena_gate import WHO  # noqa: E402


def watch(a):
    """Wrap the Motor's `play`, `confirm` and `expect.jump` and the body's step: the records on `a.w`."""
    m, ex, w = a.motor, a.motor.expect, {"plays": [], "confirms": [], "jumps": [], "air": [], "ground": []}
    a.w = w
    play, confirm, jump, step = m.play, m.confirm, ex.jump, a.sim.step

    def play_w(intent, anchor=None):
        before = (ex.air_until, ex.free_at, ex.jump_t, ex.last_kind)
        h = play(intent, anchor)
        w["plays"].append({"t": a.now[0], "kind": intent.kind, "anchor": anchor, "air_until": before[0],
                           "free_at": before[1], "jump_t": before[2], "last": before[3], "T": h.t, "gap": h.gap,
                           "presses": [(e[0], e[4]) for e in h.presses], "h": h})
        return h

    def confirm_w(what, t, air=None):
        jt, au = ex.jump_t, ex.air_until
        r = confirm(what, t, air)
        if what == "takeoff":
            w["confirms"].append({"t": t, "air": air, "taken": r is not None, "jump_t": jt, "e_t": r and r["t"],
                                  "air_until": (au, ex.air_until)})
        return r

    def jump_w(d, u, air, lag):
        r = jump(d, u, air, lag)
        w["jumps"].append({"d": d, "u": u, "t": r, "air_until": ex.air_until})
        return r

    def step_w(keys, dt):
        was = a.sim.b.state
        r = step(keys, dt)
        b = a.sim.b
        if was != "air" and b.state == "air":
            w["air"].append({"t": a.wt + dt, "x": b.x, "y": b.y, "vx": b.vx, "thrown": a.thrown})
        return r

    world = a._world

    def world_w(until):                 # each landing: the Motor's forecast of it then (the arena lands us in _world)
        n = len(a.landings)
        world(until)
        for L in a.landings[n:]:
            to = w["air"][-1] if w["air"] else None
            w["ground"].append({"t": L["t"], "x": L["x"], "y": a._floor_y(L["x"]), "what": L["what"],
                                "forecast": ex.air_until, "takeoff": to})

    a._world = world_w

    m.play, m.confirm, ex.jump, a.sim.step = play_w, confirm_w, jump_w, step_w


def case(a, seed, near):
    w = a.w
    jk, ak = a.roles["jump"], a.roles["attack"]
    own = {}
    for p in w["plays"]:
        ds = sorted((t, k) for t, k in p["presses"] if k in (jk, ak))
        if ds and p["kind"] in ("jump_shot", "back_shot") and ds[0][1] == jk:
            own[round(ds[0][0], 4)] = p
    land = [(x["t"], x) for x in a.landings]
    rows = []
    for r in a.firsts:
        if r["role"] != "jump":
            continue
        p = next((p for k, p in own.items() if abs(r["t"] - k) < 0.002), None)
        if p is None or r["knocked"]:
            continue
        t = r["t"]
        nxt = next((l for lt, l in land if lt > t), None)
        prev = next((l for lt, l in reversed(land) if lt <= t), None)
        # the landing the key is about: the next one if we were in the air at the key, else the last one
        inair = not r["free"] and not r["swing"] and nxt is not None and (prev is None or nxt["t"] - t < 1.0) and any(
            x["t"] <= t for x in w["air"]) and max((x["t"] for x in w["air"] if x["t"] <= t), default=-1) > (prev["t"] if prev else -1)
        L = nxt if inair else prev
        if L is None:
            continue
        dt = t - L["t"]
        if abs(dt) > near:
            continue
        to = max((x for x in w["air"] if x["t"] <= L["t"]), key=lambda x: x["t"], default=None)
        jd = max((j for j in w["jumps"] if j["t"] is not None and j["d"] <= (to["t"] if to else L["t"])),
                 key=lambda j: j["d"], default=None)
        conf = next((c for c in w["confirms"] if to and abs(c["t"] - to["t"]) < 0.1), None)
        rows.append({"seed": seed, "key": round(t, 4), "minus_landing": round(dt, 4), "free": r["free"],
                     "swing": r["swing"], "by": round(r["by"], 4),
                     "landing": {"t": round(L["t"], 4), "x": L["x"], "y": round(a._floor_y(L["x"]), 1), "what": L["what"]},
                     "takeoff": to and {"t": round(to["t"], 4), "x": round(to["x"], 1), "y": round(to["y"], 1),
                                        "vx": round(to["vx"], 1)},
                     "jump_key": jd and round(jd["d"], 4),
                     "forecast_at_play": round(p["air_until"], 4), "free_at_play": round(p["free_at"], 4),
                     "jump_t_at_play": round(p["jump_t"], 4), "last": p["last"], "play_t": round(p["t"], 4),
                     "anchor": p["anchor"] and p["anchor"][0], "gap": p["gap"] and round(p["gap"], 4),
                     "confirm": conf and {"t": round(conf["t"], 4), "air": conf["air"] and round(conf["air"], 4),
                                          "taken": conf["taken"], "jump_t": round(conf["jump_t"], 4),
                                          "air_until": [round(v, 4) for v in conf["air_until"]]}})
    return rows


def one(job):
    """One seed's run -> (its keys near a landing, its landings' forecasts, its early keys' lines)."""
    who, seed, seconds, near = job
    a = WHO[who](seed=seed)
    watch(a)
    a.run(seconds)
    rows = case(a, seed, near)
    tol = 0.5 / a.fps + 0.005
    lines = [f"EARLY {who} seed {seed}: " + json.dumps(r) for r in rows if not r["free"] and r["by"] > tol]
    fc = []
    # the Motor's forecast of every landing of a jump of ours (not a hit's flight), flat and lower / higher
    for L in a.w["ground"]:
        to = L["takeoff"]
        if to is None or to["thrown"] or L["what"] == "hit" or L["forecast"] == float("-inf"):
            continue
        conf = next((c for c in a.w["confirms"] if abs(c["t"] - to["t"]) < 0.1), None)
        fc.append({"seed": seed, "t": round(L["t"], 4), "err": round(L["forecast"] - L["t"], 4),
                   "drop": round(L["y"] - to["y"], 1), "air": conf and conf["air"],
                   "blocked": bool(conf and conf["taken"] and conf["air_until"][0] == conf["air_until"][1]
                                   and conf["jump_t"] > (conf["e_t"] or 0) + 1e-9)})
    return rows, fc, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seeds", type=int, nargs="+")
    ap.add_argument("--who", default="the final state")
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--near", type=float, default=0.3)
    ap.add_argument("--procs", type=int, default=5)
    ap.add_argument("--out")
    o = ap.parse_args()
    allrows, fc = [], []
    with ProcessPoolExecutor(o.procs) as ex:
        for rows, f, lines in ex.map(one, [(o.who, s, o.seconds, o.near) for s in o.seeds]):
            for ln in lines:
                print(ln)
            allrows += rows
            fc += f
    for name, sel in (("level", lambda r: abs(r["drop"]) < 3), ("lower / higher", lambda r: abs(r["drop"]) >= 3)):
        e = sorted(r["err"] for r in fc if sel(r))
        if e:
            print(f"  forecast - landing, {name} landings: n {len(e)}, min {e[0]:+.4f} p10 {e[len(e) // 10]:+.4f} "
                  f"median {statistics.median(e):+.4f} p90 {e[len(e) * 9 // 10]:+.4f} max {e[-1]:+.4f}; "
                  f"early by > 20 ms {sum(x < -0.02 for x in e)}")
    print(f"  take-off confirms kept off the forecast by a later planned jump press: {sum(r['blocked'] for r in fc)} "
          f"(of them on a lower / higher landing {sum(r['blocked'] and abs(r['drop']) >= 3 for r in fc)})")
    d = [r["minus_landing"] for r in allrows]
    print(f"{o.who}, seeds {o.seeds}: own first jump keys within {o.near} s of a landing n {len(d)}")
    if d:
        print(f"  key - landing: min {min(d):+.4f} median {statistics.median(d):+.4f} max {max(d):+.4f}; "
              f"before the landing {sum(x < 0 for x in d)}, within 20 ms either side {sum(abs(x) <= 0.02 for x in d)} "
              f"(before {sum(-0.02 <= x < 0 for x in d)}, after {sum(0 <= x <= 0.02 for x in d)})")
        print("  the 12 nearest: " + ", ".join(f"{x:+.4f}" for x in sorted(d, key=abs)[:12]))
    if o.out:
        Path(o.out).mkdir(parents=True, exist_ok=True)
        (Path(o.out) / "case.json").write_text(json.dumps({"keys": allrows, "landings": fc}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
