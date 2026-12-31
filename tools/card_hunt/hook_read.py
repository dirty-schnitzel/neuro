"""Reads hook_bot.py's bot.json against hook_inject.py's inject.json (one or more pairs) -> the two delays per key event,
classed by what the main thread was doing when the key was injected, and the looks' speed per injection block.

    python tools/card_hunt/hook_read.py OUT.json DIR [DIR ...]      each DIR holds bot.json + inject.json (+ runs/*/ticks.jsonl)

d1 = the hook's `handle` entered - just before SendInput; d2 = the stand-in board's write - just before SendInput (both
perf_counter_ns, one clock across processes). An event the hook never saw = missing. Classes: `idle` (arrangement A), the
startup stretches by name (C: import, maps_init, picture, which, perceiver, warm, `first_looks` = a run's first 30 looks,
`between` = the main thread between those), `looks` (B: after a run's first 30 looks).
"""
import json
import sys
from pathlib import Path

import numpy as np

STARTUP = ("import", "maps_init", "picture", "which", "perceiver", "warm")


def pct(v):
    v = np.asarray(v, float)
    if not len(v):
        return None
    return {"n": int(len(v)), "min": round(float(v.min()), 3), "p50": round(float(np.percentile(v, 50)), 3),
            "p90": round(float(np.percentile(v, 90)), 3), "p99": round(float(np.percentile(v, 99)), 3),
            "max": round(float(v.max()), 3)}


