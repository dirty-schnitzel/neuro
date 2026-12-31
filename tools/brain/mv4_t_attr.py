"""MV-4 T: WHO PRESSED EACH WALK KEY of a bot hunt, from the brain's own intents in the ticks (mv4_t_extract.py's pickle).
A down of side S belongs to the latest intent given before it (tick arrival <= the key) that can press S: a Play (its own turn tap, a moving shot's
key, a backward shot's away / side key), a Walk to S (named by the choice of that tick: approach / step / out; none: the walk through the last kill),
a Go (the way under way). load(name) -> (ticks, [Down]); Down.src, .tick (the intent's look), .place (the go's), .t, .side, .up."""
import bisect, json, pickle, re, sys
from types import SimpleNamespace as NS
import mv4_t_count as K

SD = {"left": -1, "right": 1}

def load(name):
    R = pickle.load(open(K.OUT / f"{name}.pkl", "rb"))
    arr = [r["arr"] if r["arr"] is not None else r["t"] for r in R]
    for i, r in enumerate(R):
        r["i"], r["a"] = i, arr[i]
    keys = K.hunt_keys(name)
    D, held = [], {}
    for t, k, d in keys:
        if k not in SD: continue
        if d and k not in held:
            x = NS(t=t, side=SD[k], up=None, i=len(D)); held[k] = x; D.append(x)
        elif not d and k in held:
            held.pop(k).up = t
    acts = []                                   # (time, look, act, chosen)
    for r in R:
        ch = next((c["chosen"] for c in r["choices"] if c["goal"] == "combat"), None)
        for a in r["acts"]:
            acts.append((r["a"], r["i"], a, ch))
    at = [a[0] for a in acts]
    for x in D:
        x.src, x.tick, x.act = "?", None, None
        j = bisect.bisect_right(at, x.t) - 1
        while j >= 0 and x.t - at[j] < 2.5:
            _, i, a, ch = acts[j]
            s = who(a, x, ch, R[i])
            if s:
                x.src, x.tick, x.act, x.ch = s, i, a, ch
                break
            j -= 1
        if x.tick is None: x.tick = min(bisect.bisect_right(arr, x.t), len(R)) - 1
    return R, D, keys

def who(a, x, ch, r):
    k, s = a["act"], a.get("side")
    if k == "go": return "go"
    if k == "walk":
        if s != x.side: return None
        if ch is None: return "walk-on"
        if ch.startswith("approach"): return "approach"
        if ch.startswith("step"): return "step"
        if ch.startswith("out"): return "out"
        return "walk-on" if ch.startswith(("linger", "go")) else "walk:" + ch
    if k == "turn": return "doubt" if s == x.side else None
    if k == "back_shot": return "back.side" if s == x.side else "back.away"
    if k == "jump": return "cross" if s == x.side else None
    if k in ("jump_shot", "ground_shot", "held_shot"):
        if s != x.side: return None
        return "shot.move" if a["moving"] else "shot.turn"
    return None

if __name__ == "__main__":
    K.idle()
    from collections import Counter
    for n in sys.argv[1:]:
        R, D, keys = load(n)
        ix = K.turns([(d.t, d.side) for d in D])
        print(n, "downs", Counter(d.src for d in D).most_common())
        c = Counter((D[i].src, D[i + 1].src) for i in ix)
        for k, v in c.most_common(): print("  ", v, k)
