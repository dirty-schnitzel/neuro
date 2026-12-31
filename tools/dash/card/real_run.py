"""PLAN-dashboard card-first, the REAL card: one arm = the real owner of the card (real_owner.py: serve --card --observe
or record --card, in-process, as neuro/__main__.py starts it), with or without the P2b dashboard (real_dash.py), started
and ended here; then its numbers. One arm at a time: the card has one owner.

    python tools/dash/card/real_run.py A|B|C|D [--seconds S] [--tag _smoke]
    python tools/dash/card/real_run.py summary        every arm's arm.json -> OUT/summary.json

  A  serve --card --observe as today: its own window (borderless, at the FHD monitor's origin), no tap       (300 s)
  B  serve with view=False + the tap + the dashboard (card mode, P2b child in the hole) on the FHD monitor   (300 s)
  C  record --card as today: its own window, no tap                                                         (180 s)
  D  record with view=False + the tap + the dashboard                                                       (180 s)

The analysis window: serve = the looks (live._observe's span); record = its frames from 2 s after the first to the
last. CPU = QueryProcessCycleTime over that window / paths_common.cycle_hz() (measured here first), beside
process_time. A screenshot of the FHD monitor (desktop duplication, paths_common.Meter, opened only for the shot) 40 s
into the looks / the recording -> OUT/real_<arm>.png. A record arm's frames_*.mkv are deleted after its numbers.
Outputs: OUT/<arm>/ (the program's folders, owner.json, taps.npy, dash.json, measure.json, stdout.txt, arm.json).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.coinit_flags = 0
import paths_common as C  # noqa: E402
import real_common as R  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\card-first\real")
HERE = Path(__file__).resolve().parent
PY = sys.executable
HOLE = (-1366, 261)
ARMS = {"A": ("serve", True, False, 300), "B": ("serve", False, True, 300),
        "C": ("record", True, False, 180), "D": ("record", False, True, 180)}


def pct(a):
    return C.pct(a)


def pictures(rows, t_lo, t_hi):
    """rows (n, arrival, Present returned, ...) -> arrival -> Present returned, rates, passed over, per minute."""
    r = sorted((x for x in rows if t_lo <= x[1] <= t_hi), key=lambda x: x[0])
    if not r:
        return {"n": 0}
    a = np.array([[x[0], x[1], x[2]] for x in r], float)
    ms = (a[:, 2] - a[:, 1]) * 1000
    span = a[-1, 1] - a[0, 1]
    out = {"n": int(len(a)), "ms_min_p50_p99_max": pct(ms), "p90": round(float(np.percentile(ms, 90)), 2),
           "shown_per_s": round(len(a) / span, 2) if span > 0 else None,
           "passed_over": int(a[-1, 0] - a[0, 0] + 1 - len(np.unique(a[:, 0]))),
           "over_16_7ms": int((ms > 16.7).sum()), "over_33_3ms": int((ms > 33.3).sum())}
    mins = []
    for k in range(int(span // 60) + 1):
        s = (a[:, 1] >= a[0, 1] + 60 * k) & (a[:, 1] < a[0, 1] + 60 * (k + 1))
        if s.sum() > 600:
            mins.append({"minute": k + 1, "n": int(s.sum()), "ms": pct(ms[s])})
    out["per_minute"] = mins
    return out


def run_arm(arm: str, seconds: float, tag: str = ""):
    prog, view, tap, dflt = ARMS[arm]
    seconds = seconds or dflt
    d = OUT / (arm + tag)
    d.mkdir(parents=True, exist_ok=True)
    hz = C.cycle_hz()
    go, abort, ready, stop = (d / f"{x}.flag" for x in ("go", "abort", "ready", "stop"))
    for f in (go, abort, ready, stop):
        f.unlink(missing_ok=True)
    cmd = [PY, str(HERE / "real_owner.py"), prog, "--seconds", str(seconds), "--out", str(d), "--abort", str(abort)]
    cmd += (["--view"] if view else []) + (["--tap", "--go", str(go)] if tap else [])
    lines, events = [], []
    import os
    own = subprocess.Popen(cmd, cwd=str(C.ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           encoding="utf-8", errors="replace", bufsize=1, env=dict(os.environ, PYTHONUNBUFFERED="1"))
    stdout = open(d / "stdout.txt", "w", encoding="utf-8")

    def pump():
        for line in own.stdout:
            lines.append((time.perf_counter(), line.rstrip()))
            stdout.write(line)
            stdout.flush()
            if "NOT 60" in line or "the card: " in line and "frames" not in line:
                events.append({"t": time.perf_counter(), "what": "card problem", "line": line.strip()})
                if "NOT 60" in line:
                    abort.write_text("x", encoding="utf-8")
    th = threading.Thread(target=pump, daemon=True)
    th.start()
    dash = None
    try:
        if tap:
            end = time.perf_counter() + 120
            while not any("REAL_READY" in x for _, x in lines) and own.poll() is None and time.perf_counter() < end:
                time.sleep(0.1)
            dash = subprocess.Popen([PY, str(HERE / "real_dash.py"), "--screen", "1", "--seconds", str(seconds + 400),
                                     "--measure", str(d / "measure.json"), "--log", str(d / "dash.json"),
                                     "--ready", str(ready), "--stop", str(stop)], cwd=str(C.ROOT),
                                    stdout=open(d / "dash_stdout.txt", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
            end = time.perf_counter() + 60
            while not ready.exists() and dash.poll() is None and time.perf_counter() < end:
                time.sleep(0.1)
            events.append({"t": time.perf_counter(), "what": "dashboard ready", "ok": ready.exists()})
            time.sleep(1.0)
            go.write_text("x", encoding="utf-8")
        # the screenshot: 40 s into the looks (serve) / the recording (record)
        key = "observing map" if prog == "serve" else "recording the card"
        shot_done, t_key = False, None
        while own.poll() is None:
            time.sleep(0.25)
            if t_key is None:
                t_key = next((t for t, x in lines if key in x), None)
            if not shot_done and t_key is not None and time.perf_counter() > t_key + 40:
                m = C.Meter(*HOLE).start()
                shot_done = m.screenshot(OUT / f"real_{arm}{tag}.png", timeout=5)
                m.close()
                events.append({"t": time.perf_counter(), "what": "screenshot", "ok": shot_done, "meter_error": m.error})
    finally:
        own.wait()
        th.join(5)
        stdout.close()
        if dash is not None:
            stop.write_text("x", encoding="utf-8")
            try:
                dash.wait(30)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(dash.pid)], capture_output=True)
                events.append({"what": "dashboard killed (ours) after 30 s"})
    res = analyse(arm, d, hz, events)
    (d / "arm.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


def analyse(arm, d: Path, hz: float, events) -> dict:
    prog, view, tap, _ = ARMS[arm]
    o = json.loads((d / "owner.json").read_text(encoding="utf-8"))
    res = {"arm": arm, "prog": prog, "view": view, "tap": tap, "cycle_hz": hz, "rc": o["rc"], "events": events,
           "window_changes": o["changes"], "reader_error": o["reader_error"], "viewer_error": o["viewer_error"]}
    text = (d / "stdout.txt").read_text(encoding="utf-8", errors="replace")
    res["stdout_tail"] = text.splitlines()[-25:]
    res["notable_lines"] = [x for x in text.splitlines() if re.search(
        r"LIE DETECTOR|NOT 60|rate:|map |not seen|moved|scene camera|aborted|error|Error|window at|REAL_ABORT", x)][:60]
    if prog == "serve":
        runs = sorted(p for p in d.iterdir() if p.is_dir() and "_card_" in p.name)
        res["runs"] = []
        for p in runs:
            nums = json.loads((p / "numbers.json").read_text(encoding="utf-8")) if (p / "numbers.json").exists() else {}
            log = (p / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines() if (p / "log.txt").exists() else []
            res["runs"].append({"folder": str(p), "numbers": nums, "log_lines": [x for x in log if re.search(
                r"map|pacer|Pacer|looks|tick|LIE|scene camera|window|keys|status|time|stopped", x)][:40]})
        if not o["spans"]:
            return res
        t_lo, t_hi = o["spans"][0][0] + 1.0, o["spans"][-1][1] - 0.5
        if o["viewer_shown"] is not None:
            res["picture_own_window"] = pictures(o["viewer_shown"], t_lo, t_hi)
    else:
        rd = sorted(p for p in d.iterdir() if p.is_dir() and p.name.endswith("_card"))
        p = rd[-1]
        res["folder"] = str(p)
        res["numbers"] = json.loads((p / "numbers.json").read_text(encoding="utf-8"))
        res["log"] = (p / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-12:]
        z = np.load(d / "record_log.npz")
        arr = z["arrival"]
        t_lo, t_hi = arr[0] + 2.0, arr[-1]
        if view and len(z["shown"]):
            sh = z["shown"]
            rows = [(n, arr[int(n) - 1], e) for n, _, e in sh]
            res["picture_own_window"] = pictures(rows, t_lo, t_hi)
            st = sh[:, 2] - sh[:, 1]
            res["own_window_show_call_ms"] = pct(st * 1000)
        mk = list(p.glob("frames_*.mkv"))
        res["mkv_deleted"] = [(m.name, m.stat().st_size) for m in mk]
        for m in mk:
            m.unlink()
    res["window_s"] = [t_lo, t_hi, round(t_hi - t_lo, 1)]
    res["owner_cpu"] = R.cpu(o["samples"], t_lo, t_hi, hz)
    if tap:
        tp = np.load(d / "taps.npy")
        s = tp[(tp[:, 1] >= t_lo) & (tp[:, 1] <= t_hi)]
        wrote = s[s[:, 4] >= 0]
        res["tap_ms"] = {"n": int(len(wrote)), "not_written": int(len(s) - len(wrote)),
                         "min_p50_p99_max": pct((wrote[:, 3] - wrote[:, 2]) * 1000),
                         "p90": round(float(np.percentile((wrote[:, 3] - wrote[:, 2]) * 1000, 90)), 3) if len(wrote) else None,
                         "places": sorted({(int(a), int(b)) for a, b in wrote[:, 4:6]})}
        if (d / "dash.json").exists():
            dl = json.loads((d / "dash.json").read_text(encoding="utf-8"))
            res["picture_dashboard"] = pictures(dl["shown"], t_lo, t_hi)
            res["dash_cpu"] = R.cpu(dl["samples"], t_lo, t_hi, hz)
            res["dash_notes"], res["dash_errors"] = dl["notes"], dl["errors"][:10]
            res["dash_places"] = sorted({(int(x[3]), int(x[4])) for x in dl["shown"]})
        if (d / "measure.json").exists():
            res["dash_measure"] = json.loads((d / "measure.json").read_text(encoding="utf-8"))
    return res


def summary():
    out = {}
    for arm in "ABCD":
        f = OUT / arm / "arm.json"
        if f.exists():
            r = json.loads(f.read_text(encoding="utf-8"))
            r.pop("stdout_tail", None)
            out[arm] = r
    rp = OUT / "replay"
    if rp.exists():
        out["replay"] = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in rp.glob("*.json")}
    sm = OUT / "smoke.json"
    if sm.exists():
        out["smoke_parity"] = json.loads(sm.read_text(encoding="utf-8"))
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(f"{OUT / 'summary.json'}: {list(out)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=list(ARMS) + ["summary"])
    ap.add_argument("--seconds", type=float, default=0)
    ap.add_argument("--tag", default="", help="a suffix of the arm's folder (a smoke run)")
    a = ap.parse_args()
    summary() if a.arm == "summary" else run_arm(a.arm, a.seconds, a.tag)


if __name__ == "__main__":
    main()
