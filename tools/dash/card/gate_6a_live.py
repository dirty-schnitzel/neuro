"""Gates G6a.4-G6a.6 (and G6a.7's key count) of PLAN-dashboard step 6a, ON THE CARD, with the module itself: the real
owner (`serve --card --observe` / `record --card`, run in-process as neuro/__main__.py starts it, the dashboard's channel
on its default names) and the real dashboard (`python -m neuro dash --mode card --screen 1`). One arm at a time: the
card has one owner. The user plays by the hole (arms with the dashboard) or by the card's own window.

    python tools/dash/card/gate_6a_live.py ARM --character NAME [--seconds S]
    python tools/dash/card/gate_6a_live.py owner ...                  (the child process)
    python tools/dash/card/gate_6a_live.py report                     every arm's arm.json -> OUT/report.json

  serve_dash    serve --card --observe --no-view + the dashboard            (600 s)  G6a.4, G6a.6, G6a.7
  serve_own     serve --card --observe with its own window, no dashboard    (600 s)  G6a.4's and G6a.6's reference
  record_dash   record --card --no-view + the dashboard                     (300 s)  G6a.5, G6a.6
  record_own    record --card with its own window, no dashboard             (300 s)  G6a.6's reference

THE OWNER here = the program's own function with nothing changed but a timing wrapper around share.Share.tap (its time
and whether it copied, per frame -> taps.npy) and, for serve, live._observe's span (the looks). The program's own
numbers (numbers.json, log.txt) are read as it wrote them. CPU = QueryProcessCycleTime (real_common.Sampler in the owner;
the dashboard's from outside, its process found by the `cmd` block's header) over the analysis window /
paths_common.cycle_hz(). The picture: the dashboard's --measure (hole.Presenter's shown: the frame's number, its
arrival, Present returned). A record arm's frames_*.mkv are deleted after its numbers (the read-back check first).
Outputs: OUT/<arm>/.
"""
from __future__ import annotations

import _thread
import argparse
import ctypes
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.coinit_flags = 0
import paths_common as C  # noqa: E402
import real_common as R  # noqa: E402
from gate_6a import block_pid, proc_cycles  # noqa: E402
from real_run import pictures  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\step6a\live")
HERE = Path(__file__).resolve().parent
PY = sys.executable
MON = (-1920, 261)
ARMS = {"serve_dash": ("serve", False, True, 600), "serve_own": ("serve", True, False, 600),
        "record_dash": ("record", False, True, 300), "record_own": ("record", True, False, 300)}


# ------------------------------------------------------------------------------------------------- the owner (child)
def owner(a):
    out = Path(a.out)
    from neuro.profile import load
    load(a.character)
    if a.prog == "serve":
        from neuro.procperf import prefer_performance
        print(prefer_performance(), flush=True)
    else:
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x80)
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    sys.setswitchinterval(0.0005)
    from neuro.card import live, share
    from neuro.config import Config
    from neuro.dash.channel import PREFIX
    taps, spans = [], []
    real_tap = share.Share.tap

    def tap(self, n, t, f):
        s, c = time.perf_counter(), self.copies
        real_tap(self, n, t, f)
        at = getattr(self.finder, "where", None)
        taps.append((n, t, s, time.perf_counter(), self.copies > c, *(at or (-1, -1))))
    share.Share.tap = tap
    real_observe = live._observe

    def observe(*args, **kw):
        spans.append([time.perf_counter(), None])
        try:
            return real_observe(*args, **kw)
        finally:
            spans[-1][1] = time.perf_counter()
    live._observe = observe
    stopf = Path(a.stop)

    def watchdog():
        while not stopf.exists():
            time.sleep(0.25)
        print("GATE_STOP: Ctrl+C raised", flush=True)
        _thread.interrupt_main()
    threading.Thread(target=watchdog, daemon=True).start()
    samp = R.Sampler().start()
    dash = None if a.view else PREFIX
    print("OWNER_READY", flush=True)
    rc = None
    try:
        if a.prog == "serve":
            rc = live.serve_card(out, Config(), a.seconds, view=a.view, x=MON[0], y=MON[1], borderless=True, every=0,
                                 dash_prefix=dash)
        else:
            from neuro.card.record import record_card
            rc = record_card(out, Config(), a.seconds, view=a.view, x=MON[0], y=MON[1], borderless=True,
                             log=out / "record_log.npz", dash_prefix=dash)
    except KeyboardInterrupt:
        print("interrupted", flush=True)
    finally:
        samp.close()
        (out / "owner.json").write_text(json.dumps({"rc": rc, "samples": samp.rows, "spans": spans}), encoding="utf-8")
        np.save(out / "taps.npy", np.array(taps, float).reshape(-1, 7))
        print("OWNER_DONE", flush=True)


