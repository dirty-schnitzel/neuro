"""What the dashboard link (tools/dash/pub/publisher.py, reader.py) costs the bot and what the reader gets. CPU only,
no GPU, nothing pressed; own block names ("neuro.dash.meas.<pid>").

    C:\\Users\\Yoav\\dev\\neuro\\.venv\\Scripts\\python.exe tools\\dash\\pub\\measure.py [--seconds 30] [--only S1,S2]
    C:\\Users\\Yoav\\dev\\neuro\\.venv\\Scripts\\python.exe tools\\dash\\pub\\measure.py formats
    C:\\Users\\Yoav\\dev\\neuro\\.venv\\Scripts\\python.exe tools\\dash\\pub\\measure.py logring

THE BOT (a process imitating the hunt loop): 30 ticks a second on its own clock; each tick ~16 ms of memory-heavy
numpy work on a frame-sized array (the tick's work, so the publish runs with a cold-ish cache, not a free CPU), then
the timed calls in the order the hunt loop would make them:
  encode  the snapshot of a REAL tick record (runs\\v2\\utility_step2b1b_2\\ticks.jsonl, the dashboard's slim view:
          t, cam, me, hp, mp, the tracker's `track`, the brain's `u`, held, mode + the tick) -> compact JSON bytes
  state   Publisher.state(bytes)
  frame   Publisher.frame(1366x768x3, tick) - copied only while a dashboard asks for frames with a fresh heartbeat
  log     Publisher.log(one line a tick: a real log.txt line, cycled - 30 lines a second, ~240 x the real rate)
  cmd     Publisher.poll(tick) + ack (no dashboard: one failed OpenFileMapping a second)
Scenarios: S0 no reader; S0f no reader but the frame always copied; S1 a reader at 30 a second; S2 at 60; S3 at 60
that hangs MID-READ (half a frame copied, then 10 s asleep) at 10 s; S4 at 60 that is SUSPENDED (NtSuspendProcess)
10 s at 10 s.
THE READER (another process): every poll frame / state / lines + the dashboard's heartbeat (frames wanted) and,
every 0.2-0.6 s, a command. It checks by CONTENT: a frame's first and last 8 bytes carry its tick (torn = they
differ from each other or from the header's tick); a snapshot's JSON carries its tick (torn = no parse / a
different tick); repeated = a tick not above the last one; log lines must come numbered +1 with the bot's own
count inside. Latency = the reader's perf_counter_ns at the first sight - the bot's at the publish (QPC: one clock
for every process); a command's = the dashboard sees the bot's ack - the dashboard wrote it.
`formats`: JSON vs pickle vs a packed layout for the same snapshots (encode + decode, bytes), in-process.
`logring`: the log ring alone - a late reader, a reader behind by less / more than the ring.
Output: F:\\dev\\maple-corpus\\work\\dashboard-plan\\pub\\measure.json, formats.json, logring.json
"""
import ctypes
import json
import os
import pickle
import random
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from publisher import LOG_N, Publisher  # noqa: E402
from reader import Dashboard, Reader  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\pub")
RUN = Path(r"C:\Users\Yoav\dev\neuro\runs\v2\utility_step2b1b_2")
PY = sys.executable


def stats(xs, unit=1.0, nd=1):
    if not len(xs):
        return {"n": 0}
    a = np.asarray(xs, float) * unit
    return {"n": int(len(a)), "min": round(float(a.min()), nd), "p50": round(float(np.percentile(a, 50)), nd),
            "p90": round(float(np.percentile(a, 90)), nd), "p99": round(float(np.percentile(a, 99)), nd),
            "max": round(float(a.max()), nd), "mean": round(float(a.mean()), nd),
            "n_over_1ms": int((a > 1000).sum()) if unit == 1.0 else None}


