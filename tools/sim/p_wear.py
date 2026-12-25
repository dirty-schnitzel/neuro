"""Measurement P: read a character's LOOK off recorded frames, with the client's own pictures: which hair, face, hat, coat, pants / overall, shoes, glove he shows.
1. a crop's pose = the composed frame that fits best with a plain look (p_match.py); only standing poses (stand1, alert) are kept;
2. slot after slot, every item of the slot is put on and the whole composed character is compared: score = the sum over its opaque pixels of
   min(|difference|, 60) - 30 (mean over B, G, R), over the crops: a pixel explained counts for the item, a wrong one against; two rounds.
Needs `p_export.ps1 -What slot` for the slots (alert,stand1 / default,backDefault / info). Output: <out>/wear_<tag>.json, wear_<tag>.png.
Run: .venv python tools/sim/p_wear.py TAG WEAPON_ID [HOW MANY CROPS]    (crops: p_who.py)"""
import ctypes, glob, json, sys, time
from pathlib import Path
sys.path.insert(0, "tools/sim")
import cv2, numpy as np
from p_look import ROOT, Img, Look, codes
from p_match import best, fit, table
from p_gear import names

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40); cv2.setNumThreads(1)
OUT = ROOT.parent; tag, weapon = sys.argv[1:3]
SLOTS = ["Hair", "Cap", "Face", "Coat", "Longcoat", "Pants", "Shoes", "Glove"]
START = {"Hair": "00030000", "Face": "00020000", "Coat": "01040002", "Pants": "01060002", "Shoes": "01072001"}
BODY = ["00002000", "00012000"]; cache = {}


class Item(Img):
    def __init__(self, slot, iid):
        self.t = {}
        for top in ("info", "alert", "stand1", "default", "backDefault"):
            f = ROOT / f"Slot/{slot}/{top}/{iid}.json"
            if f.exists(): self.t[top] = json.loads(f.read_text(encoding="utf-8"))
        self.t.setdefault("info", {})
        if slot in ("Coat", "Pants", "Shoes", "Glove"): self.t["info"] = {"vslot": {"Coat": "Ma", "Pants": "Pn", "Shoes": "So", "Glove": "GlGw"}[slot]}


def item(slot, iid):
    if (slot, iid) not in cache: cache[slot, iid] = Item(slot, iid)
    return cache[slot, iid]


PNG = {}


def look(w):
    ids = BODY + [i for i in w.values() if i] + [weapon]; lk = Look(BODY + [weapon]); lk.png = PNG
    lk.ids = ids; lk.img.update({i: item(s, i) for s, i in w.items() if i}); lk.cover = {}
    for i in sorted(ids, key=lambda i: (int(i) >= 1000000, int(i) // 10000 == 100, int(i))):
        for c in codes((lk.img[i].t.get("info") or {}).get("vslot")): lk.cover[c] = i
    return lk


def refit(w, crops):
    """Every crop's place again (+-3 px) with the look as it is now."""
    lk = look(w); out = []
    for c, a, n, right, _ in crops:
        p = lk.frame(a, n); p = p.flip() if right else p; d, dx, dy = fit(p.px, p.feet, c.astype(np.float32), 3); out.append((c, a, n, right, (dx, dy)))
    return out


def score(w, crops):
    lk = look(w); tot = 0; fr = {}
    for c, a, n, right, (dx, dy) in crops:
        if (a, n) not in fr: fr[a, n] = lk.frame(a, n)
        p = fr[a, n]; p = p.flip() if right else p; h, wd = p.px.shape[:2]; y, x = 130 + dy - p.feet[1], 100 + dx - p.feet[0]; t = c[y:y + h, x:x + wd]
        m = p.px[..., 3] > 200; tot += float((np.minimum(np.abs(t[m].astype(float) - p.px[..., :3][m]).mean(1), 60) - 30).sum())
    return tot / len(crops)


if __name__ == "__main__":
    HOW = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    nm = names(); w = {s: START.get(s) for s in SLOTS}; lk = look(w); tab = table(lk, ("stand1", "alert")); crops = []
    for f in sorted(glob.glob(str(OUT / "who" / f"{tag}_*.png"))):
        c = cv2.imread(f); b = best(tab, c, 2); d, dx, dy, a, n, s = b[0]
        crops.append((d, Path(f).name, c, a, n, s == "right", (dx, dy)))
        print(Path(f).name, [(round(q[0], 1), *q[1:]) for q in b[:2]])
    crops.sort(key=lambda q: q[0]); use = [q[2:] for q in crops[:HOW]]; print("used", [q[1] for q in crops[:HOW]]); t0 = time.time(); rep = {}
    for rnd in range(3):
        for s in SLOTS:
            if s == "Longcoat" and rnd == 0: continue
            ids = sorted({Path(f).stem for top in ("alert", "default") for f in glob.glob(str(ROOT / f"Slot/{s}/{top}/*.json"))})
            res = [(score({**w, s: None}, use), None)]
            for i in ids:
                try: res.append((score({**w, s: i, **({"Coat": None, "Pants": None} if s == "Longcoat" else {})}, use), i))
                except Exception: pass
            res.sort(key=lambda q: q[0]); now = score(w, use)
            if res[0][0] < now - 1:
                w[s] = res[0][1]
                if s == "Longcoat" and w[s]: w["Coat"] = w["Pants"] = None
            use = refit(w, use); rep[s] = [(round(q), i, nm.get(int(i)) if i else None) for q, i in res[:4]]; print(rnd, s, "->", w[s], nm.get(int(w[s])) if w[s] else None, rep[s], f"{time.time() - t0:.0f} s", flush=True)
    lk = look(w); md = []; T = []
    for c, a, n, right, (dx, dy) in use:
        p = lk.frame(a, n); p = p.flip() if right else p; h, wd = p.px.shape[:2]; y, x = 130 + dy - p.feet[1], 100 + dx - p.feet[0]; t = c[y:y + h, x:x + wd]; m = p.px[..., 3] > 200
        md.append(round(float(np.abs(t[m].astype(float) - p.px[..., :3][m]).mean()), 1)); u = np.full_like(c, 128); al = p.px[..., 3:] / 255; u[y:y + h, x:x + wd] = p.px[..., :3] * al + 128 * (1 - al); T.append(np.vstack([c[40:140, 40:160], u[40:140, 40:160]]))
    print("mean difference per crop", md, w, [q[4] for q in use]); cv2.imwrite(str(OUT / f"wear_{tag}.png"), cv2.resize(np.hstack(T), None, fx=2, fy=2, interpolation=0))
    (OUT / f"wear_{tag}.json").write_text(json.dumps(dict(look=w, names={s: nm.get(int(i)) for s, i in w.items() if i}, runners=rep, diff=md), indent=1), encoding="utf-8")
