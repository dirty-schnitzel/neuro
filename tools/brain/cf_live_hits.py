"""EVERY HIT of the bot's hunt SW (cf_live_lib.py): the strips for the eye, the table by situation beside CF and K3, the opportunities.

    python tools/brain/cf_live_hits.py strips [k k ...]   -> careful/live/strips_SW_<n>.png: 6 a page, 6 pictures a hit (contact -1.0 -0.6 -0.3 -0.1 +0.1 +0.4 s); red dot our feet, bars the
                                                              mobs' bodies (pink: the nearest at the contact; its id), green tick = x_end of the shot last chosen
    python tools/brain/cf_live_hits.py table              -> careful/live/hits.json, hits.txt (needs the eye's codes, EYE)
"""
import bisect
import json
import sys

import cf_live_lib as V
import numpy as np

B = V.B
# the HUD's -30 at these times is no Booster (no cast in the log within 2 s; the log's own hit line says one): a hit of 190 and the potion in one frame. 803.51 +6 and 803.68 -30 = one hit of 184
EXTRA = [(165.33, 190), (1217.89, 190)]


def load():
    z = V.S("SW")
    for h in z.hits:
        if h["size"] < 60 and not h["hidden"]:
            h["size"] = h["size"] + 160                         # a fall of 15-47: a Ligator's 175-207 with the pet's Meat (+160) in the same frame
        if abs(h["hud"] - 803.51) < 0.05:
            h["size"] = 184.0
    for t, n in EXTRA:
        h = dict(hud=t, size=float(n), hidden=False)
        z._one(h)
        z.hits.append(h)
    z.hits.sort(key=lambda h: h["hud"])
    for k, h in enumerate(z.hits):
        h["n"] = k
        h["ekind"] = 29 if h["size"] > 140 else 18
        i = z.at(h["t"])
        best = None                                             # the mob again, of the kind the size names
        for j in range(z.at(h["t"] - 0.30), z.at(h["t"] + 0.12) + 1):
            for m in z.mobs[j]:
                if m[5] in B.LIVE and m[1] == h["ekind"] and abs(m[3] - z.y[j]) < 100:
                    g = max(0.0, abs(m[2] - z.x[j]) - m[4])
                    if best is None or g < best[0]:
                        best = (g, m[0])
        h["mob"], h["gap"] = (best[1], round(best[0])) if best else (None, None)
        h["floor"] = next((int(z.fl[q]) for q in range(i, max(0, i - 90), -1) if z.fl[q] >= 0), -1)
    return z


def acts(z):
    """[(t, row, options chosen)] of every look a shot, a step or an approach was taken on"""
    if not hasattr(z, "ch_"):
        z.ch_ = [(r["t"], k) for k, r in enumerate(z.R) if r["ch"]]
    return z.ch_


def chosen(z, t):
    a = acts(z)
    k = bisect.bisect_right(a, (t, 1 << 30)) - 1
    if k < 0:
        return None, None
    r = z.R[a[k][1]]
    c = r["ch"][-1]
    return r, next((o for o in r["opts"] or [] if o["name"] == c.get("chosen")), dict(name=c.get("chosen")))


_clk = []


def clock(z):
    if _clk:
        return _clk[0]
    sys.path[:0] = [str(B.ROOT / "tools" / "perc"), str(B.ROOT / "tools" / "perc" / "track")]
    import frames as F
    import mv_i0_card as I
    from keys_anatomy import stay_dir
    I.allow_card_clips()
    run = stay_dir(V.CARD)[0]
    tf = np.array([json.loads(ln)["t"] for ln in open(run / "frames.jsonl", encoding="utf-8")])
    a = [e["t"] for e in z.d["keys"] if e.get("down") and e["key"] == "shift"]
    b = [e["t"] for e in map(json.loads, open(run / "keys.jsonl", encoding="utf-8")) if e.get("down") and e.get("key") == "shift"]
    q = np.array([y - x for x in a for y in b if abs(y - x) < 30])
    hist, ed = np.histogram(q, bins=np.arange(-30, 30, 0.02))
    k = int(np.argmax(hist))
    off = float(np.median(q[(q >= ed[k] - 0.02) & (q <= ed[k + 1] + 0.02)]))
    print("clock offset", round(off, 3), "keys matched", int(hist[k]), "of", len(a), flush=True)
    _clk.append((F, run, tf, off))
    return _clk[0]


