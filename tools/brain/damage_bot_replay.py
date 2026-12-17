"""PLAN-damage: THE BOT'S OWN LIVE RUN, its decisions made again by the brain as it is and by the prototype. The run's
tick record (our place, the mobs, the HUD) and its keys are handed to the brain in open loop - the body moves as it did
then, so this says what would have been CHOSEN at the run's own moments, never what would have followed (the arena and
a live run say that). No GPU, nothing pressed.

    python tools/brain/damage_bot_replay.py [RUN ...]     -> .../damage/proto/bot_replay.txt

At each tick where the run's brain chose a Combat shot: the chance (the choice rule's p) that each brain gives to a
moving jump-shot whose hop ends on a surviving mob (`onto`: 1 touch or more), to a step away, to a wait. Not in the
record, so not handed over: the mobs' HP meters (a mob hit before counts as whole) and their node (taken from the graph
by the surface under their feet). `same` = the shots offered by the brain as it is, against the record's own list: how
far the rebuilt inputs can be trusted. THE HITS: the last decision of a shot in the 2 s before each HP fall.
"""
import bisect
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_proto as P  # noqa: E402
import replay_combat as rc  # noqa: E402
import threat_lib as tl  # noqa: E402
from neuro import profile  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.humanize import Humanizer  # noqa: E402
from neuro.track import facts as F  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

LOOK = (137.5, 139.0, 141.5, 143.0, 144.5, 154.5, 155.5, 555.7, 556.0, 556.5, 557.0)    # the slope's waits (PLAN-damage)
RUNS = Path("C:/Users/Yoav/dev/neuro/runs/v2")


def load(run):
    ticks = [json.loads(x) for x in open(RUNS / run / "ticks.jsonl", encoding="utf-8")]
    keys = [json.loads(x) for x in open(RUNS / run / "keys.jsonl", encoding="utf-8")]
    return ticks, sorted(keys, key=lambda e: e["t"])


