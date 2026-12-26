"""MV-4 T: (1) turns an hour against the window (0.3-3 s), bot and user, by the keys-only classes (mv4_t_keys); (2) all backward jump-shots by the keys (the
side key opposite to the walk key that was down at the jump goes down after the jump and not later than 0.03 s after the attack): an hour, and how long the away key was down
before the jump, how it began; (3) the first walk key after a shot, to the other side than the shot's own walk key: s after the ATTACK key.
   -> t\\window.json      python tools/brain/mv4_t_window.py"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, mv4_t_keys as Y

def main():
    K.idle(); res = {}
    for s in ("L1", "HH", "REF", "K1", "K2", "K3", "K4", "N5"):
        pr, dur, _ = (Y.bot if s in K.HUNTS else Y.user)(s); h = dur / 3600
        v = sorted([(p[0], -1 if k == "left" else 1, p[1] or p[0]) for k in ("left", "right") for p in pr[k]])
        rate = {w: round(len(K.turns([x[:2] for x in v], w)) / h) for w in (.3, .45, .6, .8, 1., 1.5, 2., 3.)}
        atk, jmp = [p[0] for p in pr["space"]], [p[0] for p in pr["shift"]]
        a = np.array(atk); back, jumpshots, last = [], 0, -9
        for j in jmp:
            if j - last < .25: continue
            last = j
            k = np.searchsorted(a, j - .02)
            if k >= len(a) or a[k] > j + .5: continue
            jumpshots += 1
            down = [x for x in v if x[0] <= j + .02 and x[2] >= j - .03]
            if not down: continue
            aw = down[-1]
            sd = [x for x in v if j - .02 < x[0] <= a[k] + .03 and x[1] == -aw[1]]
            if sd: back.append((j, round(j - aw[0], 3), round(sd[0][0] - j, 3), round(sd[0][0] - aw[0], 3)))
        after = []
        for i in range(len(a)):
            if i and a[i] - a[i - 1] < .25: continue
            p = [x for x in v if a[i] - .6 < x[0] <= a[i] + .02]
            nx = next((x for x in v if x[0] > a[i] + .02), None)
            nxt_a = next((z for z in a[i + 1:] if z - a[i] > .25), 1e9)
            if p and nx and nx[1] != p[-1][1] and nx[0] < nxt_a and nx[0] - a[i] < 2: after.append(nx[0] - a[i])
        res[s] = dict(rate=rate, back=back, n_js=jumpshots, after=after, dur=dur)
        q = lambda x: Y.q(x)
        print(s, rate, "| shots", len(a), "jumpshots/h %d" % (jumpshots / h), "back/h %d (n%d)" % (len(back) / h, len(back)), "away before jump", q([b[1] for b in back]), "away<.6 share %.2f" % np.mean([b[3] < .6 for b in back] or [0]))
        print("      walk to the other side after the attack key: /h %d" % (len(after) / h), q(after), "<.35: %d/h" % (sum(x < .35 for x in after) / h))
    json.dump(res, open(K.OUT / "window.json", "w"))
main()
