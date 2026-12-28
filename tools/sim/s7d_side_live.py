"""PLAN-simulator 7d A, the last check: WHICH WAY A HIT THREW THE BOT in a live hunt no rule was found on (simulator-plan/s7d/rules_end.txt, written before). From ticks.jsonl alone. No game, no GPU.

    python tools/sim/s7d_side_live.py RUN_FOLDER ...

A hit: our HP number falls; the contact was 0.43 s before (12 hits: neuro/sim/look.py HP_S), and the throw the look from 0.15 s before that to 0.2 s after where our sideways speed jumps most. It is used when we were on
no rope, the throw is 40 px/s and more, the jump 60, and a living mob's body was within 14 px of ours (swamp_hits/side_bot.py's own choice). Only shares are told, not how often he was hit."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from h_lib import idle  # noqa: E402
from neuro.sim.rules import thrown_to  # noqa: E402

HP_S = 0.43
half: dict = {}


def width(kind: int) -> float:
    if kind not in half:
        q = json.loads((HERE.parents[1] / "assets/mcw/mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))["frames"]
        f = (q.get("stand") or q.get("move") or q.get("fly"))[0]
        half[kind] = (f["rb"][0] - f["lt"][0]) / 2
    return half[kind]


def read(folder: str) -> tuple:
    T, X, Y, P, H, M = [], [], [], [], [], []
    for ln in open(Path(folder) / "ticks.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        tr = r["timings"].get("track") or {}
        us = tr.get("us")
        if r["mode"] != "COMBAT" or not us or us[0] is None or r["obs"]["t"] is None:
            continue
        T.append(r["obs"]["t"]), X.append(us[0]), Y.append(us[1]), P.append(us[2]), H.append(r["obs"].get("hp_now")), M.append([m for m in tr.get("mobs") or [] if m[5] in ("live", "hit") and m[6]])
    return np.array(T), np.array(X, float), np.array(Y, float), P, H, M


def main(folders) -> None:
    idle()
    for folder in folders:
        T, X, Y, P, H, M = read(folder)
        at = lambda t: min(int(np.searchsorted(T, t)), len(T) - 1)                                  # noqa: E731
        new = old = n = apart = right = 0
        for i in range(1, len(T)):
            if H[i] is None or H[i - 1] is None or H[i] >= H[i - 1] or T[i] - T[i - 1] > 0.2:
                continue
            t0, best = T[i] - HP_S, None
            for u in np.arange(-0.15, 0.2, 0.033):
                k = at(t0 + u)
                if T[at(t0 + u + 0.17)] - T[at(t0 + u - 0.12)] > 0.4:
                    continue
                v0, v1 = (X[k] - X[at(t0 + u - 0.12)]) / 0.12, (X[at(t0 + u + 0.17)] - X[at(t0 + u + 0.03)]) / 0.14
                if best is None or abs(v1 - v0) > best[0]:
                    best = abs(v1 - v0), t0 + u, v0, v1
            if best is None:
                continue
            jump, t, v0, v1 = best
            k = at(t)
            if P[k] == "rope" or abs(v1) < 40 or jump < 60:
                continue
            q = [m for m in M[k] if abs(m[2] - X[k]) <= width(m[1]) + 14 and -34 <= m[3] - Y[k] <= 60]
            if not q:
                continue
            m = min(q, key=lambda m: abs(m[2] - X[k]))
            was = [z for z in M[at(t - 0.2)] if z[0] == m[0]]
            its = (m[2] - was[0][2]) / (T[k] - T[at(t - 0.2)]) if was and T[k] > T[at(t - 0.2)] else 0.0
            way, a, b = 1 if v1 > 0 else -1, thrown_to(v0, its, m[2] - X[k]), 1 if m[2] <= X[k] else -1
            n, new, old = n + 1, new + (a == way), old + (b == way)
            apart, right = apart + (a != b), right + (a != b and a == way)
        print(f"{Path(folder).name}: {n} throws usable; against our motion relative to the mob {100 * new / n:.0f} %, away from its middle {100 * old / n:.0f} %; where the two differ the first is right {right} of {apart}")


if __name__ == "__main__":
    main(sys.argv[1:])
