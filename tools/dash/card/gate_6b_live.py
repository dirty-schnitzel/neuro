"""Gates G6b.3-G6b.5 of PLAN-dashboard step 6b, ON THE CARD: the real programs from the command line (`python -m neuro
serve --card --observe --no-view` / `python -m neuro dash --mode card --screen 1`), the user playing by the hole.

    python tools/dash/card/gate_6b_live.py serve  --character NAME [--seconds 600] [--tag T]     G6b.3, G6b.5
    python tools/dash/card/gate_6b_live.py nodash --character NAME [--seconds 300] [--tag T]     G6b.5's reference
    python tools/dash/card/gate_6b_live.py record --character NAME [--seconds 1800] [--tag T]    G6b.4
    python tools/dash/card/gate_6b_live.py report                                                 every arm -> OUT/report.json

  serve   the owner + the dashboard with its test hook: what Status and Tick show on 200 looks sampled in advance (by
          their number; a look the dashboard never saw - two snapshots inside one of its polls - is counted apart),
          compared with each run's ticks.jsonl as this file reads and formats it; the Log's lines against every run's
          log.txt and the owner's own lines (its stdout); the Keys' every event against the runs' keys.jsonl; the lit
          keys on each sampled look. The cost: `parts.publish` of every look, the looks over 33.3 ms (numbers.json's
          `over_33`, the look's work, and `total_over_33`, with its record written), the dashboard's CPU by
          QueryProcessCycleTime from outside (its process: the `cmd` block's header).
  nodash  the owner alone, `--no-dash`: the same day's share of looks over 33.3 ms.
  record  the dashboard alone; the user clicks Record (no owner runs: its child `record --card --no-view --label
          ui-recording`) and Rec stop, as often as wanted, then Exit (or --seconds). Then: each recording's
          session.json labels, click -> the first recorded frame (the dashboard's "started" line on perf_counter against
          numbers.json's `t0` + frames.jsonl's first `t`), the child's exit code, and no `record --card` process left.
Outputs: OUT/<arm><tag>/ (owner_stdout.txt, dash_stdout.txt, dump.jsonl, ticks.json, measure.json, arm.json).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

import paths_common as C  # noqa: E402
from gate_6a import block_pid, proc_cycles  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\step6b\live")
PY = sys.executable
PERIOD = 1000 / 30
GROUPS = (("fit", ("fit",)), ("clouds", ("clouds",)), ("scene, movers", ("scene", "scenecam", "movers")),
          ("tracker", ("world", "track", "us_players", "ours", "spawns", "hints")))


def pct(v, qs=(50, 99, 100)):
    return [round(float(x), 3) for x in np.percentile(v, qs)] if len(v) else []


# ------------------------------------------------------------------------------------------------- running
def owner_cmd(a, out, dash: bool):
    """With the dashboard: --no-view (the user plays by the hole); without: its own window where step 6a's own-window
    arms had it (the user plays by it), --no-dash."""
    view = ["--no-view"] if dash else ["--no-dash", "--borderless", "--x", "-1920", "--y", "261"]
    return [PY, "-m", "neuro", "serve", "--card", "--observe", "--character", a.character, "--seconds", str(a.seconds),
            str(out)] + view


def dash_cmd(d, extra=()):
    return [PY, "-m", "neuro", "dash", "--mode", "card", "--screen", "1", "--character", ARGS.character,
            "--measure", str(d / "measure.json"), "--stop", str(d / "dash_stop.flag")] + list(extra)


def sample_cpu(pid_of, alive, every=1.0):
    """(wall s, cycles) of the dashboard's process while `alive()`."""
    rows, pid = [], None
    while alive():
        pid = pid or pid_of()
        c = proc_cycles(pid) if pid else None
        if c is not None:
            rows.append((time.perf_counter(), c))
        time.sleep(every)
    return rows


