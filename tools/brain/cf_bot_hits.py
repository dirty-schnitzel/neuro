"""WHICH HITS THE BOT TAKES (its two live hunts of 2026-12-26), by the situations of the user's own table (cf_hits_eye.py), beside the user on the same maps.

    python tools/brain/cf_bot_hits.py table                   -> prints: every hit, the counts by the rule
    python tools/brain/cf_bot_hits.py strips L1|HH|K1|N5      -> careful/bot/strips_<s>_<n>.png: 6 pictures a hit (contact -1.0 -0.6 -0.3 -0.1 +0.1 +0.4 s); red dot = our feet, bar = the mob's body
"""
import collections
import json
import sys

import cf_bot_lib as B
import numpy as np


def table():
    for s in ("L1", "K1", "HH", "N5"):
        z = B.S(s)
        kills = len(z.exp)
        print(f"\n== {s} {B.WHO[s]}: {len(z.hits)} hits, play {60 * z.play_h:.1f} min = {len(z.hits) / z.play_h:.1f}/h, EXP steps {kills} ({kills / z.play_h / 60:.1f}/min) = {len(z.hits) / kills:.3f} a step, "
              f"HP {sum(h['size'] for h in z.hits):.0f} = {sum(h['size'] for h in z.hits) / z.play_h:.0f}/h, casts {len(z.casts)}")
        print("  casts by kind", dict(collections.Counter(c["kind"] for c in z.casts)), "| time", {k: round(v) for k, v in z.secs.items()}, "| tag not seen", round(1 - z.ok.mean(), 3))
        for k, h in enumerate(z.hits):
            print(f"  {s}-{k:2} t {h['t']:7.2f} size {h['size']:3.0f}{' HIDDEN' if h['hidden'] else ''} {h['sit']:20} floor {h['floor']:4} mob {h['mob']} kind {h['kind']} gap {h['gap']} who {h['who']} us {h.get('us')} mv {h.get('mv')} {'(tag hidden)' if h['hiddentag'] else ''}")
        print("  by the rule", dict(collections.Counter(h["sit"] for h in z.hits).most_common()))


def clock(z):
    """hunt / capture time -> (run folder, frame index function)"""
    import frames as F
    from keys_anatomy import stay_dir
    cap = dict(L1="20261226_104310_card#0", HH="20261226_005612_card#0", K1="20261222_163004_card#0", N5="20261222_235309_card#0")[z.s]
    run = stay_dir(cap)[0]
    tf = []
    for ln in open(run / "frames.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        tf.append(r["t"])
    tf = np.array(tf)
    off = 0.0
    if z.bot:                                                      # the two programs' clocks, by the same key events
        a = [e["t"] for e in z.d["keys"] if e["down"] and e["key"] == "shift"]
        b = [e["t"] for e in map(json.loads, open(run / "keys.jsonl", encoding="utf-8")) if e.get("down") and e.get("key") == "shift"]
        q = [y - x for x in a for y in b if abs(y - x) < 60]
        hist, ed = np.histogram(q, bins=np.arange(-60, 60, 0.02))
        k = int(np.argmax(hist))
        off = float(np.median([v for v in q if ed[k] - 0.02 <= v <= ed[k + 1] + 0.02]))
        off += float(np.median([r["t"] for r in ()]) if False else 0)
        print(z.s, "clock offset", round(off, 3), "keys matched", int(hist[k]), "of", len(a), "| 2nd", int(np.sort(hist)[-3]))
    return F, run, tf, off


def strip(z, h, F, run, tf, off, W=330, HH=230, offs=(-1.0, -0.6, -0.3, -0.1, 0.1, 0.4)):
    import cv2
    L = 0.06 if z.bot else 0.0                                      # the hunt's clock is the game's: its picture reached the recorder L later
    i = z.at(h["t"])
    row = []
    for o in offs:
        j = z.at(h["t"] + o)
        k = int(np.argmin(np.abs(tf - (z.T[j] + off + L))))
        img = F.picture(run, f"{k:06d}.png")
        cam = z.cam[j]
        if np.isnan(cam[0]):
            cam = z.cam[i]
        img = img.copy()
        cv2.circle(img, (int(z.x[j] - cam[0]), int(z.y[j] - cam[1])), 4, (0, 0, 255) if z.ok[j] else (0, 255, 255), -1)
        for m in z.mobs[j]:
            q = (int(m[2] - cam[0]), int(m[3] - cam[1]))
            cv2.line(img, (int(q[0] - m[4]), q[1] + 4), (int(q[0] + m[4]), q[1] + 4), (255, 0, 255) if m[0] == h["mob"] else (255, 160, 0) if m[5] in B.LIVE else (120, 120, 120), 3)
        w, hh = 440, 306
        p = cv2.copyMakeBorder(img, hh, hh, w, w, cv2.BORDER_CONSTANT)
        a, b = int(z.x[i] - cam[0]) + w, int(z.y[i] - 50 - cam[1]) + hh
        a, b = min(max(a, w // 2), p.shape[1] - w // 2), min(max(b, hh // 2), p.shape[0] - hh // 2)
        row.append(cv2.resize(p[b - hh // 2:b + hh // 2, a - w // 2:a + w // 2], (W, HH)))
    r = np.hstack(row)
    bar = np.zeros((18, r.shape[1], 3), np.uint8)
    cv2.putText(bar, f"{h['n']} t {h['t']:.2f} size {h['size']:.0f}{' HIDDEN BY POTION' if h['hidden'] else ''} rule: {h['sit'].upper()} gap {h['gap']} who {h['who']} us {h.get('us')} mob {h.get('mv')} offs {offs}", (4, 13), 0, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, r])


def strips(s):
    import cv2
    sys.path[:0] = [str(B.ROOT / "tools" / "perc"), str(B.ROOT / "tools" / "perc" / "track")]
    import mv_i0_card as I
    I.allow_card_clips()
    z = B.S(s)
    c = clock(z)
    for k, h in enumerate(z.hits):
        h["n"] = f"{s}-{k}"
    for p in range(0, len(z.hits), 6):
        f = B.OUT / f"strips_{s}_{p // 6}.png"
        cv2.imwrite(str(f), np.vstack([strip(z, h, *c) for h in z.hits[p:p + 6]]))
        print(f, flush=True)


if __name__ == "__main__":
    table() if sys.argv[1] == "table" else strips(sys.argv[2])
