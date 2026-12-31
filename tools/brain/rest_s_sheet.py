"""Rest brief, part S: the picture sheets, for judging by eye. Reads single frames of the videos on the processor.

    python tools/brain/rest_s_sheet.py hits      -> rest/s/hits_1.png, hits_2.png: 24 hits taken on a rope (all of K1-K4's hanging one first,
                                              then evenly over the captures): left the touch (HUD fall - 0.45 s), right the fall itself
    python tools/brain/rest_s_sheet.py passes    -> passes.png: every body overlap while hanging that cost no HP
    python tools/brain/rest_s_sheet.py frames NAME OUT T [T ...]      -> OUT.png: whole frames at these times
Drawn: our body (cyan, 55 px over the feet), the rope's top (yellow line), the mobs' body boxes (red; orange hopping).
"""
import sys

import cv2

from rest_s_lib import MCW, OUT, SCENE, json, load, np
from rest_s_mobs import info
from rest_s_ropes import LIVE
from neuro.track.graph import Graph
import mv_i0_card as I

I.allow_card_clips()
import frames as F  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402

_run, _g, _n = {}, {}, {}


def pic(d, i):
    s = d["s"]
    if s not in _run:
        _run[s] = stay_dir(d["cap"])[0]
        with open(_run[s] / "frames.jsonl", encoding="utf-8") as fh:           # a stay's frames are numbered from the session's start
            rows = [json.loads(v) for v in fh]
        _n[s] = (np.array([v["t"] for v in rows if not v.get("drop")]), [v["n"] for v in rows if not v.get("drop")])
    r, (t, n) = _run[s], _n[s]
    k = int(np.argmin(np.abs(t - d["T"][i])))
    name = f"{n[k]:06d}.png"
    return (F.picture(r, name) if s in I.CARD else F.read(r, name)).copy()


def crop(d, i, title, w=300, h=250, draw=True, up=150):
    p = pic(d, i)
    cx, cy = d["cam"][i]
    k = i
    while not np.isfinite(d["x"][k]) and k > 0:
        k -= 1
    x, y = d["x"][k] - cx, d["y"][k] - cy
    if not np.isfinite(x) or not np.isfinite(y):
        x, y = 683, 400
    x, y = int(x), int(y)
    if draw and np.isfinite(cx):
        cv2.line(p, (x, y), (x, y - 55), (255, 255, 0), 2)
        if d["nd"][k] < 0:
            g = _g.setdefault(d["map"], Graph.for_map(d["map"], MCW, edges=False))
            r = -1 - int(d["nd"][k])
            cv2.line(p, (x - 40, int(g.rope_top[r] - cy)), (x + 40, int(g.rope_top[r] - cy)), (0, 255, 255), 1)
        for m in d["mobs"][i]:
            if m[5] in LIVE and m[2] is not None:
                b = info(m[1])["walk_box"]
                mx, my = int(m[2] - cx), int(m[3] - cy)
                cv2.rectangle(p, (mx - b[0], my - b[1]), (mx + b[0], my - b[2]), (0, 0, 255), 1)
    p = cv2.copyMakeBorder(p, 300, 300, 400, 400, cv2.BORDER_CONSTANT)
    x, y = x + 400, y + 300
    c = p[y - up:y - up + h, x - w // 2:x + w // 2].copy()
    cv2.rectangle(c, (0, 0), (w, 15), (0, 0, 0), -1)
    cv2.putText(c, title, (3, 12), 0, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
    return c


def sheet(P, cols, name):
    while len(P) % cols:
        P.append(np.zeros_like(P[0]))
    im = np.vstack([np.hstack(P[k:k + cols]) for k in range(0, len(P), cols)])
    cv2.imwrite(str(OUT / name), im)
    print(OUT / name, im.shape)


def ix(d, t):
    return int(np.clip(np.searchsorted(d["T"], t), 0, len(d["T"]) - 1))


def main():
    w = sys.argv[1]
    D = {}
    if w == "hits":
        H = [h for h in json.loads((OUT / "ropes_hits.json").read_text(encoding="utf-8")) if h["rope_hit"] and h["rope"] >= 0]
        first = [h for h in H if h["hang"] or h["t"] in (234.8866, 1175.1994)]
        rest = [h for h in H if h not in first]
        H = first + [rest[k] for k in np.linspace(0, len(rest) - 1, 24 - len(first)).astype(int)]
        for part in (0, 1):
            P = []
            for n, h in list(enumerate(H, 1))[part * 12:(part + 1) * 12]:
                d = D.setdefault(h["s"], load(h["s"]))
                P += [np.hstack([crop(d, ix(d, h["t"] - 0.45), f"{n} {h['s']} {h['t']:.1f} -{h['size']:.0f} feet {h['below']:.0f} under top"),
                                 crop(d, ix(d, h["t"] + 0.05), f"at the fall, {h.get('kind')} {'HANG' if h['hang'] else ''}", draw=False)])]
            sheet(P, 3, f"hits_{part + 1}.png")
    elif w == "passes":
        P = []
        for p in json.loads((OUT / "passes.json").read_text(encoding="utf-8")):
            if p["clear"] < 0 or p["hit"] and p["side"] == "above":
                d = D.setdefault(p["s"], load(p["s"]))
                P.append(np.hstack([crop(d, ix(d, t), f"{p['s']} {t:.2f} {p['side']} {p['clear']:.0f} px") for t in (p["at"], p["at"] + 0.15, p["at"] + 0.4)]))
        sheet(P, 2, "passes.png")
    else:
        s, name, ts = sys.argv[2], sys.argv[3], [float(v) for v in sys.argv[4:]]
        d = load(s)
        P = []
        for t in ts:
            p = pic(d, ix(d, t))
            cv2.putText(p, f"{s} {t:.2f}", (500, 40), 0, 1.0, (0, 255, 255), 2)
            P.append(cv2.resize(p, (911, 512), interpolation=cv2.INTER_AREA))
        sheet(P, 2, name + ".png")


if __name__ == "__main__":
    main()
