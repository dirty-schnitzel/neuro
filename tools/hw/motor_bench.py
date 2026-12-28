"""PLAN-motor.md step M1, the timing gate: a recorded key stream played through the Motor (or today's KeyDriver)
and the board, read back by this PC's key hook, while the real perception runs in the main thread.

    .venv\\Scripts\\python tools\\hw\\motor_bench.py COM8 [--cap "20261126_202434_4#0"] [--seconds 300]
        [--driver new|old] [--load perception|burn|none] [--switch-ms MS] [--timer-ms MS] [--lead 6] [--out NAME]
    .venv\\Scripts\\python tools\\hw\\motor_bench.py none ...        # no board, NOTHING IS PRESSED: only "written late"
    ... --stream FILE [--from S] [--seconds N]   # a key stream file in the capture's place (M2's board row:
                                                 # tools/brain/m2_board.py prints the two runs' commands)

Bench set-up (PLAN-motor stop rule 6): the board's USB plug in THIS PC, Notepad in front, hands off the keyboard;
at most 5 minutes; every key is released at the end. Every recorded key is typed as one of F13..F24 (keys no
program reacts to: the capture's own keys would type text and open menus), with the recording's times and holds.

What runs, as in a hunt:
- the main thread: the hunt loop's part - `tools/perf/bench.py`'s replay (the Perceiver, the self state and brain
  v2 on the fixture's frames, back to back: `--load perception`; needs `assets/scene`, so run it in the main
  folder or a worktree with it linked in), once a tick `motor.tick()` (the board's heartbeat) and the presses that
  begin within the next `LOOK` s, each asked with the driver's own verb: `tap(key, hold, after)`. Humanizing is
  off (no reaction pause, no variation), so each key event has one exact due time: down at the call + after, up
  one hold later;
- the driver's own thread (`--driver new`: neuro/motor/clock.py; `old`: runtime/keys.py KeyDriver) -> the bot's
  own send path (keyboard._send -> leonardo.Leonardo);
- the recorder's key hook in its own process, as when recording (runtime/keylog.py; time.perf_counter is one
  clock for both processes).

Printed and stored (F:\\dev\\maple-corpus\\work\\motor\\m1\\<NAME>\\: asked.jsonl, sent.jsonl, the hook's keys.jsonl,
seen.jsonl (the hook's, calibration off), report.json (+ the keymap, the stream's origin, the run's base: what
back_to_stream needs)), each beside the gate's number:
  written after its due time          p50 / p99 / max        (gate: p99 <= 1.0 ms, max <= 8 ms)
  seen by the hook after its due time  p50 / p99 / max, over 18 ms   (gate: none over 18; measurement 5: 5.27 / 8.97)
  seen after written (the link)        p50 / p99 / max
  a hold as seen against the hold asked: the share within 9 ms      (gate: >= 99 %)
  lost / doubled / out of order, flagged injected                     (gate: 0)
  the grid as seen (period, R; R at 8.0 ms)
"""
from __future__ import annotations

import argparse
import collections
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.append(str(HERE))
sys.path.append(str(ROOT))

OUT = Path(r"F:\dev\maple-corpus\work\motor\m1")
FNAMES = [f"f{13 + i}" for i in range(12)]       # the bench's key names; the firmware's codes 0xF0.. (F13..F24)
LOOK = 0.15                                      # a press is asked this long before it begins
MAX_S = 300.0                                    # stop rule 6


class Exact:
    """Humanizing off: every wait as asked."""

    @staticmethod
    def vary(secs):
        return secs

    @staticmethod
    def between(lo, hi):
        return lo


def presses_of(events: list, seconds: float, start: float | None = None) -> tuple:
    """The recording's whole presses of its 12 busiest keys in the `seconds` from `start` (its first event's time when
    None) -> ([(t, bench key, hold)] by t from `start`, {recorded key: bench key}, the keys left out)."""
    start = events[0]["t"] if start is None else start
    events = [e for e in events if 0.0 <= e["t"] - start <= seconds]
    counts = collections.Counter(e["key"] for e in events if e["down"])
    keymap = {k: FNAMES[i] for i, (k, _) in enumerate(counts.most_common(len(FNAMES)))}
    down, out = {}, []
    for e in events:
        k = e["key"]
        if k not in keymap:
            continue
        if e["down"]:
            down.setdefault(k, e["t"])
        elif k in down:
            t = down.pop(k)
            out.append((t - start, keymap[k], e["t"] - t))
    return sorted(out), keymap, sorted(set(counts) - set(keymap))


