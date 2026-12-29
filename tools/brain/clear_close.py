"""THE MOMENTS WITH A MOB CLOSE, NO SHOT ON OFFER AND A STEP AWAY THE ONLY THING THE BRAIN HAS (the clearing loop, after round 4: docs/plans/movement/clear-loop.md): what the user does there, what the bot.
This file reads: the user's recordings through the real Combat with their keys as ours, and whole simulated hunts of the bot. clear_close_table.py counts, clear_close_look.py follows single ones.

    python tools/brain/clear_close.py user [K3t CFt K4 K1 K2 REF N5]                -> OUT\\user_<NAME>.pkl (1-2 minutes each, one process a recording, one after the other)
    python tools/brain/clear_close.py sim MAP SEEDS [--tune ...] [--profile Beeperz] [--name off]   -> OUT\\sim_<name>_<MAP>_<SEED>.pkl; the digest printed is the run's without this reader
A SIMULATION or a recording: nothing here reads the game or presses a key.

EVERY LOOK   (t, now, x, y, x_cast, place, free_at, what is on offer: "" none, "s" a shot among them, "c" the case - no shot, a step or a jump over a mob; the mobs within 260 px: id, kind, x, y, half, live, casts left)
THE CASE'S LOOK holds besides the steps on offer, whatever else is, and WHY each shot at each close mob is not: the first line of combat.py's `_shots` / `aims` that says no
  band     no attack key a tenth of the hands' use brings the star's band onto it (aims, `off_share`): "near" = its far edge under the band's beginning, "behind" = its centre behind where the key is, else "height"
  punch    a cast from the ground would punch (`_punches`);  killed  our stars in the air are enough for it (`_left`);  room  the floor ends (`_room`, `_stays`);  turned  THE TURN MARK
  approach walking up to it, not yet at the distance drawn;  hold  no hold is going on;  passed  the shot was there and `_behind` (or the leash) took it away"""
import argparse
import ctypes
import json
import pickle
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\r4\close")
USER = ("K3t", "CFt", "K4", "K1", "K2", "REF", "N5")
NEAR = 260.0


def why(c, s, j: int) -> dict:
    """{(the shot's name, side): why it is not on offer at mob j}. It changes nothing in the goal."""
    out, fly = {}, c._flying()
    aims = c._aimed[2] if c._aimed[0] is s else {}
    mid, half, mx = int(s.mob_id[j]), float(s.mob_half[j]), float(s.mob_x[j])
    dead = c._left(s, j, fly.get(mid, 0)) < 1
    for shot in c.shots:
        for side in (-1, 1):
            turn = bool(s.facing) and side != s.facing
            own = turn and not shot.jump and not shot.held and s.x_turn is not None
            x = s.x_turn if own else s.x_cast
            box = [a.i for a in aims.get((shot.name, side), ())] if shot.jump else [int(a) for a in (s.box_turn[side] if own else s.box_floor[side])]
            if shot.held and c._hold_side(s) != side:
                r = "hold"
            elif j not in box:
                r = "band: behind" if (mx - x) * side < 0 else "band: near" if abs(mx - x) + half < s.f.band[0] + 4 else "band: height" if abs(mx - x) - half < s.f.reach else "band: far"
            elif dead:
                r = "killed"
            elif turn and mid in c.turned:
                r = "turned"
            elif not shot.held and c.approach is not None and c.approach[0] == mid and abs(mx - x) - half > c.approach[1] * s.f.reach:
                r = "approach"
            elif not shot.jump and c._punches(s, side, x):
                r = "punch"
            elif shot.back and not c._room(s, -side, s.f) or shot.moving and not c._room(s, side, s.f, s.x_off.get(side)) or shot.jump and not shot.back and not shot.moving and (
                    turn and not c._room(s, side, s.f) or s.drift and not c._room(s, s.drift, s.f) or not c._stays(s, 0, s.x_cast)):
                r = "room"
            else:
                r = "passed"
            out[shot.name, side] = r
    return out


def look(c, s, now: float) -> tuple:
    """(the look's row, the case's or None)"""
    do = [o.data["do"] for o in c.opts]
    what = "" if not do else "s" if "shot" in do else "c" if "step" in do or "cross" in do else "o"
    x = s.x
    near = [] if x is None else [j for j in range(len(s.mob_id)) if abs(float(s.mob_x[j]) - x) <= NEAR and abs(float(s.mob_y[j]) - s.y) < 140]
    fly = c._flying()
    row = (s.t, now, x, s.y, s.x_cast, s.place, s.free_at, what, [(int(s.mob_id[j]), int(s.mob_kind[j]), float(s.mob_x[j]), float(s.mob_y[j]), float(s.mob_half[j]), bool(s.mob_live[j]),
                                                                  c._left(s, j, fly.get(int(s.mob_id[j]), 0))) for j in near])
    if what != "c":
        return row, None
    at = {int(i): j for j, i in enumerate(s.mob_id)}
    level = {int(j) for j in s.level}
    case = {"t": s.t, "now": now, "free": s.free_at, "x": x, "x_cast": s.x_cast, "floor_y": s.floor_y, "lo": s.floor_lo, "hi": s.floor_hi, "facing": s.facing, "walk": s.walk, "place": s.place, "vx": s.vx, "other": sorted(set(do) - {"step", "cross"}),
            "rho": s.rho, "steps": [{k: o.data.get(k) for k in ("do", "side", "target", "touch", "need", "px")} for o in c.opts if o.data["do"] in ("step", "cross")],
            "mobs": [{"id": int(s.mob_id[j]), "kind": int(s.mob_kind[j]), "dx": float(s.mob_x[j]) - s.x_cast, "dy": float(s.mob_y[j]) - s.floor_y, "half": float(s.mob_half[j]), "live": bool(s.mob_live[j]), "level": j in level,
                      "left": c._left(s, j, fly.get(int(s.mob_id[j]), 0)), "why": why(c, s, j)} for j in range(len(s.mob_id)) if s.mob_ok[j] and abs(float(s.mob_x[j]) - s.x_cast) - float(s.mob_half[j]) <= s.f.reach],
            "beside": at.get(c.opts[0].data.get("target"))}
    return row, case


