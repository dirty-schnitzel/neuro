"""2b-2 offline, item `walksaway`: runs\\v2\\damage_d6's ticks around an approach through TODAY's brain (this worktree's
neuro/), in open loop - what the approach's row is on each tick of its walk, whether a choice is due, and what the
brain's top option is there.

    python b2_walksaway_replay.py [T0 T1 [FROM]]     (default 195.8 197.5, the loop from 185.0)

The loop is PLAN-damage D-6's A/B (`F:\\...\\damage\\d6\\ab\\ab.py`, mode `after_drawn`): `damage_d6_replay.build()`
(JenkinsJob2's profile, the style 'user', the hands' library, Humanizer(0.0), combat.live False, the lip on), the run's
tracked us + mobs and its keys tick by tick; injected from the record: terms.approach / walk / step / turned of the same
tick, and the approach's drawn distance from the live row. Added here, since in open loop `take` keeps nothing: what
`take` keeps while an approach is under way - `passed` (the shot targets on offer at each live choice of the
approach) and, when the brain has it, the touches the approach was chosen with (`priced`) - so `decision_due` reads
as it did live.
"""
import bisect
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import damage_d6_replay as m  # noqa: E402

RUN = Path("C:/Users/Yoav/dev/neuro/runs/v2/damage_d6")
T0, T1 = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (195.8, 197.5)
FROM = float(sys.argv[3]) if len(sys.argv) > 3 else 185.0


