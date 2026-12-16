"""Gate G1.1 of PLAN-dashboard step 1, with the module itself (neuro/dash/channel.py, link.py) - tools/dash/pub/measure.py
measured the prototype. CPU only, no game, block names of its own.

    python tools/dash/gate_channel.py [--seconds 60] [--run RUN]   -> .../dashboard-plan/step1/channel.json

THE BOT (a process): 30 ticks a second, each ~16 ms of memory-heavy work and then what the hunt loop does: the link's
`poll`, `tick` (the picture when wanted, the snapshot of a real tick record of RUN - a record made before the log grew
gets its last choice's options as the rows) and a line a tick (~100 times the real rate). THE READER (a process), 30 or 60
looks a second, checks BY CONTENT: the picture's first and last 8 bytes and the snapshot's `tick` must be the header's
tick; a number must be above the last; every line carries its number; a command every 0.2-0.6 s, two at once every
fourth time, must be taken in order. Scenarios: 30 and 60 a second; a reader that stops for 10 s in the middle of a
copy (frames must stop within 1.5 s of its last beat, the bot's cost unchanged); no reader.
"""
import argparse
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro.dash import channel as C  # noqa: E402
from neuro.dash.link import Link  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\step1")
RUN = Path(r"C:\Users\Yoav\dev\neuro\runs\v2\utility_step2b1b_2")


def spread(v, nd=1):
    if not len(v):
        return {"n": 0}
    a = np.asarray(v, float)
    return {"n": len(a), "min": round(a.min(), nd), "p50": round(float(np.percentile(a, 50)), nd),
            "p99": round(float(np.percentile(a, 99)), nd), "max": round(a.max(), nd)}


