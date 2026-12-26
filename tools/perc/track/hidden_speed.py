"""The hidden name tag's cost (rows S1, S2 of its gate): the whole live perceiver of the card (cardperc.build: the fit, drops, trackers, HUD)
over the same frames at 30 looks a second, the code of REV and the checkout's in turns.

    python tools/perc/track/hidden_speed.py [--rev c5feb0e] [--rounds 3] [K3:100:150 K4:300:340 ...]      (capture : from s : to s)
    ... --holes 12 K1 K2 K3 B1     instead: this many holes (0.2 s or more) of each capture, drawn at random (seed 0), each from 1.5 s before it
Prints, per code, the ms of a look (`observe`, wall clock): tag visible (by the kept replay) and lost: p50 / p90 / p99 / max, and the parts of
our own place. Pinned to the performance cores (0-15), normal priority: run it only while the PC is quiet; the load is printed."""
import argparse
import ctypes
import json
import pickle
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

import hidden_cache as H

PARTS = ("self", "self_wide", "self_part", "self_learn", "scene", "locate")


def drawn(s, n):
    """[(from s, to s, counted from s)] of `n` random holes"""
    from hidden_strip import holes
    R = H.load(s)["rows"]
    hs = [(R[i]["t"], R[j]["t"]) for i, j in holes(R) if 0 < i and j < len(R) and R[j]["t"] - R[i - 1]["t"] >= 0.2 and R[i]["t"] > 5]
    pick = np.random.default_rng(0).permutation(len(hs))[:n]
    return [(a - 1.5, min(b, a + 4.0), a) for a, b in sorted(hs[i] for i in pick)]


def one(rev, spans, out, n=0):
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(0xFFFF))
    for p in (H.ROOT / "tools" / "perc" / "card", H.ROOT / "tools" / "perc" / "replay", H.ROOT / "tools" / "perc", H.ROOT):
        sys.path.insert(0, str(p))
    if rev:
        import run as replay
        sys.meta_path.insert(0, replay.GitSource(rev))
    import cardperc
    import frames as rec
    res = []
    for sp in spans:
        s, *span = sp.split(":")
        R = H.load(s)["rows"]
        cl = rec.clip(H.CAPS[s], False, "hidden_speed", card=True)
        at = json.loads(open(cl.run / "frames.jsonl", encoding="utf-8").readline())["at"]
        per = cardperc.build(cl.map_id, at[0] & 1, np.load(H.ROOT / "profiles" / f"{ {'N5': 'Neuralz', 'H2': 'Neuralz'}.get(s, 'Beeperz')}_tag.npy"))
        for a, b, count in drawn(s, n) if n else [(float(span[0]), float(span[1]), float(span[0]) + 2.0)]:      # (two seconds: warming up)
            for k in range(0, len(R), 2):
                if not a <= R[k]["t"] < b:
                    continue
                f = rec.read(cl.run, R[k]["frame"])
                t0 = time.perf_counter()
                per.observe(f, R[k]["t"], keys=[])
                ms = 1000 * (time.perf_counter() - t0)
                if R[k]["t"] >= count:
                    res.append((s, k, ms, {p: per.parts.get(p, 0.0) for p in PARTS}, per.facts.tag is not None, R[k]["tag"] is not None))
    Path(out).write_bytes(pickle.dumps(res))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spans", nargs="*", default=["K3:100:150", "K3:430:470", "K1:700:740", "K4:300:340"])
    ap.add_argument("--rev", default="c5feb0e")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--holes", type=int, default=0)
    ap.add_argument("--one", nargs=2)
    a = ap.parse_args()
    if a.one:
        return one("" if a.one[0] == "new" else a.one[0], a.spans, a.one[1], a.holes)
    got = {"new": [], a.rev: []}
    d = Path(tempfile.mkdtemp())
    for i in range(a.rounds):
        for w in ((a.rev, "new") if i % 2 == 0 else ("new", a.rev)):
            load = subprocess.run(["powershell", "-NoProfile", "-c", "(Get-CimInstance Win32_Processor).LoadPercentage"], capture_output=True,
                                  text=True).stdout.strip()
            subprocess.run([sys.executable, __file__, *a.spans, "--holes", str(a.holes), "--one", w, str(d / f"{w}_{i}.pkl")], cwd=H.ROOT, check=True)
            got[w].append(pickle.loads((d / f"{w}_{i}.pkl").read_bytes()))
            z = np.array([q[2] for q in got[w][-1]])
            print(f"round {i + 1} {w:8s} (PC load before {load} %): p50 {np.median(z):.2f} ms", flush=True)
    pc = lambda v: " / ".join(f"{x:.2f}" for x in np.percentile(v, [50, 90, 99, 100]))                   # noqa: E731
    for name, pick in (("the tag visible", lambda q: q[5]), ("the tag lost (by the old reader)", lambda q: not q[5])):
        print(f"== {name}: ms a look, p50 / p90 / p99 / max")
        for w, rounds in got.items():
            if not any(pick(q) for r in rounds for q in r):
                continue
            # the same look's fastest of the rounds: what the code costs, not what else the PC did
            by = {}
            for r in rounds:
                for q in r:
                    if pick(q):
                        by.setdefault((q[0], q[1]), []).append(q)
            best = [min(v, key=lambda q: q[2]) for v in by.values()]
            print(f"   {w:8s} {len(best)} looks: {pc([q[2] for q in best])};  mean {np.mean([q[2] for q in best]):.2f}   "
                  + "  ".join(f"{p} {np.mean([q[3][p] for q in best]):.2f}" for p in PARTS))


if __name__ == "__main__":
    main()
