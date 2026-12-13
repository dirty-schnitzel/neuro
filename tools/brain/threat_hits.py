"""HITS ON US (questions 1, 2 and 5 of the threat measurement; threat_lib.py says how a hit is read off the HUD and
what a gap, a closing speed and the facing are). For every stretch of the user's (replay_brain's 14, BK apart) and the
bot's two step-2 live runs (runs\\v2\\utility_step2 = bot1, utility_step2b = bot2; JenkinsJob2, Perion Street Corner):

  Q1  hits a minute, per 100 casts, per kill (= an EXP step of the HUD), the HP share a hit took; the misreads and the
      skill costs left out, counted.
  Q2  each hit's context: the TOUCHER = the seen mob with the smallest body gap to our feet's x, its feet within
      TOUCH_DY of ours, over the frames [fall - 0.35 s, fall]; whether it was the last cast's target (within 3 s) and
      whether any cast of ours had it as target before; front / behind by the facing belief; our last key-down before
      the fall (its role, how long before); our place at the touch frame; its gap 1 s before and at the touch, its own
      speed over that second (+ = toward us); the knockback seen after (our x moved away from it, s and px).
  Q5  after a hit: the key-downs in the next 2 s, the next cast's kind / side (toward or away from the toucher) and
      delay, against the stretch's own shares of kinds.

    python tools/brain/threat_hits.py            -> F:/dev/maple-corpus/work/utility-plan/threat/hits.json (+ printed)

FOUND (2026-12-12): JenkinsJob2's own stretches 5 hits in 16.6 min (0.30 a min, 0.97 per 100 casts, 0.036 a kill;
7-14 % of the HP; 4 by Dark Stumps, 1 by no tracked mob); BK 1; the bot 4 (run 1, Dark Stumps, 7-8 %) and 6 (run 2,
Stumps, 2.1 %): 2.45 and 6.67 per 100 casts, 0.13 and 0.55 a kill. Beeperz 1.0-1.4 a min (REF 4-5 %, M1-M3 8-17 %).
Every hit on the sheet (threat_sheet.py) shows the damage number over us.

The user's casts are replay_combat.user_casts' (measurement 7 + the keys rule for "back"); the bot's are the
run-analyst's casts.json (runs\\v2\\<run>\\analyst\\). Both runs are read on world.py's mobs (the ids
casts.json names; run 2 also logged the brain's own, `timings.track`); our place is the track's (run 2 only: run 1
logged none).
"""
import bisect
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import threat_lib as tl  # noqa: E402
import replay_brain as rb  # noqa: E402
import replay_combat as rc  # noqa: E402

TOUCH_DY = 60.0
BOT_KIND = {"moving jump-shot": "moving jump", "jump-shot in place": "jump in place", "ground shot": "ground",
            "hold": "held"}


def place_of(src, i):
    if isinstance(src, tl.Run):
        return src.place[i]
    p = int(src.place[i])
    return src.PLACES[p] if p >= 0 else None


