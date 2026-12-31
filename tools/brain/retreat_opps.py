"""R2 + R6 (+ R3's comparison) of the retreat measurement: WHEN DOES THE USER STEP AWAY, AND WHEN NOT - and what the
bot does in the same situations (retreat_lib.py: the sources, "survives", the floor room).

    python tools/brain/retreat_opps.py      -> .../threat/retreat/opps.json (one row an opportunity), r2.json (tables)

THE OPPORTUNITY: a cast of ours (the user's: replay_combat.user_casts, ok casts; the bot's: the run-analyst's
casts.json) at whose moment t_c we are seen, not on a rope, and a seen live mob in the floor band within 150 px gap
SURVIVES (retreat_lib: not seen dying within 1.3 s; for the user the threat measurement's need-based rule is kept
beside it, `surv_need`). The FOCAL mob = the nearest surviving one. Anchoring on casts means a held run of casts gives
one opportunity a cast; a moment with no cast (an approach that stopped near a mob) is no opportunity.
THE ACT that follows, in the window (t_c, the next cast's first action key - its jump key-down, else its own time -
or t_c + 2.5 s): the first walk key-down that is not a turn tap (< 0.12 s and < 5 px) and has no attack key-down
inside:
    step_away       it points away from the focal mob
    backshot        ... and the next cast is a backward jump-shot whose jump key-down falls inside it
    walk_toward     it points toward the focal mob
  else, with no such walk:
    cast:<kind>     the next cast within 2.5 s (its kind; held = the hold went on)
    none            no cast and no walk in 2.5 s
Columns: the focal gap's band, its side (front = the side shot at t_c), is it the cast's target, the target's casts
still needed after this cast (user: need - 1; bot: unknown), the place (stand / air / landed = stand with air in the
0.3 s before), the floor room behind us (away from the focal mob: < 60 / 60-150 / 150+ px), the focal mob closing at
>= 10 px/s. Outcomes: a hit on us within 1.5 s and 3 s of t_c; the focal gap 1 s and 2 s after.
THE BOT (R6): the same rows on both runs (world.py's mobs: the ids casts.json names), with the brain's CHOSEN option
at its first decision after t_c and the options it was offered there (ticks.jsonl `u.choices`).
FOUND (2026-12-13): JJ2 steps away after 25 of 103 (fit) / 9 of 44 (grade) opportunities, BK 10 of 17, Beeperz 56 of
376 / 11 of 110; the bot 1 of 53 / 1 of 66 (neither a step back from the mob). The focal mob is within 30 px at 6 of
JJ2's 103 + 2 of 44, at 29 of bot1's 53 and 37 of bot2's 66; there the bot's cast got no reaction from any mob in 15 of
29 / 28 of 37 (the user's JJ2: 6 of 9 none). No backward jump-shot was offered to the bot (0 of 119).
"""
import bisect
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import retreat_lib as L  # noqa: E402
import threat_lib as tl  # noqa: E402

WIN_S = 2.5
GROUPS = ("JenkinsJob2/fit", "JenkinsJob2/grade", "JenkinsJob2/BK", "Beeperz/fit", "Beeperz/grade", "bot/bot1",
          "bot/bot2")


