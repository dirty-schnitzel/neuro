"""PLAN-utility 2b-2, the offline pass, item 10 (`punch`): THE PUNCH ZONE AGAINST THE GAME - every Lucky Seven cast
FROM THE GROUND in the user's two recordings, was it a punch or a throw, and where every mob near us was at the key.
Reads only (kept replays, keys, 2b-1's casts.json); no GPU, no video. Nothing in neuro/ is changed.

    python tools/brain/b2_punch_user.py      -> OUT/user_casts.json (one row a cast), a short count printed

CAPTURES: U13 = 20261213_101643_2#0 (2b-1's close-cast recording, made for this: its OUTCOME is 2b-1's, read off the
  frames by close_casts.py - punch = no MP step and a red number 0.34-0.38 s after the key; throw = the MP step (hit or
  "over"); nothing-np = no MP step, nothing drawn), and JJ2 = 20261210_001917_1#0 (JenkinsJob2 farming, 16.6 min; no
  frames read: throw = an MP step of 6..10 within 0.45 s; no step = "nomp" - a punch, or a key the swing swallowed:
  `since` = the time since the last cast's MP step, < SWING s = inside the swing).
A CAST FROM THE GROUND (close_casts.py's kinds): the attack (Lucky Seven) key-down with our place "stand" at it, and
  no jump key-down 0.35 s before it - or one whose feet never rose 12 px ("jump no take-off"); the jump key 0.01-0.30 s
  AFTER the attack key = "chord" (the game decides at the attack key, from the ground). U13's held re-casts: 2b-1's
  (events.py, all with an MP step). JJ2's held re-casts: an MP step of the cost while the attack key is held and no
  attack key-down in the 0.45 s before it (t = the step - LAG_MP); a held punch spends no MP and is not seen here.
THE GEOMETRY, at the key-down frame (`key`) and at the release = t + 0.125 (`rel`), for every live / hit / tentative
  mob within 250 px: facing f = the side of the last left / right key-down before t (the keys; the tracker's own
  `facing` is the same rule); cx = its centre in front (+) / behind (-); its body = x + the kind's registry body box,
  near / far = its edges' distance in front of OUR x (signed, near < far); overlap = the width shared with our body
  [x - OUR_HALF, x + OUR_HALF] (OUR_HALF 15 px, close_casts.py's; no registry value exists for our body); dy = its
  feet - ours (+ below us); kind, width.
"""
import bisect
import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402

U13, JJ2 = "20261213_101643_2#0", "20261210_001917_1#0"
OUT = L.corpus_root() / "work" / "utility-plan" / "step2b2" / "offline" / "punch"
LAG, OUR_HALF, NEAR = 0.125, 15.0, 250.0
LAG_MP, SWING = 0.13, 0.80
LIVE = ("live", "hit", "tentative")
NAMES = {6: "Stump", 11: "Dark Stump", 5: "Red Snail", 2: "Snail", 3: "Blue Snail"}


def geometry(cp, reg, i, x, y, f):
    ms = []
    for m in cp.mobs[i]:
        if m[5] not in LIVE or abs(m[2] - x) > NEAR:
            continue
        b = L.body(reg, m[1])
        lo, hi = sorted(((m[2] + b[0] - x) * f, (m[2] + b[2] - x) * f))
        ov = max(0.0, min(m[2] + b[2], x + OUR_HALF) - max(m[2] + b[0], x - OUR_HALF))
        ms.append({"id": int(m[0]), "kid": int(m[1]), "kind": NAMES.get(int(m[1]), str(m[1])),
                   "cx": round(float((m[2] - x) * f), 1), "near": round(float(lo), 1), "far": round(float(hi), 1),
                   "overlap": round(float(ov), 1), "dy": round(float(m[3] - y), 1), "w": round(b[2] - b[0], 1),
                   "state": m[5]})
    ms.sort(key=lambda z: abs(z["cx"]))
    return ms


def us_at(cp, t, win=0.12):
    i = cp.at(t)
    for d in range(0, 12):
        for k in (i - d, i + d):
            if 0 <= k < cp.n and abs(cp.T[k] - t) <= win and not np.isnan(cp.me[k, 0]):
                return k, float(cp.me[k, 0]), float(cp.me[k, 1])
    return i, None, None


