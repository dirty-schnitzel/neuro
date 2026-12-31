"""A headless dashboard: what the gates of PLAN-dashboard step 1 measure the bot with, and a console to press its
buttons by hand. It reads the real blocks of a running serve / record / replay.py.

    python tools/dash/client.py press KIND[=ARG] [...]        one command after the other, each with its ack's time
                                                              (control=on, control=off; `control` alone = a switch)
    python tools/dash/client.py watch [--seconds S] [--frames] [--hz 60] [--out FILE]
                                                              every snapshot (-> FILE, a JSON line each) and every line;
                                                              --frames: asks for the picture too
    python tools/dash/client.py acks [--n 40] [--kind flag] [--every 0.5]
                                                              n commands, their acks' times (G1.4: p99 <= 60 ms)
    python tools/dash/client.py phases [--seconds S]          every change of the phase and of "keys up", with its time
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from neuro.dash import channel as C  # noqa: E402


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))]


def spread(v, unit="ms") -> str:
    return (f"n {len(v)}, min {min(v):.1f} / p50 {q(v, .5):.1f} / p99 {q(v, .99):.1f} / max {max(v):.1f} {unit}"
            if v else "n 0")


def attach(prefix, wait=15.0) -> C.Reader:
    r, end = C.Reader(prefix, retry_s=0.1), time.perf_counter() + wait
    while not r.attach():
        if time.perf_counter() > end:
            sys.exit("no bot: no serve, record or replay has the blocks")
        time.sleep(0.05)
    return r


def ack(r, d, n, wait=15.0, frames=False) -> float | None:
    """ms until the bot's ack has reached command n."""
    t0 = time.perf_counter()
    while r.bot()["ack"] < n:
        d.beat(frames)
        if time.perf_counter() - t0 > wait:
            return None
        time.sleep(0.0005)
    return 1000 * (time.perf_counter() - t0)


def press(a, r, d):
    for item in a.kinds:
        kind, _, arg = item.partition("=")
        b = r.bot()
        ms = ack(r, d, d.send(kind, arg))
        print(f"{item:10s} while {b['phase']!r}: " + ("NO ACK in 15 s" if ms is None else f"ack {ms:.1f} ms"))
        time.sleep(0.2)
        for _, x in r.lines():
            print("   ", x)


def watch(a, r, d):
    out = open(a.out, "w", encoding="utf-8") if a.out else None
    end, next_t = time.perf_counter() + a.seconds, time.perf_counter()
    seen, frames, gaps, back, torn, ages, last = 0, 0, 0, 0, 0, [], None
    while time.perf_counter() < end:
        d.beat(a.frames)
        s = r.state()
        if s is not None:
            tick, t, raw = s
            ages.append((time.perf_counter_ns() - t) / 1e6)
            x = json.loads(raw)
            torn += x["tick"] != tick
            if last is not None and x.get("hunt") == last[0]:
                gaps += max(0, tick - last[1] - 1)
                back += tick <= last[1]
            last, seen = (x.get("hunt"), tick), seen + 1
            if out:
                out.write(raw.decode() + "\n")
        if a.frames and r.frame() is not None:
            frames += 1
        for _, line in r.lines():
            if not a.quiet:
                print(line)
        next_t += 1 / a.hz
        time.sleep(max(0.0, next_t - time.perf_counter()))
    print(f"snapshots {seen}: {gaps} missed, {back} repeated or out of order, {torn} torn; frames {frames}; age when read "
          f"{spread(ages)}; lines lost {r.lost_lines}; copies made again {r.torn}")


def acks(a, r, d):
    ms, lost = [], 0
    for _ in range(a.n):
        x = ack(r, d, d.send(a.kind), wait=3.0)
        lost += x is None
        ms += [] if x is None else [x]
        end = time.perf_counter() + a.every * random.uniform(0.6, 1.4)
        while time.perf_counter() < end:
            d.beat(False)
            time.sleep(0.01)
    print(f"{a.kind} while {r.bot()['phase']!r}: ack {spread(ms)}; not answered in 3 s: {lost}")


def phases(a, r, d):
    end, was, t0 = time.perf_counter() + a.seconds, None, time.perf_counter()
    worst = 0.0
    while time.perf_counter() < end:
        d.beat(False)
        b = r.bot()
        now = b["phase"], b["keys_up"], b["rec"], b["mode"]
        if now != was:
            print(f"{time.perf_counter() - t0:8.3f}s  {now[0]:20s} keys up: {str(now[1]):5s}  recording: {now[2]}  mode: {now[3]}"
                  f"   (the heartbeat's longest silence in the one before: {worst:.0f} ms)", flush=True)
            was, worst = now, 0.0
        worst = max(worst, b["age_ms"])
        time.sleep(0.001)


def kind_arg(item: str) -> str:
    if item.partition("=")[0] not in C.KINDS:
        raise argparse.ArgumentTypeError(f"{item!r}: the kind is not one of {', '.join(C.KINDS)}")
    return item


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prefix", default=C.PREFIX)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("press")
    p.add_argument("kinds", nargs="+", type=kind_arg, metavar="KIND[=ARG]", help=f"KIND: one of {', '.join(C.KINDS)}")
    p = sub.add_parser("watch")
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--hz", type=float, default=60.0)
    p.add_argument("--frames", action="store_true")
    p.add_argument("--quiet", action="store_true", help="do not print the lines")
    p.add_argument("--out")
    p = sub.add_parser("acks")
    p.add_argument("--n", type=int, default=40)
    p.add_argument("--kind", default="flag", choices=C.KINDS)
    p.add_argument("--every", type=float, default=0.5)
    p = sub.add_parser("phases")
    p.add_argument("--seconds", type=float, default=600.0)
    a = ap.parse_args()
    r = attach(a.prefix)
    d = C.Commands(a.prefix)
    try:
        {"press": press, "watch": watch, "acks": acks, "phases": phases}[a.cmd](a, r, d)
    except KeyboardInterrupt:
        pass
    finally:
        r.close()
        d.close()


if __name__ == "__main__":
    main()