def pct(v, scale=1000.0) -> dict | None:
    if len(v) == 0:
        return None
    v = np.asarray(v, float) * scale
    return {"n": int(len(v)), "min": round(float(v.min()), 3), "p50": round(float(np.percentile(v, 50)), 3),
            "p90": round(float(np.percentile(v, 90)), 3), "p99": round(float(np.percentile(v, 99)), 3),
            "max": round(float(v.max()), 3)}


def best_grid(t_ms) -> dict:
    best = (0.0, 0.0)
    for T in np.arange(1.0, 20.0001, 0.05):
        ph = 2 * np.pi * (t_ms % T) / T
        best = max(best, (float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())), round(float(T), 2)))
    return {"period_ms": best[1], "R": round(best[0], 3)}


def r_at(t_ms, T) -> float:
    ph = 2 * np.pi * (np.asarray(t_ms) % T) / T
    return round(float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())), 3)


def grids(ts) -> dict | None:
    """The best period of the times and of the gaps between neighbours (tools/brain/keys_anatomy.py's two
    questions), and R at the board's 8.0 ms and the user's keyboard's 7.5 ms."""
    if len(ts) < 3:
        return None
    t = np.sort(np.asarray(ts, float)) * 1000.0
    d = np.diff(t)
    d = d[(d > 0) & (d < 2000)]
    return {"times": best_grid(t), "gaps": best_grid(d), "gaps_R_at_8.0": r_at(d, 8.0), "gaps_R_at_7.5": r_at(d, 7.5),
            "gaps_R_at_15.6": r_at(d, 15.6)}


def analyse(asked: list, sent: list, seen: list | None) -> dict:
    """`asked` [{"key", "t", "secs", "fed_late"}] (a press: down due at t, up at t + secs), `sent` [{"t", "key",
    "down"}] (the writes), `seen` the same from the hook (+ "inj"; None: no board) -> the report. Events are paired
    per key and direction by their order; a key whose counts differ is counted lost / doubled and left out of the
    timings."""
    def split(ev):
        out = collections.defaultdict(lambda: ([], []))
        for e in ev:
            out[e["key"]][0 if e["down"] else 1].append(e["t"])
        return out
    A = collections.defaultdict(list)
    for a in asked:
        A[a["key"]].append(a)
    S, N = split(sent), split(seen or [])
    rep = {"presses_asked": len(asked), "events_sent": len(sent), "asked_late": sum(1 for a in asked if a["fed_late"])}
    wl, not_sent = [], 0
    sl, link, hold_err, lost, doubled = [], [], [], 0, 0
    for k, a in A.items():
        sd, su = S[k]
        not_sent += abs(len(a) - len(sd)) + abs(len(a) - len(su))
        if len(sd) != len(a) or len(su) != len(a):
            continue
        wl += [sd[i] - a[i]["t"] for i in range(len(a))] + [su[i] - a[i]["t"] - a[i]["secs"] for i in range(len(a))]
        if seen is None:
            continue
        nd, nu = N[k]
        for got, want in ((nd, sd), (nu, su)):
            lost += max(0, len(want) - len(got))
            doubled += max(0, len(got) - len(want))
        if len(nd) != len(a) or len(nu) != len(a):
            continue
        sl += [nd[i] - a[i]["t"] for i in range(len(a))] + [nu[i] - a[i]["t"] - a[i]["secs"] for i in range(len(a))]
        link += [nd[i] - sd[i] for i in range(len(a))] + [nu[i] - su[i] for i in range(len(a))]
        hold_err += [abs((nu[i] - nd[i]) - a[i]["secs"]) for i in range(len(a))]
    rep["events_not_sent_or_extra"] = not_sent
    rep["written_after_due_ms"] = pct(wl)
    rep["grid_sent"] = grids([e["t"] for e in sent])
    rep["grid_sent_holds"] = _hold_grid(sent)
    if seen is None:
        return rep
    one_key = 0                                                # a key's own downs and ups must alternate
    state = {}
    for e in seen:
        if state.get(e["key"], False) == e["down"]:
            one_key += 1
        state[e["key"]] = e["down"]
    idx, n = {}, collections.Counter()                         # the place of each sent event, by key and direction
    for i, e in enumerate(sent):
        idx[(e["key"], e["down"], n[(e["key"], e["down"])])] = i
        n[(e["key"], e["down"])] += 1
    n, order = collections.Counter(), []
    for e in seen:
        order.append(idx.get((e["key"], e["down"], n[(e["key"], e["down"])])))
        n[(e["key"], e["down"])] += 1
    order = [i for i in order if i is not None]
    swaps = [abs(sent[a]["t"] - sent[b]["t"]) for a, b in zip(order, order[1:]) if a > b]
    rep.update({
        "events_seen": len(seen), "lost": lost, "doubled": doubled, "out_of_order_one_key": one_key,
        "out_of_order_two_keys": len(swaps), "out_of_order_two_keys_written_apart_ms": pct(swaps),
        "flagged_injected": sum(1 for e in seen if e.get("inj")),
        "hook_lag_5ms_or_more": sum(1 for e in seen if e.get("lag")),
        "seen_after_due_ms": pct(sl), "seen_after_due_over_18ms": sum(1 for x in sl if x > 0.018),
        "seen_after_written_ms": pct(link),
        "hold_seen_minus_asked_abs_ms": pct(hold_err),
        "holds_within_9ms": round(float(np.mean(np.asarray(hold_err) <= 0.009)), 4) if hold_err else None,
        "grid_seen": grids([e["t"] for e in seen]), "grid_seen_holds": _hold_grid(seen)})
    return rep


