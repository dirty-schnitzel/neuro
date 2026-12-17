"""THE TOUCHES THE GAME COUNTED (damage_hits_purple.py's events: a damage number or MISS over us) against the HUD,
our movement and the tracked mobs (questions 3, 6 and 7, and the lag of question 1).

  LAG      a hit event -> the HUD's HP fall (`hud_dt`); a hit event -> damage_hits.py's ONSET (our movement).
  WINDOW   consecutive counted touches (hit or miss) of one source: the gaps, by pair (hit->hit, hit->miss,
           miss->hit, miss->miss); the shortest. Only gaps under 4 s. An event under DUP_S = 0.9 s after the last
           kept one is dropped first (one text read twice when our crop leaves it and comes back: checked by eye) -
           so gaps under 0.9 s cannot be seen by this table. A MISS with no tracked mob within 30 px is `miss?`
           (another player's, `dedupe`) and left out of every table.
  SAFE     a tracked body box over our feet (damage_hits_touch.py's OVERLAP) >= 1.6 s after the last counted touch
           with no counted touch in the next 0.15 s: frames and runs (what the tracker's box says touches but the
           game did not count).
  THROUGH  (question 6) inside (touch, touch + 1.5 s): we crossed a tracked mob's body BY OUR OWN MOVEMENT (our feet
           moved >= 40 px/s the crossing's way over the 0.2 s around it, faster than the mob), after we stood again,
           and the next counted touch came later than the crossing: listed with the keys held.
  EPISODES (question 7) damage_hits_touch.py's standing episodes with the counted touches inside each.

    python tools/brain/damage_hits_events.py [HITS.json] [TOUCH.json]   -> OUT/events.txt, OUT/events.json
"""
import bisect
import glob
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_hits_lib as L  # noqa: E402
import damage_hits_touch as TT  # noqa: E402

OUTL = []
DUP_S = 0.9
MISS_GAP = 30.0


