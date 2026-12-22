"""Measurement E (bot), step 7: how late brain v2 sees a landing, where the bad links end, which links hold the
in-range rope misses.

  late landing: from the first tick of the last still stretch (y within 2 px of where we ended) to the first tick
  SelfTracker calls ground, per jump / drop / fall that worked.
Run: python tools/nav/mv_ebot_late.py GROUP     -> <OUT>/late_<group>.json
"""
import collections
import json
import pickle
import sys

import mv_ebot_lib as L
from mv_ebot_lib import SRC, ST, T, Y, q


def main():
    grp = sys.argv[1]
    rows = pickle.loads((L.OUT / f"rows_{grp}.pkl").read_bytes())
    late, dt = [], []
    for r in rows[:40]:
        tk = L.load(r["run"])["ticks"]
        ts = [k[T] for k in tk]
        import bisect
        for m in r["moves"]:
            if not m["ok"] or m["kind"] not in ("jump", "drop", "fall") or not m.get("t_land") or m["knock"]:
                continue
            i = bisect.bisect_left(ts, m["t_land"])
            if tk[i][ST] != "g" or tk[i][SRC] != "tag":
                continue
            j = i
            while j > 0 and abs(tk[j - 1][Y] - tk[i][Y]) <= 2 and tk[j - 1][ST] == "a":
                j -= 1
            late.append(ts[i] - ts[j])
        dt.append((ts[-1] - ts[0]) / len(ts))
    ends = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    for r in rows:
        for m in r["moves"]:
            if m["link"] and not m["cut"] and (m["t_off"] is not None or m["kind"] in ("exit", "descend")):
                k = (r["map"],) + tuple(m["link"])
                ends[k][m["end_node"]] += 1
                tot[k] += 1
    bad = {str(k): dict(v.most_common(4)) for k, v in ends.items() if tot[k] >= 10 and v[k[3]] / tot[k] < 0.5}
    full = [m for r in rows for m in r["moves"] if m["link"] and not m["cut"]]
    out = {"seen late (s)": q(late), "tick (s)": q(dt, 3), "bad links end on": bad,
           "all link moves": [len(full), sum(m["ok"] for m in full), round(sum(m["ok"] for m in full) / len(full), 3)],
           "bad links' share of the failures": round(sum(1 for r in rows for m in r["moves"] if m["link"] and not m["cut"] and not m["ok"]
                                                         and str((r["map"],) + tuple(m["link"])) in bad)
                                                     / max(1, sum(not m["ok"] for m in full)), 3)}
    (L.OUT / f"late_{grp}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
