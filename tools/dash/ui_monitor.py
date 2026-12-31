"""CPU / memory sampler for the dashboard drawing tests (runs in the throwaway venv that has psutil).

    python ui_monitor.py OUT.json SECONDS GROUP=PID[,PID...] | GROUP=@PID (no children) | GROUP=~CMDLINE_PART

Every second, for each group: the CPU % (100 = one logical core; psutil's cpu_percent) and memory (working set
'rss' and private bytes 'private', MB) summed over the PIDs and ALL their descendants (re-scanned each second, so
Edge's renderer / GPU processes are counted as they appear). Also dwm.exe and the whole machine's CPU (% of all
logical cores). Writes per-second rows + a summary.
"""
import json
import sys
import time

import numpy as np
import psutil


def tree(spec):
    out = {}
    if isinstance(spec, str) and spec.startswith("~"):            # every process whose command line holds it
        for p in psutil.process_iter(["cmdline"]):
            try:
                cl = p.info["cmdline"] or []
                if cl and "msedge" in cl[0].lower() and spec[1:] in " ".join(cl):   # never the monitor itself
                    out[p.pid] = p
            except psutil.Error:
                pass
        return out
    if isinstance(spec, str) and spec.startswith("@"):            # this one process only
        p = psutil.Process(int(spec[1:]))
        return {p.pid: p}
    for pid in spec:
        try:
            p = psutil.Process(pid)
        except psutil.NoSuchProcess:
            continue
        out[p.pid] = p
        for c in p.children(recursive=True):
            out[c.pid] = c
    return out


def main():
    path, seconds = sys.argv[1], float(sys.argv[2])
    groups = {}
    for a in sys.argv[3:]:
        k, v = a.split("=")
        groups[k] = v if v[0] in "~@" else [int(x) for x in v.split(",")]
    dwm = [p for p in psutil.process_iter(["name"]) if p.info["name"] == "dwm.exe"]
    groups_procs = {}
    known = {}
    psutil.cpu_percent(None)
    for p in dwm:
        p.cpu_percent(None)
    rows = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        # prime new processes
        for g, pids in groups.items():
            for pid, p in tree(pids).items():
                if pid not in known:
                    try:
                        p.cpu_percent(None)
                    except psutil.Error:
                        continue
                    known[pid] = p
        time.sleep(1.0)
        row = {"t": round(time.time() - t0, 2), "machine_pct": psutil.cpu_percent(None)}
        for g, pids in groups.items():
            cpu = rss = priv = 0.0
            n = 0
            for pid in tree(pids):
                p = known.get(pid)
                if p is None:
                    continue
                try:
                    cpu += p.cpu_percent(None)
                    m = p.memory_info()
                    rss += m.rss / 2**20
                    priv += getattr(m, "private", m.vms) / 2**20
                    n += 1
                except psutil.Error:
                    pass
            row[g] = {"cpu": round(cpu, 2), "rss_mb": round(rss, 1), "private_mb": round(priv, 1), "procs": n}
        try:
            row["dwm"] = {"cpu": round(sum(p.cpu_percent(None) for p in dwm), 2)}
        except psutil.Error:
            pass
        rows.append(row)
    summ = {}
    rows_s = rows[2:] if len(rows) > 4 else rows                      # drop the start-up seconds
    for g in list(groups) + ["dwm", "machine_pct"]:
        if g == "machine_pct":
            xs = np.array([r[g] for r in rows_s])
        else:
            xs = np.array([r[g]["cpu"] for r in rows_s if g in r])
        if len(xs) == 0:
            continue
        s = {"n": int(len(xs)), "cpu_min": float(xs.min()), "cpu_p50": float(np.median(xs)),
             "cpu_p90": float(np.percentile(xs, 90)), "cpu_max": float(xs.max()), "cpu_mean": round(float(xs.mean()), 2)}
        if g in groups:
            s["rss_mb_last"] = rows_s[-1][g]["rss_mb"]
            s["rss_mb_max"] = max(r[g]["rss_mb"] for r in rows_s)
            s["private_mb_last"] = rows_s[-1][g]["private_mb"]
            s["procs"] = rows_s[-1][g]["procs"]
        summ[g] = s
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"summary": summ, "rows": rows, "logical_cores": psutil.cpu_count()}, f, indent=1)


if __name__ == "__main__":
    main()