def one(d: Path):
    b = json.loads((d / "bot.json").read_text(encoding="utf-8"))
    inj = json.loads((d / "inject.json").read_text(encoding="utf-8"))
    seen = b["seen"]
    by = {}                                           # match in order: the next seen event with this scan and direction
    j = 0
    for k, (seq, up, t0, t1, n, rate) in enumerate(inj["events"]):
        want = seq % 250 + 1
        for jj in range(j, min(j + 50, len(seen))):
            if seen[jj][2] == want and bool(seen[jj][3]) == bool(up):
                by[k] = seen[jj]
                j = jj + 1
                break
    marks = [m for m in b["marks"] if m[0] in STARTUP]
    looks = {k: np.array(v, dtype=np.int64).reshape(-1, 2) for k, v in b.get("looks", {}).items()}
    run = looks[max(looks, key=lambda k: len(looks[k]))] if looks else np.zeros((0, 2), np.int64)
    first30_end = run[min(29, len(run) - 1), 1] if len(run) else None
    first_start = run[0, 0] if len(run) else None
    gcs = np.array([g[:2] for g in b.get("gcs", [])], dtype=np.int64).reshape(-1, 2)
    rows = []
    for k, (seq, up, t0, t1, n, rate) in enumerate(inj["events"]):
        if b["mode"] == "idle":
            cls = "idle"
        else:
            inside = [m for m in marks if m[1] <= t0 <= m[2]]
            if inside:
                cls = min(inside, key=lambda m: m[2] - m[1])[0]
            elif first_start is not None and t0 >= first_start:
                cls = "first_looks" if t0 <= first30_end else "looks"
            else:
                cls = "between"
        s = by.get(k)
        in_look = bool(len(run) and ((run[:, 0] <= t0) & (t0 <= run[:, 1])).any())
        in_gc = bool(len(gcs) and ((gcs[:, 0] - 1_000_000 <= t0) & (t0 <= gcs[:, 1])).any())
        rows.append({"seq": seq, "up": up, "t": t0, "rate": rate, "cls": cls, "seen": s is not None,
                     "d1": None if s is None else (s[0] - t0) / 1e6, "d2": None if s is None or not s[1] else (s[1] - t0) / 1e6,
                     "send_ms": (t1 - t0) / 1e6, "in_look": in_look, "in_gc": in_gc})
    # the looks' speed per block
    speed = []
    ticks = []
    for f in sorted((d / "runs").glob("*/ticks.jsonl")) if (d / "runs").exists() else []:
        ticks += [json.loads(x)["timings"]["tick_ms"] for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
    ticks = np.array(ticks[:len(run)]) if len(ticks) >= len(run) else None
    for rate, b0, b1 in inj["blocks"]:
        m = (run[:, 0] >= b0) & (run[:, 0] < b1) if len(run) else np.zeros(0, bool)
        if m.sum() < 10:
            continue
        ob = (run[m, 1] - run[m, 0]) / 1e6
        tk = ticks[m] if ticks is not None else ob
        st = run[m, 0]
        gaps = np.diff(st) / 1e6
        speed.append({"rate": rate, "seconds": round((b1 - b0) / 1e9, 1), "looks": int(m.sum()),
                      "looks_per_s": round(float(m.sum() / ((b1 - b0) / 1e9)), 2), "tick_ms": pct(tk),
                      "over_33": int((tk > 33.3).sum()), "observe_ms": pct(ob),
                      "gap_ms": pct(gaps), "gaps_over_40": int((gaps > 40).sum())})
    return b, rows, speed


def main():
    out = Path(sys.argv[1])
    res = {"dirs": {}, "classes": {}, "speed": {}, "outliers": []}
    allrows = []
    for d in map(Path, sys.argv[2:]):
        b, rows, speed = one(d)
        for r in rows:
            r["dir"] = d.name
        allrows += rows
        res["dirs"][d.name] = {"mode": b["mode"], "sent": len(rows), "seen": sum(r["seen"] for r in rows),
                               "hook_saw_total": len(b["seen"]), "lag_max_ms": b["lag_max_ms"], "hook_error": b["hook_error"],
                               "fwd": b["fwd"], "writes": b["writes"], "stream": b.get("stream"),
                               "marks": [[m[0], round((m[2] - m[1]) / 1e6, 1)] for m in b["marks"]],
                               "gc_n": len(b.get("gcs", [])),
                               "gc_max_ms": round(max(((g[1] - g[0]) / 1e6 for g in b.get("gcs", [])), default=0), 2)}
        res["speed"][d.name] = speed
    for cls in sorted({r["cls"] for r in allrows}):
        for rate in sorted({r["rate"] for r in allrows}):
            rr = [r for r in allrows if r["cls"] == cls and r["rate"] == rate]
            if not rr:
                continue
            ok = [r for r in rr if r["seen"]]
            res["classes"][f"{cls}@{rate:g}"] = {
                "sent": len(rr), "missing": len(rr) - len(ok),
                "d1_ms": pct([r["d1"] for r in ok]), "d2_ms": pct([r["d2"] for r in ok if r["d2"] is not None]),
                "write_after_enter_ms": pct([r["d2"] - r["d1"] for r in ok if r["d2"] is not None]),
                "sendinput_returns_ms": pct([r["send_ms"] for r in rr]),
                "d1_in_look": pct([r["d1"] for r in ok if r["in_look"]]),
                "d1_between_looks": pct([r["d1"] for r in ok if not r["in_look"]]),
                "in_gc": sum(r["in_gc"] for r in rr)}
    ok = sorted((r for r in allrows if r["seen"]), key=lambda r: -r["d1"])
    res["outliers"] = [{k: r[k] for k in ("dir", "cls", "rate", "seq", "up", "d1", "d2", "in_look", "in_gc")} for r in ok[:25]]
    res["missing"] = [{k: r[k] for k in ("dir", "cls", "rate", "seq", "up")} for r in allrows if not r["seen"]][:50]
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    for k, v in res["classes"].items():
        print(k, "sent", v["sent"], "missing", v["missing"], "\n  d1", v["d1_ms"], "\n  d2", v["d2_ms"])
    for d, sp in res["speed"].items():
        for s in sp:
            print(d, s["rate"], s["seconds"], s["looks"], s["looks_per_s"], s["tick_ms"], s["over_33"], s["gaps_over_40"])
    for d, v in res["dirs"].items():
        print(d, {k: v[k] for k in ("sent", "seen", "hook_saw_total", "lag_max_ms", "hook_error", "stream", "gc_n", "gc_max_ms")})
        print("  marks", v["marks"])


if __name__ == "__main__":
    main()