def context(src, geo, hit, casts, roles, facing):
    """Q2 and Q5 for one hit. `casts`: [{"t", "kind", "side", "tid"}] in time order; `roles`: {role: [key-down t]}."""
    t = hit["t"]
    i0, i1 = src.at(t - tl.LOOK_S), src.at(t)
    best = None
    for i in range(i0, i1 + 1):
        x, y = src.me[i]
        if np.isnan(x):
            continue
        for m in src.mobs[i]:
            if m[5] not in tl.LIVE or abs(m[3] - y) > TOUCH_DY:
                continue
            g = geo.gap(x, m[2], m[1])
            if best is None or g < best[0]:
                best = (g, i, m)
    out = {"t": round(t, 3), "size": hit["size"], "share": hit["share"]}
    if best is None:
        out["toucher"] = None
        return out
    g, i, m = best
    x, y = src.me[i]
    side = 1 if m[2] >= x else -1
    f = facing(src.T[i])
    out.update({"toucher": {"id": m[0], "kind": int(m[1]), "name": geo.name.get(int(m[1])), "gap": round(g, 1),
                            "dy": round(float(m[3] - y), 1), "t": round(float(src.T[i]), 3)},
                "side": "unknown" if not f else "front" if side == f else "behind",
                "place": place_of(src, i)})
    before = [c for c in casts if c["t"] < t]
    last = before[-1] if before else None
    out["last_cast"] = None if last is None else {"dt": round(t - last["t"], 3), "kind": last["kind"],
                                                   "at_toucher": last.get("tid") == m[0]}
    out["was_target_last_3s"] = bool(last is not None and t - last["t"] <= 3.0 and last.get("tid") == m[0])
    out["shot_at_before"] = any(c.get("tid") == m[0] for c in before)
    lk = max(((role, d) for role, ds in roles.items() for d in ds if d < t), key=lambda z: z[1], default=None)
    out["last_key"] = None if lk is None else {"role": lk[0], "dt": round(t - lk[1], 3)}
    # the toucher's gap 1 s before and its own speed over that second
    tr = geo.tracks().get(m[0])
    j = src.at(t - 1.0)
    gx = src.me[j, 0]
    m1 = next((mm for mm in src.mobs[j] if mm[0] == m[0]), None)
    out["gap_1s_before"] = None if m1 is None or np.isnan(gx) else round(geo.gap(gx, m1[2], m1[1]), 1)
    v = geo.vx(m[0], src.T[i], win=1.0)
    out["mob_speed_toward_1s"] = None if v is None else round(v * -side, 1)
    out["mob_speed_toward_0.5s"] = None if geo.vx(m[0], src.T[i]) is None else round(geo.vx(m[0], src.T[i]) * -side, 1)
    out["our_speed_toward_1s"] = None if np.isnan(gx) else round((x - gx) * side / max(src.T[i] - src.T[j], 1e-3), 1)
    # the knockback: our x over the 0.6 s after the fall, away from the toucher
    k = src.at(t + 0.6)
    xs = [src.me[a, 0] for a in range(i1, k + 1) if not np.isnan(src.me[a, 0])]
    out["knock_px_away"] = None if not xs else round(float(max((xx - x) * -side for xx in xs)), 1)
    out["air_after"] = any(place_of(src, a) == "air" for a in range(i1, k + 1))
    # Q5: what came next
    nxt = [c for c in casts if t < c["t"] <= t + 2.0]
    out["next_cast"] = None if not nxt else {"dt": round(nxt[0]["t"] - t, 3), "kind": nxt[0]["kind"],
                                             "side": None if not nxt[0].get("side") else
                                             "toward" if nxt[0]["side"] == side else "away"}
    keys = sorted((d, role) for role, ds in roles.items() for d in ds if t < d <= t + 2.0)
    out["keys_next_2s"] = [(round(d - t, 3), role) for d, role in keys]
    wk = [(d, role) for d, role in keys if role == "walk"]
    if wk:
        # which walk key: from the presses (the side away / toward the toucher)
        W = src.walk_presses()
        w = next((w_ for w_ in W if w_[0] == wk[0][0]), None)
        out["first_walk_next_2s"] = {"dt": round(wk[0][0] - t, 3),
                                     "dir": None if w is None else "toward" if (1 if w[2] == "right" else -1) == side else "away"}
    else:
        out["first_walk_next_2s"] = None
    return out


def user(spec):
    name = spec.partition(":")[0]
    cp = rb.cap_of(name)
    geo = tl.Geo(cp)
    hits, mis, costs = tl.user_hits(spec)
    cs = rc.user_casts(spec)
    casts = [{"t": c["t"], "kind": c["kind"], "side": c["f"], "tid": c["tid"]} for c in cs]
    kr = tl.key_roles(cp)
    roles = {r: tl.downs(cp, ks) for r, ks in kr.items()}
    facing = tl.facing_fn(cp)
    ctx = [context(cp, geo, h, casts, roles, facing) for h in hits]
    return summary(spec, cp.profile.name, tl.minutes(spec), len(cs), tl.exp_steps(cp, rb.intervals(spec)), hits, mis,
                   costs, ctx, Counter(c["kind"] for c in cs))


