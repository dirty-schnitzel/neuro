"""TOUCHES WITHOUT DAMAGE and MOBS ON US (questions 3 and 7 of the damage measurement), every frame of every source.

OVERLAP (a frame, a mob): a seen mob (live / hit / tentative) whose stand body box (`mob.<kind>.body_box`, at its
tracked feet) holds our feet's x and overlaps HC's box of ours in height (our feet up to 50 px above them). DEPTH =
how far inside: min(our x - box left, box right - our x) in px. Each overlap frame is labelled with the time since the
last hit's ONSET (damage_hits.py's records; a hit without an onset: its HUD time less the source's median lag) and
whether a hit's onset follows within 0.1 s (`hit`). "Safe" = no onset within 0.1 s after it.

    window   the frames 0-4 s after an onset (the no-damage window question): per 0.25 s bin, overlap frames and how
             many were followed by a hit
    outside  overlap frames >= 1.7 s after the last onset (or none before): how many, how many led to a hit, by the
             mob's state (live / hit) and by depth; runs of >= 0.2 s with no hit listed

EPISODES (question 7): while we STAND (3 frames in a row), a run of overlap frames of ONE mob (gaps under 0.1 s
bridged): its length; the mob's x against ours on entry and on exit (entry side; exit `through` = the other side,
`back` = the side it came from, `still on us` at the end); its own speed during (|vx| < 10 px/s = `stopped`), our own
speed (`follows` = it moved our way within 30 px/s of us while we moved >= 40 px/s); `hit_before` = the tracker saw
it in state "hit" in the 20 s before; `hp_hit` = a hit's onset during the episode.

    python tools/brain/damage_hits_touch.py [HITS.json]   -> OUT/touch.json, OUT/touch.txt (+ printed)
"""
import glob
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_hits_lib as L  # noqa: E402

OUTL = []


