"""PACING IN THE LIVE HUNTS, and the body model's keys in them: every stored card hunt of the utility brain's mover (ticks.jsonl of any worktree).

    python tools/brain/clear_pace_live.py read --side DIR     -> OUT\\live.json
    python tools/brain/clear_pace_live.py table

THE STRETCHES as clear_pace.py's, from one EXP step to the next. THE MODEL IS RUN AGAIN beside the recorded looks: nav/body.py's Follow of the frozen side, on the feet, the keys told on each tick (timings.keys), the
delay and the buffs' speeds as the hunt logged them, a swing from each attack key-down that found the body free. How far that is the hunt's own model: `apart` = the share of looks on which its middle copy lies more
than 6 px from the one the hunt logged (`body.at`). `stuck` = looks on which its middle copy holds a key the log of keys has up."""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clear_pace as C  # noqa: E402

MAIN = Path(r"C:\Users\Yoav\dev\neuro")
MOVES = ("left", "right", "up", "down")


def hunts() -> list:
    roots = [MAIN, *sorted((MAIN / ".claude" / "worktrees").iterdir())]
    return [f for r in roots for f in sorted((r / "runs").glob("*/*/ticks.jsonl")) if not (f.parent / "simulated.json").exists()]


def read_ticks(f: Path):
    """The ticks with the mover's body in them, cut to what is used; None: not such a hunt"""
    out = []
    with open(f, encoding="utf-8") as h:
        for n, ln in enumerate(h):
            if '"body": {' not in ln:
                if n > 3000 and not out:
                    return None
                if out:
                    q = json.loads(ln)
                    out.append((q["obs"]["t"], None, None, None, None, None, q["timings"].get("keys") or [], None, None, None, str(q["timings"].get("paused"))))
                continue
            q = json.loads(ln)
            o, t = q["obs"], q["timings"]
            g = t["u"]["goals"]
            w = g["combat"]["terms"]["where"]
            us = (t.get("track") or {}).get("us")
            out.append((o["t"], us, o.get("platform"), o.get("rope"), o.get("hp_now"), o.get("exp_points"), t.get("keys") or [], w["body"], w.get("goal"), {k: v for k, v in (((g.get("buff") or {}).get("terms") or {}).get("left") or {}).items()},
                        t.get("paused") and str(t["paused"]), t["u"].get("fg"), (g["combat"]["terms"].get("state")), len([m for m in (t.get("track") or {}).get("mobs") or [] if m[6]])))
    return out


def model_of(q: list, map_id: int, character: str):
    """The hunt's looks again through Follow -> [(t, the wrong keys, how far from the logged model, {lag})]"""
    from neuro.config import Config
    from neuro.nav.body import AIR, ROPE, STAND, Follow, KeyLog, Terrain, motion_of
    from neuro.sim.settings import Character, Settings
    from neuro.sim.world import World
    from neuro.track import facts as F
    w = World(Settings(map=map_id, character=Character(character)))
    cfg, prof = Config(), w.sheet.prof
    T, log = Terrain(w.map.graph, cfg.body), KeyLog()
    motions = {}

    def motion(on):
        if on not in motions:
            reg = F.base(cfg)
            F.add_profile(reg, prof, active=on)
            motions[on] = motion_of(reg), float(reg["us.swing_s"])
        return motions[on]
    attack = {k for k, r in {v: k for k, v in __import__("neuro.motor.gestures", fromlist=["roles_of"]).roles_of(prof).items()}.items() if r == "attack"}
    jump = {prof.roles().get("jump")}
    f, hp, free, out, lag = None, None, -1.0, [], None
    ropes = [(r.x, r.top, r.bottom) for r in T.ropes]
    for z in q:
        t, us, plat, rope, now, _, keys, body = z[:8]
        left = z[9] if len(z) > 9 and z[9] else {}
        m, swing = motion(tuple(sorted(k for k, v in left.items() if v and v > 0)))
        if f is None:
            f = Follow(T, log, m, (body or {}).get("lag") or 0.0, cfg.body)
        if m != f.motion:
            f.set(motion=m)
        for when, key, down in keys:
            r = "jump" if key in jump else key
            log.key(when, r, down)
            if down and key in attack and when >= free:
                log.hold(when, when + swing)
                free = when + swing
        if len(log.ev) > 1500:
            del log.ev[:-300]
            for v in log.by.values():
                del v[:-200]
            del log.holds[:-50]
        if now is not None:
            if hp is not None and now != hp:
                f.hurt()
            hp = now
        if us is None:
            f.look(t, None, AIR, 0)
        else:
            place, node = {"stand": STAND, "rope": ROPE}.get(us[2], AIR), 0
            if place == STAND:
                node = int(plat or 0)
            elif place == ROPE:
                node = -1 - min(range(len(ropes)), key=lambda i: abs(ropes[i][0] - us[0]) + max(0.0, ropes[i][1] - us[1] - 20, us[1] - 20 - ropes[i][2]))
            f.look(t, (us[0], us[1]), place, node)
        if body is not None and body["lag"] != lag:      # (it moved after that look)
            lag = body["lag"]
            f.set(lag=lag)
        bad = apart = early = None
        if f.copies:
            b = f.copies[1]
            a, k = set(b.held), set(log.at(b.kt))
            bad = sorted((a - k)) + ["-" + x for x in sorted(k - a)]
            b0 = f.copies[0]
            early = sorted(set(b0.held) ^ set(log.at(b0.kt)))
            if body is not None and body.get("at"):
                apart = max(abs(b.x - body["at"][0]), abs(b.y - body["at"][1]))
        out.append((t, "+".join(bad) if bad else "", apart, "+".join(early) if early else ""))
    return out