def live_rows():
    out = []
    with open(RUN / "ticks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            u = (r.get("timings") or {}).get("u") or {}
            ch = next((c for c in u.get("choices") or [] if c.get("goal") == "combat"), None)
            comb = ((u.get("goals") or {}).get("combat") or {})
            out.append({"t": (r.get("obs") or {}).get("t"), "us": ((r.get("timings") or {}).get("track") or {}).get("us"),
                        "opts": u.get("options") or [], "chosen": None if ch is None else (ch["chosen"], ch.get("target")),
                        "terms": comb.get("terms")})
    return out


d = pickle.load(open(RUN / "analyst" / "ticks.pkl", "rb"))
LIVE = live_rows()
b, graph = m.build(lip=True)
c = b.combat
T = d["ticks"]
assert len(T) == len(LIVE)
keys = sorted(({"t": e["t"], "key": e["key"], "down": e["down"]} for e in d["keys"] if e.get("inj", True)),
              key=lambda e: e["t"])
kt = [e["t"] for e in keys]
cur = {"i": None, "shoot": None}
orig_beyond = c._beyond


def beyond(s, side):                        # the approach priced at the distance the live run drew (ab.py after_drawn)
    far = orig_beyond(s, side)
    if far is not None:
        lv = LIVE[cur["i"]]
        us = lv["us"]
        ap = next((o for o in lv["opts"] if o["name"] == f"approach {'left' if side < 0 else 'right'}"), None)
        if ap is not None and ap.get("x_end") is not None and us and not (lv["terms"] or {}).get("approach"):
            px = (ap["x_end"] - us[0]) * side
            cur["shoot"] = 1.0 - (px - far[1]) / s.f.reach
        if cur["shoot"] is not None:
            c.shoot = cur["shoot"]
    return far


c._beyond = beyond


def node(x, y):
    best = min(((abs(float(graph.surface_y([int(n)], [x])[0]) - y), int(n)) for n in
                [kk for kk, ii in graph.index.items() if ii < len(graph.left)]
                if graph.left[graph.index[int(n)]] <= x <= graph.right[graph.index[int(n)]]), default=(99, 0))
    return best[1] if best[0] < 30 else 0


k = bisect.bisect_right(kt, FROM)
last, floor = None, 0
passed, priced, ap_id = set(), None, None
for i, tk in enumerate(T):
    t = tk["t"]
    if t < FROM:
        continue
    if t > T1:
        break
    cur["i"] = i
    k1 = bisect.bisect_right(kt, t)
    ks, k = keys[k:k1], k1
    tr = tk["track"]
    terms = tk["terms"] or {}
    if not tr or not tr.get("us"):
        continue
    x, y, place, face = tr["us"]
    vx = 0.0 if last is None or t - last[0] > 0.2 else (x - last[1]) / (t - last[0])
    last = (t, x)
    if place == "stand":
        floor = node(x, y) or floor
    us = {"seen": True, "x": x, "y": y, "place": place, "node": floor, "from_node": floor, "facing": face, "vx": vx,
          "hp": [tk["hp"], tk["hp_max"]], "mp": [tk["mp"], tk["mp_max"]], "exp": tk["exp"], "slots": {}}
    ms = [SimpleNamespace(id=q[0], kind=q[1], x=q[2], y=q[3], node=node(q[2], q[3]), state=q[5], seen=q[6], hp=None,
                          confirmed=True) for q in tr["mobs"]]
    ap = terms.get("approach")
    c.approach = None if not ap else (int(ap[0]), float(ap[1]))
    c.walk = terms.get("walk") or 0
    if c.approach is None or c.approach[0] != ap_id:
        passed, priced, ap_id = set(), None, None if c.approach is None else c.approach[0]
    c.passed = set(passed)
    if hasattr(c, "priced"):
        c.priced = priced or 0
    stp = terms.get("step")
    if stp:
        if c.step is None or c.step["side"] != stp[0]:
            c.step = {"side": int(stp[0]), "x0": x, "px": float(stp[1]), "until": t + 3.0}
            c.stepped = True
    else:
        c.step = None
    if "turned" in terms:
        c.turned = set(int(v) for v in terms["turned"])
    b.step(t, us, ms, ks, [])
    s = b.situation
    opts = c.opts or []
    lv = LIVE[i]
    # what the live `take` kept from this tick's choice (for the next tick's injection)
    if lv["chosen"] and lv["chosen"][0].startswith("approach"):
        offered = {o.get("target") for o in lv["opts"] if not o["name"].startswith(("approach", "wait", "step", "jump over"))}
        row = next((o for o in lv["opts"] if o["name"] == lv["chosen"][0]), {})
        if ap_id != lv["chosen"][1]:
            passed, ap_id = set(), lv["chosen"][1]
            priced = row.get("touch")
        passed |= offered
        if priced is None or hasattr(c, "priced"):
            priced = row.get("touch") if priced is None else priced
    if not (T0 <= t <= T1) or not opts:
        continue
    for o in opts:
        o.V = o.V if o.V is not None else 0.0
    due = c.decision_due(s)
    top = m.choose(opts, b.style.tau("combat", s.rho), b.style.kappa("combat"), 1.0, m.Humanizer(0.0, 1))
    apo = next((o for o in opts if o.data.get("do") == "approach"), None)
    mob = {q[0]: q[2] for q in tr["mobs"]}
    print(f"{t:8.3f} x {x:7.1f} | live due {terms.get('due')} chose {lv['chosen']} | replay due {due} top {top.name} "
          f"({top.data.get('target')}) p {round(top.p or 0, 3)}"
          + ("" if apo is None else f" | approach tgt {apo.data['target']} touch {apo.data['touch']} x_end "
                                    f"{round(apo.data['x_end'], 1)} p {round(apo.p or 0, 3)}")
          + f" | m24 {mob.get(24)} m26 {mob.get(26)} | passed {sorted(passed)} priced {priced}")
    if due or terms.get("due"):
        for o in sorted(opts, key=lambda o: -(o.p or 0))[:6]:
            print(f"            {o.name:<26} tgt {o.data.get('target')} p {round(o.p or 0, 4)} V {round(o.V, 3)} "
                  f"touch {o.data.get('touch')} x_end {None if o.data.get('x_end') is None else round(o.data['x_end'], 1)}")
