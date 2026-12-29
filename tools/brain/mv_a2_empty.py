"""Movement plan, measurement A2, K4 (platform mode): WHAT THE USER DOES WITH NOTHING TO SHOOT.

    python tools/brain/mv_a2_empty.py K4 [--home 194 231]        # -> A2/empty_<cap>.json, prints
    python tools/brain/mv_a2_empty.py K4 --strips 20             # -> A2/empty_<cap>_strips<n>.png and a text line each

  home      the floors with 15 % of play or more. The whole capture counts, rests too, chat stretches not.
  here      nothing shootable from where the user is (mv_a_lib's box: 400 px each side, -130..+80 px of the ground)
  home      no live mob in view on ANY home floor (a mob's floor = its node) - what "the platforms are empty" means
  a stretch a run of it; flickers of a mob under 0.2 s are bridged; it starts at the end of the cast cycle it began in
            (a mob is gone from the key of the cast that kills it) and counts from 0.5 s; `off` = begun off the home floors
  activity  each 1/60 s, the first that fits: buff | off home (stood last on another floor) | change (between two home floors)
            | shot (a cast's cycle) | dry (0.3 s from an attack press that gave no cast) | rope (hanging still) | climb | hop (a jump
            from a floor back to it, under 30 px sideways) | jump-run (the same, further) | walk (over 40 px/s) | stand, key
            (a play key down) | stand, no key
  a walk    a run of walk + jump-run, gaps under 0.3 s bridged, 60 px or more, ended by a turn; `to`: the change of floor it
            ended in (within 0.6 s) | a live mob of a home floor ahead | an end of the floor (within 80 px) | the rope (within 40)
            | else the middle. The nearest spawn point to its end beside it (and by chance: the mean over the floor).
  the end   (home) the first live mob on a home floor in view; `first key` = the first walk key towards it (0 when already
            down), a jump or attack key; the first cast
"""
import argparse
import bisect
import collections
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a2_lib import OUT, load, q, qs  # noqa: E402
from mv_a_lib import LIVE  # noqa: E402

ACT = ("buff", "off home", "change", "shot", "dry", "rope", "climb", "hop", "jump-run", "walk", "stand, key", "stand, no key", "unseen")
COL = dict(zip(ACT, ((255, 0, 255), (60, 60, 230), (255, 160, 0), (0, 200, 0), (0, 120, 60), (0, 110, 190), (0, 165, 255), (255, 255, 0),
                     (200, 200, 60), (160, 220, 160), (150, 150, 150), (255, 255, 255), (60, 60, 60))))
KEYS = ("left", "right", "up", "down", "shift", "space")


def held(a, k):
    m = np.zeros(a.n, bool)
    for d, u in a.cp.pr.get(k, []):
        m[a.ix(d):a.ix(u if u is not None else d + .1) + 1] = True
    return m


def runs(m):
    d = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0]))
    return list(zip(d[::2], d[1::2]))


