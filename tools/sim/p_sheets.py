"""Measurement P: the sheets and the cost of one look. Run: .venv python tools/sim/p_sheets.py poses|compare|effects|cost
poses    <out>/sheet_poses_<name>.png   every frame a star thrower needs, facing left and right, a red line at the feet, the delay in ms
compare  <out>/sheet_compare.png        the game | the composed frame laid on the same pixels | what differs (x3), Beeperz as he is seen on 12-22
effects  <out>/sheet_effects.png        stars, Lucky Seven, the buffs, digits, tombstone, level up
cost     <out>/cost.json                files, MB, seconds to load and compose all of a look, the composed atlas"""
import json
import sys
import time
sys.path.insert(0, "tools/sim")
import cv2
import numpy as np
from p_look import ROOT, Look, over, where

OUT = ROOT.parent
SEEN = "00002000,00012000,00020000,00030000,01057037,01007102,01072038,01082037,01472001".split(",")      # Beeperz as the frames show him (p_gear.py)
PLAIN = "00002000,00012000,00020000,00030000,01040002,01060002,01072001,01082002,01472022".split(",")
ACT = ["stand1", "alert", "alert2", "walk1", "jump", "rope", "ladder", "prone", "proneStab", "sit", "dead", "swingO1", "swingO2", "swingO3", "stabO1", "stabO2"]


def put(dst, src, x, y, a=1.0):
    """src (BGRA) over a BGR picture, cut at the edges."""
    h, w = src.shape[:2]; x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0: return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32); al = s[..., 3:] / 255 * a; d = dst[y0:y1, x0:x1]
    d[:] = (s[..., :3] * al + d * (1 - al)).round().astype(np.uint8)


def label(im, s, y=12, col=(0, 0, 0)): cv2.putText(im, s, (3, y), 0, .38, col, 1, cv2.LINE_AA)


def poses(ids, name):
    lk = Look(ids); rows = []
    for a in ACT:
        t = []
        for n in lk.frames(a)[:4]:
            p = lk.frame(a, n)
            for q, s in ((p, "L"), (p.flip(), "R")):
                c = np.full((96, 120, 3), 200, np.uint8); put(c, q.px, 60 - q.feet[0], 86 - q.feet[1]); c[86, 45:75] = (0, 0, 255); label(c, f"{a}:{n} {p.delay} {s}"); t.append(c)
        while len(t) < 8: t.append(np.full((96, 120, 3), 200, np.uint8))
        rows.append(np.hstack(t))
    cv2.imwrite(str(OUT / f"sheet_poses_{name}.png"), cv2.resize(np.vstack([np.hstack(rows[k:k + 2]) for k in range(0, len(rows), 2)]), None, fx=1, fy=1))
    print(name, "not there:", sorted({str(m) for m in lk.missing}))


def compare():
    lk = Look(SEEN); rows = {r["file"]: r for r in json.loads((OUT / "match.json").read_text())}; T = []
    pick = [("throw1", 0.0), ("walk_right", 0.97), ("air2", .33), ("rope", 0), ("throw1", .2), ("throw1", .4), ("throw1", .65), ("throw2", .7), ("throw1", .7)]
    for tag, dt in pick:
        r = [r for r in rows.values() if r["tag"] == tag and abs(r["dt"] - dt) < .01 and (tag != "rope" or r["best"][0][3] == "ladder")][0]
        c = cv2.imread(str(OUT / "crops" / r["file"])); m, dx, dy, a, n, s = r["best"][0]; p = lk.frame(a, n); p = p.flip() if s == "right" else p
        x, y = 100 + dx - p.feet[0], 130 + dy - p.feet[1]; b = c.copy(); g = np.full_like(c, 200); put(b, p.px, x, y); put(g, p.px, x, y)
        d = np.minimum(np.abs(b.astype(int) - c) * 3, 255).astype(np.uint8); w = slice(42, 142), slice(35, 165); t = [cv2.resize(v[w], None, fx=3, fy=3, interpolation=0) for v in (c, g, b, d)]
        for v, s2 in zip(t, (f"GAME {r['file']}", f"COMPOSED {a}:{n} {s}", "composed laid on the game", f"difference x3 (mean {m:.1f})")): label(v, s2, 14, (0, 255, 255) if v is not t[1] else (0, 0, 0)); cv2.line(v, (180, (130 + dy - 42) * 3), (210, (130 + dy - 42) * 3), (0, 0, 255), 1)
        T.append(np.vstack(t))
    cv2.imwrite(str(OUT / "sheet_compare.png"), np.hstack(T))


