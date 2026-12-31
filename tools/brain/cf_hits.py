"""WHERE THE HITS COME FROM on CF and K3 (the careful recording, part 3): every hit with what we did, the mob, who walked into whom, how
long it had been near; the rate of hits per time and per opportunity of each situation; picture strips for the check by eye.

    python tools/brain/cf_hits.py table            -> careful/hits.json, prints
    python tools/brain/cf_hits.py strips CF|K3     -> careful/strips_<s>_<n>.png, 8 hits a page, 5 pictures a hit (-1.0, -0.5, -0.2, 0, +0.3 s)

CONTACT   the damage number's first frame (careful/touch_<s>.json, cf_touch.py), less nothing; without one the feet's throw (mv_g_events);
          without either the HUD's fall - 0.30 s (the median number -> HUD lag is printed). Sampled every 4th frame: up to 0.07 s late.
THE MOB   the size names its kind (83-99 Jr. Necki, 175-208 Ligator). The mob = the tracked mob of that kind whose body (Ligator +-43 px, Jr. Necki
          +-14) is nearest our feet over [contact - 0.35, contact + 0.05], its feet within 110 px of ours; gap over 60 px = `mob unseen`.
SITUATION at contact - 0.05 s, the first that fits (state() - the same function labels every frame of the play, for the rates):
  after a hit      an earlier hit's contact 0.05-2.5 s before (the game takes the next one 1.5 s later), no new floor since
  rope             hanging on a rope
  rope's top       standing or in the air within 1.0 s of leaving a rope at its top (our feet within 25 px of its top)
  off a rope       in the air after a leap off a rope elsewhere, or within 0.5 s of its landing
  landing down     in the air on the way to a LOWER floor (drop, fall, jump down), or within 0.5 s of its landing
  crossing up      in the air on the way to another floor, not lower, or within 0.5 s of its landing
  jump-shot        in the air from the same floor with a cast in the flight, or within 0.3 s after the landing
  hop              in the air from the same floor with no cast in the flight, or within 0.3 s after
  shooting         on the ground, a cast's cycle running (its key -> the swing's end)
  approach         on the ground, moving over 40 px/s, a cast later on this stay
  to the exit      on the ground, moving, no cast later on this stay
  standing         on the ground, none of these
  Where our tag is hidden the place comes from the keys (a jump key within 0.6 s = in the air): `by keys`.
WHO       over the 0.4 s before contact (body gap closing): our part of the closing = our speed toward the mob / (ours + the mob's), clipped 0-1:
          over 0.65 we walked into it, under 0.35 it walked into us, between = both.
NEAR      how long, unbroken but for 0.3 s, the mob had been within 200 px of us and 110 px of height before the contact; SEEN = since its track began.
"""
import bisect
import collections
import json
import sys

import cf_lib as L
import numpy as np

HALF = {29: 43.0, 18: 14.0}
SITS = ("after a hit", "rope", "rope's top", "off a rope", "landing down", "crossing up", "jump-shot", "hop", "shooting", "approach", "to the exit",
        "standing", "lost")


def feet(cp):
    ok = ~np.isnan(cp.me[:, 0])
    return np.interp(cp.T, cp.T[ok], cp.me[ok, 0]), np.interp(cp.T, cp.T[ok], cp.me[ok, 1]), ok


def flight_s(dy, jump):
    """seconds in the air to a floor dy px lower: g 2000 px/s2, fall 670 px/s at most, a jump's 554 px/s up, a drop's small hop"""
    v = 554.0 if jump else 0.0
    t = y = 0.0
    v = -v
    while y < dy or v < 0:
        v = min(670.0, v + 2000 / 240)
        y += v / 240
        t += 1 / 240
        if t > 3:
            break
    return t