def bot(name, reg):
    run = tl.Run(name, mobs_from="world")       # casts.json names world.py's ids
    geo = tl.Geo(run, reg)
    jr = rb.cap_of("JJ2").profile.roles()
    roles_k = {"attack": ["space", jr.get("basic_attack") or "q"], "jump": [jr["jump"]], "walk": ["left", "right"],
               "loot": [jr["pickup"]], "hp": [jr["hp_potion"]], "mp": [jr["mp_potion"]], "updown": ["up", "down"]}
    roles = {r: sorted(t0 for k in ks for t0, _ in run.pr.get(k, [])) for r, ks in roles_k.items()}
    hits, mis, costs = tl.hp_falls(run.T, run.hp, run.hp_max, roles["hp"], [])
    W = run.walk_presses()
    wt = [w[0] for w in W]

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][2] == "right" else -1) if j >= 0 else 0

    casts = []
    for c in run.casts:
        tid = c["react"][1] if c.get("react") else (c["box_ids"][0] if c.get("box_ids") else None)
        if c.get("box"):
            tid = c["react"][1] if c.get("react") else min(c["box"], key=lambda b: abs(b["dx"]))["id"]
        casts.append({"t": c["t"], "kind": BOT_KIND.get(c["kind"], c["kind"]), "side": c["side"], "tid": tid})
    ctx = [context(run, geo, h, casts, roles, facing) for h in hits]
    ex, last = 0, None
    for e in run.exp:
        if e is not None:
            ex += last is not None and e > last
            last = e
    mins = (run.T[-1] - run.T[0]) / 60
    return summary(name, f"JenkinsJob2 (bot, mobs from {run.src})", mins, len(casts), ex, hits, mis, costs, ctx,
                   Counter(c["kind"] for c in casts))


def summary(spec, who, mins, ncasts, kills, hits, mis, costs, ctx, kinds):
    sh = [h["share"] for h in hits]
    return {"spec": spec, "group": tl.group(spec) if not spec.startswith("bot") else "bot", "who": who,
            "minutes": round(mins, 2), "casts": ncasts, "kills_exp_steps": kills, "hits": len(hits),
            "hits_a_min": round(len(hits) / mins, 3), "hits_100_casts": round(100 * len(hits) / max(ncasts, 1), 2),
            "hits_a_kill": round(len(hits) / max(kills, 1), 3), "share_a_hit": tl.q(sh),
            "misreads": [(round(f["t"], 2), f["size"]) for f in mis], "skill_costs": [(round(f["t"], 2), f["size"]) for f in costs],
            "kinds": dict(kinds), "ctx": ctx}


def main():
    tl.OUT.mkdir(parents=True, exist_ok=True)
    rows = [user(s) for s in tl.ALL + ("BK",)]
    reg = rb.registry_of(rb.cap_of("JJ2"))
    rows += [bot("bot1", reg), bot("bot2", reg)]
    print(f"{'stretch':7} {'group':5} {'min':>6} {'casts':>5} {'kills':>5} {'hits':>4} {'/min':>6} {'/100c':>6} "
          f"{'/kill':>6}  share a hit p50 (min-max)   misreads / costs")
    for r in rows:
        s = r["share_a_hit"]
        sh = "" if not s else "%.3f (%.3f-%.3f)" % (s["p50"], s["min"], s["max"])
        print(f"{r['spec']:7} {r['group']:5} {r['minutes']:6.2f} {r['casts']:5} {r['kills_exp_steps']:5} {r['hits']:4} "
              f"{r['hits_a_min']:6.3f} {r['hits_100_casts']:6.2f} {r['hits_a_kill']:6.3f}  {sh:24} "
              f"{len(r['misreads'])} / {len(r['skill_costs'])}")
    (tl.OUT / "hits.json").write_text(json.dumps(rows, indent=1, default=str), encoding="utf-8")
    print("->", tl.OUT / "hits.json")


if __name__ == "__main__":
    main()
