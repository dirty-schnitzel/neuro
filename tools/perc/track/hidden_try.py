"""The hidden name tag: a PROTOTYPE of finding ourselves by what is visible of our name tag and of our body, run over the crops of
hidden_crops.py in time order, as live: the pictures are learned only from looks whose tag was read exactly, before the hole.

    python tools/perc/track/hidden_try.py run K1 K2 ...      -> OUT/try/<short>.pkl: per hole look the best place of each candidate
    candidates: tag (its visible part), body, both

One pixel of a picture put at a place says: INFORMATIVE the picture and the expected scene differ there by more than INF; of those SEEN the
frame shows the picture's value (TOL), ABSENT it shows the scene; EXCUSED (not counted) = scenery of a layer above ours is drawn there and
the frame shows it. The tag's picture = c + b x the scene behind it (its box is see-through), b and c per pixel learned from exact looks.
"""
import pickle
import subprocess
import sys
import time

import numpy as np

import hidden_cache as H
import hidden_crops as X

INF, TOL = 14.0, 9.0
BW, BH, BX, BY = 136, 104, 68, 104            # the body's window: its size, the tag's middle top inside it
UI = ((0, 0, 215, 195), (1140, 45, 1366, 160), (930, 620, 1085, 705), (-999, 700, 2999, 2000))     # hud.UI_RECTS, the chat's rectangle as world
GRAY = np.array([.114, .587, .299], np.float32)


class Look:
    """A crop as arrays: I grey picture, E grey expected scene, flags; (ox, oy) = where the crop's top-left is on the screen"""

    def __init__(self, a, ox, oy, card, layer):
        self.I = card.to_bgr(a[..., :3]).astype(np.float32) @ GRAY
        self.E = a[..., 3:6].astype(np.float32) @ GRAY
        b = a[..., 6]
        self.known, self.shows, cov = (b & 1) > 0, (b & 2) > 0, (b >> 2) > layer
        ui = np.zeros(cov.shape, bool)
        for x0, y0, x1, y1 in UI:
            ui[max(0, y0 - oy):max(0, y1 - oy), max(0, x0 - ox):max(0, x1 - ox)] = True
        if ox < 0:
            ui[:, :-ox] = True
        if ox + ui.shape[1] > 1366:
            ui[:, 1366 - ox:] = True
        if oy < 0:
            ui[:-oy] = True
        self.hid = cov & self.shows | ui                     # nothing of us can be seen there
        self.ox, self.oy = ox, oy


class TagModel:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.s = np.zeros((5, h, w), np.float64)            # n, E, I, EE, EI
        self.b = self.c = None

    def learn(self, L, x, y):
        q = (slice(y, y + self.h), slice(x, x + self.w))
        m = (L.known[q] & ~L.hid[q]).astype(np.float64)
        e, i = L.E[q].astype(np.float64), L.I[q].astype(np.float64)
        if self.b is not None:
            m *= np.abs(self.c + self.b * e - i) <= 25      # (a mob, a number over the tag)
        self.s += np.stack([m, m * e, m * i, m * e * e, m * e * i])
        n, se, si, see, sei = self.s
        n = n + 1e-6
        var = see / n - (se / n) ** 2
        cov = sei / n - se * si / n / n
        self.b = np.clip((cov + 0.3 * 25) / (var + 25), 0, 1).astype(np.float32)          # a weak prior: 0.3 of the scene
        self.c = (si / n - self.b * se / n).astype(np.float32)
        self.n = n


