"""MV-4 T: every left / right turn round (mv4_t_count.turns) sorted by THE KEYS ALONE, one rule for the bot and the user:
  back        the jump key goes down with the first walk key down (or up to 0.12 s before it), the second key 0-0.35 s after the jump, and the first attack after
              the jump comes with or after the second key, within 0.5 s of the jump: the backward jump-shot (the hop away, the star back)
  after shot  an attack press between the first key (0.15 s before it on) and the second: the first key was the shot's (its turn or its hop), the second
              goes the other way
  before shot no attack between, one within 0.45 s after the second key: the second key is a shot's
  walk        neither: a walk turned round. `rope`: up or down pressed within 0.5 s of it
Also the first key's hold (its up less its down), the time between the two downs, the gap between the first's up and the second's down.
    python tools/brain/mv4_t_keys.py          -> t\\keys.json + a table (L1, HH; REF, K1-K4, N5)"""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K

CAPS = ("REF", "K1", "K2", "K3", "K4", "N5")
CLS = ("back", "after shot", "before shot", "walk", "walk, rope")

def user(s):
    import mv_i0_card as I
    from capload import Cap
    cap = Cap("20261210_103325_2#0" if s == "REF" else I.CARD[s], need_state=False)
    pr = {k: [(p[0], p[1]) for p in cap.pr.get(k, [])] for k in ("left", "right", "up", "down", "space", "shift")}
    return pr, cap.dur, cap

def bot(n):
    pr, held = {k: [] for k in ("left", "right", "up", "down", "space", "shift")}, {}
    ks = K.hunt_keys(n)
    for t, k, d in ks:
        if k not in pr: continue
        if d and k not in held: held[k] = t
        elif not d and k in held: pr[k].append((held.pop(k), t))
    return {k: sorted(v) for k, v in pr.items()}, ks[-1][0] - ks[0][0], None

def between(v, a, b):
    i = np.searchsorted(v, a); return i < len(v) and v[i] < b

def sort_turns(pr):
    v = sorted([(p[0], k, p[1]) for k in ("left", "right") for p in pr[k]], key=lambda x: x[0])
    atk, jmp = np.array([p[0] for p in pr["space"]]), np.array([p[0] for p in pr["shift"]])
    ud = np.array(sorted(p[0] for k in ("up", "down") for p in pr[k]))
    out = []
    for i in K.turns([x[:2] for x in v]):
        t1, k1, u1 = v[i]; t2, k2, u2 = v[i + 1]
        u1 = u1 or t2; u2 = u2 or t2 + 9
        j = jmp[(jmp > t1 - .12) & (jmp <= t2) & (jmp >= t2 - .35) & (jmp < u1 + .03)]
        if len(j) and between(atk, t2 - .03, j[-1] + .5) and not between(atk, j[-1] - .02, t2 - .03): c = "back"
        elif between(atk, t1 - .15, t2): c = "after shot"
        elif between(atk, t2, t2 + .45): c = "before shot"
        else: c = "walk, rope" if between(ud, t1 - .5, t2 + .5) else "walk"
        out.append(dict(i=i, t=t1, dt=t2 - t1, held=u1 - t1, held2=u2 - t2, gap=t2 - u1, cls=c, s1=-1 if k1 == "left" else 1))
    return out

def q(x):
    x = np.array(x, float)
    return "-" if not len(x) else "n%d %s" % (len(x), "/".join("%.2f" % z for z in np.percentile(x, (0, 10, 50, 90, 100))))

if __name__ == "__main__":
    K.idle()
    res = {}
    for s in ("L1", "HH") + CAPS:
        pr, dur, cap = (bot if s in K.HUNTS else user)(s)
        T = sort_turns(pr); res[s] = dict(dur=dur, turns=T)
        c = Counter(x["cls"] for x in T)
        print(s, "min %.1f" % (dur / 60), "n", len(T), "/h %.0f" % (len(T) / dur * 3600), {k: (c[k], round(c[k] / dur * 3600)) for k in CLS}, "space", len(pr["space"]), "walk downs", len(pr["left"]) + len(pr["right"]))
        for k in CLS: print("     held1", k, q([x["held"] for x in T if x["cls"] == k]), "| dt", q([x["dt"] for x in T if x["cls"] == k]))
    json.dump(res, open(K.OUT / "keys.json", "w"))