def pr(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUTL.append(s)


def grp(name):
    return "bot" if L.who(name) == "bot" else f"user {L.char(name)}"


def onsets_of(rows):
    lags = [r["lag"] for r in rows if r["lag"] is not None]
    ml = float(np.median(lags)) if lags else 0.45
    return sorted(r["t_hud"] - (r["lag"] if r["lag"] is not None else ml) for r in rows)


def scan(s, onsets):
    import bisect
    import threat_lib as tl
    top = {}
    frames = []          # (t, mid, kind, state, depth, since, hit_next, place, x, mx, mvx)
    for i in range(s.n):
        x, y = s.me[i]
        if np.isnan(x):
            continue
        t = float(s.T[i])
        j = bisect.bisect_right(onsets, t) - 1
        since = t - onsets[j] if j >= 0 else None
        nxt = onsets[j + 1] - t if j + 1 < len(onsets) else None
        for m in s.mobs[i]:
            if m[5] not in tl.LIVE:
                continue
            k = int(m[1])
            lt, rb = s.geo.box.get(k, (-20.0, 20.0))
            lo, hi = m[2] + lt, m[2] + rb
            if not (lo <= x <= hi):
                continue
            if k not in top:
                b = s.geo.reg.get(f"mob.{k}.body_box")
                top[k] = float(b[1]) if b else -40.0
            if not (y >= m[3] + top[k] and y - 50 <= m[3]):
                continue
            frames.append((t, m[0], k, m[5], float(min(x - lo, hi - x)), since,
                           nxt is not None and nxt <= 0.1, s.place(i), float(x), float(m[2]), i))
    return frames


def episodes(s, frames, onsets):
    """Q7 episodes (the module's text)."""
    by = defaultdict(list)
    for f in frames:
        by[f[1]].append(f)
    hitseen = defaultdict(list)
    for i in range(s.n):
        for m in s.mobs[i]:
            if m[5] == "hit":
                hitseen[m[0]].append(float(s.T[i]))
    out = []
    for mid, fs in by.items():
        run = []
        for f in fs + [None]:
            if f is not None and run and f[0] - run[-1][0] <= 0.1:
                run.append(f)
                continue
            if run:
                st = [r for r in run if r[7] == "stand"]
                if len(st) >= 3:
                    out.append(episode(s, mid, run, onsets, hitseen[mid]))
            run = [f] if f is not None else []
    return [e for e in out if e]


def episode(s, mid, run, onsets, hits_t):
    t0, t1 = run[0][0], run[-1][0]
    i0, i1 = run[0][10], run[-1][10]
    # entry: the mob's side of us just before the run (or at its first frame); exit: just after
    def side_at(i):
        m = L.mob_at(s, i, mid)
        if m is None or np.isnan(s.me[i, 0]):
            return 0
        return 1 if m[2] > s.me[i, 0] else -1
    ent = next((side_at(k) for k in range(i0 - 1, max(0, i0 - 8), -1) if side_at(k)), side_at(i0))
    ex_i = next((k for k in range(i1 + 1, min(s.n, i1 + 8)) if L.mob_at(s, k, mid) is not None), None)
    gone = ex_i is None
    ext = 0 if gone else side_at(ex_i)
    still = i1 >= s.n - 2
    dur = t1 - t0 + 1.0 / s.fps
    mx0, mx1 = run[0][9], run[-1][9]
    mvx = (mx1 - mx0) / dur if dur > 0 else 0.0
    ux = (s.me[i1, 0] - s.me[i0, 0]) / dur if dur > 0 else 0.0
    if gone:
        what = "lost (died or unseen)"
    elif ext == 0:
        what = "still on us"
    elif ext == ent:
        what = "back (left the way it came)"
    else:
        what = "through (left on the other side)"
    if abs(ux) >= 40 and abs(mvx - ux) <= 30:
        move = "follows"
    elif abs(mvx) < 10:
        move = "stopped"
    else:
        move = "walks"
    hb = any(t0 - 20 <= h < t0 for h in hits_t)
    hp = any(t0 - 0.05 <= o <= t1 + 0.05 for o in onsets)
    states = Counter(r[3] for r in run)
    return {"t0": round(t0, 3), "dur": round(dur, 3), "mid": mid, "kind": run[0][2], "entry": ent, "exit": ext,
            "what": what, "mob_vx": round(mvx, 1), "our_vx": round(float(ux), 1), "move": move, "hit_before": hb,
            "hp_hit": hp, "states": dict(states), "depth_max": round(max(r[4] for r in run), 1)}


def main():
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(max(glob.glob(str(L.OUT / "hits*.json")), key=os.path.getmtime))
    d = json.loads(p.read_text(encoding="utf-8"))
    rows_by = defaultdict(list)
    for h in d["hits"]:
        rows_by[h["src"]].append(h)
    names = [s["src"] for s in d["sources"]]
    W = defaultdict(lambda: defaultdict(lambda: [0, 0]))      # group -> bin -> [frames, frames followed by a hit]
    OUTS = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # group -> (state, depth bin) -> [frames, hit]
    EP = defaultdict(list)
    safe_runs = defaultdict(list)
    for nm in names:
        s = L.source(nm)
        ons = onsets_of(rows_by[nm])
        fr = scan(s, ons)
        g = grp(nm)
        for f in fr:
            since = f[5]
            if since is not None and since < 4.0:
                W[g][int(since / 0.25)][0] += 1
                W[g][int(since / 0.25)][1] += f[6]
            if since is None or since >= 1.7:
                db = "<5" if f[4] < 5 else "5-15" if f[4] < 15 else ">=15"
                OUTS[g][(f[3], db)][0] += 1
                OUTS[g][(f[3], db)][1] += f[6]
        # safe runs outside the window: one mob, consecutive frames, no hit following
        cur = None
        for f in sorted(fr):
            ok = (f[5] is None or f[5] >= 1.7) and not f[6]
            if ok and cur and cur["mid"] == f[1] and f[0] - cur["t1"] <= 0.1:
                cur["t1"] = f[0]
                cur["dmax"] = max(cur["dmax"], f[4])
                cur["states"].add(f[3])
                continue
            if cur and cur["t1"] - cur["t0"] >= 0.2:
                safe_runs[g].append((round(cur["t1"] - cur["t0"], 3), nm, round(cur["t0"], 2), cur["mid"],
                                     sorted(cur["states"]), round(cur["dmax"], 1)))
            cur = {"mid": f[1], "t0": f[0], "t1": f[0], "dmax": f[4], "states": {f[3]}} if ok else None
        eps = episodes(s, fr, ons)
        for e in eps:
            e["src"] = nm
        EP[g] += eps
        pr(f"{nm}: overlap frames {len(fr)}, episodes standing {len(eps)}")
    G = ("user JJ2", "user BZ", "bot")
    pr("\n== Q3 overlap frames after an onset, per 0.25 s bin: frames / followed by a hit within 0.1 s")
    for g in G:
        pr(f"   {g:8} " + "  ".join(f"{b * 0.25:.2f}:{W[g][b][0]}/{W[g][b][1]}" for b in range(16)))
    pr("\n== Q3 overlap frames OUTSIDE the window (>= 1.7 s after the last onset): frames / followed by a hit")
    for g in G:
        pr(f"   {g:8} " + "  ".join(f"{k[0]} depth {k[1]}: {v[0]}/{v[1]}" for k, v in sorted(OUTS[g].items())))
        rs = sorted(safe_runs[g], reverse=True)
        pr(f"   {'':8} runs >= 0.2 s with no hit: {len(rs)}; the longest: {rs[:8]}")
    pr("\n== Q7 MOBS ON US while we stand (episodes)")
    for g in G:
        eps = EP[g]
        for hb in (True, False):
            es = [e for e in eps if e["hit_before"] == hb]
            if not es:
                continue
            pr(f"   {g:8} {'hit before' if hb else 'never hit '} n {len(es):4}  length {L.q([e['dur'] for e in es])}")
            pr(f"   {'':8} {'':10} leaves: {dict(Counter(e['what'] for e in es))}")
            pr(f"   {'':8} {'':10} moves: {dict(Counter(e['move'] for e in es))}  hp hit during: "
               f"{sum(e['hp_hit'] for e in es)}  depth max p50 {L.q([e['depth_max'] for e in es])['p50']}")
            lg = sorted(es, key=lambda e: -e["dur"])[:5]
            pr(f"   {'':8} {'':10} longest: {[(e['src'], e['t0'], e['dur'], e['what'], e['move'], e['hp_hit']) for e in lg]}")
    out = L.out_path("touch.json")
    out.write_text(json.dumps({"episodes": {g: EP[g] for g in G}, "safe_runs": {g: safe_runs[g] for g in G},
                               "window": {g: {str(b): v for b, v in W[g].items()} for g in G}},
                              indent=1, default=str), encoding="utf-8")
    t = L.out_path("touch.txt")
    t.write_text("\n".join(OUTL), encoding="utf-8")
    print("->", out, t)


if __name__ == "__main__":
    main()
