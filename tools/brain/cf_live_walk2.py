"""cf_live_walk's question on the user's own jump-shots (CF, K3), which no forecast has chosen: flags against real near landings, by how long the TARGET is walked on, the others 0.9 s.

    python tools/brain/cf_live_walk2.py       -> careful/live/walk2.txt

The look = 0.4 s before the take-off (0.96 s before the landing, as the bot's choice); x_end = the take-off + a hop (91 px) the way he flies, or the take-off itself in place (his real take-off: the
brain would have to foretell that too). The target = the nearest living body on the shot's side within 330 px on our height. Survivors only.
"""
import cf_live_lib as V
import cf_live_table as T
import numpy as np
from cf_live_walk import walk

import cf_bot_shots as SH

B = V.B
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


for s in ("CF", "K3", "SW"):
    z, Q = SH.shots(s)
    sel = []
    for q in Q:
        i = z.at(q["t0"] - 0.4)
        y = z.y[z.at(q["t0"])]
        M = [m for m in z.mobs[i] if m[5] in B.LIVE and not z.die.get(m[0], 1e9) <= q["t"] + 0.95 and abs(m[3] - y) < 60]
        tg = min((m for m in z.mobs[i] if m[5] in B.LIVE and abs(m[3] - y) < 60 and 0 <= (m[2] - z.x[i]) * q["side"] < 330), key=lambda m: abs(m[2] - z.x[i]), default=None)
        q["w"] = (M, tg and tg[0])
        sel.append(q)
    real = np.array([q["g"] < 30 or q["hit"] for q in sel])
    hit = np.array([q["hit"] for q in sel])
    pr(s, "jump-shots", len(sel), "near or hit", int(real.sum()), "hits", int(hit.sum()))
    for ht, ho in ((0.9, 0.9), (0.5, 0.9), (0.35, 0.9), (0.2, 0.9), (0.0, 0.9), (0.0, 0.0), (0.35, 0.35)):
        f = np.array([any(max(0.0, abs(walk(z, m, ht if m[0] == q["w"][1] else ho) - q["xl"]) - m[4]) <= 30 for m in q["w"][0]) for q in sel])
        pr(f"   target {ht:.2f}, others {ho:.2f} s: flagged {f.sum():3} right {int((f & real).sum()):3} = {(f & real).sum() / max(1, f.sum()):.0%}; of the near ones seen {(f & real).sum() / real.sum():.0%}; hits seen {int((f & hit).sum())} of {int(hit.sum())}")
(V.LIVE_DIR / "walk2.txt").write_text("\n".join(OUT), encoding="utf-8")