# ---- the user ---------------------------------------------------------------------------------------------------------------
def user(s: str) -> None:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    if s in ("CFt", "K3t"):
        import cf_swamp_lib  # noqa: F401
    import mv4_c_replay as C
    import mv_s2_lib as L
    import replay_brain
    import replay_combat as RC
    looks, cases, real = [], [], RC.replay

    def replay(name, style, hands, on_tick, **k):
        def tick(t, brain):
            on_tick(t, brain)
            row, case = look(brain.combat, brain.situation, t)
            looks.append(row)
            if case:
                cases.append(case)
        return real(name, style, hands, tick, **k)
    RC.replay = replay
    C.OUT = OUT / "c"
    C.OUT.mkdir(parents=True, exist_ok=True)
    C.run(s, "live")
    recs = pickle.loads((C.OUT / f"dec_{s}_live.pkl").read_bytes())["recs"]
    cp, d = replay_brain.cap_of(s), L.load(s, need_a=False)
    role = cp.profile.roles()
    place = "".join({cp.STAND: "s", cp.AIR: "a", cp.ROPE: "r"}.get(int(p), "?") for p in cp.place)
    (OUT / f"user_{s}.pkl").write_bytes(pickle.dumps(dict(
        name=s, looks=looks, cases=cases, minutes=d.info["play_min"], T=cp.T, x=cp.me[:, 0], y=cp.me[:, 1], place=place, node=cp.node,
        casts=[{k: r.get(k) for k in ("t", "f", "kind", "tj", "tg", "ok", "out", "how", "x", "dx_j")} | {"sw": r["sw"]} for r in recs], hits=[h["t"] for h in d.hits], kills=[k["t"] for k in d.kills],
        keys={k: [(a, b) for a, b in cp.pr.get(role[r] if r in role else r, [])] for k, r in (("jump", "jump"), ("attack", "attack"), ("plain", "basic_attack"), ("left", "left"), ("right", "right"), ("up", "up"), ("down", "down"))}), 4))
    print(f"{s}: {len(cases)} looks of the case, {d.info['play_min']:.1f} minutes played")


# ---- the bot, simulated -----------------------------------------------------------------------------------------------------
def sim(m: int, seed: int, tune: dict, profile: str, name: str, seconds: float) -> None:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    st = Settings.from_dict({"map": m, "character": {"profile": profile}, "seconds": seconds, "seed": seed, "player": {"name": "brain", "options": {"buffs": True, "likeness": 1.0, **({"tune": tune} if tune else {})}}})
    r = Run(st).watch()
    c, looks, cases = r.player.brain.combat, [], []
    plain = c.options

    def options(s):
        out = plain(s)
        row, case = look(c, s, r.player.now)
        looks.append(row)
        if case:
            due = c.decision_due(s) if c.step is None and c.way is None else False
            cases.append({**case, "due": due})
        return out
    c.options = options
    r.run()
    q = r.eye.track
    press, on = {}, {}
    for t, role, down in q.keys:
        if down:
            on.setdefault(role, t)
        elif role in on:
            press.setdefault(role, []).append((on.pop(role), t))
    (OUT / f"sim_{name}_{m}_{seed}.pkl").write_bytes(pickle.dumps(dict(
        name=f"{name}_{m}_{seed}", looks=looks, cases=cases, minutes=r.seconds / 60, T=[k.t for k in q.looks], us=[tuple(k) for k in q.looks], fields=q.looks[0]._fields, keys=press, events=[(e.what, *e) for e in r.world.events],
        figures=r.measures()["figures"], stop=r.stop, steps=r.record.steps, digest=r.digest()), 4))
    print(f"{name} {m} {seed}: stop {r.stop}, digest {r.digest()[:16]}, looks of the case {len(cases)}, touches a kill {r.measures()['figures']['touches a kill']:.3f}", flush=True)
    r.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("user", "sim"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--tune", nargs="*", default=["utility.where_just_left=true", "utility.foresee_end=true"])
    ap.add_argument("--profile", default="Beeperz")
    ap.add_argument("--name", default="off")
    ap.add_argument("--seconds", type=float, default=996.0)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.what == "user" and len(a.names) == 1:
        user(a.names[0])
    elif a.what == "user":
        for s in a.names or USER:
            subprocess.run([sys.executable, __file__, "user", s], check=True)
    else:
        lo, _, hi = a.names[1].partition("-")
        from clear_runs import hunt_on
        for n in range(int(lo), int(hi or lo) + 1):
            while hunt_on():
                __import__("time").sleep(30)
            sim(int(a.names[0]), n, {k: json.loads(v) for k, _, v in (x.partition("=") for x in a.tune)}, a.profile, a.name, a.seconds)