def records(run, n=2000, every=8):
    out, rows = [], []
    with open(Path(run) / "ticks.jsonl", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i % every:
                continue
            r = json.loads(line)
            u = r["timings"].get("u")
            if u is not None and "options" not in u:
                for c in u["choices"]:
                    if c["goal"] == "combat" and len(c["options"]) > 1:
                        rows = [{"target": 47, "side": 1, "turn": False, "gain0": 5.0, "touch": 0, "kind_habit": 0.4595,
                                 "side_habit": 0.8, **o} for o in c["options"]]
                u["options"] = rows
                u["goals"].get("combat", {}).get("terms", {}).update(state="deciding", due=True, turned=[47])
            r["timings"].setdefault("exp", {"total": 376, "hour": 2270, "last5": 2100, "level_ups": 0})
            r["timings"].setdefault("serve", {"mode": "auto", "rec": False})
            out.append(r)
            if len(out) >= n:
                break
    return out


def role_bot(prefix, seconds, run, out):
    recs = records(run)
    link = Link(C.Publisher(prefix), "serve", print)
    link.phase("hunting", False)
    link.where = {"hunt": 1, "map": 10004040, "map_name": "Victoria Road / Perion Street Corner", "character": "x"}
    rng = np.random.default_rng(1)
    img = rng.integers(0, 255, C.FRAME_SHAPE, np.uint8)
    a, b = rng.integers(0, 255, C.FRAME_SHAPE, np.uint8), np.empty(C.FRAME_SHAPE, np.int16)
    t0 = nxt = time.perf_counter()
    rows, n, late, took = [], 0, 0, []
    print("up", flush=True)
    while time.perf_counter() - t0 < seconds:
        nxt += 1 / 30
        n += 1
        end = time.perf_counter() + 0.016
        while time.perf_counter() < end:
            np.add(a, n & 7, out=b, casting="unsafe")
        stamp = np.array([n], np.uint64).view(np.uint8)
        img.reshape(-1)[:8] = img.reshape(-1)[-8:] = stamp
        r = recs[n % len(recs)]
        o = SimpleNamespace(**{k: r["obs"][k] for k in ("t", "hp_now", "hp_max", "mp_now", "mp_max")})
        link.spent()
        link.poll()
        for kind in C.KINDS:
            if link.take(kind):
                took.append(kind)
                break
        link.tick(n, img, o, r["mode"], r["timings"], ())
        hunt = link.spent()                                 # a hunt's tick: the poll, the picture, the snapshot
        link.log(f"#{n} {'x' * (n % 120)}")
        rows.append((time.perf_counter() - t0, hunt, link.spent(), int(link.pub.want_frame)))
        wait = nxt - time.perf_counter()
        late += wait <= 0
        time.sleep(max(0.0, wait))
    link.close()
    Path(out).write_text(json.dumps({"rows": rows, "late": late, "ticks": n, "took": took}), encoding="utf-8")


def role_reader(prefix, seconds, hz, hang, out):
    r = C.Reader(prefix, retry_s=0.02)
    while not r.attach():
        time.sleep(0.005)
    d = C.Commands(prefix)
    t0 = nxt = time.perf_counter()
    x = {k: 0 for k in ("frames", "frames_torn", "frames_repeated", "snapshots", "snapshots_torn", "snapshots_repeated",
                        "lines", "lines_gap", "lines_wrong")}
    lf = ls = ll = 0
    sent, waits, acks, sizes, ages, k, next_cmd, hung = [], {}, [], [], [], 0, t0 + 0.5, False
    while time.perf_counter() - t0 < seconds:
        nxt += 1 / hz
        d.beat(True)
        if hang and not hung and time.perf_counter() - t0 > hang:
            hung = True
            np.copyto(r.dst[:384], r._src[:384])            # half a picture copied, then nothing for 10 s
            time.sleep(10)
            nxt = time.perf_counter()
        f = r.frame()
        if f is not None:
            flat = f[2].reshape(-1)
            x["frames"] += 1
            x["frames_torn"] += not (int(flat[:8].view(np.uint64)[0]) == int(flat[-8:].view(np.uint64)[0]) == f[0])
            x["frames_repeated"] += f[0] <= lf
            lf = f[0]
        s = r.state()
        if s is not None:
            ages.append((time.perf_counter_ns() - s[1]) / 1e6)
            x["snapshots"] += 1
            sizes.append(len(s[2]))
            try:
                x["snapshots_torn"] += json.loads(s[2])["tick"] != s[0]
            except ValueError:
                x["snapshots_torn"] += 1
            x["snapshots_repeated"] += s[0] <= ls
            ls = s[0]
        for _, line in r.lines():
            n, _, rest = line.partition(" ")
            n = int(n[1:])
            x["lines"] += 1
            x["lines_gap"] += bool(ll) and n != ll + 1
            x["lines_wrong"] += rest != "x" * (n % 120)
            ll = n
        got = r.bot()["ack"]
        for n in [n for n in waits if n <= got]:
            acks.append(1000 * (time.perf_counter() - waits.pop(n)))
        if time.perf_counter() >= next_cmd and time.perf_counter() - t0 < seconds - 1:
            k += 1
            for kind in (("stop", "hunt") if k % 4 == 0 else (random.choice(("flag", "mark", "mode")),)):
                waits[d.send(kind)] = time.perf_counter()
                sent.append(kind)
            next_cmd = time.perf_counter() + random.uniform(0.2, 0.6)
        time.sleep(max(0.0, nxt - time.perf_counter()))
    x.update(lines_lost=r.lost_lines, copied_again=r.torn, sent=sent, not_acked=len(waits), ack_ms=spread(acks),
             age_ms=spread(ages), snapshot_bytes=spread(sizes, 0))
    Path(out).write_text(json.dumps(x), encoding="utf-8")
    r.close()
    d.close()


def scenario(name, seconds, run, hz=None, hang=0):
    prefix = f"neuro.dash.gate.{os.getpid()}.{name}"
    OUT.mkdir(parents=True, exist_ok=True)
    fb, fr = OUT / f"_bot_{name}.json", OUT / f"_reader_{name}.json"
    me = [sys.executable, str(Path(__file__).resolve())]
    bot = subprocess.Popen(me + ["_bot", prefix, str(seconds + 4), str(run), str(fb)], stdout=subprocess.PIPE, text=True)
    assert bot.stdout.readline().strip() == "up"
    if hz:
        subprocess.run(me + ["_reader", prefix, str(seconds), str(hz), str(hang), str(fr)], check=True)
    bot.wait()
    b = json.loads(fb.read_text("utf-8"))
    rows = np.array(b["rows"])[30:]
    wanted = rows[:, 3] > 0
    out = {"ticks": b["ticks"], "late": b["late"], "tick_ms_no_frames": spread(rows[~wanted, 1], 3),
           "tick_ms_frames": spread(rows[wanted, 1], 3), "line_ms": spread(rows[:, 2], 3)}
    if hz:
        x = out["reader"] = json.loads(fr.read_text("utf-8"))
        x["commands_in_order"] = b["took"] == x.pop("sent")
        x["commands"] = len(b["took"])
    if hang:                                                # the longest stretch with frames wanted ends: the reader hung
        t = rows[:, 0]
        off = [t[i] for i in range(1, len(t)) if wanted[i - 1] and not wanted[i]]
        on = [t[i] for i in range(1, len(t)) if wanted[i] and not wanted[i - 1]]
        out["frames_stopped_at_s"], out["frames_back_at_s"] = [round(v, 2) for v in off], [round(v, 2) for v in on]
    for p in (fb, fr):
        p.unlink(missing_ok=True)
    return out


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "_bot":
        return role_bot(sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5])
    if len(sys.argv) > 1 and sys.argv[1] == "_reader":
        return role_reader(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6])
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--run", default=str(RUN))
    a = ap.parse_args()
    res = {"no reader": scenario("none", min(a.seconds, 30), a.run),
           "30 a second": scenario("r30", a.seconds, a.run, 30), "60 a second": scenario("r60", a.seconds, a.run, 60),
           "60, hung at 10 s": scenario("hang", max(30.0, a.seconds / 2), a.run, 60, 10)}
    (OUT / "channel.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
