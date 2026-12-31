"""PLAN-utility 2b-2 offline, item 10 (`punch`): THE BOT'S CASTS FROM THE GROUND in its live runs on Perion Street
Corner - punch or throw, and where every mob near us was at the key - to check the rule found on the user's recordings
(b2_punch_user.py, b2_punch_rules.py) on cases that were not used to find it. Reads only; no GPU.

    python tools/brain/b2_punch_bot.py      -> OUT/bot_casts.json (one row a cast from the ground), the no-MP rows printed

RUNS: utility_step2a, utility_step2b, utility_step2b1, damage_d4, damage_d6 (each `ticks.jsonl` holds the tracker's
  us and mobs: close_bot.Ticks). A CAST FROM THE GROUND: an attack (`space`) key-down with the tracker's place "stand"
  on the tick at the key, and no jump (`shift`) key-down in the 0.35 s before it - or one after which every tick from
  -0.05 to +0.15 s is still "stand" ("no take-off"); a shift key-down 0-0.30 s AFTER it = "chord". The held re-casts: the
  run-analyst's casts.json rows with `held` / `by_hold` (t = its time).
OUTCOME: throw = the HUD's MP falls 6..12 within 0.45 s (the largest fall against the value 0.02 s before the key);
  nomp = no such fall (a punch, or a key swallowed by a swing: `since` = the time since the last MP cast-step).
GEOMETRY at the key (the tick at t) and at the release (t + 0.125): b2_punch_user.py's (facing = the last left / right
  key-down of keys.jsonl; the bodies from the registry; OUR_HALF 15).
"""
import bisect
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402
from close_bot import Ticks  # noqa: E402
from b2_punch_user import OUT, OUR_HALF, NAMES, LAG  # noqa: E402

RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
NAMES_RUNS = ("utility_step2a", "utility_step2b", "utility_step2b1", "damage_d4", "damage_d6")
LIVE = ("live", "hit", "tentative")


def geometry(tk, reg, i, f):
    x, y = tk.me[i]
    if np.isnan(x):
        return None
    ms = []
    for m in tk.mobs[i]:
        if m[4] not in LIVE or abs(m[2] - x) > 250:
            continue
        b = L.body(reg, m[1])
        lo, hi = sorted(((m[2] + b[0] - x) * f, (m[2] + b[2] - x) * f))
        ov = max(0.0, min(m[2] + b[2], x + OUR_HALF) - max(m[2] + b[0], x - OUR_HALF))
        ms.append({"id": int(m[0]), "kid": int(m[1]), "kind": NAMES.get(int(m[1]), str(m[1])),
                   "cx": round(float((m[2] - x) * f), 1), "near": round(float(lo), 1), "far": round(float(hi), 1),
                   "overlap": round(float(ov), 1), "dy": round(float(m[3] - y), 1), "w": round(b[2] - b[0], 1),
                   "state": m[4]})
    ms.sort(key=lambda z: abs(z["cx"]))
    return ms


def mp_fall(tk, t, win=0.45):
    i0 = tk.at(t - 0.02)
    v0 = tk.mp[i0]
    if v0 is None:
        return None
    best = None
    j = i0
    while j + 1 < tk.n and tk.T[j + 1] <= t + win:
        j += 1
        v = tk.mp[j]
        if v is not None and v0 - v >= 6 and (best is None or v0 - v > best[0]):
            best = (v0 - v, round(float(tk.T[j] - t), 3))
            if best[0] >= 6:
                break
    return best


def main():
    L.patch()
    reg = L.registry()
    rows = []
    for name in NAMES_RUNS:
        d = RUNS / name
        tk = Ticks(d)
        keys = [json.loads(s) for s in open(d / "keys.jsonl", encoding="utf-8")]
        downs = [e["t"] for e in keys if e["key"] == "space" and e["down"]]
        jd = sorted(e["t"] for e in keys if e["key"] == "shift" and e["down"])
        W = sorted((e["t"], e["key"]) for e in keys if e["key"] in ("left", "right") and e["down"])
        wt = [w[0] for w in W]
        cj = json.loads((d / "analyst" / "casts.json").read_text(encoding="utf-8"))
        casts = cj["casts"] if isinstance(cj, dict) else cj
        held = [float(c["t"]) for c in casts if c.get("held") or c.get("by_hold")]
        steps = [float(tk.T[i]) for i in range(1, tk.n) if tk.mp[i] is not None and tk.mp[i - 1] is not None
                 and 6 <= tk.mp[i - 1] - tk.mp[i] <= 12]
        items = sorted([(t, "key") for t in downs] + [(t, "held") for t in held if not any(abs(t - k) < 0.02
                                                                                       for k in downs)])
        for t, how in items:
            i = tk.at(t)
            if tk.place[i] != "stand":
                continue
            j = bisect.bisect_left(jd, t - 0.35)
            tj = jd[j] if j < len(jd) and jd[j] <= t + 0.30 else None
            if how == "held":
                kind = "held"
            elif tj is None:
                kind = "ground"
            elif tj > t:
                kind = "chord"
            elif all(tk.place[k] == "stand" for k in range(tk.at(t - 0.05), tk.at(t + 0.15) + 1)):
                kind = "no take-off"                       # (one tick "air" around the key: an air cast, left out)
            else:
                continue
            k = bisect.bisect_right(wt, t) - 1
            f = (1 if W[k][1] == "right" else -1) if k >= 0 else 1
            st = mp_fall(tk, t)
            prev = [s for s in steps if s < t - 0.02]
            g = geometry(tk, reg, i, f)
            if g is None:
                continue
            ir = tk.at(t + LAG)
            rows.append({"run": name, "t": round(t, 3), "kind": kind, "how": how, "f": f,
                         "us": [float(tk.me[i, 0]), float(tk.me[i, 1])], "mp_step": list(st) if st else None,
                         "outcome": "throw" if st else "nomp", "since_step": round(t - prev[-1], 3) if prev else None,
                         "tj": round(tj - t, 3) if tj is not None else None, "key": g,
                         "rel": geometry(tk, reg, ir, f) or []})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bot_casts.json").write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8")
    from collections import Counter
    for name in NAMES_RUNS:
        rs = [r for r in rows if r["run"] == name]
        print(name, len(rs), dict(Counter((r["kind"], r["outcome"]) for r in rs)))
    print("\nno MP step:")
    for r in rows:
        if r["outcome"] == "nomp":
            ms = [(m["kind"], m["cx"], m["near"], m["far"], m["overlap"], m["dy"]) for m in r["key"]
                  if abs(m["dy"]) <= 80][:2]
            print(f"  {r['run']:16s} {r['t']:8.2f} {r['kind']:11s} since {r['since_step']} tj {r['tj']} f {r['f']:+d} {ms}")


if __name__ == "__main__":
    main()