def brain_runs(ticks, keys, on, tau, touch):
    P.install(on, touch=touch, tau=tau)
    cfg, reg, prof = Config(), None, profile.load("JenkinsJob2")
    reg = F.base(cfg)
    F.add_profile(reg, prof)
    from arena import ASSETS
    from neuro.track.kinds import kinds
    m = json.loads((ASSETS / "maps" / "10004040" / "map.json").read_text(encoding="utf-8"))
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in m.get("mobs") or [] if (ASSETS / "mobs" / str(s["id"]) / "mob.json").exists()}
    kinds(mobs, [], reg)
    reg.put("us.takeoff_lag_s", 0.025, "s", "the run's (damage_offset_bot)")
    graph = Graph.for_map(10004040, ASSETS, edges=False)
    st = styles.load("user")
    if tau:
        st.choice["combat"]["tau_s"] = tau
    b = P.U.Utility(cfg, reg, prof, st, Humanizer(0.0, 1), 10004040, graph, 1.0, hands=rc.hands_lib())
    b.combat.live = False

    def node(x, y):
        ids = graph.ids[:len(graph.left)] if hasattr(graph, "ids") else [k for k, i in graph.index.items() if i < len(graph.left)]
        best = min(((abs(float(graph.surface_y([int(n)], [x])[0]) - y), int(n)) for n in ids
                    if graph.left[graph.index[int(n)]] <= x <= graph.right[graph.index[int(n)]]), default=(99, 0))
        return best[1] if best[0] < 30 else 0
    from neuro.brain.utility.tiers import choose
    kt = [e["t"] for e in keys]
    out, k, last, floor = [], 0, None, 0
    for d in ticks:
        t = d["obs"]["t"]
        tr = (d.get("timings") or {}).get("track")
        k1 = bisect.bisect_right(kt, t)
        ks, k = keys[k:k1], k1
        if not tr or not tr.get("us"):
            continue
        x, y, place, face = tr["us"]
        vx = 0.0 if last is None or t - last[0] > 0.2 else (x - last[1]) / (t - last[0])
        last = (t, x)
        if place == "stand":
            floor = node(x, y) or floor
        us = {"seen": True, "x": x, "y": y, "place": place, "node": floor, "from_node": floor, "facing": face, "vx": vx,
              "hp": [d["obs"]["hp_now"], d["obs"]["hp_max"]], "mp": [d["obs"]["mp_now"], d["obs"]["mp_max"]],
              "exp": d["obs"]["exp_points"], "slots": {}}
        ms = [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=node(m[2], m[3]), state=m[5], seen=m[6], hp=None,
                              confirmed=True) for m in tr["mobs"]]
        b.step(t, us, ms, [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in ks], [])
        for at in LOOK:                         # named moments: what is on offer there, in words
            if on and at <= t < at + 1 / 30 and b.combat.opts:
                o = b.combat.opts
                choose(o, b.style.tau("combat", b.situation.rho), b.style.kappa("combat"), 1.0, b.hz)
                print(f"   {t:.2f} at x {x:.0f} y {y:.0f} ({place}); mobs near "
                      f"{[(m.id, round(m.x - x), round(m.y - y)) for m in ms if abs(m.x - x) < 250 and abs(m.y - y) < 130]}: "
                      + ", ".join(f"{q.name} {q.p:.2f}" + (f" (a shot after {q.data['need']:.0f} px)" if "need" in q.data else "") for q in o), flush=True)
        ch = [c for c in ((d["timings"].get("u") or {}).get("choices") or ()) if c["goal"] == "combat"]
        if not ch or not any("shot" in c["chosen"] for c in ch):
            continue
        o = b.combat.opts
        if not o:
            continue
        choose(o, b.style.tau("combat", b.situation.rho), b.style.kappa("combat"), 1.0, b.hz)
        p = Counter()
        for q in o:
            what = q.data["do"]
            if what == "shot" and q.data["shot"].moving:
                what = "onto" if q.data["touch"] >= 1 else "moving, clear"
            elif what == "shot" and q.data["touch"] >= 1:
                what = "other shot, touched"
            p[what] += q.p
        out.append({"t": t, "p": p, "names": sorted(q.name for q in o if q.data["do"] == "shot"),
                    "log": sorted(q["name"] for q in ch[0]["options"] if "shot" in q["name"]), "chose": ch[0]["chosen"]})
    return out


def main():
    lines = []
    say = lambda s: (lines.append(s), print(s, flush=True))     # noqa: E731
    for run in sys.argv[1:] or ["utility_step2b1b_2"]:
        ticks, keys = load(run)
        res = {"as it is": brain_runs(ticks, keys, [], None, None),
               "prototype": brain_runs(ticks, keys, ["timed", "step", "ends", "tap"], 4.0, 4.8)}
        a = res["as it is"]
        say(f"== {run}: {len(a)} decisions of a shot; same shots offered as the record {sum(r['names'] == r['log'] for r in a)}")
        for name, rows in res.items():
            tot = Counter()
            for r in rows:
                tot.update(r["p"])
            say(f"  {name:10} " + ", ".join(f"{w} {v / len(rows):.3f}" for w, v in sorted(tot.items(), key=lambda z: -z[1])))
        hp = [(d["obs"]["t"], d["obs"]["hp_now"]) for d in ticks if d["obs"].get("hp_now") is not None]
        falls = [t for (t0, h0), (t, h) in zip(hp, hp[1:]) if h < h0 - 5]
        for t in falls:
            row = []
            for name, rows in res.items():
                r = next((r for r in reversed(rows) if t - 2.4 <= r["t"] <= t - 0.4), None)
                row.append("no decision" if r is None else f"{name} at {r['t']:.2f} ({r['chose']}): " + ", ".join(f"{w} {v:.2f}" for w, v in r["p"].items()))
            say(f"  hit {t:7.2f}: " + " | ".join(row))
    (P.OUT / "bot_replay.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