def effects():
    j = lambda f: json.loads((ROOT / f"{f}.json").read_text(encoding="utf-8")); lk = Look(SEEN); R = []

    def strip(title, frames, h, ox, oy, w, pose=None):
        t = []; frames = [f for f in frames if "$c" in f]
        for f in frames[:12]:
            c = np.full((h, w, 3), 90, np.uint8)
            if pose: p = lk.frame(*pose); put(c, p.px, ox - p.feet[0], oy - p.feet[1])
            o = f.get("origin", [0, 0]); put(c, cv2.imread(str(ROOT / f["$c"][2]), -1), ox - o[0], oy - o[1]); t.append(c)
        r = np.hstack(t); label(r, title, 12, (255, 255, 255)); R.append(r)
    num = lambda d: [d[k] for k in sorted((k for k in d if k.isdigit()), key=int)]
    stars = [f for i in range(11) for f in num(j(f"Item/stars/{2070000 + i:08d}"))[:1]]; strip("stars 02070000-10, bullet/0", stars, 50, 30, 30, 60)
    s7 = j("Skill/4001003"); strip("Lucky Seven effect (with swingO1:2)", num(s7["effect"]), 90, 115, 80, 170, ("swingO1", 2)); strip("Lucky Seven hit/0", num(s7["hit"]["0"]), 70, 35, 40, 70)
    for i, n, h in (("4101001", "Haste effect", 90), ("4101000", "Claw Booster effect", 90), ("4001001", "Dark Sight effect", 120), ("0001002", "Nimble Feet effect", 130), ("0001001", "Recovery effect", 140)):
        d = j(f"Skill/{i}"); strip(n, num(d["effect"]), h, 80, h - 10, 160, ("alert", 0))
        if "affected" in d: strip(n + ": affected", num(d["affected"]), h, 80, h - 10, 160, ("alert", 0))
    B = j("Effect/BasicEff")
    for k in ("NoRed0", "NoRed1", "NoCri0", "NoCri1", "NoViolet0", "NoViolet1"): strip(k + " 0-9" + (", Miss" if "Miss" in B[k] else ""), num(B[k]) + ([B[k]["Miss"]] if "Miss" in B[k] else []), 60, 52, 52, 104)
    T = j("Effect/Tomb"); strip("tombstone fall 0, 6, 12-19, land", [T["fall"][str(k)] for k in (0, 6, 12, 13, 14, 15, 16, 17, 18, 19)] + num(T["land"]), 70, 55, 60, 110)
    strip("LevelUp 0, 3, 6 ... 18", num(B["LevelUp"])[::3], 350, 150, 345, 300, ("stand1", 0))
    w = max(r.shape[1] for r in R); cv2.imwrite(str(OUT / "sheet_effects.png"), np.vstack([cv2.copyMakeBorder(r, 0, 2, 0, w - r.shape[1], cv2.BORDER_CONSTANT, value=(90, 90, 90)) for r in R]))


def cost():
    exp = {}
    for ids, name in ((SEEN, "Beeperz as seen"), (PLAIN, "plain clothes, Beginner's Garnier")):
        t0 = time.perf_counter(); lk = Look(ids); t1 = time.perf_counter(); pic = {}; used = set()
        for a in ACT:
            for n in lk.frames(a): pic[a, n] = lk.frame(a, n); used |= {q[5] for q in pic[a, n].parts}
        t2 = time.perf_counter()
        for a, n in pic: lk.frame(a, n)
        t3 = time.perf_counter(); allf = []; bad = []
        for a in lk.actions():
            for n in lk.frames(a):
                try: allf.append(lk.frame(a, n))
                except Exception as e: bad.append((a, n, repr(e)))
        png = sum(len(cv2.imencode(".png", p.px)[1]) for p in pic.values()); have = [ROOT / q for q in used]
        exp[name] = dict(frames=len(pic), part_pictures=len(used), part_kb=round(sum(f.stat().st_size for f in have) / 1024, 1), exported_pictures=sum(1 for i in ids for _ in (ROOT / "png" / where(i)).glob("*.png")),
                         exported_kb=round(sum(f.stat().st_size for i in ids for f in (ROOT / "png" / where(i)).glob("*.png")) / 1024), json_kb=round(sum((ROOT / f"{where(i)}.json").stat().st_size for i in ids) / 1024),
                         load_json_ms=round((t1 - t0) * 1e3), read_and_compose_ms=round((t2 - t1) * 1e3), compose_again_ms=round((t3 - t2) * 1e3), composed_png_kb=round(png / 1024, 1), composed_raw_kb=round(sum(p.px.nbytes for p in pic.values()) / 1024),
                         every_action_frames=len(allf), failed=bad)
    print(json.dumps(exp, indent=1)); (OUT / "cost.json").write_text(json.dumps(exp, indent=1))


if __name__ == "__main__":
    for w in sys.argv[1:]:
        if w == "poses": poses(SEEN, "beeperz_seen"); poses(PLAIN, "plain")
        else: {"compare": compare, "effects": effects, "cost": cost}[w]()