class E:
    def __init__(self, s, home=None):
        self.a = a = load(s)
        T, n = a.T, a.n
        play = a.cl != "rest"
        P = a.dt[play].sum()
        self.home = home or [f for f in set(a.floor.tolist()) if a.dt[play & (a.floor == f)].sum() / P >= .15]
        self.chat = np.zeros(n, bool)
        for x, y in a.chat:
            self.chat[a.ix(x):a.ix(y)] = True
        doomed = {k["vic"][0]: a.casts[k["cast"]]["t"] for k in a.kills if k["vic"]}
        self.hm = np.zeros(n, int)
        for i in range(0, n, 3):
            self.hm[i:i + 3] = sum(m[5] in LIVE and T[i] < doomed.get(m[0], 1e9) and a.rep.get(int(m[4] or 0)) in self.home for m in a.cp.mobs[i])
        self.doomed = doomed
        self.off = ~np.isin(a.floor, self.home)
        self.activity()

    def activity(self):
        a = self.a
        T, n, cp = a.T, a.n, a.cp
        act = np.full(n, "", dtype="U14")

        def put(m, k):
            act[(act == "") & m] = k
        m = np.zeros(n, bool)
        for x, y, _ in a.buffruns:
            m[a.ix(x):a.ix(y)] = True
        put(m, "buff")
        put(self.off, "off home")
        m = np.zeros(n, bool)
        for x in a.X:
            if x["b"] in self.home:
                m[x["i0"]:x["i1"]] = True
        rope, air = a.pl == cp.ROPE, a.pl == cp.AIR
        v = np.zeros(n)
        w = 6
        v[w:-w] = (a.x[2 * w:] - a.x[:-2 * w]) / (T[2 * w:] - T[:-2 * w])
        vy = np.zeros(n)
        vy[w:-w] = np.abs(a.y[2 * w:] - a.y[:-2 * w]) / (T[2 * w:] - T[:-2 * w])
        still_rope = np.zeros(n, bool)
        for i, j in runs(rope & (np.nan_to_num(vy, nan=99) < 15)):
            if T[j - 1] - T[i] >= .3:
                still_rope[i:j] = True
        put(m & ~still_rope, "change")
        put(a.cyc, "shot")
        m = np.zeros(n, bool)
        ct = np.array([c["t"] for c in a.casts])
        self.dry = []
        for k in ("space", "c"):
            for d, _ in cp.pr.get(k, []):
                if np.abs(ct - d).min() > .35:
                    m[a.ix(d):a.ix(d + .3)] = True
                    self.dry.append(d)
        put(m, "dry")
        put(still_rope, "rope")
        put(rope, "climb")
        for i, j in runs(air):
            if i and j < n and a.pl[i - 1] == cp.STAND and a.pl[j] == cp.STAND:
                put(np.isin(np.arange(n), np.arange(i, j)), "hop" if abs(a.x[j] - a.x[i - 1]) < 30 else "jump-run")
        self.v = np.nan_to_num(v)
        put(np.isnan(a.x), "unseen")
        put(np.abs(self.v) > 40, "walk")
        k = np.zeros(n, bool)
        for z in KEYS + ("z", "1", "2", "c"):
            k |= held(a, z)
        put(k, "stand, key")
        put(~k, "stand, no key")
        self.act = act

    def stretches(self, empty, least=.5):
        a = self.a
        m = empty & ~self.chat
        for i, j in runs(~m):
            if a.T[j - 1] - a.T[i] < .2 and not self.chat[i:j].any():
                m[i:j] = True
        out = []
        for i, j in runs(m):
            while i < j and a.cyc[i]:
                i += 1
            if j > i and a.T[j - 1] - a.T[i] >= least:
                out.append((i, j))
        return out

    def table(self, name, st):
        a, r = self.a, {}
        L = [float(a.T[j - 1] - a.T[i]) for i, j in st]
        tot = float(a.dt[~self.chat].sum())
        r["length"], r["share of the recording"] = q(L), round(100 * sum(L) / tot, 1)
        r["over 2 / 5 / 10 s: n, s"] = [(sum(x > z for x in L), round(sum(x for x in L if x > z), 1)) for z in (2, 5, 10)]
        nb = int(np.ceil(a.T[-1] / 300))
        mm = np.zeros(a.n, bool)
        for i, j in st:
            mm[i:j] = True
        r["per 5 min: n, share"] = [(sum(a.T[i] // 300 == b for i, _ in st), round(100 * float(a.dt[mm & (a.T // 300 == b)].sum() / a.dt[~self.chat & (a.T // 300 == b)].sum())))
                                    for b in range(nb)]
        fill = {}
        for nm, lo, hi in (("all", 0, 1e9), ("under 2 s", 0, 2), ("2-5 s", 2, 5), ("over 5 s", 5, 1e9)):
            z = np.zeros(a.n, bool)
            for (i, j), x in zip(st, L):
                if lo <= x < hi:
                    z[i:j] = True
            s = float(a.dt[z].sum())
            if s:
                fill[nm] = {k: (round(float(a.dt[z & (self.act == k)].sum()), 1), round(100 * float(a.dt[z & (self.act == k)].sum()) / s, 1)) for k in ACT}
        r["fill: s, %"] = fill
        r["in class rest (no key 2 s or more), %"] = round(100 * float(a.dt[mm & (a.cl == "rest")].sum()) / sum(L), 1)
        c = [sum(1 for x, y in runs(self.act[i:j] == "hop")) for i, j in st]
        r["hops: n, stretches with one"] = sum(c), sum(x > 0 for x in c)
        nk = [float(a.T[y - 1] - a.T[x]) for i, j in st for x, y in runs(np.isin(self.act[i:j], ("stand, no key", "rope")))]
        r["unbroken stands without a key (on a rope too), 0.3 s or more"] = q([x for x in nk if x >= .3])
        r["dry attack presses"] = sum(1 for d in self.dry if mm[a.ix(d)])
        ex = 0
        kt = [k["t"] for k in a.kills]
        ex = sum(mm[a.ix(t)] for t in kt)
        r["kills paid inside (cast before)"] = int(ex)
        return r, mm, L

    def walks(self, mm):
        a = self.a
        out = []
        mv = mm & np.isin(self.act, ("walk", "jump-run"))
        for i, j in runs(~mv):
            if a.T[j - 1] - a.T[i] < .3 and i and j < a.n and mm[i:j].all():
                mv[i:j] = True
        for i, j in runs(mv):
            s = i
            sg = np.sign(self.v[i:j])
            cuts = [i + 1 + k for k in np.flatnonzero(np.diff(np.where(sg == 0, 1, sg)))] + [j]
            for e in cuts:
                if e - s > 3 and abs(a.x[e - 1] - a.x[s]) >= 60:
                    f = int(a.floor[e - 1])
                    d = np.sign(a.x[e - 1] - a.x[s])
                    x = a.x[e - 1]
                    x0, x1 = a.outl[f][:2]
                    nxt = next((z for z in a.X if 0 <= z["t0"] - a.T[e - 1] + .1 <= .7), None)
                    ahead = [m for m in a.cp.mobs[s] if m[5] in LIVE and a.rep.get(int(m[4] or 0)) in self.home and (m[2] - a.x[s]) * d > 0 and a.T[s] < self.doomed.get(m[0], 1e9)]
                    rx = [float(z) for z in a.g.rope_x]
                    to = (f"change to {nxt['b']}" if nxt else "a mob in view" if ahead else "an end" if (x - x0 < 80 and d < 0) or (x1 - x < 80 and d > 0)
                          else "the rope" if min(abs(x - z) for z in rx) < 40 else "the middle")
                    sp = [float(z) for z, nn in zip(a.g.spawn_x, a.g.spawn_node) if a.rep.get(int(nn), int(nn)) == f]
                    gx = np.linspace(x0, x1, 200)
                    out.append(dict(t=round(float(a.T[s]), 1), s=round(float(a.T[e - 1] - a.T[s]), 2), px=round(float(abs(a.x[e - 1] - a.x[s]))), floor=f, to=to,
                                    spawn=round(min(abs(x - z) for z in sp)) if sp else None,
                                    spawn_chance=round(float(np.mean([min(abs(g - z) for z in sp) for g in gx]))) if sp else None))
                s = e
        return out

    def ends(self, st):
        """home stretches: who came first"""
        a = self.a
        L, R = held(a, "left"), held(a, "right")
        out = []
        ct = [c["start"] for c in a.casts]
        born = {}
        for i, ms in enumerate(a.cp.mobs):
            for m in ms:
                born.setdefault(m[0], i)
        prev = 0
        for i, j in st:
            r = dict(t=round(float(a.T[i]), 1), s=round(float(a.T[j - 1] - a.T[i]), 2), floor=int(a.floor[i]), end_floor=int(a.floor[min(j, a.n - 1)]))
            # did the user leave the floor he stood on inside it
            X = [x for x in a.X if a.T[i] <= x["t0"] < a.T[j - 1]]
            r["left"] = [(int(x["a"]), int(x["b"]), round(float(x["t0"] - a.T[i]), 1)) for x in X]
            ms = [m for m in a.cp.mobs[min(j + 2, a.n - 1)] if m[5] in LIVE and a.rep.get(int(m[4] or 0)) in self.home]
            if j < a.n - 5 and ms and not np.isnan(a.x[j]):
                m = min(ms, key=lambda z: abs(z[2] - a.x[j]) + (0 if a.rep.get(int(z[4])) == a.floor[j] else 300))
                r["mob"] = dict(dx=round(float(m[2] - a.x[j])), same_floor=bool(a.rep.get(int(m[4])) == a.floor[j]), new=bool(a.T[j] - a.T[born[m[0]]] < .3))
                sx = m[2] - a.cp.cam[j][0]
                r["mob"]["screen_x"] = round(float(sx)) if np.isfinite(sx) else None
                key = R if m[2] > a.x[j] else L
                k = np.flatnonzero(key[j:j + 600])
                r["walk_key"] = round(float(a.T[j + k[0]] - a.T[j]), 2) if len(k) else None
                anyk = [d for z in KEYS for d, _ in a.cp.pr.get(z, []) if a.T[j] <= d < a.T[j] + 10]
                r["any_key"] = 0.0 if any(held_now[j] for held_now in (L, R)) else round(float(min(anyk) - a.T[j]), 2) if anyk else None
                k = bisect.bisect_left(ct, a.T[j] - .02)
                r["cast"] = round(float(ct[k] - a.T[j]), 2) if k < len(ct) and ct[k] - a.T[j] < 20 else None
                r["idle_before"] = str(self.act[max(i, j - 2)])
            out.append(r)
        return out


def strip(e, i, j, title, W=900, H=300):
    a = e.a
    t0, t1 = float(a.T[i]) - 2, float(a.T[j - 1]) + 3
    im = np.full((H, W, 3), 24, np.uint8)
    X = lambda t: int(60 + (t - t0) / (t1 - t0) * (W - 70))  # noqa: E731
    lo = min(a.outl[f][0] for f in e.home) - 40
    hi = max(a.outl[f][1] for f in e.home) + 40
    Y = lambda x: int(22 + (np.clip(x, lo, hi) - lo) / (hi - lo) * 178)  # noqa: E731
    cv2.rectangle(im, (X(a.T[i]), 20), (X(a.T[j - 1]), 202), (44, 44, 44), -1)
    for z in a.g.rope_x:
        if lo < z < hi:
            cv2.line(im, (60, Y(z)), (W - 10, Y(z)), (30, 60, 95), 1)
    s, z = a.ix(t0), a.ix(t1)
    for k in range(s, z, 4):
        for m in a.cp.mobs[k]:
            if m[5] in LIVE and a.rep.get(int(m[4] or 0)) in e.home:
                cv2.circle(im, (X(a.T[k]), Y(m[2])), 1, (70, 70, 255) if a.rep.get(int(m[4])) == a.floor[k] else (60, 130, 200), -1)
    for k in range(s, z):
        if not np.isnan(a.x[k]):
            cv2.circle(im, (X(a.T[k]), Y(a.x[k])), 2, COL[str(e.act[k])], -1)
    for c in a.casts:
        if t0 < c["t"] < t1 and not np.isnan(a.x[c["i"]]):
            cv2.circle(im, (X(c["t"]), Y(a.x[c["i"]])), 6, (0, 255, 0), 1)
    for n, k in enumerate(KEYS):
        y = 214 + n * 11
        cv2.putText(im, k, (4, y + 5), 0, .34, (170, 170, 170), 1)
        for d, u in a.cp.pr.get(k, []):
            u = u if u is not None else d + .1
            if u > t0 and d < t1:
                cv2.rectangle(im, (X(max(d, t0)), y - 3), (max(X(min(u, t1)), X(max(d, t0)) + 1), y + 4), (220, 200, 120), -1)
    step = 1 if t1 - t0 < 25 else 5
    for t in np.arange(np.ceil(t0), t1, step):
        cv2.line(im, (X(t), 200), (X(t), 206), (110, 110, 110), 1)
    for f in e.home:
        cv2.putText(im, f"{f}", (4, 30 + 14 * e.home.index(f)), 0, .36, (110, 110, 110), 1)
    # which floor: a line under the title
    for k in range(s, z, 2):
        cv2.line(im, (X(a.T[k]), 16), (X(a.T[k]), 19), {e.home[0]: (200, 120, 60), e.home[-1]: (60, 200, 200)}.get(int(a.floor[k]), (60, 60, 230)), 1)
    cv2.putText(im, title, (60, 12), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    return im


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("cap"), p.add_argument("--home", type=int, nargs="+"), p.add_argument("--strips", type=int, default=0)
    o = p.parse_args()
    e = E(o.cap, o.home)
    a = e.a
    js = lambda z: z.item() if hasattr(z, "item") else str(z)  # noqa: E731
    H = e.stretches(e.hm == 0)
    if o.strips:
        big = sorted([z for z in H if a.T[z[1] - 1] - a.T[z[0]] >= 1.5])
        rng = np.random.default_rng(4)
        pick = sorted(rng.permutation(len(big))[:o.strips])
        P = []
        for n, k in enumerate(pick):
            i, j = big[k]
            z = np.zeros(a.n, bool)
            z[i:j] = True
            f = {x: round(float(a.dt[z & (e.act == x)].sum()), 1) for x in ACT}
            f = {x: y for x, y in f.items() if y >= .1}
            print(f"[{n}] {a.T[i]:.1f} {a.T[j - 1] - a.T[i]:.1f}s", f, json.dumps({x: y for x, y in e.ends([(i, j)])[0].items() if x not in ("t", "s")}, default=js))
            P.append(strip(e, i, j, f"[{n}] {a.T[i]:.1f} s, {a.T[j - 1] - a.T[i]:.1f} s"))
        while len(P) % 2:
            P.append(np.full_like(P[0], 24))
        leg = np.full((24, 1800, 3), 24, np.uint8)
        for n, (k, c) in enumerate(COL.items()):
            cv2.rectangle(leg, (8 + n * 136, 6), (20 + n * 136, 18), c, -1)
            cv2.putText(leg, k, (24 + n * 136, 17), 0, .42, (230, 230, 230), 1)
        half = (len(P) + 3) // 4 * 2
        for n, part in enumerate((P[:half], P[half:])):
            f = OUT / f"empty_{o.cap}_strips{n + 1}.png"
            cv2.imwrite(str(f), np.vstack([leg] + [np.hstack(part[k:k + 2]) for k in range(0, len(part), 2)]))
            print("written", f)
        return
    R = {"home floors": e.home}
    for nm, st in (("here", e.stretches(a.M["shoot"] == 0)), ("home", H), ("home, begun on a home floor", [z for z in H if not e.off[z[0]]])):
        r, mm, L = e.table(nm, st)
        W = e.walks(mm)
        r["walks"] = dict(n=len(W), px=q([w["px"] for w in W], 0), to={k: (len(v), round(sum(w["s"] for w in v), 1)) for k in sorted({w["to"] for w in W}) for v in [[w for w in W if w["to"] == k]]},
                          spawn=q([w["spawn"] for w in W], 0), spawn_by_chance=q([w["spawn_chance"] for w in W], 0))
        R[nm] = r
    en = e.ends(H)
    R["ends"] = en
    ok = [z for z in en if "mob" in z]
    sm = {}
    for nm, z in (("all", ok), ("2 s or more", [z for z in ok if z["s"] >= 2]), ("mob on our floor", [z for z in ok if z["mob"]["same_floor"]]),
                  ("mob on the other home floor", [z for z in ok if not z["mob"]["same_floor"]])):
        sm[nm] = dict(n=len(z), new_id=sum(x["mob"]["new"] for x in z), dist=q([abs(x["mob"]["dx"]) for x in z], 0), any_key=q([x["any_key"] for x in z]), walk_key=q([x["walk_key"] for x in z]),
                      walk_key_already=sum(x["walk_key"] == 0 for x in z), cast=q([x["cast"] for x in z]))
    R["the mob that ended it"] = sm
    lv = [z for z in en if z["left"]]
    R["left the floor inside the stretch"] = dict(n=len(lv), of=len(en), after_s=q([z["left"][0][2] for z in lv]), first=dict(collections.Counter(f"{z['left'][0][0]}>{z['left'][0][1]}" for z in lv)),
                                                  stayed_length=q([z["s"] for z in en if not z["left"]]))
    (OUT / f"empty_{o.cap}.json").write_text(json.dumps(R, indent=1, default=js), encoding="utf-8")
    for k, v in R.items():
        if k == "ends":
            continue
        print("##", k)
        if not isinstance(v, dict):
            print("  ", v)
            continue
        for x, y in v.items():
            if isinstance(y, dict) and "p50" in y:
                y = qs(y)
            if x.startswith("fill"):
                for z, w in y.items():
                    print("   fill", z, {q_: s for q_, s in w.items() if s[0] > 0})
                continue
            print("  ", x, json.dumps(y, default=js) if not isinstance(y, str) else y)


if __name__ == "__main__":
    main()