def _hold_grid(ev) -> dict | None:
    down, h = {}, []
    for e in ev:
        if e["down"]:
            down[e["key"]] = e["t"]
        elif e["key"] in down:
            h.append(e["t"] - down.pop(e["key"]))
    return best_grid(np.asarray(h) * 1000.0) if len(h) >= 3 else None


def back_to_stream(seen: list, keymap: dict, base_t: float, origin: float) -> list:
    """The hook's events (bench keys, times from the run's t0) -> the played stream's own keys on its own clock: a
    press due at stream time T was due at base_t + (T - origin)."""
    back = {v: k for k, v in keymap.items()}
    return [{"t": e["t"] - base_t + origin, "key": back[e["key"]], "down": e["down"]} for e in seen if e["key"] in back]


def file_keys(path: str) -> list:
    """A key stream written as JSON lines ({"t", "key", "down"}; resynth.py run's streams), sorted by time."""
    ev = [json.loads(s) for s in Path(path).read_text(encoding="utf-8").splitlines() if s.strip()]
    return sorted(ev, key=lambda e: e["t"])


def stay_keys(cap: str) -> list:
    import glob
    from neuro import config
    for p in glob.glob(str(Path(config.CORPUS) / "*" / "*" / "*" / "stay.json")):
        if json.loads(Path(p).read_text(encoding="utf-8")).get("seg") == cap:
            f = Path(p).parent / "keys.jsonl"
            ev = [json.loads(s) for s in f.read_text(encoding="utf-8").splitlines() if s.strip()]
            return sorted((e for e in ev if not e.get("inj")), key=lambda e: e["t"])
    raise SystemExit(f"{cap}: no capture with that id in the bank")


def run_logger(path: str, t0: float) -> None:
    from neuro.runtime.keylog import KeyLogger
    log = KeyLogger(path, t0).start()
    print("ready" if not log.error else f"error {log.error}", flush=True)
    sys.stdin.readline()
    log.stop()