class H:
    def __init__(self, s):
        self.s, self.d = s, L.load(s)
        d, a = self.d, self.d.a
        self.a, self.cp, self.T = a, a.cp, a.T
        self.x, self.y, self.ok = feet(self.cp)
        f = L.CAREFUL / f"touch_{s}.json"
        self.touch = json.loads(f.read_text(encoding="utf-8"))["events"] if f.exists() else []
        for e in self.touch:                                      # a MISS half hidden by our own numbers or the grass (3 of 3 by eye)
            if e["kind"] == "other" and e["violet"] > 200 and abs(e["t"] - 274.098) > 0.01:
                e["kind"] = "miss"
        self.hits = []
        # K3 274.5 s: a hit of 190 and the pet's +160 in one frame = -30, which mv_a2_lib takes for Claw Booster's cost (the number 190 is
        # on the picture, no Booster was cast): put back. The only such fall on the two captures
        more = [dict(t_hud=h["hp_t"], onset=h["t"], size=190) for h in d.hits if h["size"] == 30]
        for h in sorted(a.hits + more, key=lambda h: h["t_hud"]):
            e = next((e for e in self.touch if -0.05 <= h["t_hud"] - e["t"] <= 1.0), None)
            t, by = (e["t"], "number") if e else (h["onset"], "throw") if h["onset"] else (h["t_hud"] - 0.30, "HUD")
            self.hits.append(dict(t=float(t), by=by, hud=float(h["t_hud"]), size=abs(int(h["size"])), onset=h["onset"],
                                  kind=29 if abs(h["size"]) > 140 else 18))
        self.states()
        for h in self.hits:
            self.one(h)

    # ------------------------------------------------------------------ a label for every frame
    def states(self):
        a, T, n, cp = self.a, self.T, self.a.n, self.cp
        pl = a.pl.copy()
        jd = [t for t, _ in cp.pr.get("shift", [])]
        # our tag hidden: a jump key 0.08-0.62 s before = in the air, else on the ground
        hid = ~self.ok
        self.bykeys = hid
        for i in np.flatnonzero(hid & (pl != cp.ROPE)):
            k = bisect.bisect_right(jd, T[i] - 0.08) - 1
            pl[i] = cp.AIR if k >= 0 and T[i] - jd[k] < 0.62 else cp.STAND
        self.pl = pl
        lab = np.full(n, "", dtype="U14")

        def paint(i, j, name):
            s = lab[max(0, i):max(0, j)]
            s[s == ""] = name
        ix = lambda t: int(np.searchsorted(T, t))  # noqa: E731
        lab[pl == cp.ROPE] = "rope"
        tops = {-1 - k: float(v) for k, v in enumerate(a.g.rope_top)}
        self.ex, self.tr = [], []                                 # opportunities: rope exits at a top; ways to another floor
        e = np.flatnonzero(np.diff(np.r_[0, (a.pl == cp.ROPE).astype(int), 0]))
        for p, q in zip(e[::2], e[1::2]):
            if q >= n or T[q - 1] - T[p] < 0.1:
                continue
            r = int(a.nd[q - 1])
            top = abs(self.y[q - 1] - tops.get(r, 1e9)) <= 25
            if any(0 < T[q] - z["t"] < 0.4 for z in self.ex):
                continue
            self.ex.append(dict(t=float(T[q]), top=bool(top), rope=r, on=float(T[q] - T[p]), i=int(q)))
            if top:
                paint(q, ix(T[q] + 1.0), "rope's top")
            else:
                k = q
                while k < n and pl[k] == cp.AIR:
                    k += 1
                paint(q, ix(T[min(k, n - 1)] + 0.5), "off a rope")
        for x in a.X:
            if x["ropes"]:
                continue
            low = x["dy"] > 5
            # up to the last take-off: before it he may have stood in the grass
            t1 = x["t1"]
            if x["b"] == L.GROUND:                                    # the landing in the grass is seen late: the flight's own length
                t1 = min(t1, x["t0"] + flight_s(x["dy"], x["kind"].startswith("jump")) + 0.05)
            paint(x["i0"] + 1, ix(t1 + 0.5), "landing down" if low else "crossing up")
            self.tr.append(dict(t=x["t0"], t1=x["t1"], low=low, kind=x["kind"], a=x["a"], b=x["b"]))
        ct = [c["t"] for c in self.d.casts]
        e = np.flatnonzero(np.diff(np.r_[0, (pl == cp.AIR).astype(int), 0]))
        self.fl = []
        for p, q in zip(e[::2], e[1::2]):
            if T[min(q, n - 1)] - T[p] < 0.15 or (lab[p:q] != "").mean() > 0.5:
                continue
            shot = bisect.bisect_left(ct, T[p] - 0.12) < bisect.bisect_left(ct, T[min(q, n - 1)])
            self.fl.append(dict(t=float(T[p]), t1=float(T[min(q, n - 1)]), shot=shot))
            paint(p, ix(T[min(q, n - 1)] + 0.3), "jump-shot" if shot else "hop")
        for c in self.d.casts:
            paint(ix(c["t"]), ix(c["t"] + c["sw"]), "shooting")
        v = np.zeros(n)
        w = 6
        v[w:-w] = (self.x[2 * w:] - self.x[:-2 * w]) / np.maximum(T[2 * w:] - T[:-2 * w], 1e-3)
        self.v = v
        for i in np.flatnonzero(lab == ""):
            t = T[i]
            wk = cp.held(t, "left") or cp.held(t, "right") if hid[i] else abs(v[i]) > 40
            if not wk:
                lab[i] = "standing"
                continue
            k = bisect.bisect_left(ct, t)
            s = a.stay[i] if a.stay[i] >= 0 else -9
            end = a.S[s]["tb"] if s >= 0 else t + 3
            lab[i] = "approach" if k < len(ct) and ct[k] <= end + 0.05 else "to the exit"
        self.base = lab.copy()
        for h in self.hits:                                          # the second hit's window
            i, j = ix(h["t"] + 0.05), ix(h["t"] + 2.5)
            fl = a.floor[max(0, i - 6)]
            seg = np.arange(i, min(j, n))
            seg = seg[a.floor[seg] == fl]
            lab[seg] = "after a hit"
        self.lab = lab

    # ------------------------------------------------------------------ one hit
    def one(self, h):
        T, cp, x, y = self.T, self.cp, self.x, self.y
        i = cp.at(h["t"] - 0.05)
        h["sit"], h["base"] = str(self.lab[i]), str(self.base[i])
        h["hidden"], h["floor"] = bool(self.bykeys[i]), int(self.a.floor[i])
        j0, j1 = cp.at(h["t"] - 0.35), cp.at(h["t"] + 0.05)
        best = None
        for j in range(j0, j1 + 1):
            for m in cp.mobs[j]:
                if m[1] != h["kind"] or m[5] == "dying" or abs(m[3] - y[j]) > 110:
                    continue
                g = max(0.0, abs(m[2] - x[j]) - HALF[m[1]])
                if best is None or g <= best[0]:
                    best = (g, j, m)
        h.update(mob=None, gap=None, who=None, near=None, seen=None, side=None)
        h["pages"] = None
        ct = [c["t"] for c in self.d.casts]
        k = bisect.bisect_left(ct, h["t"]) - 1
        h["cast_ago"] = round(h["t"] - ct[k], 2) if k >= 0 else None
        if k >= 0 and h["cast_ago"] < 1.5:
            c = self.d.casts[k]
            h["cast_kind"] = c["kind"]
        if best is None or best[0] > 60:
            return
        mid = self.d.root.get(best[2][0], best[2][0])
        h["mob"], h["gap"] = int(mid), round(float(best[0]))
        tr = {}
        for j in range(cp.at(h["t"] - 12), j1 + 1):
            for m in cp.mobs[j]:
                if self.d.root.get(m[0], m[0]) == mid:
                    tr[j] = m
        js = sorted(tr)
        t = h["t"]
        near = t
        for j in reversed(js):
            if T[j] > t:
                continue
            m = tr[j]
            if abs(m[2] - x[j]) <= 200 and abs(m[3] - y[j]) <= 110:
                if near - T[j] > 0.3:
                    break
                near = T[j]
            elif near - T[j] > 0.3:
                break
        h["near"] = round(float(t - near), 2)
        h["seen"] = round(float(t - T[js[0]]), 2)
        b = cp.at(t)
        u = cp.at(t - 0.4)
        jb = min(js, key=lambda j: abs(j - b))
        ju = min(js, key=lambda j: abs(j - u))
        if T[jb] - T[ju] > 0.15:
            dt = T[jb] - T[ju]
            side = np.sign(tr[ju][2] - x[ju]) or 1.0
            us, mob = (x[jb] - x[ju]) / dt * side, -(tr[jb][2] - tr[ju][2]) / dt * side
            h["us"], h["mv"] = round(float(us)), round(float(mob))
            p, q = max(us, 0), max(mob, 0)
            vert = abs(y[jb] - y[ju]) > 60
            h["fell_on"] = bool(vert and abs(tr[ju][2] - x[ju]) <= HALF[h["kind"]] + 20)
            h["who"] = "neither (vertical)" if p + q < 20 else "we" if p / (p + q) > 0.65 else "mob" if p / (p + q) < 0.35 else "both"
        h["wounded"] = any(c["t"] < t and c.get("tg") == mid and c["how"] in ("react",) for c in self.d.casts[max(0, k - 8):k + 1])
        h["target"] = bool(k >= 0 and self.d.casts[k].get("tg") == mid)

    def secs(self):
        dt = np.where(self.d.play, self.a.dt, 0)
        return {s: float(dt[self.lab == s].sum()) for s in SITS}


