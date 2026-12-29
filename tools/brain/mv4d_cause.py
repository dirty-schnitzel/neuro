"""PLAN-movement MV-4d: WHAT THE BRAIN KNEW BEFORE EACH HIT, of two live hunts on The Murky Swamp II, from their folders alone (ticks.jsonl, log.txt), by one rule for both.

    python tools/brain/mv4d_cause.py            H7 = 20261227_144410_card_hunt_7 (MV-4b's), H3 = 20261227_235214_card_hunt_3 (MV-4c's) -> OUT/cause_<HUNT>.json; prints

HIT      the log's `hit on us` and the three it missed (H3's analyst: 810.1, 1106.26, 1210.21 s; H7: two right after a Claw Booster, not in here); the contact = CONTACT_S before the HUD's fall
CHOICE   Combat's last one that had the body by the contact (chosen in a swing or a flight: from the free moment on, + 0.05 s), SINCE_S back at most; `priced` = the touch of the option it took. A buff's cast after it: the hit is the buff's
FREE     on offer at that choice with no touch: another shot; a step, a crossing or an approach; else linger or nothing
NEAR     for every jump-shot: at the look LAND_S after its choice a living mob of our height, alive 0.5 s later still, with its body under 30 px from us, or a hit in between
WALK     the flags counted again with the shot's TARGET walked on until our star is there - the first of ours in the air at it, else this shot's own - and every other mob as built (0.9 s)"""
import json
import pickle
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4d")
HUNTS = {"H7": ("20261227_144410_card_hunt_7", ()), "H3": ("20261227_235214_card_hunt_3", (810.1, 1106.26, 1210.21))}
CONTACT_S, SINCE_S, LAND_S, SWING_S, FLIGHT = 0.43, 1.6, 0.97, 0.6, (0.566, 0.00136)
LIVE = ("live", "hit", "tentative")


def load(h):
    f = OUT / f"ticks_{h}.pkl"
    if not f.exists():
        rows = []
        for ln in open(ROOT / "runs" / "card_hunt" / HUNTS[h][0] / "ticks.jsonl", encoding="utf-8"):
            r = json.loads(ln)
            u, tr, o = r["timings"].get("u") or {}, r["timings"].get("track") or {}, r["obs"]
            c = ((u.get("goals") or {}).get("combat") or {}).get("terms") or {}
            rows.append({"t": o["t"], "us": tr.get("us"), "xc": tr.get("x_cast"), "xo": tr.get("x_off"), "xt": tr.get("x_turn"), "mobs": [tuple(m) for m in tr.get("mobs") or []], "opts": u.get("options"), "ch": u.get("choices"),
                         "acts": [a.get("act") for a in u.get("acts") or ()], "rho": u.get("rho"), "free": c.get("free_at"), "walk": c.get("walk"), "step": c.get("step"), "state": c.get("state"), "fg": u.get("fg"), "approach": c.get("approach")})
        f.parent.mkdir(parents=True, exist_ok=True)
        pickle.dump(rows, open(f, "wb"))
    rows, past = pickle.load(open(f, "rb")), {}
    for r in rows:                                          # each mob's speed over its last 0.25 s (track/mobs.py's; 0: it stands, or was just hit)
        out = []
        for m in r["mobs"]:
            v = past.setdefault(m[0], [])
            v.append((r["t"], m[2]))
            while r["t"] - v[0][0] > 0.27:
                v.pop(0)
            out.append((*m, (m[2] - v[0][1]) / (r["t"] - v[0][0]) if r["t"] - v[0][0] > 0.1 else 0.0))
        r["mobs"] = out
    log = (ROOT / "runs" / "card_hunt" / HUNTS[h][0] / "log.txt").read_text(encoding="utf-8", errors="replace")
    hits = sorted([float(a) for a in re.findall(r"hit on us at ([\d.]+) s", log)] + list(HUNTS[h][1]))
    casts = [(float(a), b, int(c), d) for a, b, c, d in re.findall(r"cast at ([\d.]+) s: (.*?) at mob (\d+) -> (.*)", log)]
    return rows, hits, casts


def ends_of():
    from neuro.track.graph import Graph
    g = Graph.for_map(10003111, ROOT / "assets" / "mcw", edges=False)
    ids = [k for k, i in g.index.items() if i < len(g.left)]
    lo, hi = np.array([g.left[g.index[k]] for k in ids], float), np.array([g.right[g.index[k]] for k in ids], float)

    def at(x, y):
        ys = np.abs(np.asarray(g.surface_y(ids, [x] * len(ids)), float) - y)
        ys[(x < lo) | (x > hi) | np.isnan(ys)] = 1e9
        k = int(np.argmin(ys))
        return (lo[k], hi[k]) if ys[k] < 20 else (x - 1e6, x + 1e6)
    return at