def make_load(kind: str):
    """-> (one tick of the hunt loop's work, its name)."""
    if kind == "none":
        return (lambda: time.sleep(0.005)), "none (5 ms sleeps)"
    if kind == "burn":
        def burn():
            t0, x = time.perf_counter(), 0
            while time.perf_counter() - t0 < 0.010:      # pure Python: holds the interpreter
                x += 1
            time.sleep(0.006)
        return burn, "burn (10 ms of Python in every 16)"
    sys.path.append(str(ROOT / "tools" / "perf"))
    sys.path.append(str(ROOT / "tools" / "perc"))
    import cv2
    import bench as perf
    import frames as rec
    sys.path.append(str(ROOT / "tests"))
    from old_sim import SimDriver
    files = perf.fixture_frames()
    per, me, brain, _ = perf.build(perf.ANT4)
    shift = rec.xshift(Path(files[0]).parent)
    imgs = [rec.unshift(cv2.imread(str(p)), shift) for p in files]
    drv, st = SimDriver(), {"i": 0, "t": 0.0}

    def tick():
        st["i"] += 1
        st["t"] += 0.06
        obs = per.observe(imgs[st["i"] % len(imgs)], st["t"])
        drv.keys(st["t"])
        brain.step(st["t"], obs, me.update(st["t"], obs.me_map, obs.map_pos, drv.want), drv)
    for _ in range(12):                                  # the first CUDA calls are not a hunt's tick
        tick()
    return tick, f"perception (tools/perf/bench.py's replay, {len(imgs)} frames in a loop, back to back)"


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--logger":
        run_logger(sys.argv[2], float(sys.argv[3]))
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("port", help="the adapter's port (COM8), or `none`: no board, nothing pressed")
    ap.add_argument("--cap", default="20261126_202434_4#0")
    ap.add_argument("--stream", default=None, help="a key stream file (JSON lines) in the capture's place")
    ap.add_argument("--from", dest="start", type=float, default=0.0, help="--stream: seconds after its first event")
    ap.add_argument("--seconds", type=float, default=MAX_S)
    ap.add_argument("--driver", default="new", choices=("new", "old"))
    ap.add_argument("--load", default="perception", choices=("perception", "burn", "none"))
    ap.add_argument("--switch-ms", type=float, default=None, help="config Motor.switch_s for this run, in ms")
    ap.add_argument("--timer-ms", type=int, default=None, help="config Motor.timer_ms for this run (0 = Windows' own)")
    ap.add_argument("--lead", type=float, default=6.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    a.seconds = min(a.seconds, MAX_S)
    board = a.port.lower() != "none"
    from neuro import keyboard, leonardo
    from neuro.config import Config, Humanize
    from neuro.procperf import prefer_performance
    print(prefer_performance())
    cfg = Config()
    if a.switch_ms is not None:
        cfg.motor.switch_s = a.switch_ms / 1000.0
    if a.timer_ms is not None:
        cfg.motor.timer_ms = a.timer_ms
    out = OUT / (a.out or f"{a.driver}_{a.load}" + ("" if board else "_noboard"))
    out.mkdir(parents=True, exist_ok=True)
    if a.stream:
        src = file_keys(a.stream)
        origin = src[0]["t"] + a.start
        a.cap = Path(a.stream).name
    else:
        src = stay_keys(a.cap)
        origin = src[0]["t"]
    stream, keymap, left_out = presses_of(src, a.seconds, origin)
    print(f"{a.cap}: {len(stream)} presses in {a.seconds:g} s, typed as F13.. ({keymap}); left out: {left_out or 'none'}")
    tick, load_name = make_load(a.load)
    print(f"load: {load_name}")

    t0 = time.perf_counter()
    sent, leo, logger = [], None, None
    if board:
        leonardo.CODES.update({n: 0xF0 + i for i, n in enumerate(FNAMES)})
        leo = leonardo.Leonardo(a.port)
        keyboard.use_sender(leo)
        print(f"switch to Notepad, hands off: the board types F13..F24 in {a.lead:g} s, for {a.seconds:g} s", flush=True)
        time.sleep(a.lead)
        logger = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--logger", str(out / "keys.jsonl"),
                                   repr(t0)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=str(ROOT))
        print("the hook: " + logger.stdout.readline().strip(), flush=True)

    down = set()

    def send(key, up):
        if up != (key in down):                          # the KeyDriver's own repeat of a held key: the board
            return                                       # (Leonardo.send) drops it, so it is no write
        (down.discard if up else down.add)(key)
        if board:
            keyboard._send(key, up)
        sent.append({"t": time.perf_counter() - t0, "key": key, "down": not up})
    focused = (lambda: leo.ok) if board else (lambda: True)
    hcfg = Humanize()
    hcfg.react_min_s = hcfg.react_max_s = hcfg.release_min_s = hcfg.release_max_s = hcfg.tap_gap_s = 0.0
    if a.driver == "new":
        from neuro.motor.motor import Motor
        drv = Motor(send, focused, Exact(), hcfg, link=leo, mcfg=cfg.motor, t0=t0)
    else:
        from neuro.runtime.keys import KeyDriver
        drv = KeyDriver(send, focused, Exact(), hcfg)
    asked, ticks, status, waiting, refused = [], [], "ok", [], 0
    try:
        if board:                                        # calibration: each key once -> its name in the hook's log
            for n in FNAMES:
                leo.send(n, False)
                time.sleep(0.03)
                leo.send(n, True)
                time.sleep(0.03)
            time.sleep(0.3)
        drv.start()
        base = time.perf_counter() + 0.5
        i, end = 0, base + (stream[-1][0] + stream[-1][2] if stream else 0) + 0.5
        while time.perf_counter() < end:
            a0 = time.perf_counter()
            if not focused():
                status = "the link was lost"
                break
            if a.driver == "new":
                drv.tick()
            while i < len(stream) and base + stream[i][0] - time.perf_counter() <= LOOK:
                waiting.append(stream[i])
                i += 1
            again = []
            for t, key, secs in waiting:
                now = time.perf_counter()
                after = max(0.0, base + t - now)
                if drv.tap(key, secs, after=after):
                    asked.append({"key": key, "t": now + after - t0, "secs": secs, "fed_late": base + t < now})
                elif now < base + t + 0.5:
                    again.append((t, key, secs))         # this key's last press still waits: asked again next tick
                else:
                    refused += 1                         # never taken: left out, counted
            waiting = again
            tick()
            ticks.append(time.perf_counter() - a0)
        time.sleep(0.3)
    finally:
        drv.release_all()
        drv.stop()
        if board:
            leo.release_all()
            time.sleep(0.3)
            line = leo.stats()
            leo.close()
            keyboard.use_sender(None)
            logger.stdin.write("\n")
            logger.stdin.flush()
            logger.wait(5)
    seen = None
    if board:
        raw = [json.loads(s) for s in (out / "keys.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
        names = [e["key"] for e in raw if e["down"]][:len(FNAMES)]
        back = dict(zip(names, FNAMES))
        typed = [e for e in raw if e["key"] in back]
        other = len(raw) - len(typed)
        seen = [dict(e, key=back[e["key"]]) for e in typed[2 * len(FNAMES):] if not e.get("end")]
    rep = {"cap": a.cap, "seconds": a.seconds, "driver": a.driver, "load": load_name, "port": a.port, "status": status,
           "switch_ms": 1000 * cfg.motor.switch_s if a.driver == "new" else None,
           "timer_ms": cfg.motor.timer_ms if a.driver == "new" else None,
           "ticks": pct(ticks), "presses_in_the_stream": len(stream), "presses_never_taken": refused,
           "keys_left_out": left_out, "keymap": keymap, "origin": origin, "base_t": base - t0}
    rep.update(analyse(asked, sent, seen))
    if board:
        rep.update({"board": line, "other_keys_in_the_hooks_log": other,
                    "calibration_ok": len(back) == len(FNAMES)})
    if a.driver == "new":
        rep["motor"] = drv.late_line()
    (out / "asked.jsonl").write_text("\n".join(json.dumps(x) for x in asked), encoding="utf-8")
    (out / "sent.jsonl").write_text("\n".join(json.dumps(x) for x in sent), encoding="utf-8")
    if seen is not None:                                 # the hook's events, the calibration taken off, bench keys
        (out / "seen.jsonl").write_text("\n".join(json.dumps(x) for x in seen), encoding="utf-8")
    (out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