def pic(z, t, cx, cy, mob=None, xend=None, W=330, HH=230, w=440, hh=306, txt=""):
    import cv2
    F, run, tf, off = clock(z)
    j = z.at(t)
    img = F.picture(run, f"{int(np.argmin(np.abs(tf - (z.T[j] + off + (z.R[j]['L'] or 0.061))))):06d}.png").copy()
    cam = z.cam[j]
    if np.isnan(cam[0]):
        cam = z.cam[max(0, j - 10)]
    cv2.circle(img, (int(z.x[j] - cam[0]), int(z.y[j] - cam[1])), 4, (0, 0, 255) if z.ok[j] else (0, 255, 255), -1)
    for m in z.mobs[j]:
        q = (int(m[2] - cam[0]), int(m[3] - cam[1]))
        c = (120, 120, 120) if m[5] not in B.LIVE else (255, 0, 255) if m[0] == mob else (255, 160, 0)
        cv2.line(img, (int(q[0] - m[4]), q[1] + 4), (int(q[0] + m[4]), q[1] + 4), c, 3)
        cv2.putText(img, str(m[0]), (q[0] - 12, q[1] + 20), 0, 0.5, c, 1, cv2.LINE_AA)
    if xend is not None:
        cv2.line(img, (int(xend - cam[0]), int(cy - cam[1]) - 20), (int(xend - cam[0]), int(cy - cam[1]) + 80), (0, 255, 0), 2)
    p = cv2.copyMakeBorder(img, hh, hh, w, w, cv2.BORDER_CONSTANT)
    a, b = int(cx - cam[0]) + w, int(cy - 50 - cam[1]) + hh
    a, b = min(max(a, w // 2), p.shape[1] - w // 2), min(max(b, hh // 2), p.shape[0] - hh // 2)
    o = cv2.resize(p[b - hh // 2:b + hh // 2, a - w // 2:a + w // 2], (W, HH))
    if txt:
        cv2.putText(o, txt, (4, 14), 0, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
    return o


def strip(z, h, offs=(-1.0, -0.6, -0.3, -0.1, 0.1, 0.4)):
    import cv2
    i = z.at(h["t"])
    r, o = chosen(z, h["t"])
    row = np.hstack([pic(z, h["t"] + v, z.x[i], z.y[i], h["mob"], (o or {}).get("x_end"), txt=f"{v:+.1f} {z.lab[z.at(h['t'] + v)]}") for v in offs])
    bar = np.zeros((18, row.shape[1], 3), np.uint8)
    s = f"#{h['n']} t {h['t']:.2f} {'Lig' if h['ekind'] == 29 else 'NECKI'} {h['size']:.0f} fl {h['floor']} rule {h['sit'].upper()} mob {h['mob']} gap {h['gap']} | chosen {h['t'] - r['t']:.2f} s before: {o['name']} at {o.get('target')} touch {o.get('touch')} p {o.get('p')} x_end {o.get('x_end') and round(o['x_end'])} us {z.x[i]:.0f}" if o else ""
    cv2.putText(bar, s, (4, 13), 0, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, row])


def strips(pick):
    import cv2
    z = load()
    H = [z.hits[k] for k in pick] if pick else z.hits
    for p in range(0, len(H), 6):
        f = V.LIVE_DIR / f"strips_SW_{'pick' if pick else ''}{p // 6}.png"
        cv2.imwrite(str(f), np.vstack([strip(z, h) for h in H[p:p + 6]]))
        print(f, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "strips":
        strips([int(v) for v in sys.argv[2:]])
