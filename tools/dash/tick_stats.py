"""Tick record statistics for the dashboard plan (read only).

usage: python tick_stats.py RUN_DIR [RUN_DIR ...] --out JSON
Per run: bytes per ticks.jsonl line (p50/p99/max), ticks per second (obs.t), the
size of each top-level field and of the sub-fields of timings / facts, the share
of ticks with a utility choice, log.txt lines per minute.
"""
import json, sys, os, re
import numpy as np


def pct(a):
    a = np.asarray(a, float)
    if not len(a):
        return None
    return {"n": int(len(a)), "min": float(a.min()), "p50": float(np.percentile(a, 50)),
            "mean": round(float(a.mean()), 2), "p99": float(np.percentile(a, 99)), "max": float(a.max())}


def size(v):
    return len(json.dumps(v))


def run(d):
    path = os.path.join(d, "ticks.jsonl")
    lines, ts, keys = [], [], {}
    sub = {}
    n_choice = 0
    n_mobs, n_drops = [], []
    with open(path, "rb") as f:
        for raw in f:
            lines.append(len(raw))
            r = json.loads(raw)
            obs = r.get("obs") or {}
            if obs.get("t") is not None:
                ts.append(obs["t"])
            for k, v in r.items():
                keys.setdefault(k, []).append(size(v))
            for top in ("timings", "facts", "obs"):
                for k, v in (r.get(top) or {}).items():
                    sub.setdefault(f"{top}.{k}", []).append(size(v))
            u = (r.get("timings") or {}).get("u") or {}
            for k, v in u.items():
                sub.setdefault(f"timings.u.{k}", []).append(size(v))
            if u.get("choices"):
                n_choice += 1
            n_mobs.append(len(obs.get("mobs") or []))
            n_drops.append(len((r.get("facts") or {}).get("drops") or []))
    ts = np.asarray(ts)
    dt = np.diff(ts) if len(ts) > 1 else np.array([])
    logp = os.path.join(d, "log.txt")
    log_t = []
    with open(logp, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"\s*(\d+\.\d+)s ", line)
            if m:
                log_t.append(float(m.group(1)))
    span_min = (log_t[-1] - log_t[0]) / 60 if len(log_t) > 1 else None
    return {
        "run": d, "ticks": len(lines), "file_bytes": os.path.getsize(path),
        "bytes_per_line": pct(lines),
        "secs": float(ts[-1] - ts[0]) if len(ts) else None,
        "ticks_per_s": float((len(ts) - 1) / (ts[-1] - ts[0])) if len(ts) > 1 else None,
        "dt_ms": pct(dt * 1000),
        "top_fields_bytes": {k: pct(v) for k, v in keys.items()},
        "sub_fields_bytes": {k: pct(v) for k, v in sorted(sub.items(), key=lambda kv: -np.mean(kv[1]))},
        "ticks_with_choice": n_choice,
        "mobs_per_tick": pct(n_mobs), "drops_per_tick": pct(n_drops),
        "log_lines": len(log_t), "log_minutes": span_min,
        "log_lines_per_min": len(log_t) / span_min if span_min else None,
    }


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args[args.index("--out") + 1]
    dirs = [a for a in args if a != "--out" and a != out]
    res = [run(d) for d in dirs]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    for r in res:
        print(r["run"], r["ticks"], "ticks", round(r["secs"] or 0, 1), "s", round(r["ticks_per_s"] or 0, 2), "/s")
        print("  line bytes", r["bytes_per_line"])
        print("  dt ms", r["dt_ms"])
        print("  top", {k: (v["p50"], v["max"]) for k, v in r["top_fields_bytes"].items()})
        print("  sub (top 25 by mean)", [(k, v["mean"], v["max"]) for k, v in list(r["sub_fields_bytes"].items())[:25]])
        print("  choice ticks", r["ticks_with_choice"], "mobs", r["mobs_per_tick"], "drops", r["drops_per_tick"])
        print("  log", r["log_lines"], "lines", r["log_minutes"], "min", r["log_lines_per_min"], "/min")
