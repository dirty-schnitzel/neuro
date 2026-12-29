"""TOUCHES (PLAN-damage: a mob's body on ours, shown by a damage number or a "MISS" over us) on CF and K3, off the picture - only where a touch
is possible, not the whole video: every 4th frame while a tracked mob's body is within 60 px sideways and 110 px in height of our feet, or a
mob is on the ground within 200 px of our last known place while our tag is hidden, and 1.2 s before each HP fall.

    python tools/brain/cf_touch.py CF | K3        -> careful/touch_<s>.json: events [t, x, size, violet, kind hit / miss / other, hud_dt], the windows

Pixels, sizes and kinds: damage_hits_purple.py's own functions. hit = an HP fall of ours 0-1.0 s after; miss = the size or the violet of a MISS;
other = anything else purple. An event under 0.9 s after the one before is the same text read twice (damage_hits_events.py).
A miss with no mob's body within 60 px over the 0.2 s before is `miss?` (another player's).
"""
import json
import sys

import cf_lib as L
import numpy as np

import damage_hits_purple as P

STEP = 4
P.SKIP_S = 0.2                              # every 4th frame is read: its onset looks back over two of ours (0.133 s)
HALF = {29: 43.0, 18: 14.0}
RUN = {}


def feet(cp):
    """our feet over the whole recording, holes bridged by a straight line"""
    ok = ~np.isnan(cp.me[:, 0])
    return np.interp(cp.T, cp.T[ok], cp.me[ok, 0]), np.interp(cp.T, cp.T[ok], cp.me[ok, 1]), ok


def windows(d):
    cp, n = d.a.cp, d.a.n
    x, y, ok = feet(cp)
    want = np.zeros(n, bool)
    for i in range(0, n, 2):
        for m in cp.mobs[i]:
            if m[5] in ("live", "hit", "tentative", "hidden") and abs(m[3] - y[i]) < 110 and abs(m[2] - x[i]) - HALF[m[1]] < (60 if ok[i] else 200):
                want[max(0, i - 6):i + 12] = True
    for h in d.a.hits:
        i = cp.at(h["t_hud"])
        want[max(0, i - 72):i + 6] = True
    return want, x, y, ok


def rows(s, i, fy):
    """The picture of frame i, only the rows the text can be in made back to BGR (the rest black): 4 times faster than the whole"""
    import frames as F
    from keys_anatomy import stay_dir
    L.I.allow_card_clips()
    if s not in RUN:
        RUN[s] = stay_dir(L.I.CARD[s])[0]
    k = F.read(RUN[s], f"{i:06d}.png")
    if k is None:
        return None
    a, b = max(0, int(fy) - P.TOP - 60), max(1, min(k.shape[0], int(fy) - P.BOTTOM + 90))
    out = np.zeros_like(k)
    out[a:b] = F.card_bgr(k[a:b])
    return out


def main(s):
    d = L.load(s)
    cp, T = d.a.cp, d.a.T
    want, x, y, ok = windows(d)
    idx = np.flatnonzero(want)
    idx = idx[idx % STEP == 0]
    print(s, "windows cover", round(float(want.mean()), 3), "frames read", len(idx), flush=True)
    counts, ev, op = [], [], []

    def close(e):
        size, vio = P.size_window(e["frames"], e["anchor"])
        ev.append(dict(t=round(float(e["t"]), 3), x=round(e["anchor"][0]), y=round(e["anchor"][1]), size=size, violet=vio))
    for k, i in enumerate(idx):
        t = float(T[i])
        for e in [e for e in op if t - e["t"] > P.WIN_S]:
            op.remove(e)
            close(e)
        cm = cp.cam[i]
        img = None if np.isnan(cm[0]) else rows(s, i, y[i] - cm[1])
        c = None if img is None else P.text_counts(img, x[i] - cm[0], y[i] - cm[1])
        counts.append((t, -1 if c is None else c[0]))
        if c is None:
            continue
        # the window's first frame: nothing known before it
        if P.onset_at(counts, len(counts) - 1) and not any(t - e["t"] < 0.3 for e in op):
            op.append(dict(t=t, anchor=(float(x[i]), float(y[i])), frames=[]))
        for e in op:
            e["frames"].append((img, (float(cm[0]), float(cm[1]))
                                , None))
        if k % 500 == 0:
            print(k, len(ev), flush=True)
    for e in op:
        close(e)
    hud = [h["t_hud"] for h in d.a.hits]
    out = []
    for e in sorted(ev, key=lambda e: e["t"]):
        if out and e["t"] - out[-1]["t"] < 0.9:
            continue
        f = next((h for h in hud if -0.05 <= h - e["t"] <= 1.0), None)
        e["hud_dt"] = None if f is None else round(float(f - e["t"]), 3)
        e["kind"] = P.kind_of(e["size"], e["violet"], e["hud_dt"])
        i = cp.at(e["t"])
        gap = min((max(0.0, abs(m[2] - x[j]) - HALF[m[1]]) for j in range(max(0, i - 12), i + 1) for m in cp.mobs[j]
                   if m[5] != "dying" and abs(m[3] - y[j]) < 110), default=999.0)
        e["gap"], e["seen"] = round(float(gap)), bool(ok[i])
        if e["kind"] == "miss" and gap > 60:
            e["kind"] = "miss?"
        out.append(e)
    un = [float(h) for h in hud if not any(-0.05 <= h - e["t"] <= 1.0 for e in out)]
    import collections
    print(s, collections.Counter(e["kind"] for e in out), "HP falls", len(hud), "without a text", un)
    (L.CAREFUL / f"touch_{s}.json").write_text(json.dumps(dict(events=out, without=un, cover=float(want.mean()), read=len(idx),
                                                              counts=[[round(a, 2), b] for a, b in counts])), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