def table():
    out = {}
    HS = {s: H(s) for s in ("K3", "CF")}
    for s, h in HS.items():
        play = float(h.a.dt[h.d.play].sum()) / 60
        sec = h.secs()
        n = collections.Counter(z["sit"] for z in h.hits)
        nb = collections.Counter(z["base"] for z in h.hits if z["sit"] == "after a hit")
        lag = [z["hud"] - z["t"] for z in h.hits if z["by"] == "number"]
        print(f"== {s}: {len(h.hits)} hits, play {play:.1f} min; contact by", collections.Counter(z["by"] for z in h.hits), "number -> HUD",
              np.round(np.percentile(lag, [0, 10, 50, 90, 100]), 2) if lag else None)
        for k in SITS:
            hp = sum(z["size"] for z in h.hits if z["sit"] == k)
            print(f"  {k:13} hits {n[k]:3} {n[k] / len(h.hits):5.0%}  time {sec[k]:6.0f} s {sec[k] / play / 60:5.1%}  a minute of it {n[k] / max(sec[k], 1e-9) * 60 if sec[k] else 0:5.2f}"
                  f"  an hour of play {n[k] / play * 60:5.1f}  HP {hp}")
        print("  after a hit, what it was otherwise:", dict(nb))
        for key in ("who", "kind", "cast_kind", "target", "wounded", "fell_on", "hidden", "floor"):
            print("  ", key, dict(collections.Counter(str(z.get(key)) for z in h.hits)))
        for key in ("near", "seen", "gap", "cast_ago"):
            v = [z[key] for z in h.hits if z.get(key) is not None]
            print("  ", key, "n", len(v), "p10/50/90/max", np.round(np.percentile(v, [10, 50, 90, 100]), 2))
        op = dict(tops=sum(z["top"] for z in h.ex), leaps=sum(not z["top"] for z in h.ex), down=sum(z["low"] for z in h.tr), up=sum(not z["low"] for z in h.tr),
                  jumpshots=sum(z["shot"] for z in h.fl), hops=sum(not z["shot"] for z in h.fl), casts=len(h.d.casts),
                  ground_casts=sum(c["kind"] in ("ground", "held") for c in h.d.casts), hits=len(h.hits))
        print("  opportunities", op)
        out[s] = dict(play_min=play, secs=sec, opp=op, hits=h.hits, trips=dict(collections.Counter(z["kind"] for z in h.tr)))
    (L.CAREFUL / "hits.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    return HS


def strip(h, z, offs=(-1.0, -0.5, -0.2, 0.0, 0.3), W=300, HH=200):
    """five pictures around the place of the hit, the same crop, 0.75 x"""
    import cv2
    cp = h.cp
    i = cp.at(z["t"])
    cx, cy = h.x[i], h.y[i] - 60
    row = []
    for o in offs:
        j = cp.at(z["t"] + o)
        img, cam = L.frame(h.s, float(h.T[j])), cp.cam[j]
        if np.isnan(cam[0]):
            cam = cp.cam[i]
        img = img.copy()
        u = (int(h.x[j] - cam[0]), int(h.y[j] - cam[1]))
        cv2.circle(img, u, 4, (0, 0, 255) if h.ok[j] else (0, 255, 255), -1)
        for m in cp.mobs[j]:
            if h.d.root.get(m[0], m[0]) == z["mob"]:
                q = (int(m[2] - cam[0]), int(m[3] - cam[1]))
                cv2.line(img, (int(q[0] - HALF[m[1]]), q[1] + 4), (int(q[0] + HALF[m[1]]), q[1] + 4), (255, 0, 255), 3)
        w, hh = 400, 270
        p = cv2.copyMakeBorder(img, hh, hh, w, w, cv2.BORDER_CONSTANT)
        a, b = int(cx - cam[0]) + w, int(cy - cam[1]) + hh
        a, b = min(max(a, w // 2), p.shape[1] - w // 2), min(max(b, hh // 2), p.shape[0] - hh // 2)
        c = p[b - hh // 2:b + hh // 2, a - w // 2:a + w // 2]
        row.append(cv2.resize(c, (W, HH)))
    r = np.hstack(row)
    bar = np.zeros((18, r.shape[1], 3), np.uint8)
    txt = (f"{z['n']}  t {z['t']:.2f} ({z['by']})  {'Ligator' if z['kind'] == 29 else 'Jr. Necki'} {z['size']}  {z['sit'].upper()} [{z['base']}]  floor {z['floor']}  who {z['who']} "
           f"us {z.get('us')} mob {z.get('mv')}  near {z['near']} s seen {z['seen']} s gap {z['gap']}  cast {z['cast_ago']} s ago {z.get('cast_kind', '')}{'  HIDDEN' if z['hidden'] else ''}")
    cv2.putText(bar, txt, (4, 13), 0, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, r])


def strips(s, pick=None, name=None):
    import cv2
    h = H(s)
    for k, z in enumerate(h.hits):
        z["n"] = f"{s}-{k}"
    L_ = h.hits if pick is None else [h.hits[k] for k in pick]
    per = 8 if pick is None else len(L_)
    for p in range(0, len(L_), per):
        cv2.imwrite(str(L.CAREFUL / (name or f"strips_{s}_{p // per}.png")), np.vstack([strip(h, z) for z in L_[p:p + per]]))


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table()
    elif sys.argv[1] == "strips":
        strips(sys.argv[2])
    elif sys.argv[1] == "sheet":                                     # sheet CF 0,4,7 NAME.png
        strips(sys.argv[2], [int(v) for v in sys.argv[3].split(",")], sys.argv[4])