def rows_of(cap, outcomes=None):
    from capload import Cap
    cp = Cap(cap)
    reg = L.registry()
    roles = cp.profile.roles()
    att = next(s.key for s in cp.profile.skills if s.name == "Lucky Seven")
    jump_k = roles["jump"]
    downs = sorted(e["t"] for e in cp.keys if e["key"] == att and e["down"])
    jd = sorted(e["t"] for e in cp.keys if e["key"] == jump_k and e["down"])
    W = sorted((e["t"], e["key"]) for e in cp.keys if e["key"] in ("left", "right") and e["down"])
    wt = [w[0] for w in W]
    # every MP cast-step (6..10) of the capture
    steps = []
    for i in range(1, cp.n):
        a, b = cp.mp[i - 1], cp.mp[i]
        if a is not None and b is not None and 6 <= a - b <= 10:
            steps.append(float(cp.T[i]))

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][1] == "right" else -1) if j >= 0 else 0

    items = [(t, "key") for t in downs]
    if outcomes is not None:
        items += [(t, "held") for t, o in outcomes.items() if o["kind"] == "held"]
    else:
        for s in steps:
            if cp.held(s - 0.05, att) and not any(0 <= s - d <= 0.45 for d in downs):
                items.append((s - LAG_MP, "held"))
    items.sort()
    rows = []
    for t, how in items:
        i0, x0, y0 = us_at(cp, t)
        if x0 is None or cp.place[i0] != cp.STAND:
            continue
        j = bisect.bisect_left(jd, t - 0.35)
        tj = jd[j] if j < len(jd) and jd[j] <= t + 0.30 else None
        kind = "held" if how == "held" else "ground" if tj is None else "chord" if tj > t else None
        if kind is None:
            rise = 0.0
            ia, xa, ya = us_at(cp, tj)
            k = cp.at(tj)
            while k < cp.n and cp.T[k] <= tj + 0.4:
                if ya is not None and not np.isnan(cp.me[k, 1]):
                    rise = max(rise, ya - cp.me[k, 1])
                k += 1
            if ya is not None and rise >= 12:
                continue                                   # a jump-shot: not a cast from the ground
            kind = "no take-off"
        f = facing(t)
        if f == 0:
            continue
        st = cp.step(cp.mp, t, 0.45, -1)
        mp = bool(st and 6 <= st[0] <= 10)
        prev = [s for s in steps if s < t - 0.02]
        since = round(t - prev[-1], 3) if prev else None
        r = {"cap": cap, "t": round(t, 4), "kind": kind, "f": f, "us": [x0, y0], "mp_step": list(st) if st else None,
             "mp": mp, "since_step": since, "tj": round(tj - t, 3) if tj is not None else None,
             "dirs_held": list(cp.held_set(t))}
        if outcomes is not None:
            o = outcomes.get(round(t, 4))
            r["outcome"] = {"hit": "throw", "over": "throw", "miss": "throw", "punch": "punch",
                            "nothing-np": "nothing", "punch-miss": "punch"}[o["outcome"]] if o else None
            r["outcome_2b1"] = o["outcome"] if o else None
        else:
            r["outcome"] = "throw" if mp else "nomp"
        r["key"] = geometry(cp, reg, i0, x0, y0, f)
        ir, xr, yr = us_at(cp, t + LAG)
        r["rel"] = geometry(cp, reg, ir, xr, yr, f) if xr is not None else []
        rows.append(r)
    return rows


def main():
    L.patch()
    c = json.loads((L.OUT / "casts.json").read_text(encoding="utf-8"))["casts"]
    out13 = {round(r["t"], 4): r for r in c}
    rows = rows_of(U13, out13)
    os.environ.pop("BRAIN_NOCACHE", None)              # JJ2's compact arrays are cached (amend/cache)
    rows += rows_of(JJ2)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "user_casts.json").write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8")
    for cap in (U13, JJ2):
        rs = [r for r in rows if r["cap"] == cap]
        print(cap, len(rs), Counter((r["kind"], r["outcome"]) for r in rs))
        near = [r for r in rs if any(abs(m["cx"]) <= 120 and abs(m["dy"]) <= 60 for m in r["key"])]
        print("  a mob within 120 px (|dy| <= 60):", len(near), Counter(r["outcome"] for r in near))


if __name__ == "__main__":
    main()