def serve(a, dash=True):
    d = OUT / (("serve" if dash else "nodash") + (a.tag or ""))
    d.mkdir(parents=True, exist_ok=True)
    runs = d / "runs"
    looks = sorted(random.Random(3).sample(range(30, int(a.seconds * 30 * 0.9)), 200))
    (d / "ticks.json").write_text(json.dumps(looks), encoding="utf-8")
    ds = None
    if dash:
        (d / "dash_stop.flag").unlink(missing_ok=True)
        ds = subprocess.Popen(dash_cmd(d, ["--dump", str(d / "dump.jsonl"), "--dump-ticks", str(d / "ticks.json")]),
                              cwd=str(C.ROOT), stdout=open(d / "dash_stdout.txt", "w", encoding="utf-8"),
                              stderr=subprocess.STDOUT)
        time.sleep(3.0)
    own = subprocess.Popen(owner_cmd(a, runs, dash), cwd=str(C.ROOT), stdout=open(d / "owner_stdout.txt", "w",
                           encoding="utf-8"), stderr=subprocess.STDOUT)
    print(f"{'serve' if dash else 'nodash'}: the owner runs for {a.seconds:.0f} s of looks - play by "
          f"{"the hole" if dash else "the card's own window"}",
          flush=True)
    cpu = sample_cpu(lambda: block_pid("neuro.dash.v1.cmd"), lambda: own.poll() is None) if dash else []
    own.wait()
    if ds is not None:
        time.sleep(1.0)
        (d / "dash_stop.flag").write_text("stop")
        ds.wait(30)
    hz = C.cycle_hz()
    res = {"character": a.character, "owner_rc": own.returncode, "runs": [p.name for p in sorted(runs.iterdir()) if p.is_dir()]}
    if len(cpu) > 10:
        c = np.array(cpu)
        res["dash_cpu_pct_of_one_core"] = round(float((c[-1, 1] - c[0, 1]) / hz / (c[-1, 0] - c[0, 0]) * 100), 2)
    (d / "arm.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    analyse(d)


# ------------------------------------------------------------------------------------------------- reading
def records(d):
    """Every run's looks: {(run number, look n): record}, and the runs' folders in order."""
    runs = sorted(p for p in (d / "runs").iterdir() if p.is_dir())
    recs = {}
    for p in runs:
        k = int(p.name.rsplit("_", 1)[1])
        for line in (p / "ticks.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            recs[(k, r["n"])] = r
    return recs, runs


def want(rec, character):
    """What Status and Tick must show for one look, from its record alone."""
    tm, o = rec["timings"], rec["obs"]
    ms, parts = tm.get("tick_ms"), tm.get("parts") or {}
    groups = [(lab, round(sum(parts.get(k, 0) or 0 for k in ks), 1)) for lab, ks in GROUPS]
    used = {k for _, ks in GROUPS for k in ks}
    groups.append(("other", round(sum(v for k, v in parts.items() if k not in used and isinstance(v, (int, float))), 1)))
    groups.append(("brain", 0.0))
    return {"status": {"run": f"run {round(o['t'], 4):.1f} s", "tick": "tick -" if ms is None else f"tick {ms:.0f} ms",
                       "brain": "brain -", "mobs": "mobs tracked -" if tm.get("mobs") is None else
                       f"mobs tracked {tm['mobs']}", "character": character},
            "work": "-" if ms is None else f"{ms:.1f} of {PERIOD:.1f} ms", "groups": groups,
            "lit": sorted(set(tm.get("down") or []) | {k for _, k, dn in tm.get("keys") or () if dn})}


def analyse(d):
    res = json.loads((d / "arm.json").read_text(encoding="utf-8"))
    recs, runs = records(d)
    nums = [json.loads((p / "numbers.json").read_text(encoding="utf-8")) for p in runs]
    pub = [r["timings"]["parts"]["publish"] for r in recs.values() if "publish" in (r["timings"].get("parts") or {})]
    res["looks"] = len(recs)
    res["over_33"] = {"looks": sum(n.get("looks", 0) for n in nums), "over_33": sum(n.get("over_33", 0) for n in nums),
                      "total_over_33": sum(n.get("total_over_33", 0) for n in nums)}
    lk = max(1, res["over_33"]["looks"])
    res["over_33"]["share_pct"] = round(100 * res["over_33"]["over_33"] / lk, 3)
    res["over_33"]["total_share_pct"] = round(100 * res["over_33"]["total_over_33"] / lk, 3)
    res["publish_ms"] = {"n": len(pub), "p50_p99_max": pct(pub)}
    res["tick_ms"] = pct([r["timings"]["tick_ms"] for r in recs.values()], (50, 99, 100))
    dump = d / "dump.jsonl"
    if dump.exists():
        character = res.get("character")
        rows = [json.loads(x) for x in dump.read_text(encoding="utf-8").splitlines() if x.strip()]
        end = next((r for r in rows if r.get("end")), None)
        got = {(r["run"], r["tick"]): r for r in rows if not r.get("end")}
        bad, seen = {}, 0
        for key, r in got.items():
            if key not in recs:
                bad[str(key)] = ["no such look in ticks.jsonl"]
                continue
            seen += 1
            w, st, tk = want(recs[key], character), r["status"], r["tick_w"]
            diff = [k for k in ("run", "tick", "brain", "mobs") if st[k] != w["status"][k]]
            if character and st["character"] != character:
                diff.append("character")
            if tk["work"] != w["work"]:
                diff.append(("work", tk["work"], w["work"]))
            if [(g[0], g[1]) for g in tk["groups"]] != w["groups"]:
                diff.append(("groups", tk["groups"], w["groups"]))
            if sorted(r["keys"]["lit"]) != w["lit"]:
                diff.append(("lit", r["keys"]["lit"], w["lit"]))
            if diff:
                bad[str(key)] = diff
        asked = json.loads((d / "ticks.json").read_text(encoding="utf-8"))
        never = [k for k in recs if k[1] in asked and k not in got]
        res["g63_widgets"] = {"asked_looks": len(asked), "dumped": len(got), "compared": seen, "mismatched": len(bad),
                              "mismatches": dict(list(bad.items())[:20]),
                              "looks_in_the_runs_never_dumped": len(never), "never_examples": never[:10]}
        if end is not None:
            shown = [(t + " " + s).strip() if t else s for _, t, s in end["lines"]]
            nums_l = [k for k, _, _ in end["lines"]]
            say_line = re.compile(r"^\s*\d+\.\d+s ")
            run_lines = [x.strip() for p in runs for x in (p / "log.txt").read_text(encoding="utf-8",
                         errors="replace").splitlines() if say_line.match(x)]
            own_lines = [x.strip() for x in (d / "owner_stdout.txt").read_text(encoding="utf-8",
                         errors="replace").splitlines() if say_line.match(x)]
            it = iter(shown)
            res["g63_log"] = {"ring_lines": len(shown), "repeated": len(nums_l) - len(set(nums_l)),
                              "lost_by_reader": end["lost_lines"],
                              "run_log_lines": len(run_lines),
                              "run_log_lines_in_order_in_ring": all(x in it for x in run_lines),
                              "run_log_lines_missing": [x for x in run_lines if x not in shown][:10],
                              "owner_lines": len(own_lines),
                              "owner_lines_missing": [x for x in own_lines if x not in shown][:10],
                              "ring_lines_not_said": [x for x in shown if x not in own_lines][:10]}
            kj = [[k["t"], k["key"], k["down"]] for p in runs if (p / "keys.jsonl").exists()
                  for k in map(json.loads, (p / "keys.jsonl").read_text(encoding="utf-8").splitlines())]
            ks = end["keys_seen"]
            res["g63_keys"] = {"keys_jsonl": len(kj), "seen": len(ks), "equal": ks == kj,
                               "repeated": len(ks) - len({tuple(k) for k in ks}),
                               "lost": len([k for k in kj if k not in ks])}
        m = d / "measure.json"
        if m.exists():
            mj = json.loads(m.read_text(encoding="utf-8"))
            res["dash_measure"] = {k: mj.get(k) for k in ("seconds", "snapshots", "paint_ms")}
    (d / "arm.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("g63_widgets",)}, indent=1, default=str))
    if "g63_widgets" in res:
        print(json.dumps({k: v for k, v in res["g63_widgets"].items() if k != "mismatches"}, indent=1))


# ------------------------------------------------------------------------------------------------- G6b.4
def record(a):
    from neuro.config import corpus_root
    d = OUT / ("record" + (a.tag or ""))
    d.mkdir(parents=True, exist_ok=True)
    bank = corpus_root() / "card"
    before = {p.name for p in bank.iterdir()} if bank.exists() else set()
    (d / "dash_stop.flag").unlink(missing_ok=True)
    ds = subprocess.Popen(dash_cmd(d), cwd=str(C.ROOT), stdout=open(d / "dash_stdout.txt", "w", encoding="utf-8"),
                          stderr=subprocess.STDOUT)
    print("record: click Record, play a little, click Rec stop; again, at least 5 times; then Exit", flush=True)
    try:
        ds.wait(a.seconds)
    except subprocess.TimeoutExpired:
        (d / "dash_stop.flag").write_text("stop")
        ds.wait(30)
    time.sleep(2.0)
    out = (d / "dash_stdout.txt").read_text(encoding="utf-8", errors="replace")
    starts = [float(x) for x in re.findall(r"started `neuro record` \(pid \d+, ([\d.]+) s on perf_counter\)", out)]
    ends = re.findall(r"the `record` we started has ended \(code (-?\d+)\)", out)
    new = sorted(p for p in bank.iterdir() if p.is_dir() and p.name not in before) if bank.exists() else []
    recs = []
    for p in new:
        s = json.loads((p / "session.json").read_text(encoding="utf-8"))
        n = json.loads((p / "numbers.json").read_text(encoding="utf-8")) if (p / "numbers.json").exists() else {}
        first = None
        fj = p / "frames.jsonl"
        if fj.exists():
            with open(fj, encoding="utf-8") as f:
                line = f.readline()
            first = json.loads(line)["t"] if line.strip() else None
        t_first = None if first is None or "t0" not in n else n["t0"] + first
        click = max((c for c in starts if t_first is not None and c < t_first), default=None)
        recs.append({"folder": p.name, "labels": s.get("labels"), "profile": (s.get("profile") or {}).get("name"),
                     "frames": (n.get("video") or {}).get("frames"), "dropped": (n.get("video") or {}).get("dropped"),
                     "click_to_first_frame_s": None if click is None else round(t_first - click, 3)})
    left = subprocess.run(["powershell", "-NoProfile", "-Command",
                           "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*neuro record --card*' -and "
                           "$_.Name -eq 'python.exe' } "
                           "| ForEach-Object { $_.ProcessId }"], capture_output=True, text=True).stdout.split()
    delays = [r["click_to_first_frame_s"] for r in recs if r["click_to_first_frame_s"] is not None]
    res = {"clicks": len(starts), "child_exits": ends, "recordings": recs,
           "ui_recording_labelled": sum("ui-recording" in (r["labels"] or []) for r in recs),
           "click_to_first_frame_s": {"n": len(delays), "all": delays, "p50_max": pct(delays, (50, 100))},
           "record_card_processes_left": left}
    (d / "arm.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


def report(a):
    out = {p.name: json.loads((p / "arm.json").read_text(encoding="utf-8")) for p in sorted(OUT.iterdir())
           if (p / "arm.json").exists()}
    (OUT / "report.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out, indent=1, default=str)[:6000])


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("serve", "nodash", "record", "report", "analyse"))
    ap.add_argument("--character", default="Neuralz")
    ap.add_argument("--seconds", type=float, default=None)
    ap.add_argument("--tag", default="")
    ap.add_argument("--dir", default=None, help="analyse: the arm's folder")
    a = ARGS = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.what == "serve":
        a.seconds = a.seconds or 600
        serve(a, True)
    elif a.what == "nodash":
        a.seconds = a.seconds or 300
        serve(a, False)
    elif a.what == "record":
        a.seconds = a.seconds or 1800
        record(a)
    elif a.what == "analyse":
        analyse(Path(a.dir))
    else:
        report(a)


if __name__ == "__main__":
    main()