# ------------------------------------------------------------------------------------------------- one arm
def run_arm(a):
    prog, view, with_dash, dflt = ARMS[a.what]
    seconds = a.seconds or dflt
    d = OUT / (a.what + (a.tag or ""))
    d.mkdir(parents=True, exist_ok=True)
    hz = C.cycle_hz()
    stopf = d / "stop.flag"
    stopf.unlink(missing_ok=True)
    cmd = [PY, __file__, "owner", "--prog", prog, "--character", a.character, "--seconds", str(seconds), "--out", str(d),
           "--stop", str(stopf)] + (["--view"] if view else [])
    stdout = open(d / "stdout.txt", "w", encoding="utf-8")
    own = subprocess.Popen(cmd, cwd=str(C.ROOT), stdout=stdout, stderr=subprocess.STDOUT)
    dash, dsamples = None, []
    try:
        if with_dash:
            time.sleep(3.0)
            (d / "dash_stop.flag").unlink(missing_ok=True)
            dash = subprocess.Popen([PY, "-m", "neuro", "dash", "--mode", "card", "--screen", "1", "--measure",
                                     str(d / "measure.json"), "--stop", str(d / "dash_stop.flag")], cwd=str(C.ROOT),
                                    stdout=open(d / "dash_stdout.txt", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
            pid = None
            while own.poll() is None:
                if pid is None:
                    pid = block_pid("neuro.dash.v1.cmd")
                if pid:
                    dsamples.append((time.perf_counter(), proc_cycles(pid)))
                time.sleep(0.5)
        else:
            own.wait()
    except KeyboardInterrupt:
        stopf.write_text("x", encoding="utf-8")
    finally:
        own.wait()
        stdout.close()
        if dash is not None:
            (d / "dash_stop.flag").write_text("x", encoding="utf-8")     # its Exit's way: the measure file written
            try:
                dash.wait(20)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(dash.pid)], capture_output=True)
    res = analyse(a.what, d, hz, dsamples)
    (d / "arm.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


def cpu_of(samples, t_lo, t_hi, hz):
    s = [x for x in samples if t_lo <= x[0] <= t_hi and x[1] is not None]
    if len(s) < 2:
        return None
    return round(100 * (s[-1][1] - s[0][1]) / hz / (s[-1][0] - s[0][0]), 2)


def analyse(arm, d: Path, hz: float, dsamples) -> dict:
    prog, view, with_dash, _ = ARMS[arm]
    o = json.loads((d / "owner.json").read_text(encoding="utf-8"))
    res = {"arm": arm, "rc": o["rc"], "stdout_tail": (d / "stdout.txt").read_text("utf-8", "replace").splitlines()[-30:]}
    if prog == "serve":
        if not o["spans"]:
            return res
        t_lo, t_hi = o["spans"][0][0] + 1.0, o["spans"][-1][1] - 0.5
        res["runs"] = []
        for p in sorted(x for x in d.iterdir() if x.is_dir() and "_card_" in x.name):
            nums = json.loads((p / "numbers.json").read_text(encoding="utf-8")) if (p / "numbers.json").exists() else {}
            looks = nums.get("looks", 0) - nums.get("lost_tag", 0)
            res["runs"].append({"folder": p.name, "seconds": nums.get("seconds"), "tick_p50_p90_p99_max": nums.get("tick"),
                                "looks": looks, "over_33": nums.get("over_33"),
                                "over_33_share_pct": round(100 * nums.get("over_33", 0) / looks, 3) if looks else None,
                                "card": nums.get("card"), "keys": nums.get("keys"), "status": nums.get("status")})
    else:
        p = sorted(x for x in d.iterdir() if x.is_dir() and x.name.endswith("_card"))[-1]
        res["folder"] = str(p)
        res["numbers"] = json.loads((p / "numbers.json").read_text(encoding="utf-8"))
        arr = np.load(d / "record_log.npz")["arrival"]
        t_lo, t_hi = arr[0] + 2.0, arr[-1]
        sys.path.insert(0, str(C.ROOT / "tools" / "perc" / "card"))
        import step1
        try:
            res["step1_rows"] = [list(x) for x in step1.rows(p, readback=True)]
        except Exception as e:                                       # noqa: BLE001
            res["step1_rows"] = f"{type(e).__name__}: {e}"
        for m in p.glob("frames_*.mkv"):
            m.unlink()
    res["window_s"] = [t_lo, t_hi, round(t_hi - t_lo, 1)]
    res["owner_cpu_pct"] = R.cpu(o["samples"], t_lo, t_hi, hz)
    tp = np.load(d / "taps.npy")
    if len(tp):
        s = tp[(tp[:, 1] >= t_lo) & (tp[:, 1] <= t_hi)]
        cp = s[s[:, 4] > 0]
        res["copy_ms"] = {"n": int(len(cp)), "not_copied": int(len(s) - len(cp)),
                          "min_p50_p99_max": C.pct((cp[:, 3] - cp[:, 2]) * 1000) if len(cp) else None,
                          "places": sorted({(int(x), int(y)) for x, y in cp[:, 5:7]})}
    if with_dash and (d / "measure.json").exists():
        m = json.loads((d / "measure.json").read_text(encoding="utf-8"))
        res["picture_dashboard"] = pictures(m["hole"]["shown"], t_lo, t_hi)
        res["dash_note"], res["dash_error"] = m["hole"]["note"], m["hole"]["error"]
        res["dash_cpu_pct"] = cpu_of(dsamples, t_lo, t_hi, hz)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=tuple(ARMS) + ("owner",))
    ap.add_argument("--character", required=True)
    ap.add_argument("--seconds", type=float, default=0.0)
    ap.add_argument("--tag", default="")
    ap.add_argument("--prog", default="serve")
    ap.add_argument("--view", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--stop", default=None)
    a = ap.parse_args()
    owner(a) if a.what == "owner" else run_arm(a)


if __name__ == "__main__":
    main()