def pr(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUTL.append(s)


def dedupe(s, ev0, cnt=None):
    """The events kept: an event under DUP_S after the last kept one is dropped (one text read twice); a MISS with
    no tracked mob within MISS_GAP px of our feet (feet within 60 px) over [t - 0.15, t] becomes `miss?` (another
    player's MISS next to us: seen by eye on bot-2b1 135.5-137.1, a player standing beside the bot)."""
    ev = []
    for e in ev0:
        if ev and e["t"] - ev[-1]["t"] < DUP_S:
            if cnt is not None:
                cnt["dropped as a second read of one text"] += 1
            continue
        ev.append(dict(e))
    for e in ev:
        if e["kind"] == "miss":
            tc = L.toucher(s, e["t"], look=0.15)
            if tc is None or tc[0] > MISS_GAP:
                e["kind"] = "miss?"
    return ev


def newest(pat):
    return Path(max(glob.glob(str(L.OUT / pat)), key=os.path.getmtime))


def purple(name):
    fs = sorted(glob.glob(str(L.OUT / f"purple_{name}*.json")), key=os.path.getmtime)
    return json.loads(Path(fs[-1]).read_text(encoding="utf-8")) if fs else None


def main():
    hp = Path(sys.argv[1]) if len(sys.argv) > 1 else newest("hits*.json")
    tp = Path(sys.argv[2]) if len(sys.argv) > 2 else newest("touch*.json")
    d = json.loads(hp.read_text(encoding="utf-8"))
    touch = json.loads(tp.read_text(encoding="utf-8"))
    rows_by = defaultdict(list)
    for h in d["hits"]:
        rows_by[h["src"]].append(h)
    G = ("user JJ2", "user BZ", "bot")
    lag_hud, lag_on = defaultdict(list), defaultdict(list)
    gaps = defaultdict(lambda: defaultdict(list))
    cnt = defaultdict(Counter)
    safe = defaultdict(lambda: [0, 0])
    safe_runs = defaultdict(list)
    thr = defaultdict(list)
    ev_by = {}
    for s_meta in d["sources"]:
        nm = s_meta["src"]
        P = purple(nm)
        if P is None:
            pr(f"{nm}: no purple file")
            continue
        g = TT.grp(nm)
        ev0 = sorted(P["events"], key=lambda e: e["t"])
        # one text read twice: our crop moves off a text that stays in its place (a jump) and back onto it - an
        # event under DUP_S after the last kept one is dropped (seen by eye on JJ2-close 8.19 and 255.94)
        ev = dedupe(L.source(nm), ev0, cnt[g])
        ev_by[nm] = ev
        for e in ev:
            cnt[g][e["kind"]] += 1
        cnt[g]["HUD hits without an event"] += len(P["hits_without_event"])
        cnt[g]["frames"] += P["frames"]
        cnt[g]["frames unread"] += P["frames_unread"]
        for e in ev:
            if e["kind"] == "hit":
                lag_hud[g].append(e["hud_dt"])
                r = next((h for h in rows_by[nm] if abs(h["t_hud"] - (e["t"] + e["hud_dt"])) < 0.02), None)
                if r is not None and r["onset"] is not None:
                    lag_on[g].append(round(r["onset"]["t"] - e["t"], 3))
        cm = [e for e in ev if e["kind"] in ("hit", "miss")]
        for a, b in zip(cm, cm[1:]):
            dt = b["t"] - a["t"]
            if dt < 4.0:
                gaps[g][f"{a['kind']}->{b['kind']}"].append(round(dt, 3))
        # SAFE overlaps and THROUGH need the frames
        s = L.source(nm)
        ct = [e["t"] for e in cm]
        fr = TT.scan(s, ct)
        cur = None
        for f in fr:
            t = f[0]
            j = bisect.bisect_right(ct, t) - 1
            since = t - ct[j] if j >= 0 else 99.0
            nxt = ct[j + 1] - t if j + 1 < len(ct) else 99.0
            if since >= 1.6 and nxt > 0.15:
                safe[g][0] += 1
                if cur and cur["mid"] == f[1] and t - cur["t1"] <= 0.1:
                    cur["t1"] = t
                    cur["d"] = max(cur["d"], f[4])
                    cur["st"].add(f[3])
                else:
                    if cur and cur["t1"] - cur["t0"] >= 0.3:
                        safe_runs[g].append((round(cur["t1"] - cur["t0"], 3), nm, round(cur["t0"], 2), cur["mid"],
                                             sorted(cur["st"]), round(cur["d"], 1)))
                    cur = {"mid": f[1], "t0": t, "t1": t, "d": f[4], "st": {f[3]}}
            elif since >= 1.6:
                safe[g][1] += 1
        if cur and cur["t1"] - cur["t0"] >= 0.3:
            safe_runs[g].append((round(cur["t1"] - cur["t0"], 3), nm, round(cur["t0"], 2), cur["mid"],
                                 sorted(cur["st"]), round(cur["d"], 1)))
        # THROUGH
        import threat_lib as tl
        for k, e in enumerate(cm):
            t0 = e["t"]
            t1 = min(t0 + 1.5, cm[k + 1]["t"] if k + 1 < len(cm) else t0 + 1.5)
            # stood again: 3 frames standing after the event
            i = s.at(t0)
            stand_t = None
            run = 0
            for kk in range(i, s.at(t0 + 1.5) + 1):
                run = run + 1 if s.place(kk) == "stand" else 0
                if run >= 3 and s.T[kk] - t0 > 0.15:
                    stand_t = float(s.T[kk - 2])
                    break
            if stand_t is None:
                continue
            sides = {}
            for kk in range(s.at(stand_t), s.at(t1) + 1):
                x, y = s.me[kk]
                if np.isnan(x):
                    continue
                for m in s.mobs[kk]:
                    if m[5] not in tl.LIVE or abs(m[3] - y) > L.TOUCH_DY:
                        continue
                    lt, rb = s.geo.box.get(int(m[1]), (-20.0, 20.0))
                    sd = -1 if x < m[2] + lt else 1 if x > m[2] + rb else 0
                    if sd == 0:
                        continue
                    prev = sides.get(m[0])
                    sides[m[0]] = (sd, kk)
                    if prev is None or prev[0] == sd:
                        continue
                    # crossed: from prev[1] to kk; ours and the mob's speed over it
                    a, b = prev[1], kk
                    dt = max(s.T[b] - s.T[a], 1e-3)
                    ux = (s.me[b, 0] - s.me[a, 0]) / dt
                    ma = L.mob_at(s, a, m[0])
                    mvx = 0.0 if ma is None else (m[2] - ma[2]) / dt
                    way = sd                     # we ended on this side of it: we moved this way relative to it
                    own = ux * way >= 40 and abs(ux) > abs(mvx)
                    keys = s.held(float(s.T[a]), ["left", "right"] + s.roles["jump"])
                    thr[g].append({"src": nm, "touch_t": t0, "touch": e["kind"], "cross_dt": round(float(s.T[b]) - t0, 3),
                                   "stand_dt": round(stand_t - t0, 3), "next_touch_dt": round(t1 - t0, 3)
                                   if k + 1 < len(cm) and cm[k + 1]["t"] <= t0 + 1.5 else None,
                                   "us_vx": round(float(ux), 1), "mob_vx": round(float(mvx), 1), "own": bool(own),
                                   "cross_s": round(float(dt), 3), "keys": keys, "mid": m[0], "kind": int(m[1]),
                                   "place": s.place(b)})
        pr(f"{nm}: events {dict(Counter(e['kind'] for e in ev))}")
    pr("\n== COUNTS")
    for g in G:
        pr(f"   {g:8} {dict(cnt[g])}")
    pr("\n== LAG: a hit's damage number -> the HUD's HP fall, and -> our movement's onset (+ = after the number)")
    for g in G:
        pr(f"   {g:8} HUD   {TT.L.q(lag_hud[g])}")
        pr(f"   {'':8} onset {TT.L.q(lag_on[g])}")
    pr("\n== Q3 WINDOW: gaps between counted touches (hit or MISS) under 4 s")
    for g in G:
        allg = [x for v in gaps[g].values() for x in v]
        pr(f"   {g:8} all {TT.L.q(allg)}; the 12 shortest {sorted(allg)[:12]}")
        for k, v in sorted(gaps[g].items()):
            pr(f"   {'':8} {k:11} {TT.L.q(v)}")
        hist = Counter(round(x * 20) / 20 for x in allg if x < 2.5)
        pr(f"   {'':8} histogram (0.05 s bins, < 2.5 s): {sorted(hist.items())}")
    pr("\n== Q3 SAFE: tracked overlap frames >= 1.6 s after the last counted touch: with no touch in 0.15 s / with one")
    for g in G:
        pr(f"   {g:8} {safe[g][0]} / {safe[g][1]}; runs >= 0.3 s with no counted touch: {len(safe_runs[g])}; longest "
           f"{sorted(safe_runs[g], reverse=True)[:6]}")
    pr("\n== Q6 THROUGH a mob by our own movement inside (touch, touch + 1.5 s), after standing again")
    for g in G:
        own = [x for x in thr[g] if x["own"]]
        pr(f"   {g:8} crossings after standing {len(thr[g])}; by our own movement {len(own)}; "
           f"of them with a counted touch later in the 1.5 s: {sum(1 for x in own if x['next_touch_dt'] is not None)}")
        for x in own:
            pr(f"      {x['src']:11} touch {x['touch_t']:9} ({x['touch']}) stood +{x['stand_dt']} crossed +{x['cross_dt']} "
               f"in {x['cross_s']} s us {x['us_vx']} mob {x['mob_vx']} keys {x['keys']} place {x['place']} "
               f"next touch {x['next_touch_dt']}")
    pr("\n== Q7 EPISODES (standing, one mob's box over our feet): counted touches inside")
    for g in G:
        eps = touch["episodes"][g]
        for e in eps:
            ev = ev_by.get(e["src"], [])
            e["touches"] = Counter(x["kind"] for x in ev if e["t0"] - 0.05 <= x["t"] <= e["t0"] + e["dur"])
        for hb in (True, False):
            es = [e for e in eps if e["hit_before"] == hb]
            if not es:
                continue
            k = Counter()
            for e in es:
                k["hit"] += e["touches"].get("hit", 0) > 0
                k["miss only"] += e["touches"].get("hit", 0) == 0 and e["touches"].get("miss", 0) > 0
                k["none"] += not e["touches"].get("hit") and not e["touches"].get("miss")
            lo = [e["dur"] for e in es if e["dur"] >= 1.6]
            pr(f"   {g:8} {'hit before' if hb else 'never hit '} n {len(es)}: with a counted hit {k['hit']}, a MISS "
               f"only {k['miss only']}, none {k['none']}; episodes >= 1.6 s {len(lo)}, of them with no counted touch "
               f"{sum(1 for e in es if e['dur'] >= 1.6 and not e['touches'])}")
    out = L.out_path("events.txt")
    out.write_text("\n".join(OUTL), encoding="utf-8")
    j = L.out_path("events.json")
    j.write_text(json.dumps({"through": thr, "safe_runs": safe_runs, "gaps": gaps}, indent=1, default=str),
                 encoding="utf-8")
    print("->", out, j)


if __name__ == "__main__":
    main()
