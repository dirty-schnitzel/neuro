"""What json.dumps of a tick record costs (the recorder does it on the hunt loop's thread), and the size of a slim
dashboard snapshot (read only, CPU). usage: python dump_cost.py TICKS_JSONL [N]"""
import json, sys, time, pickle
import numpy as np

path, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2000
recs = []
with open(path, encoding="utf-8") as f:
    for i, line in enumerate(f):
        if i % 9 == 0:
            recs.append(json.loads(line))
        if len(recs) >= n:
            break
ms, slim_b, pk_b = [], [], []
for r in recs:
    t = time.perf_counter()
    json.dumps(r, default=str)
    ms.append(1000 * (time.perf_counter() - t))
    u = (r.get("timings") or {}).get("u") or {}
    slim = {"t": r["obs"]["t"], "cam": r["obs"].get("scene_cam"), "me": r["obs"].get("me_map"),
            "hp": [r["obs"].get("hp_now"), r["obs"].get("hp_max")], "mp": [r["obs"].get("mp_now"), r["obs"].get("mp_max")],
            "track": (r.get("timings") or {}).get("track"), "u": u, "held": (r.get("timings") or {}).get("held"),
            "mode": r.get("mode")}
    slim_b.append(len(json.dumps(slim, separators=(",", ":"))))
    pk_b.append(len(pickle.dumps(slim, protocol=5)))
q = lambda a: {"n": len(a), "min": round(min(a), 4), "p50": round(float(np.median(a)), 4),
               "p99": round(float(np.percentile(a, 99)), 4), "max": round(max(a), 4)}
print("json.dumps of a full tick record, ms:", q(ms))
print("slim snapshot (obs basics + track + u + held), compact JSON bytes:", q(slim_b))
print("same, pickle bytes:", q(pk_b))
