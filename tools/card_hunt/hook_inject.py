"""Injects the probe key (F24, vk 0x87) with SendInput, for hook_bot.py's hook to swallow (it reaches no window while that
hook is in). One press = a key-down and a key-up; each event's scan field carries its number (seq % 250 + 1) so the hook's
side can be matched to it; perf_counter_ns is noted just before and just after each SendInput call.

    python tools/card_hunt/hook_inject.py OUT.json --wait-file F --stop-file F --blocks 0:30,3:45,10:30 [--cycles N]

`--blocks`: rate (presses a second; 0 = none) : seconds, played in order, `--cycles` times. The gap between two presses is
drawn uniformly in 0.4-1.6 / rate; a press is held 30-90 ms (at most 60 % of its gap). Starts when the wait file exists
(the bot's hook is in), ends early when the stop file exists (the bot is done).
"""
import argparse
import ctypes
import json
import random
import time
from ctypes import wintypes as w
from pathlib import Path

PROBE_VK = 0x87
KEYEVENTF_KEYUP = 0x0002
ns = time.perf_counter_ns


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", w.WORD), ("wScan", w.WORD), ("dwFlags", w.DWORD), ("time", w.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("mouseData", w.DWORD), ("dwFlags", w.DWORD), ("time", w.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("u", _U)]


u32 = ctypes.WinDLL("user32", use_last_error=True)
u32.SendInput.argtypes = [w.UINT, ctypes.POINTER(INPUT), ctypes.c_int]


def send(seq, up):
    i = INPUT(type=1)
    i.u.ki = KEYBDINPUT(PROBE_VK, seq % 250 + 1, KEYEVENTF_KEYUP if up else 0, 0, seq)
    t0 = ns()
    n = u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
    return t0, ns(), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--wait-file", type=Path, required=True)
    ap.add_argument("--stop-file", type=Path, required=True)
    ap.add_argument("--blocks", required=True)
    ap.add_argument("--cycles", type=int, default=1)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    blocks = [(float(r), float(s)) for r, s in (b.split(":") for b in a.blocks.split(","))] * a.cycles
    while not a.wait_file.exists():
        if a.stop_file.exists():
            return
        time.sleep(0.01)
    ev, spans, seq = [], [], 0
    try:
        for rate, secs in blocks:
            b0 = ns()
            end = b0 + secs * 1e9
            while ns() < end and not a.stop_file.exists():
                if rate <= 0:
                    time.sleep(0.05)
                    continue
                gap = rnd.uniform(0.4, 1.6) / rate
                hold = rnd.uniform(0.03, min(0.09, 0.6 * gap))
                t_press = time.perf_counter()
                for up in (False, True):
                    t0, t1, n = send(seq, up)
                    ev.append((seq, up, t0, t1, n, rate))
                    seq += 1
                    if not up:
                        time.sleep(hold)
                left = gap - (time.perf_counter() - t_press)
                if left > 0:
                    time.sleep(left)
            spans.append((rate, b0, ns()))
            if a.stop_file.exists():
                break
    finally:
        a.out.write_text(json.dumps({"events": ev, "blocks": spans}), encoding="utf-8")
        print(f"sent {len(ev)} events in {len(spans)} blocks", flush=True)


if __name__ == "__main__":
    main()