def study(h, ends):
    from neuro.brain.utility.mover import walked
    R, hits, casts = load(h)
    T = np.array([r["t"] for r in R])
    at = lambda t: int(min(len(R) - 1, max(0, np.searchsorted(T, t, "right") - 1)))                 # noqa: E731
    picks = [(r["t"], k, c["chosen"]) for k, r in enumerate(R) for c in r["ch"] or () if c.get("goal") == "combat" and c.get("chosen")]
    pt = np.array([max(p[0], R[p[1]]["free"] or 0.0) + 0.05 for p in picks])
    buffs = [r["t"] for r in R if any(a in ("cast", "buff_cast", "buff") for a in r["acts"])]
    out, why, free, kinds = [], Counter(), Counter(), Counter()
    for q in hits:
        t = q - CONTACT_S
        j = int(np.searchsorted(pt, t, "right")) - 1
        if any(0 <= t - b < 1.2 and (j < 0 or b >= pt[j]) for b in buffs):
            why["a buff's cast"] += 1
            out.append({"hit": q, "why": "buff"})
            continue
        if j < 0 or t - pt[j] > SINCE_S:
            why["no choice near (a way, a rope, a fall)"] += 1
            out.append({"hit": q, "why": "none"})
            continue
        ct, k, name = picks[j]
        o = next((o for o in R[k]["opts"] if o["name"] == name), {})
        do = "shot" if "shot" in name or name.startswith("hold") else name.split()[0]
        out.append({"hit": q, "t": ct, "name": name, "touch": o.get("touch"), "turn": o.get("turn"), "p": o.get("p"), "opts": [(p["name"], p.get("touch"), p.get("p")) for p in R[k]["opts"]]})
        if do != "shot":
            why[f"after {do}"] += 1
            continue
        pr = bool(o.get("touch"))
        why[f"shot, {'priced' if pr else 'not priced'}"] += 1
        kinds[f"{name.rsplit(' ', 1)[0]}{', turning' if o.get('turn') else ''}"] += 1
        if pr:
            rest = [p for p in R[k]["opts"] if p["name"] != name and not p.get("touch")]
            free["another shot" if any("shot" in p["name"] or p["name"].startswith("hold") for p in rest) else "a step, a crossing, an approach" if any(p["name"].split()[0] in ("step", "cross", "approach") for p in rest)
                 else "only linger" if rest else "nothing"] += 1
    print(f"\n== {h}: {len(hits)} hits. {dict(why.most_common())}\n   the shots: {dict(kinds.most_common())}\n   priced and hit, on offer with no touch: {dict(free.most_common())}")
    # ---- the flags of every jump-shot, as built and with the target stopped by our star
    last = {}
    for m in R:
        for x in m["mobs"]:
            if x[5] in LIVE:
                last[x[0]] = m["t"]
    n = Counter()
    for ct, k, name in picks:
        if "jump-shot" not in name:
            continue
        r = R[k]
        o = next((o for o in r["opts"] if o["name"] == name), None)
        if o is None or o.get("x_end") is None or not r["us"] or r["us"][1] is None:
            continue
        j, y = at(ct + LAND_S), r["us"][1]
        w = R[j]["us"]
        if not w or w[0] is None:
            continue
        near = any(m[5] in LIVE and last.get(m[0], 0) > R[j]["t"] + 0.5 and abs(m[2] - w[0]) - m[4] < 30 and abs(m[3] - w[1]) < 40 for m in R[j]["mobs"])
        hit = any(ct + 0.2 <= q - CONTACT_S <= ct + LAND_S + 0.4 for q in hits)
        real = near or hit
        free_in = max(0.06, (r["free"] or 0) - ct)
        a = o.get("touch") or 0
        tg = next((m for m in r["mobs"] if m[0] == o["target"]), None)
        b = a
        if tg is not None and tg[7] is not None and abs(tg[7]) >= 15 and tg[5] != "hit":
            lo, hi = ends(tg[2], tg[3])
            own = free_in + 0.12 + FLIGHT[0] * SWING_S + FLIGHT[1] * abs(tg[2] - o["x"])
            fly = [c + FLIGHT[0] * SWING_S + FLIGHT[1] * abs(tg[2] - o["x"]) - ct for c, _, i, _ in casts if i == o["target"] and ct - 1.0 < c <= ct]
            stop = min([own, *(max(0.0, f) for f in fly if f > -0.1)])
            is_near = lambda s: abs(walked(tg[2], tg[7], lo, hi, s) - o["x_end"]) - tg[4] <= 30           # noqa: E731
            was, now = is_near(min(0.9, free_in + 0.61)), is_near(min(0.9, free_in + 0.61, stop))
            # (does it live through this shot? only then does the brain count it)
            worth, exp = o.get("gain0") or 0, 58.0 if tg[1] == 29 else 39.0
            if worth < 0.75 * exp:
                b = a - was + now if (a or now) else a
            n["target walks"] += 1
            n["... with a star of ours in the air at it"] += bool(fly)
        for nm, f in (("as built", a >= 1), ("the target stopped by our star", b >= 1)):
            n[f"{nm}: flags"] += f
            n[f"{nm}: right"] += f and real
            n[f"{nm}: hits seen"] += f and hit
        n["jump-shots"] += 1
        n["really near or hit"] += real
        n["hits"] += hit
    print("   ", dict(n))
    (OUT / f"cause_{h}.json").write_text(json.dumps(out, indent=0), encoding="utf-8")


if __name__ == "__main__":
    e = ends_of()
    for name in HUNTS:
        study(name, e)