class Body:
    """one picture of us: pixels (dx, dy from the tag's middle top) and values"""

    def __init__(self, t, m, v):
        self.t0 = self.t = t
        self.hits = 0
        self.m, self.v, self.key, self.few = m, v, None, None

    def sample(self, n=200):
        if self.few is None:
            j = np.nonzero(self.m.ravel())[0]
            j = j[:: max(1, len(j) // n)]
            self.few = (j, self.v.ravel()[j])
        return self.few

    def pts(self):
        ys, xs = np.nonzero(self.m)
        return xs - BX, ys - BY, self.v[ys, xs]


def window(L, x, y):
    """the body's window of a look with the tag's middle top at crop (x, y) -> slices or None"""
    if y - BY < 0 or x - BX < 0 or x - BX + BW > L.I.shape[1] or y > L.I.shape[0]:
        return None
    return slice(y - BY, y), slice(x - BX, x - BX + BW)


class Bank:
    MOST = 80

    def __init__(self):
        self.now = None
        self.all, self.pics = [], {}                          # pics: key -> (dx, dy, values) of every picture that was ever usable
        self.log = {"new": 0, "ok": 0, "drop": 0}

    def usable(self):
        return [b for b in self.all if b.key is not None]

    def learn(self, L, x, y, t, at=(0, 0)):
        """`at`: our place on the map: a picture counts as seen again only from another place or after another picture (what stands beside
        us - the pet, a mob - stays beside us while we stand)"""
        import cv2
        q = window(L, x, y)
        if q is None:
            return
        I, E, hid, shows, known = L.I[q], L.E[q], L.hid[q], L.shows[q], L.known[q]
        mid = (slice(BY - 70, BY), slice(BX - 22, BX + 22))
        if hid[mid].mean() > 0.08 or known[mid].mean() < 0.9:
            return                                            # we are partly hidden ourselves
        un = known & ~shows
        n, lab, st, _ = cv2.connectedComponentsWithStats(un.astype(np.uint8), connectivity=8)
        core = lab[BY - 45:BY - 5, BX - 8:BX + 8]             # right above the tag: we stand there, whatever stands beside us
        k = np.bincount(core.ravel(), minlength=2)
        k[0] = 0
        if k.max() < 0.6 * core.size:
            return
        m = lab == int(k.argmax())
        # do we know this one?
        best, vis = None, (known & ~hid).ravel()
        If, Ef = I.ravel(), E.ravel()
        rough = []
        for b in self.all:                                    # a sample of each picture's pixels first; the best three with all
            j, v = b.sample()
            inf = vis[j] & (np.abs(v - Ef[j]) > INF)
            rough.append((inf & (np.abs(v - If[j]) <= TOL)).sum() / max(1, inf.sum()))
        for b in (self.all[i] for i in np.argsort(-np.array(rough))[:3]) if rough else ():
            use = b.m & known & ~hid
            inf = use & (np.abs(b.v - E) > INF)
            ok = inf & (np.abs(b.v - I) <= TOL)
            a = ok.sum() / max(1, inf.sum())
            e = (m & use & (np.abs(b.v - I) <= TOL)).sum() / max(1, m.sum())
            if best is None or a > best[0]:
                best = (a, e, b, ok, inf)
        if best is not None and best[0] >= 0.8 and best[1] >= 0.6:
            b = best[2]
            anew = max(abs(at[0] - b.at[0]), abs(at[1] - b.at[1])) > 8 or self.now is not b and t - b.t > 0.3
            if anew and b.hits < 6:                           # what did not agree is not ours (the pet, a mob beside us)
                b.m &= best[3] | ~best[4]
                b.key = b.few = None
            b.hits += anew
            b.t, self.now = t, b
            if anew:
                b.at = at
            if b.hits >= 2 and b.key is None:
                b.key = len(self.pics)
                self.pics[b.key] = b.pts()
            self.log["ok"] += 1
            return
        self.all.append(Body(t, m, I.copy()))
        self.all[-1].at, self.now = at, self.all[-1]
        self.log["new"] += 1
        if len(self.all) > self.MOST:
            old = min(self.all, key=lambda b: (min(b.hits, 3), b.t))
            self.all.remove(old)
            self.log["drop"] += 1


def count(L, xs, ys, dx, dy, v, b=None):
    """places (P,) x a picture's pixels (S,) -> informative, seen, absent (P,), int32. `b`: the value is v + b x the scene"""
    h, w = L.I.shape
    X_, Y_ = xs[:, None] + dx[None], ys[:, None] + dy[None]
    on = (X_ >= 0) & (X_ < w) & (Y_ >= 0) & (Y_ < h)
    i = np.where(on, Y_ * w + X_, 0)
    E, I = L.E.ravel()[i], L.I.ravel()[i]
    fl = L.fl.ravel()[i]
    val = v[None] if b is None else v[None] + b[None] * E
    use = on & (fl & 1 > 0)
    inf = use & (np.abs(val - E) > INF)
    seen = inf & (np.abs(val - I) <= TOL)
    absent = inf & ~seen & (fl & 2 > 0)
    return inf.sum(1), seen.sum(1), absent.sum(1)


def score(c):
    return c[1] - 1.0 * c[2] - 0.5 * (c[0] - c[1] - c[2])


AROUND = np.array([(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1)])


def body_at(L, x, y, bodies, tries=None):
    """the best picture of us with the tag's middle top within 1 px of (x, y) -> (score, x, y, inf, seen, absent, which)"""
    best = None
    pl = AROUND + (x, y)
    for n in range(len(bodies)) if tries is None else tries:
        c = count(L, pl[:, 0], pl[:, 1], *bodies[n])
        sc = score(c)
        i = int(np.argmax(sc))
        if best is None or sc[i] > best[0]:
            best = (float(sc[i]), int(pl[i, 0]), int(pl[i, 1]), *(int(a[i]) for a in c), n)
    return best


def search(L, xs, ys, tag, bodies, rng, tpl, S=56, top=8):
    """All the candidates' evidence on one look, places in crop pixels:
      T    the tag's visible part by correlation: (x, y, r, share of its pixels visible, the best r more than 10 px away)
      Tb   the body asked at T: (score, x, y, inf, seen, absent, which)
      B    the body alone, its best 5 places: [(the same + the tag asked within 2 px of it: r, share visible, x, y; by its law at
           the body's own place: inf, seen, absent)]
      N    today's reader (the whole tag) at the same places: (x, y, r)
      F    the tag by its drawing law: (x, y, inf, seen, absent)"""
    out, h = {}, tag.h
    maps = ncc_maps(L, tpl)
    cx, cy = xs - tag.w // 2, ys
    at = lambda m, x, y, no: np.where((x >= 0) & (y >= 0) & (x < m.shape[1]) & (y < m.shape[0]),            # noqa: E731
                                      m[np.clip(y, 0, m.shape[0] - 1), np.clip(x, 0, m.shape[1] - 1)], no)
    v = at(maps["ncc"][0], cx, cy, -1)
    j = int(np.argmax(v))
    out["N"] = (int(xs[j]), int(ys[j]), float(v[j]))
    r, n = maps["nccm"]
    v, vn = at(r, cx, cy, -1), at(n, cx, cy, 0)
    j = int(np.argmax(v))
    far = np.maximum(np.abs(xs - xs[j]), np.abs(ys - ys[j])) > 10
    out["T"] = (int(xs[j]), int(ys[j]), float(v[j]), float(vn[j]), float(v[far].max()) if far.any() else -1.0)
    tdx, tdy = np.tile(np.arange(tag.w), h) - tag.w // 2, np.repeat(np.arange(h), tag.w)
    tv, tb = tag.c.ravel(), tag.b.ravel()
    p = rng.permutation(len(tdx))[:160]
    z = score(count(L, xs, ys, tdx[p], tdy[p], tv[p], tb[p]))
    best = None
    for q in np.argsort(-z)[:top]:
        c = [int(a[0]) for a in count(L, xs[q:q + 1], ys[q:q + 1], tdx, tdy, tv, tb)]
        if best is None or score(c) > score(best[2:]):
            best = (int(xs[q]), int(ys[q]), *c)
    out["F"] = best
    if not bodies:
        return out
    t = out["T"]
    out["Tb"] = body_at(L, t[0], t[1], bodies)
    half = np.nonzero(((xs - xs[0]) % 2 == 0) & ((ys - ys[0]) % 2 == 0))[0]
    zz = np.array([len(dx) / S * score(count(L, xs[half], ys[half], dx[q], dy[q], v_[q]))
                   for dx, dy, v_ in bodies for q in (rng.permutation(len(dx))[:S],)])
    left, got = zz.max(0), []                            # the best picture at every place
    for _ in range(5):                                      # the best places, more than 4 px from each other
        j = int(np.argmax(left))
        if left[j] < 200:
            break
        c = max((body_at(L, xs[half[j]], ys[half[j]], bodies, (k,)) for k in np.argsort(-zz[:, j])[:3]), key=lambda q: q[0])
        left[np.maximum(np.abs(xs[half] - xs[half[j]]), np.abs(ys[half] - ys[half[j]])) <= 4] = -9e9
        near = [(float(at(r, np.array([c[1] + dx - tag.w // 2]), np.array([c[2] + dy]), -1)[0]), c[1] + dx, c[2] + dy)
                for dx in range(-2, 3) for dy in range(-2, 3)]
        m = max(near)
        law = count(L, np.array([c[1]]), np.array([c[2]]), tdx, tdy, tv, tb)
        got.append((*c, m[0], float(at(n, np.array([m[1] - tag.w // 2]), np.array([m[2]]), 0)[0]), m[1], m[2], *(int(a[0]) for a in law)))
    out["B"] = sorted(got, key=lambda q: -q[0])
    return out


def hp(g, m=None):
    import cv2
    if m is None:
        return g - cv2.GaussianBlur(g, (0, 0), 2.0)
    w = cv2.GaussianBlur(m, (0, 0), 2.0)
    return (g - cv2.GaussianBlur(g * m, (0, 0), 2.0) / np.maximum(w, 1e-3)) * m


def ncc_maps(L, tpl):
    """correlation of the high-passed grey picture with the tag's: {"ncc": today's reader, "nccm": only the pixels no front scenery hides} ->
    (r, the share of the tag's pixels visible) with the tag's top-left at every pixel"""
    import cv2
    t = tpl.astype(np.float32)
    out = {}
    corr = lambda a, b: cv2.matchTemplate(a.astype(np.float32), b.astype(np.float32), cv2.TM_CCORR)          # noqa: E731
    for name, m in (("ncc", np.ones_like(L.I)), ("nccm", 1.0 - L.hid)):
        m = m.astype(np.float32)
        h, tt, one = hp(L.I, m if name == "nccm" else None), hp(t), np.ones_like(t)
        n = np.maximum(corr(m, one), 1e-3)
        mh, mt = corr(h * m, one) / n, corr(m, tt) / n
        vh, vt = corr(h * h * m, one) / n - mh ** 2, corr(m, tt * tt) / n - mt ** 2
        r = (corr(h * m, tt) / n - mh * mt) / np.sqrt(np.maximum(vh, 1e-3) * np.maximum(vt, 1e-3))
        r[(vh < 9) | (n < 0.12 * t.size)] = -1
        out[name] = (r, n / t.size)
    return out


TPL = {"N5": "Neuralz", "H2": "Neuralz"}


def template(s):
    return np.load(H.ROOT / "profiles" / f"{TPL.get(s, 'Beeperz')}_tag.npy")


def layer_of(map_id):
    """(x, y map px of our feet) -> the layer of the floor at / below them (perception/fit.py `_layers`' rule)"""
    import json
    m = json.loads((H.ROOT / "assets" / "mcw" / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
    f = np.array([(*((f["x1"], f["y1"], f["x2"], f["y2"]) if f["x1"] < f["x2"] else (f["x2"], f["y2"], f["x1"], f["y1"])),
                   int(f.get("layerId", 0))) for f in (m.get("footholds") or {}).values() if f["x1"] != f["x2"]], float)

    def at(x, y):
        on = f[(f[:, 0] <= x) & (f[:, 2] >= x)]
        ya = on[:, 1] + (x - on[:, 0]) * (on[:, 3] - on[:, 1]) / (on[:, 2] - on[:, 0]) if len(on) else np.zeros(0)
        ok = ya >= y - 6
        return int(on[ok][np.argmin(ya[ok])][4]) if ok.any() else 0
    return at


def learn(s):
    """the pictures as they were at the start of every hole -> OUT/try/<short>_bank.pkl"""
    from neuro.card.space import Card
    R = H.load(s)["rows"]
    si, sp, par, mp = X.load(s, 0)
    first = {}
    for k, _, _ in X.load(s, 1)[0]:
        first[k] = 1
    card, layer = Card(par, dev="cpu"), layer_of(mp)
    w, h = R[si[0][0]]["tag"][2:4]
    tag, bank, snaps, t0, L_ = TagModel(w, h), Bank(), [], time.perf_counter(), 0
    hk, z, last = sorted(first), 0, None
    seen, was, step = [], -9.0, max(1.0, (R[-1]["t"] - 120) / 400)
    for (k, ox, oy), a in zip(si, sp):
        while z < len(hk) and hk[z] < k:                          # the hole looks before this one
            snaps.append((hk[z], last, L_, None if tag.b is None else (tag.b, tag.c), [b.key for b in bank.usable()]))
            z += 1
        r = R[k]
        C, x, y = r["C"], r["tag"][0] + w // 2, r["tag"][1]
        L_ = layer(x + C[0], y - 1 + C[1])
        if tag.b is not None and r["t"] > 120 and r["t"] - was >= step and r["tag"][4] >= 0.85:
            was = r["t"]
            seen.append((k, L_, (tag.b, tag.c), [b.key for b in bank.usable()]))
        if last is None or r["tag"][4] >= 0.8:
            L = Look(np.asarray(a), ox, oy, card, L_)
            tag.learn(L, x - ox - w // 2, y - oy)
            bank.learn(L, x - ox, y - oy, r["t"], (x + C[0], y + C[1]))
        last = (r["t"], x + C[0], y + C[1])
    while z < len(hk):
        snaps.append((hk[z], last, L_, (tag.b, tag.c), [b.key for b in bank.usable()]))
        z += 1
    (H.OUT / "try").mkdir(exist_ok=True)
    (H.OUT / "try" / f"{s}_bank.pkl").write_bytes(pickle.dumps(dict(snaps=snaps, seen=seen, pics=bank.pics, wh=(w, h))))
    print(s, bank.log, len(bank.usable()), "usable", f"{time.perf_counter() - t0:.0f} s", flush=True)


def before(R, k):
    """our exact places of the 0.12 s before row k: [(t, x, y)] map px, the tag's middle top"""
    i, out = k - 1, []
    while i >= 0 and R[k]["t"] - R[i]["t"] < 0.16:
        r = R[i]
        if r["tag"] and r["C"]:
            out.append((r["t"], r["tag"][0] + r["tag"][2] // 2 + r["C"][0], r["tag"][1] + r["C"][1]))
        i -= 1
    return out[::-1]


def ahead(path, t):
    """our motion's place at t: the last place + the speed of the last 0.12 s"""
    (t1, x1, y1), (t0, x0, y0) = path[-1], next(p for p in path if path[-1][0] - p[0] < 0.12)
    d = t1 - t0
    vx, vy = ((x1 - x0) / d, (y1 - y0) / d) if d > 0.03 else (0.0, 0.0)
    return x1 + vx * (t - t1), y1 + vy * (t - t1)


def run(s, part, parts):
    from neuro.card.space import Card
    d = pickle.loads((H.OUT / "try" / f"{s}_bank.pkl").read_bytes())
    R = H.load(s)["rows"]
    hi, hp, par, mp = X.load(s, 1)
    card, rng, out = Card(par, dev="cpu"), np.random.default_rng(0), []
    at = {k: q for q, (k, _, _) in enumerate(hi)}
    snaps = [q for q in d["snaps"] if q[0] in at and q[3] is not None]
    starts = [i for i in range(len(snaps)) if i == 0 or snaps[i][0] - snaps[i - 1][0] > 2]      # whole holes to one process
    n_of = np.searchsorted(starts, np.arange(len(snaps)), "right") - 1
    path, was, t0, tpl = [], None, time.perf_counter(), template(s)
    gx, gy = (q.ravel() for q in np.meshgrid(np.arange(-28, 29), np.arange(-44, 53)))
    for (k, last, layer, (b, c), keys), hole in zip(snaps, n_of):
        if hole % parts != part:
            continue
        if hole != was:
            tag = TagModel(*d["wh"])
            tag.b, tag.c, was = b, c, hole
            path = before(R, k)
            bodies = [d["pics"][q] for q in keys]
        r, (_, ox, oy) = R[k], hi[at[k]]
        C = r["C"]
        L = Look(np.asarray(hp[at[k]]), ox, oy, card, layer)
        L.fl = (L.known & ~L.hid).astype(np.uint8) | (L.shows.astype(np.uint8) << 1)
        px, py = X.HOLE[2], X.HOLE[3]
        want, sure = None, False
        if path and r["t"] - path[-1][0] < 0.25:                  # tracking: where our motion puts us now
            want, sure = ahead(path, r["t"]), True
            u = r["t"] - path[-1][0]
            w = (np.abs(px + gx - (want[0] - C[0] - ox)) <= 14 + 120 * u) & (np.abs(py + gy - (want[1] - C[1] - oy)) <= 18 + 240 * u)
            if w.sum() < 400:
                w[:] = True
        else:
            w = np.ones(len(gx), bool)
        res = to_map(search(L, px + gx[w], py + gy[w], tag, bodies, rng, tpl), ox + C[0], oy + C[1])
        z = decide(res, want, sure)
        if z is not None:
            path = [p for p in path if r["t"] - p[0] < 0.3] + [(r["t"], z[0], z[1])]
        out.append((k, len(bodies), int(w.sum()), res, want, z))
    (H.OUT / "try" / f"{s}_{part}.pkl").write_bytes(pickle.dumps(out))
    print(s, part, len(out), "hole looks", f"{time.perf_counter() - t0:.0f} s", flush=True)


def to_map(res, x, y):
    out = {n: (v[0] + x, v[1] + y, *v[2:]) for n, v in res.items() if n in ("T", "N", "F")}
    if res.get("Tb"):
        v = res["Tb"]
        out["Tb"] = (v[0], v[1] + x, v[2] + y, *v[3:])
    out["B"] = [(*(v[0], v[1] + x, v[2] + y), *v[3:9], v[9] + x, v[10] + y, *v[11:]) for v in res.get("B") or []]
    return out


R_ALONE, R_BOTH, SHARE, SEEN, NEAR, BARE = 0.6, 0.3, 0.8, 500, 14.0, 0.2


def decide(q, want=None, sure=False):
    """the evidence of `search` -> our place (x, y, how) or None. `want`: where our motion puts us by now; `sure`: from looks just before
    this one. THE TAG: its visible part correlates (R_ALONE), wherever in the window. BOTH: the body at one of its best places and what is
    visible of the tag there agree. BODY: only where our motion puts us (NEAR), and only where the tag CAN be hidden: next to none of its
    place can be seen, or something that moves covers it - where the bare scenery shows in the tag's box (BARE) there is no tag."""
    T = q["T"]
    if T[2] >= R_ALONE:
        return (T[0], T[1], "tag")
    ok = [b for b in q.get("B") or [] if b[4] >= SEEN and b[4] / max(1, b[3]) >= SHARE and b[0] >= 0.75 * q["B"][0][0]]
    both = [b for b in ok if b[7] >= R_BOTH and b[8] >= 0.12]
    if both:
        b = max(both, key=lambda b: b[7])
        return (b[9], b[10], "both")
    off = lambda b: max(abs(b[1] - want[0]), abs(b[2] - want[1]))                    # noqa: E731
    alone = [b for b in ok if off(b) <= NEAR and (b[8] < 0.12 or b[13] <= max(60, BARE * b[11]))] if sure else []
    if alone:
        b = min(alone, key=off)
        return (b[1], b[2], "body")
    return None


def cover(s, part, parts):
    """THE CONTROLLED TEST: looks whose tag was read exactly, covered by the front scenery of a random hole look (`shape`), and with the whole
    tag hidden (`all`) -> OUT/try/<short>_cover_<part>.pkl: [(row, cover, share of the tag left, the true place, the evidence)]"""
    from neuro.card.space import Card
    d = pickle.loads((H.OUT / "try" / f"{s}_bank.pkl").read_bytes())
    R = H.load(s)["rows"]
    si, sp, par, _ = X.load(s, 0)
    donor = s if s in ("K3",) else "K3"                              # the Swamp's grass: the densest cover there is
    di, dp, _, _ = X.load(donor, 1)
    card, rng, tpl, out = Card(par, dev="cpu"), np.random.default_rng(1), template(s), []
    snaps = d["seen"][part::parts]
    gx, gy = (q.ravel() for q in np.meshgrid(np.arange(-28, 29), np.arange(-44, 45)))
    at, t0 = {k: q for q, (k, _, _) in enumerate(si)}, time.perf_counter()
    for k, layer, (b, c), keys in snaps:
        r, (_, ox, oy), a = R[k], si[at[k]], np.asarray(sp[at[k]])
        C, tag, bodies = r["C"], TagModel(*d["wh"]), [d["pics"][q] for q in keys]
        tag.b, tag.c = b, c
        x, y = r["tag"][0] + d["wh"][0] // 2 - ox, r["tag"][1] - oy
        jx, jy = int(rng.integers(-12, 13)), int(rng.integers(-20, 21))        # the window is not centred on the answer
        for kind in ("shape", "all"):
            L = Look(a, ox, oy, card, layer)
            m = np.zeros(L.I.shape, bool)
            if kind == "shape":
                q = np.asarray(dp[int(rng.integers(len(dp)))])[..., 6]
                f = ((q >> 2) > 4) & ((q & 2) > 0)
                x0, y0 = x - X.HOLE[2], y - X.HOLE[3]                        # the hole look's tag place on ours
                ya, xa = np.nonzero(f)
                ya, xa = ya + y0, xa + x0
                ok = (ya >= 0) & (xa >= 0) & (ya < m.shape[0]) & (xa < m.shape[1])
                m[ya[ok], xa[ok]] = True
            else:
                m[y - 6:, :] = True
            L.hid = L.hid | m
            hid = L.hid[y:y + tag.h, x - tag.w // 2:x - tag.w // 2 + tag.w].mean()
            L.fl = (L.known & ~L.hid).astype(np.uint8) | (L.shows.astype(np.uint8) << 1)
            out.append((k, kind, 1 - float(hid), (x, y), search(L, x + jx + gx, y + jy + gy, tag, bodies, rng, tpl)))
    (H.OUT / "try" / f"{s}_cover_{part}.pkl").write_bytes(pickle.dumps(out))
    print(s, "cover", part, len(out), f"{time.perf_counter() - t0:.0f} s", flush=True)


def many(cmds, most=4):
    live = []
    for c in cmds:
        while len(live) >= most:
            live = [p for p in live if p.poll() is None]
            time.sleep(0.2)
        live.append(subprocess.Popen([sys.executable, __file__, *map(str, c)], cwd=H.ROOT))
    [p.wait() for p in live]


if __name__ == "__main__":
    H.idle()
    if sys.argv[1] == "run":
        many([("learn", s) for s in sys.argv[2:]])
        many([(w, s, k, 4) for s in sys.argv[2:] for w in ("part", "cover") for k in range(4)])
    elif sys.argv[1] == "holes":                                 # the pictures are there already
        many([("part", s, k, 4) for s in sys.argv[2:] for k in range(4)])
    else:
        import torch
        torch.set_num_threads(1)
        if sys.argv[1] == "learn":
            learn(sys.argv[2])
        elif sys.argv[1] == "cover":
            cover(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
        else:
            run(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