def decisions(S):
    """The bot's decision log: [(t, chosen, [option names])] from ticks.jsonl."""
    out = []
    with open(S.run.dir / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            u = d["timings"].get("u") or {}
            for c in u.get("choices") or []:
                if c.get("goal") == "combat" and c.get("chosen"):
                    out.append((u["t"], c["chosen"], [o["name"] for o in c["options"]], c.get("context")))
    return out


def opps(spec, mobs_from="track"):
    S = L.Src(spec, mobs_from)
    casts = L.casts_of(S)
    att = S.downs["attack"]
    hits = S.hits()
    W = S.walk_presses()
    wt = [w[0] for w in W]
    dec = decisions(S) if S.bot else None
    dt_ = [d[0] for d in dec] if dec else None
    out = []
    for k, c in enumerate(casts):
        tc = c["t"]
        if not S.inside(tc):
            continue
        i = S.at(tc)
        if S.place[i] in ("rope", None):
            continue
        near = S.near(i, 150.0)
        if near is None:
            continue
        surv = [m for m in near if S.survives(m["id"], tc)]
        if not surv:
            continue
        m = min(surv, key=lambda z: z["gap"])
        s = m["s"]
        nxt = casts[k + 1] if k + 1 < len(casts) else None
        t_first = None if nxt is None else (nxt["tj"] if nxt["tj"] is not None and nxt["tj"] > tc else nxt["t"])
        t_end = tc + WIN_S if t_first is None else min(t_first, tc + WIN_S)
        act, wrow = None, None
        for j in range(bisect.bisect_right(wt, tc), len(W)):
            t0, t1, key = W[j]
            if t0 >= t_end:
                break
            t1e = t1 if t1 is not None else t0 + 5
            a, b = S.at(t0), S.at(t1e)
            mv = S.me[b, 0] - S.me[a, 0]
            if t1e - t0 < L.TAP_S and (np.isnan(mv) or abs(mv) < L.TAP_PX):
                continue
            if any(t0 <= x <= t1e for x in att):
                break
            d = 1 if key == "right" else -1
            if d == -s:
                act = ("backshot" if nxt is not None and nxt["kind"] == "back" and nxt["tj"] is not None
                       and t0 <= nxt["tj"] <= t1e else "step_away")
            else:
                act = "walk_toward"
            wrow = {"delay": round(t0 - tc, 3), "len": round(t1e - t0, 3),
                    "moved_away": None if np.isnan(mv) else round(float(mv * -s), 1)}
            break
        if act is None:
            act = ("cast:" + nxt["kind"]) if nxt is not None and nxt["t"] <= tc + WIN_S else "none"
        # the place
        pl = S.place[i]
        if pl == "stand" and any(S.place[a] == "air" for a in range(S.at(tc - 0.3), i)):
            pl = "landed"
        room = S.floor_room(i, -s)
        need_after = None if S.bot or c["need"] is None or m["id"] != c["tid"] else c["need"] - 1
        row = {"spec": spec, "group": tl.group(spec) if not S.bot else spec,
               "who": L.who_of(spec), "t": round(tc, 3), "kind": c["kind"], "mob": m["id"], "mkind": m["kind"],
               "gap": m["gap"], "band": L.band_gap(m["gap"]), "side": "front" if s == c["f"] else "behind",
               "is_target": m["id"] == c["tid"], "need_after": need_after,
               "surv_need": None if S.bot else (m["id"] != c["tid"] or c["need"] is None or c["need"] > 1),
               "place": pl, "room": None if room is None else round(room), "close": m["close"],
               "closing": m["close"] is not None and m["close"] >= 10.0, "n_surv150": len(surv),
               "act": act, "walk": wrow, "next_kind": None if nxt is None else nxt["kind"],
               "next_dt": None if nxt is None else round(nxt["t"] - tc, 3),
               "next_at_focal": None if nxt is None else nxt["tid"] == m["id"],
               "next_side": None if nxt is None else ("toward" if nxt["f"] == s else "away"),
               "react": None if not S.bot else (c["react"][2] if c["react"] else "none"),
               "react_focal": None if not S.bot else bool(c["react"] and c["react"][1] == m["id"]),
               "focal_in_box": None if not S.bot else m["id"] in (c["raw"].get("box_ids") or []),
               "hit_1.5s": any(tc < h <= tc + 1.5 for h in hits), "hit_3s": any(tc < h <= tc + 3.0 for h in hits),
               "gap_1s": S.gap_to(m["id"], m["kind"], tc + 1.0), "gap_2s": S.gap_to(m["id"], m["kind"], tc + 2.0)}
        if dec:
            q = bisect.bisect_right(dt_, tc)
            if q < len(dec) and dec[q][0] <= tc + WIN_S:
                row["bot_chosen"] = dec[q][1]
                row["bot_offered"] = dec[q][2]
                row["bot_dec_dt"] = round(dec[q][0] - tc, 3)
        out.append(row)
    return out


def room_band(r):
    v = r["room"]
    return "?" if v is None else "<60" if v < 60 else "60-150" if v < 150 else "150+"


def need_band(r):
    if not r["is_target"]:
        return "not target"
    v = r["need_after"]
    return "?" if v is None else "0 (dies)" if v <= 0 else "1" if v == 1 else "2+"


CONDS = {"band": lambda r: r["band"], "side": lambda r: r["side"], "band x side": lambda r: f"{r['band']} {r['side']}",
         "is_target": lambda r: str(r["is_target"]), "need_after": need_band, "place": lambda r: r["place"],
         "room_behind": room_band, "closing": lambda r: str(r["closing"]), "kind_of_cast": lambda r: r["kind"]}
ACTS = ("step_away", "backshot", "walk_toward", "cast:moving jump", "cast:jump in place", "cast:held", "cast:ground",
        "cast:back", "cast:other", "none")


def act_key(a):
    return a if a in ACTS else "cast:other" if a.startswith("cast:") else a


def table(rows):
    t = {}
    for cname, cf in CONDS.items():
        d = defaultdict(Counter)
        for r in rows:
            d[cf(r)][act_key(r["act"])] += 1
        t[cname] = {k: {"n": sum(v.values()), **dict(v)} for k, v in sorted(d.items())}
    return t


def main():
    rows = []
    for spec in L.USER_SPECS:
        o = opps(spec)
        print(f"{spec:6} opportunities {len(o)}; acts {dict(Counter(r['act'] for r in o))}")
        rows += o
    for b in ("bot1", "bot2"):
        o = opps(b, "world")
        print(f"{b:6} opportunities {len(o)}; acts {dict(Counter(r['act'] for r in o))}")
        rows += o
    L.save("opps.json", rows)
    r2 = {"tables": {}, "outcomes": {}, "bot": {}}
    for g in GROUPS:
        who, grp = g.split("/")
        rs = [r for r in rows if r["who"] == who and r["group"] == grp]
        if not rs:
            continue
        r2["tables"][g] = table(rs)
        # outcome by act, within the near bands (R3's comparison: the same conditions with and without a step away)
        oc = {}
        for band in ("0-30", "30-60", "60-100", "100-150", "all"):
            for side in ("front", "behind", "all"):
                sub = [r for r in rs if (band == "all" or r["band"] == band) and (side == "all" or r["side"] == side)]
                for a in ("step_away", "not step_away"):
                    ss = [r for r in sub if (r["act"] == "step_away") == (a == "step_away")]
                    if ss:
                        oc[f"{band}|{side}|{a}"] = {
                            "n": len(ss), "hit_1.5s": sum(r["hit_1.5s"] for r in ss), "hit_3s": sum(r["hit_3s"] for r in ss),
                            "gap_1s": tl.q([r["gap_1s"] for r in ss]), "gap_2s": tl.q([r["gap_2s"] for r in ss])}
        r2["outcomes"][g] = oc
        sa = [r for r in rs if r["act"] == "step_away"]
        r2.setdefault("step_away", {})[g] = {"n": len(sa), "of": len(rs), "delay": tl.q([r["walk"]["delay"] for r in sa]),
                                             "len": tl.q([r["walk"]["len"] for r in sa]),
                                             "moved_away": tl.q([r["walk"]["moved_away"] for r in sa]),
                                             "next_at_focal": sum(bool(r["next_at_focal"]) for r in sa)}
        if who == "bot":
            r2["bot"][g] = {"chosen": dict(Counter((r.get("bot_chosen") or "none").rsplit(" ", 1)[0] for r in rs)),
                            "offered_backward": sum(any("backward" in o for o in r.get("bot_offered") or []) for r in rs),
                            "by_band": {b: dict(Counter((r.get("bot_chosen") or "none").rsplit(" ", 1)[0]
                                                        for r in rs if r["band"] == b)) for b in L.GAP_BANDS},
                            "hit_1.5s_by_band": {b: [sum(r["hit_1.5s"] for r in rs if r["band"] == b),
                                                     sum(r["band"] == b for r in rs)] for b in L.GAP_BANDS},
                            "gap_1s_by_band": {b: tl.q([r["gap_1s"] for r in rs if r["band"] == b]) for b in L.GAP_BANDS}}
        # the user's: the need-based survival against the uniform one
        if who != "bot":
            r2.setdefault("surv_need_disagree", {})[g] = sum(r["surv_need"] is False for r in rs)
    L.save("r2.json", r2)
    for g, t in r2["tables"].items():
        print(f"\n== {g}")
        for cname in ("band", "side", "is_target", "need_after", "place", "room_behind", "closing"):
            print(f"  {cname}")
            for k, v in t[cname].items():
                n = v["n"]
                print(f"    {k:12} n {n:4}  " + "  ".join(f"{a.replace('cast:', 'c:')} {v.get(a, 0) / n:.2f}"
                                                      for a in ACTS if v.get(a)))


if __name__ == "__main__":
    main()