def load_ticks(n=3000, every=5):
    recs = []
    with open(RUN / "ticks.jsonl", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i % every == 0:
                recs.append(json.loads(line))
            if len(recs) >= n:
                break
    return recs


def slim(r, k):
    o, tm = r["obs"], r.get("timings") or {}
    return {"k": k, "t": o["t"], "cam": o.get("scene_cam"), "me": o.get("me_map"),
            "hp": [o.get("hp_now"), o.get("hp_max")], "mp": [o.get("mp_now"), o.get("mp_max")],
            "track": tm.get("track"), "u": tm.get("u"), "held": tm.get("held"), "mode": r.get("mode")}


def log_lines():
    return [ln.rstrip("\n") for ln in open(RUN / "log.txt", encoding="utf-8") if ln.strip()]


# ------------------------------------------------------------------ the bot
def role_bot(prefix, seconds, always_frame, out):
    recs = load_ticks()
    lines = log_lines()
    rng = np.random.default_rng(1)
    img = rng.integers(0, 255, (768, 1366, 3), np.uint8)
    work_a = rng.integers(0, 255, (768, 1366, 3), np.uint8)
    work_b = np.empty((768, 1366, 3), np.int16)
    pub = Publisher(prefix, always_frame=always_frame)
    period = 1 / 30
    t0 = time.perf_counter()
    nxt = t0
    rows, late = [], 0
    tick = 0
    while time.perf_counter() - t0 < seconds:
        nxt += period
        tick += 1
        w_end = time.perf_counter() + 0.016            # the tick's work: ~16 ms of memory traffic
        while time.perf_counter() < w_end:
            np.add(work_a, tick & 7, out=work_b, casting="unsafe")
        stamp = np.array([tick], np.uint64).view(np.uint8)
        img.reshape(-1)[:8] = stamp
        img.reshape(-1)[-8:] = stamp
        a = time.perf_counter_ns()
        data = json.dumps(slim(recs[tick % len(recs)], tick), separators=(",", ":")).encode()
        b = time.perf_counter_ns()
        pub.state(data, tick)
        c = time.perf_counter_ns()
        copied = pub.frame(img, tick)
        d = time.perf_counter_ns()
        pub.log(f"#{pub.line_n + 1} {lines[tick % len(lines)]}")
        e = time.perf_counter_ns()
        for n, kind, arg, t_ns in pub.poll(tick):
            pub.ack(n)
        f = time.perf_counter_ns()
        rows.append((time.perf_counter() - t0, (b - a) / 1e3, (c - b) / 1e3, (d - c) / 1e3, (e - d) / 1e3,
                     (f - e) / 1e3, (f - b) / 1e3, int(copied), len(data)))
        dl = nxt - time.perf_counter()
        if dl > 0:
            time.sleep(dl)
        else:
            late += 1
    pub.close()
    Path(out).write_text(json.dumps({"rows": rows, "late": late, "ticks": tick, "acted": pub.acted}), encoding="utf-8")


# ------------------------------------------------------------------ the reader / dashboard
def role_reader(prefix, seconds, hz, hang_at, out):
    Path(out + ".pid").write_text(str(os.getpid()), encoding="utf-8")    # (the venv's python.exe is a launcher:
    r = Reader(prefix, retry_s=0.05)                                       # its Popen pid is not this process)
    while not r.attach():
        time.sleep(0.01)
    d = Dashboard(prefix)
    t0 = time.perf_counter()
    res = {"frames": 0, "frames_torn": 0, "frames_repeat": 0, "states": 0, "states_torn": 0, "states_repeat": 0,
           "lines": 0, "lines_gap": 0, "lines_repeat": 0, "lines_text_wrong": 0}
    f_lat, s_lat, c_lat, f_copy = [], [], [], []
    last_f = last_s = 0
    last_line = None
    pending = {}
    next_cmd = t0 + 0.5
    period = 1 / hz
    nxt = t0
    hung = False
    while time.perf_counter() - t0 < seconds:
        nxt += period
        d.beat(True)
        if hang_at and not hung and time.perf_counter() - t0 >= hang_at:
            hung = True                                         # MID-READ: half a frame copied, then asleep
            src = np.ndarray((768 * 1366 * 3,), np.uint8, r.b["frame"].buf, 64)
            np.copyto(r.dst.reshape(-1)[:len(src) // 2], src[:len(src) // 2])
            time.sleep(10)
            nxt = time.perf_counter()
        a = time.perf_counter_ns()
        fr = r.frame()
        b = time.perf_counter_ns()
        if fr is not None:
            tick, t_ns, pic = fr
            f_copy.append((b - a) / 1e3)
            flat = pic.reshape(-1)
            h, tl = int(flat[:8].view(np.uint64)[0]), int(flat[-8:].view(np.uint64)[0])
            res["frames"] += 1
            res["frames_torn"] += not (h == tl == tick)
            res["frames_repeat"] += tick <= last_f
            last_f = max(last_f, tick)
            f_lat.append((b - t_ns) / 1e3)
        st = r.state()
        now = time.perf_counter_ns()
        if st is not None:
            tick, t_ns, data = st
            res["states"] += 1
            try:
                k = json.loads(data)["k"]
                res["states_torn"] += k != tick
            except Exception:                                   # noqa: BLE001
                res["states_torn"] += 1
            res["states_repeat"] += tick <= last_s
            last_s = max(last_s, tick)
            s_lat.append((now - t_ns) / 1e3)
        for n, text, cut in r.lines():
            res["lines"] += 1
            if last_line is not None:
                res["lines_gap"] += n > last_line + 1
                res["lines_repeat"] += n <= last_line
            last_line = n
            res["lines_text_wrong"] += not text.startswith(f"#{n} ")
        alive, ack, btick, age = r.bot()
        for n in [n for n in pending if n <= ack]:
            c_lat.append((time.perf_counter_ns() - pending.pop(n)) / 1e3)
        if time.perf_counter() >= next_cmd and time.perf_counter() - t0 < seconds - 1:
            n = d.send("mark", "measure")
            pending[n] = time.perf_counter_ns()
            next_cmd = time.perf_counter() + random.uniform(0.2, 0.6)
        dl = nxt - time.perf_counter()
        if dl > 0:
            time.sleep(dl)
    res["lost_lines_counted"] = r.lost_lines
    res["seqlock_retries"] = r.torn_retries
    res["cmd_unacked"] = len(pending)
    res["frame_latency_us"] = stats(f_lat)
    res["state_latency_us"] = stats(s_lat)
    res["frame_copy_us"] = stats(f_copy)
    res["cmd_latency_us"] = stats(c_lat)
    Path(out).write_text(json.dumps(res), encoding="utf-8")
    d.close()
    r.close()


def suspend(pid, on):
    nt = ctypes.WinDLL("ntdll")
    k32 = ctypes.WinDLL("kernel32")
    k32.OpenProcess.restype = ctypes.c_void_p
    h = k32.OpenProcess(0x0800, False, pid)                     # PROCESS_SUSPEND_RESUME
    (nt.NtSuspendProcess if on else nt.NtResumeProcess)(ctypes.c_void_p(h))
    k32.CloseHandle(ctypes.c_void_p(h))


def scenario(name, seconds, reader_hz=None, always=False, hang_at=0, suspend_at=0):
    prefix = f"neuro.dash.meas.{os.getpid()}.{name}"
    bo, ro = OUT / f"_bot_{name}.json", OUT / f"_reader_{name}.json"
    for p in (bo, ro):
        p.unlink(missing_ok=True)
    bot = subprocess.Popen([PY, str(HERE / "measure.py"), "_bot", prefix, str(seconds), str(int(always)), str(bo)])
    rd = None
    time.sleep(1.0)                                             # (the bot loads its tick records first)
    if reader_hz:
        rd = subprocess.Popen([PY, str(HERE / "measure.py"), "_reader", prefix, str(seconds - 6), str(reader_hz),
                               str(hang_at), str(ro)])
        if suspend_at:
            time.sleep(suspend_at)
            pid = int(Path(str(ro) + ".pid").read_text(encoding="utf-8"))
            suspend(pid, True)
            time.sleep(10)
            suspend(pid, False)
        rd.wait()
    bot.wait()
    b = json.loads(bo.read_text(encoding="utf-8"))
    rows = np.array(b["rows"])
    rows = rows[30:]                                            # the first second: imports, first attach
    names = ["encode", "state", "frame", "log", "cmd"]
    res = {"scenario": name, "reader_hz": reader_hz, "always_frame": always, "hang_at_s": hang_at,
           "suspend_at_s": suspend_at, "bot_ticks": b["ticks"], "bot_late_ticks": b["late"],
           "cmds_acted": b["acted"], "frames_copied": int(rows[:, 7].sum()),
           "snapshot_bytes": stats(rows[:, 8], nd=0)}
    for i, nm in enumerate(names):
        res[f"{nm}_us"] = stats(rows[:, 1 + i])
    res["publish_total_us (state+frame+log+cmd)"] = stats(rows[:, 6])
    res["publish_total_with_encode_us"] = stats(rows[:, 6] + rows[:, 1])
    if hang_at or suspend_at:                                   # the reader's bad 10 s alone (it starts ~1 s late)
        at = 1.0 + (hang_at or suspend_at)
        m = (rows[:, 0] >= at + 0.2) & (rows[:, 0] < at + 9.8)
        res["during_the_hang"] = {"frames_copied": int(rows[m, 7].sum()), "ticks": int(m.sum()),
                                  "total_us": stats(rows[m, 6]), "frame_us": stats(rows[m, 3])}
    if rd is not None:
        res["reader"] = json.loads(ro.read_text(encoding="utf-8"))
    for p in (bo, ro, Path(str(ro) + ".pid")):
        p.unlink(missing_ok=True)
    return res


# ------------------------------------------------------------------ formats
def formats():
    recs = load_ticks(3000, 5)
    snaps = [slim(r, i) for i, r in enumerate(recs)]
    out = {"n": len(snaps)}
    STATES = {"live": 0, "dying": 1, "dead": 2}

    def pack(s):
        """Packed: a fixed head (k, t, cam, me, hp, mp, mode, held) + the tracker's mobs as 7-field rows; the brain's
        `u` (a nested, changing dict) stays JSON - there is no fixed layout for it."""
        tr = s["track"] or {}
        us = tr.get("us") or [0, 0, "", 0]
        mobs = tr.get("mobs") or []
        head = struct.pack("<Id4f4i2f8s8s", s["k"], s["t"], *(s["cam"] or (0, 0)), *(s["me"] or (0, 0)),
                           *[v or 0 for v in s["hp"] + s["mp"]], us[0] or 0, us[1] or 0,
                           (s["mode"] or "").encode()[:8], ",".join(s["held"] or []).encode()[:8])
        rows = struct.pack(f"<H{len(mobs) * 7}f", len(mobs),
                           *[v for m in mobs for v in (m[0], m[1], m[2], m[3], m[4], STATES.get(m[5], 3), m[6])])
        u = json.dumps(s["u"], separators=(",", ":")).encode()
        return head + rows + u

    def unpack(b):
        k, t, cx, cy, mx, my, hp, hpm, mp, mpm, ux, uy, mode, held = struct.unpack_from("<Id4f4i2f8s8s", b, 0)
        off = struct.calcsize("<Id4f4i2f8s8s")
        nm = struct.unpack_from("<H", b, off)[0]
        mobs = np.frombuffer(b, np.float32, nm * 7, off + 2).reshape(nm, 7)
        u = json.loads(b[off + 2 + nm * 28:])
        return k, mobs, u

    for name, enc, dec in [("json", lambda s: json.dumps(s, separators=(",", ":")).encode(), json.loads),
                           ("pickle5", lambda s: pickle.dumps(s, protocol=5), pickle.loads),
                           ("packed+u_json", pack, unpack),
                           ("json_without_u", lambda s: json.dumps({k: v for k, v in s.items() if k != "u"},
                                                                    separators=(",", ":")).encode(), json.loads)]:
        e_us, d_us, size = [], [], []
        for s in snaps:
            a = time.perf_counter_ns()
            b = enc(s)
            c = time.perf_counter_ns()
            dec(b)
            d = time.perf_counter_ns()
            e_us.append((c - a) / 1e3)
            d_us.append((d - c) / 1e3)
            size.append(len(b))
        out[name] = {"encode_us": stats(e_us, nd=2), "decode_us": stats(d_us, nd=2), "bytes": stats(size, nd=0)}
    (OUT / "formats.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


# ------------------------------------------------------------------ the log ring alone
def logring():
    out = {"ring_lines": LOG_N}
    cases = [("late_reader_after_600", 600, None), ("late_reader_after_3000", 3000, None),
             ("behind_by_1000_each_time", 20000, 1000), ("behind_by_1500_each_time", 20000, 1500)]
    for name, total, step in cases:
        prefix = f"neuro.dash.ring.{os.getpid()}.{name}"
        p = Publisher(prefix)
        got, lost = [], 0
        if step is None:                                      # the reader attaches after `total` lines
            for i in range(total):
                p.log(f"#{i + 1} line")
            r = Reader(prefix)
            r.attach()
            got = [n for n, t, c in r.lines()]
            lost = r.lost_lines
            ok_text = True
        else:
            r = Reader(prefix)
            r.attach()
            ok_text = True
            for i in range(total):
                p.log(f"#{i + 1} line")
                if (i + 1) % step == 0:
                    for n, t, c in r.lines():
                        got.append(n)
                        ok_text &= t == f"#{n} line"
            for n, t, c in r.lines():
                got.append(n)
            lost = r.lost_lines
        rep = len(got) - len(set(got))
        out[name] = {"written": total, "read": len(got), "first": got[0] if got else None,
                     "last": got[-1] if got else None, "lost_counted": lost, "repeated": rep,
                     "read_plus_lost_equals_written_since_attach": len(got) + lost,
                     "ascending": all(b > a for a, b in zip(got, got[1:])), "text_ok": ok_text}
        r.close()
        p.close()
    long = "x" * 2000
    p = Publisher(f"neuro.dash.ring.{os.getpid()}.long")
    r = Reader(f"neuro.dash.ring.{os.getpid()}.long")
    r.attach()
    p.log(long)
    (n, t, c), = r.lines()
    out["a 2000-char line"] = {"kept_chars": len(t), "cut_flag": c}
    r.close()
    p.close()
    (OUT / "logring.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def main():
    a = sys.argv[1:]
    if a and a[0] == "_bot":
        return role_bot(a[1], float(a[2]), bool(int(a[3])), a[4])
    if a and a[0] == "_reader":
        return role_reader(a[1], float(a[2]), float(a[3]), float(a[4]), a[5])
    OUT.mkdir(parents=True, exist_ok=True)
    if a and a[0] == "formats":
        return formats()
    if a and a[0] == "logring":
        return logring()
    seconds = float(a[a.index("--seconds") + 1]) if "--seconds" in a else 30.0
    only = set(a[a.index("--only") + 1].split(",")) if "--only" in a else None
    plan = [("S0", dict()), ("S0f", dict(always=True)), ("S1", dict(reader_hz=30)), ("S2", dict(reader_hz=60)),
            ("S3", dict(reader_hz=60, hang_at=10)), ("S4", dict(reader_hz=60, suspend_at=10))]
    res = {"seconds": seconds, "cpus": os.cpu_count(), "conditions": "CPU only; the game may or may not run; "
           "another session may use the machine; Ultimate Performance plan", "scenarios": []}
    for name, kw in plan:
        if only and name not in only:
            continue
        r = scenario(name, seconds, **kw)
        res["scenarios"].append(r)
        print(name, json.dumps({k: r[k] for k in ("publish_total_us (state+frame+log+cmd)", "frames_copied")}),
              flush=True)
    path = OUT / ("measure.json" if not only else f"measure_{'_'.join(sorted(only))}.json")
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