def read(side: str) -> None:
    sys.path[:] = [side] + [p for p in sys.path if Path(p or ".").resolve() != HERE]
    import neuro
    assert str(Path(neuro.__file__).resolve()).startswith(str(Path(side).resolve()))
    out = {}
    for f in hunts():
        d = f.parent
        log = (d / "log.txt").read_text(encoding="utf-8", errors="replace") if (d / "log.txt").exists() else ""
        q = read_ticks(f)
        if not q or q[-1][0] - q[0][0] < 30:
            continue
        T = np.array([z[0] for z in q])
        runs = np.array([z[10] in (None, "None", "") and z[1] is not None or False for z in q])
        exp = [(z[0], z[5]) for z in q if z[5] is not None]
        kills = [b[0] for a, b in zip(exp, exp[1:]) if b[1] != a[1]]
        walk = [(k[0], k[1]) for z in q for k in z[6] if k[2] and k[1] in ("left", "right")]
        turn = np.array([t for (t, k), (_, was) in zip(walk[1:], walk) if k != was])
        S = []
        for a, b in zip([T[0]] + kills, kills + [T[-1]]):
            if b - a >= C.LEAST_S:
                i, j = np.searchsorted(T, (a, b))
                x = [z[1][0] for z in q[i:j] if z[1]]
                on = Counter(str(z[2]) for z in q[i:j] if z[1] and z[1][2] == "stand")
                S.append({"a": round(float(a), 2), "b": round(float(b), 2), "turns": int(((turn > a) & (turn < b)).sum()), "swing": C.zigzag(x) if len(x) > 9 else 0, "play": round(float(runs[i:j].mean()), 2), "x": [min(x), max(x)] if x else None,
                          "on": on.most_common(3), "rope": round(float(np.mean([bool(z[1]) and z[1][2] == "rope" for z in q[i:j]])), 2), "seen": round(float(np.mean([(z[13] if len(z) > 13 else 0) > 0 for z in q[i:j]])), 2),
                          "goals": Counter(str(z[8]) for z in q[i:j]).most_common(3), "fg": Counter(str(z[11]) if len(z) > 11 else "-" for z in q[i:j]).most_common(3)})
        m = re.search(r"\b(100\d{5})\b", log)
        ch = re.search(r"character (\w+)", log)
        row = {"dir": str(d), "map": int(m.group(1)) if m else None, "character": ch.group(1) if ch else None, "secs": float(T[-1] - T[0]), "stretches": S, "kills": len(kills)}
        try:
            M = model_of(q, row["map"], row["character"])
            dt = np.minimum(np.diff([z[0] for z in M], append=M[-1][0]), 0.2)
            ap = [z[2] for z in M if z[2] is not None]
            row.update(apart=float(np.mean(np.array(ap) > 6)) if ap else None, stuck=[(round(z[0], 2), z[1]) for z in M if z[1]], early=float(sum(e for z, e in zip(M, dt) if z[3])), stuck_s=float(sum(e for z, e in zip(M, dt) if z[1])),
                       lags=[round(float(v), 4) for v in np.percentile([z[7]["lag"] for z in q if z[7]], (0, 50, 100))])
        except Exception as e:
            row["fault"] = repr(e)
        out[str(d)] = row
        print(d.parts[-4], d.name, row["map"], row["character"], f"{row['secs']:.0f} s", "kills", len(kills), "apart", row.get("apart"), "stuck s", row.get("stuck_s"), "early s", row.get("early"), "lags", row.get("lags"), row.get("fault", ""),
              [(s["a"], round(s["b"] - s["a"]), s["turns"]) for s in S if s["b"] - s["a"] >= 20 and s["turns"] >= 6 and s["play"] > 0.5], flush=True)
    (C.OUT / "live.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("read",))
    ap.add_argument("--side", default=str(C.CLEAR / "sides" / "7ce28fefc92a"))
    a = ap.parse_args()
    read(a.side)
