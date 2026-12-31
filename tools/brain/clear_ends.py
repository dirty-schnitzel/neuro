"""400 MADE-UP STEPS AWAY and the shot after each, the bot's keys beside the user's (the clearing loop's round 2, config `foresee_end`). No hunt: a level floor, one mob that stands, the real brain, hands,
Motor and Door, and our body by the game's rules (neuro/nav/body.py). Nothing here reads the game or presses a key.

    python tools/brain/clear_ends.py on|off [--n 400]

Each step is chosen at 1.0 s, standing, 50-90 px from the mob. Printed: from the choice of the step to the attack key; the walk key away up -> the one toward the mob down (change), -> the attack key (whole),
beside the user's moments in the style (their steps on the ground: clear_change.py, which prints all of them too) with the 95 % of their own sampling; where the shot's movement ended less where it was
foretold to, px; how many ended within 30 px of the mob's body (a touch), and how many were priced so."""
import argparse
import ctypes
import sys
from collections import Counter, defaultdict
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import numpy as np  # noqa: E402
import test_utility_combat as T  # noqa: E402
from test_body import fh, the_map  # noqa: E402

from neuro.brain.utility import style as styles  # noqa: E402
from neuro.brain.utility.tiers import Play, choose  # noqa: E402
from neuro.config import Humanize  # noqa: E402
from neuro.humanize import Humanizer  # noqa: E402
from neuro.motor import gestures as G  # noqa: E402
from neuro.motor.library import Library  # noqa: E402
from neuro.motor.motor import Motor  # noqa: E402
from neuro.nav.body import STAND, Body, KeyLog, Motion, Terrain  # noqa: E402
from neuro.runtime.door import Door, Expected  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

P, LAG = (10, 25, 50, 75, 90), 0.045


def one(seed: int, on: bool, style, terrain) -> dict:
    lib, hz, now, sent, log = Library.load(styles.STYLES / "yoav-thief-m2fit.json", seed=seed), Humanizer(0.15, seed), [1.0], [], KeyLog()
    c, look, f = T.rig(style=style, hz=hz, hands=lib)
    c.cfg.foresee_end, c.cfg.touch_times = on, 2.0
    f.put("us.takeoff_lag_s", LAG, "s", "made up")
    look.turn_after = c.turns_timed
    b = Body(terrain, log, Motion(f["us.walk_speed"], 125.0, f["us.jump_speed"], f["game.gravity"]), LAG)
    b.put(STAND, 1000.0, 300.0, node=1)
    b.run(1.0)
    roles = G.roles_of(c.profile)
    role = {k: r for r, k in roles.items()}

    def send(key, up):
        sent.append((now[0], role[key], not up))
        log.key(now[0], role[key], not up)
    m = Motor(send, lambda: True, hz, Humanize(seed=seed), clock=lambda: now[0], style=lib, roles=roles, facts=f, period=1 / 30)
    m.keys.repeat = None
    door, expect, mob, t, play, took, began = Door(m, style, hz, c.cfg, None), Expected(m), T.a_mob(1, 1050.0 + seed % 40), 1.0, None, None, None
    for _ in range(150):
        t += 1 / 30
        while (due := m.keys.pump(now[0])) is not None and due <= t:
            now[0] = max(now[0], due)
        now[0] = t
        b.run(t)
        s = T.see(look, t, [mob], keys=m.tick(t), expect=expect, x=b.x, y=b.y, place="stand" if b.mode == STAND else "air", vx=b.vx)
        c.options(s)
        acts = []
        if began is None:
            c.take(s, next(iter(T.steps(c, s).values())), acts)
            began = t
        elif play is None and c.opts and c.decision_due(s):
            for o in c.opts:
                o.V = o.gain - s.rho * o.secs
            o = choose(c.opts, style.tau("combat", s.rho), style.kappa("combat"), 1.0, hz)
            c.take(s, o, acts)
            play = next((a for a in acts if isinstance(a, Play)), None)
            took = o.data
        door.see(s)
        c.go_on(s, acts)
        door.do(acts, s)
        if play is not None and play.handle.cancelled:
            play = None
        if play is not None and play.handle.casts and t > play.handle.casts[0] + 0.25 and b.mode == STAND:
            break
    if play is None or not play.handle.casts or took["side"] != 1 or took["shot"].back:
        return {"other": 1}
    at = lambda r, down: [x for x, k, d in sent if k == r and d is down]                       # noqa: E731
    key, up, to = play.handle.casts[0], at("left", False)[-1], at("right", True)[-1]
    return {"shot": took["shot"].name, "from the choice": key - began, "change": to - up, "whole": key - up, "past": b.x - took["x_end"], "touch": abs(b.x - mob.x) <= 60.0, "priced": took["touch"] > 0, "foretold": play.anchor == "step_end"}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("on", choices=("on", "off"))
    a.add_argument("--n", type=int, default=400)
    a = a.parse_args()
    style, terrain = styles.load("user"), Terrain(Graph(the_map(fh(1, -3000, 300, 6000, 300)), edges=False))
    rows = [one(i, a.on == "on", style, terrain) for i in range(a.n)]
    good, by = [r for r in rows if "shot" in r], defaultdict(list)
    q = lambda v: " ".join(f"{x:7.3f}" for x in np.percentile(v, P))                            # noqa: E731
    print(f"{a.on}: {len(rows)} steps, a shot turning back {len(good)}, foretold {sum(r['foretold'] for r in good)}; p10 25 50 75 90")
    print("  from the choice of the step to the attack key", q([r["from the choice"] for r in good]))
    for i, k in enumerate(("change", "whole")):
        u, v = np.array([m[i] for m in style.combat["changes"]["step"]]), [r[k] for r in good]
        lo, hi = np.percentile(np.percentile(np.random.default_rng(1).choice(u, (4000, len(u))), P, axis=1), [2.5, 97.5], axis=1)
        d = np.percentile(v, P) - np.percentile(u, P)
        print(f"  {k:7s} the user {len(u)} {q(u)}   spread " + " ".join(f"[{x:.3f} {y:.3f}]" for x, y in zip(lo, hi)))
        print(f"          the bot     {q(v)}   less the user's {' '.join(f'{x:+.3f}' for x in d)}; lower than the spread at {[p for p, x, y in zip(P, np.percentile(v, P), lo) if x < y] or 'none'}")
    for r in good:
        by[r["shot"]].append(r["past"])
    for k, v in by.items():
        print(f"  {k:20s} n {len(v):3d}, px past its foretold end {q(v)}")
    print(f"  ended in a touch {np.mean([r['touch'] for r in good]):.3f}, priced so {np.mean([r['priced'] for r in good]):.3f}; {Counter('other' in r for r in rows)[True]} left out (a backward shot, none made)")


if __name__ == "__main__":
    main()
