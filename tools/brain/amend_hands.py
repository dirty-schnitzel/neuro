"""Plans' amendment (2026-12-10), THE HANDS: which statistics of the user's key stream are the same across three
character states (JJ2; Beeperz with Meba: M1, M2, M3; Beeperz with Steel Titans: REF) and which differ, judged against
two floors measured here: M1 against M2 (two captures of one state) and REF cut into 8 consecutive parts (~9.8 min
each, the rest stretch 2762-2911 s left out). SP (the spearman) only for the keys both classes use. Keys only; the
attack speed at an attack press comes from amend_hands_buffs.py's confirmed Claw Booster casts.

    python tools/brain/amend_hands.py [--out DIR]

Writes DIR/stats.json (every statistic of every segment: raw summaries), DIR/compare.json (every pair), DIR/summary.md
(the one table, a row a statistic), DIR/extra.json (the one-level-down looks), and prints the summary.

Statistic kinds: d = a distribution (quantiles; two-sample KS distance D, its asymptotic p), s = a share (k / n,
+- 1.96 binomial SE; the difference in points, a two-proportion z), m = a rate a minute (per-minute counts: the mean,
the minutes' p10 / p90; the ratio of the means, a Welch z), c = a correlation of the logs (r; Fisher z), k = a
categorical mix (total variation distance; chi-square p, Wilson-Hilferty).
"""
import argparse
import bisect
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keys_anatomy import load_keys, presses, stay_dir  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\amend\hands")
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0", "SP": "20261121_000219_2#0"}
REST = (2762.0, 2911.0)
NPARTS = 8
ROLE_A = {"space": "attack", "shift": "jump", "z": "loot", "1": "buff", "2": "buff", "delete": "hp", "end": "mp",
          "home": "mp", "left": "walk", "right": "walk", "up": "updown", "down": "updown"}
ROLE_SP = {"q": "attack", "shift": "jump", "z": "loot", "delete": "hp", "end": "mp", "left": "walk", "right": "walk",
           "up": "updown", "down": "updown", "w": "attack2", "e": "rush"}
SHARED = ("hold.jump", "hold.loot", "hold.walk", "hold.updown", "hold.hp", "hold.mp", "lag1.jump", "lag1.loot",
          "lag1.walk", "loot.", "turn.", "walk.", "jumpheld.", "pot.", "jump.since_jump_up", "idle.", "hand.loot|",
          "hand.jump|walk", "hand.jump|nothing", "hand.walk|", "hand.pot|")
# attack speed: the swing (s) = 0.80 x (10 + tier) / 16
SWING = {"JJ2": (0.75, 0.75), "M": (0.65, 0.55), "REF": (0.70, 0.60)}   # (no Booster, Booster up)
BOOST_S = 100.0
RUN_GAP = 1.0


# ===================================================================== segments
class Seg:
    """A capture or a part of one: its presses (key -> [(down, up)]) with the down inside the segment, the key events
    inside it, the contiguous intervals it covers (pairs of presses only inside one interval), its minutes."""

    def __init__(self, name, cap, roles, pr_all, keys, intervals, swing_fn):
        self.name, self.cap, self.roles, self.swing = name, cap, roles, swing_fn
        self.iv = intervals
        self.minutes = sum(b - a for a, b in intervals) / 60
        inside = lambda t: any(a <= t < b for a, b in intervals)  # noqa: E731
        self.pr = {k: [(a, b) for a, b in v if inside(a)] for k, v in pr_all.items()}
        self.pr_all = pr_all               # for "held at t" (a key pressed before the segment still counts)
        self.keys = [e for e in keys if inside(e["t"])]
        self._idx = {k: ([a for a, _ in v], v) for k, v in pr_all.items()}

    def blk(self, t):
        for i, (a, b) in enumerate(self.iv):
            if a <= t < b:
                return i
        return -1

    def same(self, t0, t1):
        b = self.blk(t0)
        return b >= 0 and b == self.blk(t1)

    def held(self, k, t):
        """key k down at t (pressed strictly before t, not yet up)."""
        if k not in self._idx:
            return False
        downs, v = self._idx[k]
        i = bisect.bisect_left(downs, t) - 1
        if i < 0:
            return False
        a, b = v[i]
        return b is None or b > t

    def held_roles(self, t, skip=None):
        return {self.roles[k] for k in self.roles if k != skip and self.held(k, t)}

    def by_role(self, role):
        return sorted((a, b, k) for k, r in self.roles.items() if r == role for a, b in self.pr.get(k, []))


# ===================================================================== statistics of one segment
def D(v):
    return ("d", [float(x) for x in v])


def S(k, n):
    return ("s", int(k), int(n))


def C(pairs):
    return ("c", [(float(x), float(y)) for x, y in pairs])


def K(cnt):
    return ("k", dict(collections.Counter(cnt)))


def per_minute(seg, times):
    """counts a minute over the segment's whole 60-s bins (a last bin of 30 s or more scaled to a minute)."""
    out = []
    ts = np.sort(np.asarray(times, float))
    for a, b in seg.iv:
        s = a
        while s < b:
            e = min(s + 60, b)
            if e - s >= 30:
                n = np.searchsorted(ts, e) - np.searchsorted(ts, s)
                out.append(float(n) * 60 / (e - s))
            s += 60
    return ("m", out)


def stats(seg):
    R = {}
    st = R.__setitem__
    J = seg.by_role("jump")
    A = seg.by_role("attack")
    Z = seg.by_role("loot")
    W = seg.by_role("walk")
    P = sorted(seg.by_role("hp") + seg.by_role("mp"))
    sw = seg.swing

    # ---------------- holds and lag-1
    for role in ("jump", "attack", "loot", "walk", "updown", "hp", "mp", "buff"):
        v = seg.by_role(role)
        st(f"hold.{role}", D([b - a for a, b, _ in v if b is not None]))
        pairs = []
        for k in {k for _, _, k in v}:
            hk = [(a, b) for a, b, kk in v if kk == k and b is not None]
            for (a0, b0), (a1, b1) in zip(hk, hk[1:]):
                if seg.same(a0, a1) and b0 - a0 > 0 and b1 - a1 > 0:
                    pairs.append((math.log(b0 - a0), math.log(b1 - a1)))
        st(f"lag1.{role}", C(pairs))
    st("hold.pot", D([b - a for a, b, _ in P if b is not None]))

    # ---------------- chord (jump -> attack within 0.25 s)
    jd = [a for a, _, _ in J]
    chords, lone, used = [], [], set()
    for a, b, _ in A:
        i = bisect.bisect_left(jd, a - 0.25)
        cand = [(abs(a - jd[j]), j) for j in range(i, len(jd)) if jd[j] <= a + 0.25]
        if not cand:
            lone.append((a, b))
            continue
        _, j = min(cand)
        used.add(j)
        ja, jb, _ = J[j]
        chords.append(dict(ja=ja, jb=jb, aa=a, ab=b, off=a - ja,
                           walk=bool({"walk"} & seg.held_roles(ja))))
    st("chord.share", S(len(chords), len(A)))
    st("chord.offset", D([c["off"] for c in chords]))
    st("chord.attack_first", S(sum(c["off"] < 0 for c in chords), len(chords)))
    both = [c for c in chords if c["ab"] is not None and c["jb"] is not None]
    st("chord.attack_up_first", S(sum(c["ab"] < c["jb"] for c in both), len(both)))
    st("chord.corr_holds", C([(math.log(c["jb"] - c["ja"]), math.log(c["ab"] - c["aa"])) for c in both
                              if c["jb"] > c["ja"] and c["ab"] > c["aa"]]))
    st("chord.upgap", D([c["ab"] - c["jb"] for c in both]))            # attack-up minus jump-up
    st("jump.with_shot", S(len(used), len(J)))
    # context: walk held at the jump press
    st("chord.walk_share", S(sum(c["walk"] for c in chords), len(chords)))
    st("chord.offset|walk", D([c["off"] for c in chords if c["walk"]]))
    st("chord.offset|nowalk", D([c["off"] for c in chords if not c["walk"]]))
    # context: attack hold in a chord or alone; jump hold with a shot or not
    st("hold.attack|chord", D([c["ab"] - c["aa"] for c in chords if c["ab"] is not None]))
    st("hold.attack|alone", D([b - a for a, b in lone if b is not None]))
    st("hold.jump|shot", D([b - a for j, (a, b, _) in enumerate(J) if j in used and b is not None]))
    st("hold.jump|noshot", D([b - a for j, (a, b, _) in enumerate(J) if j not in used and b is not None]))

    # ---------------- what is held at a jump press
    cat = []
    for a, _, _ in J:
        h = seg.held_roles(a)
        cat.append("updown" if "updown" in h else "walk" if "walk" in h else "none" if not h - {"jump"} else "other")
    st("jumpheld.mix", K(cat))
    for c_ in ("walk", "none", "updown"):
        st(f"jumpheld.{c_}", S(cat.count(c_), len(cat)))

    # ---------------- walk: taps, changes of direction
    st("walk.tap", S(sum(1 for a, b, _ in W if b is not None and b - a < 0.2), len(W)))
    st("walk.hold|long", D([b - a for a, b, _ in W if b is not None and b - a >= 0.2]))
    sw_ = []
    for (a0, b0, k0), (a1, b1, k1) in zip(W, W[1:]):
        if k0 != k1 and b0 is not None and abs(a1 - b0) < 0.5 and seg.same(a0, a1):
            sw_.append(a1 - b0)
    st("turn.gap", D(sw_))
    st("turn.overlap", S(sum(x < 0 for x in sw_), len(sw_)))

    # ---------------- attack rhythm (each press's own swing)
    gaps, rel, ins, ins45, tot = [], [], 0, 0, 0
    for (a0, b0, _), (a1, b1, _) in zip(A, A[1:]):
        if not seg.same(a0, a1):
            continue
        g = a1 - a0
        tot += 1
        s0 = sw(a0) if sw else None
        if s0 and g < s0:
            ins += 1
        if g < 0.45:
            ins45 += 1
        if g < 3:
            gaps.append(g)
            if s0:
                rel.append(g / s0)
    st("atk.gap", D(gaps))
    if sw:
        st("atk.gap_rel", D(rel))
        st("atk.inside_swing", S(ins, tot))
    st("atk.inside_045", S(ins45, tot))
    # runs of casts (presses less than RUN_GAP apart)
    runs, cur = [], [A[0]] if A else []
    for x0, x1 in zip(A, A[1:]):
        if x1[0] - x0[0] < RUN_GAP and seg.same(x0[0], x1[0]):
            cur.append(x1)
        else:
            runs.append(cur)
            cur = [x1]
    if cur:
        runs.append(cur)
    st("run.len", D([len(r) for r in runs]))
    first = {r[0][0] for r in runs}
    cf = [c for c in chords if c["aa"] in first]
    cl = [c for c in chords if c["aa"] not in first]
    st("chord.offset|first", D([c["off"] for c in cf]))
    st("chord.offset|later", D([c["off"] for c in cl]))
    st("hold.attack|first", D([b - a for a, b, _ in A if a in first and b is not None]))
    st("hold.attack|later", D([b - a for a, b, _ in A if a not in first and b is not None]))
    st("hold.jump|chord_first", D([c["jb"] - c["ja"] for c in cf if c["jb"] is not None]))
    st("hold.jump|chord_later", D([c["jb"] - c["ja"] for c in cl if c["jb"] is not None]))
    st("run.chord_share|first", S(len(cf), len(first & {a for a, _, _ in A})))
    st("run.chord_share|later", S(len(cl), len(A) - len(first)))

    # ---------------- timing against the previous action
    au = sorted(b for _, b, _ in A if b is not None)
    ad = [a for a, _, _ in A]

    def prev(arr, t):
        i = bisect.bisect_left(arr, t) - 1
        return arr[i] if i >= 0 else None

    s1, s2, s3 = [], [], []
    for j, (a, b, _) in enumerate(J):
        if j and J[j - 1][1] is not None and seg.same(J[j - 1][0], a) and a - J[j - 1][1] < 3:
            s1.append(a - J[j - 1][1])
        p = prev(ad, a)
        if p is not None and seg.same(p, a) and a - p < 3:
            s2.append(a - p)
        p = prev(au, a)
        if p is not None and seg.same(p, a) and a - p < 3:
            s3.append(a - p)
    st("jump.since_jump_up", D(s1))
    st("jump.since_atk_down", D(s2))
    st("jump.since_atk_up", D(s3))
    s4 = []
    for (a0, b0, _), (a1, b1, _) in zip(A, A[1:]):
        if b0 is not None and seg.same(a0, a1) and a1 - b0 < 3:
            s4.append(a1 - b0)
    st("atk.since_atk_up", D(s4))

    # ---------------- loot bursts
    bs, cur, inner = [], 1, []
    for (a0, _, _), (a1, _, _) in zip(Z, Z[1:]):
        if a1 - a0 < 0.4 and seg.same(a0, a1):
            cur += 1
            inner.append(a1 - a0)
        else:
            bs.append(cur)
            cur = 1
    if Z:
        bs.append(cur)
    st("loot.burst_size", D(bs))
    st("loot.burst_gap", D(inner))

    # ---------------- potions
    pc, aj = [], []
    for a, b, k in P:
        h = seg.held_roles(a, skip=k) - {"hp", "mp"}
        pc.append("chord" if h & {"jump", "attack"} else "walk" if h == {"walk"} else "none" if not h else
                  "updown" if "updown" in h else "other")
        p = prev(jd, a)
        if p is not None and seg.same(p, a) and a - p < 5:
            aj.append(a - p)
    st("pot.mix", K(pc))
    for c_ in ("none", "walk", "chord"):
        st(f"pot.{c_}", S(pc.count(c_), len(pc)))
    st("pot.after_jump", D(aj))

    # ---------------- the hand table: a key-down of role R while role H is down
    allp = sorted((a, b, k) for k in seg.roles for a, b in seg.pr.get(k, []))
    grp = {"hp": "pot", "mp": "pot"}
    tab = collections.defaultdict(collections.Counter)
    for a, _, k in allp:
        r = grp.get(seg.roles[k], seg.roles[k])
        h = {grp.get(x, x) for x in seg.held_roles(a, skip=k)}
        tab[r]["n"] += 1
        if not h:
            tab[r]["nothing"] += 1
        for x in h:
            tab[r][x] += 1
    for r, cnt in tab.items():
        for x in ("walk", "jump", "attack", "loot", "updown", "pot", "buff", "nothing"):
            st(f"hand.{r}|{x}", S(cnt.get(x, 0), cnt["n"]))

    # ---------------- idle (no key of any kind down) and events a second
    ev = [e for e in seg.keys if e["key"] not in ("f7", "f8")]
    down, idle, t_prev = set(), [], None
    for e in ev:
        if e["down"]:
            if e["key"] in down:
                continue
            if not down and t_prev is not None and seg.same(t_prev, e["t"]):
                idle.append((t_prev, e["t"] - t_prev))
            down.add(e["key"])
        else:
            down.discard(e["key"])
            if not down:
                t_prev = e["t"]
    st("idle.len", D([x for _, x in idle if x >= 0.3]))
    for s_ in (1, 2, 5):
        st(f"idle.ge{s_}", per_minute(seg, [t for t, x in idle if x >= s_]))
    # share of each minute with nothing down
    shares = []
    for a, b in seg.iv:
        s = a
        while s < b:
            e_ = min(s + 60, b)
            if e_ - s >= 30:
                tot_ = sum(max(0, min(t + x, e_) - max(t, s)) for t, x in idle if t < e_ and t + x > s)
                shares.append(100 * tot_ / (e_ - s))
            s += 60
    st("idle.pct_of_minute", ("m", shares))
    ts = [e["t"] for e in ev]
    st("ev.per_min", per_minute(seg, ts))
    per = []
    tsa = np.asarray(ts)
    for a, b in seg.iv:
        for s in range(int(math.ceil(a)), int(b)):
            per.append(int(np.searchsorted(tsa, s + 1) - np.searchsorted(tsa, s)))
    st("ev.per_sec", D(per))
    st("ev.sec_ge9", S(sum(x >= 9 for x in per), len(per)))
    for r_ in ("jump", "attack", "loot", "walk", "pot"):
        src = P if r_ == "pot" else seg.by_role(r_)
        st(f"rate.{r_}", per_minute(seg, [a for a, _, _ in src]))

    # ---------------- 2-grams of key-downs (roles; every gap under 0.35 s)
    downs = [(a, grp.get(seg.roles[k], seg.roles[k])) for a, _, k in allp]
    bi, bg = collections.Counter(), collections.defaultdict(list)
    for (t0, r0), (t1, r1) in zip(downs, downs[1:]):
        if t1 - t0 < 0.35 and seg.same(t0, t1):
            bi[f"{r0}>{r1}"] += 1
            bg[f"{r0}>{r1}"].append(t1 - t0)
    st("ngram2.mix", K(bi))
    for g in ("jump>attack", "walk>jump", "loot>loot", "attack>jump", "jump>walk", "walk>walk", "attack>walk",
              "walk>attack", "updown>jump", "jump>jump"):
        st(f"ngram2.gap.{g}", D(bg.get(g, [])))
        st(f"ngram2.share.{g}", S(bi.get(g, 0), sum(bi.values())))
    return R


def ngrams_top(seg, n, top=8):
    grp = {"hp": "pot", "mp": "pot"}
    allp = sorted((a, grp.get(seg.roles[k], seg.roles[k])) for k in seg.roles for a, _ in seg.pr.get(k, []))
    cnt, gp = collections.Counter(), collections.defaultdict(list)
    for i in range(len(allp) - n + 1):
        w = allp[i:i + n]
        g = [w[j + 1][0] - w[j][0] for j in range(n - 1)]
        if max(g) >= 0.35 or not seg.same(w[0][0], w[-1][0]):
            continue
        key = " ".join(x[1] for x in w)
        cnt[key] += 1
        gp[key].append(g)
    return [(k, c, [int(1000 * np.median([g[j] for g in gp[k]])) for j in range(n - 1)]) for k, c in cnt.most_common(top)]


# ===================================================================== summaries and comparisons
def q(v):
    v = np.asarray(v, float)
    if len(v) == 0:
        return {"n": 0}
    p = np.percentile(v, [10, 50, 90])
    return {"n": len(v), "p10": round(p[0], 3), "p50": round(p[1], 3), "p90": round(p[2], 3),
            "min": round(float(v.min()), 3), "max": round(float(v.max()), 3)}


def corr(pairs):
    if len(pairs) < 10:
        return None
    a = np.asarray(pairs)
    return float(np.corrcoef(a[:, 0], a[:, 1])[0, 1])


def summarize(o):
    if o[0] == "d":
        return q(o[1])
    if o[0] == "s":
        k, n = o[1], o[2]
        p = k / n if n else float("nan")
        return {"k": k, "n": n, "share": round(p, 4), "ci95": round(1.96 * math.sqrt(p * (1 - p) / n), 4) if n else None}
    if o[0] == "m":
        v = np.asarray(o[1])
        return {"minutes": len(v), "mean": round(float(v.mean()), 3) if len(v) else None,
                "p10": round(float(np.percentile(v, 10)), 2) if len(v) else None,
                "p90": round(float(np.percentile(v, 90)), 2) if len(v) else None}
    if o[0] == "c":
        r = corr(o[1])
        return {"n": len(o[1]), "r": round(r, 3) if r is not None else None}
    if o[0] == "k":
        n = sum(o[1].values())
        return {"n": n, "mix": {k: round(v / n, 3) for k, v in sorted(o[1].items(), key=lambda kv: -kv[1])}}


def merge(a, b):
    if a[0] == "d":
        return ("d", a[1] + b[1])
    if a[0] == "s":
        return ("s", a[1] + b[1], a[2] + b[2])
    if a[0] == "m":
        return ("m", a[1] + b[1])
    if a[0] == "c":
        return ("c", a[1] + b[1])
    if a[0] == "k":
        c = collections.Counter(a[1])
        c.update(b[1])
        return ("k", dict(c))


def norm_sf(z):
    return 0.5 * math.erfc(abs(z) / math.sqrt(2)) * 2      # two-sided


def lattice(v):
    """Times on a common 30-ms lattice: the November captures' times take only 2 of the 4 phases of the 7.5-ms grid
    in every 30 ms (mod 30 ms: 0 and 22.5), December's all 4; bins of 30 ms starting at 22.5 ms mod 30 hold 2 of the
    first and 4 of the second, so a KS distance on them is not inflated by the lattice. Integers stay distinct."""
    return np.floor((np.asarray(v, float) - 0.0225 + 0.001) / 0.03)


def ks(a, b, binned=True):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if binned:
        a, b = lattice(a), lattice(b)
    a, b = np.sort(a), np.sort(b)
    if len(a) < 5 or len(b) < 5:
        return None, None
    x = np.concatenate([a, b])
    d = float(np.abs(np.searchsorted(a, x, "right") / len(a) - np.searchsorted(b, x, "right") / len(b)).max())
    ne = len(a) * len(b) / (len(a) + len(b))
    lam = (math.sqrt(ne) + 0.12 + 0.11 / math.sqrt(ne)) * d
    p = 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * lam * lam) for k in range(1, 101))
    return d, min(1.0, max(0.0, p))


def chi2_sf(x, df):
    if df <= 0:
        return 1.0
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 0.5 * math.erfc(z / math.sqrt(2))


def compare(a, b):
    """-> (effect, p, text): effect is the distance the floors are measured in."""
    if a[0] == "d":
        d, p = ks(a[1], b[1])
        return (d, p, None if d is None else f"D {d:.2f}")
    if a[0] == "s":
        if a[2] < 5 or b[2] < 5:
            return (None, None, None)
        p1, p2 = a[1] / a[2], b[1] / b[2]
        pp = (a[1] + b[1]) / (a[2] + b[2])
        se = math.sqrt(pp * (1 - pp) * (1 / a[2] + 1 / b[2])) or 1e-9
        return (abs(p1 - p2), norm_sf((p1 - p2) / se), f"{100 * (p1 - p2):+.1f} pt")
    if a[0] == "m":
        x, y = np.asarray(a[1]), np.asarray(b[1])
        if len(x) < 3 or len(y) < 3 or x.mean() <= 0 or y.mean() <= 0:
            return (None, None, None)
        se = math.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y)) or 1e-9
        r = x.mean() / y.mean()
        return (abs(math.log(r)), norm_sf((x.mean() - y.mean()) / se), f"x{r:.2f}")
    if a[0] == "c":
        r1, r2 = corr(a[1]), corr(b[1])
        if r1 is None or r2 is None:
            return (None, None, None)
        z = (math.atanh(max(-.999, min(.999, r1))) - math.atanh(max(-.999, min(.999, r2)))) / math.sqrt(
            1 / (len(a[1]) - 3) + 1 / (len(b[1]) - 3))
        return (abs(r1 - r2), norm_sf(z), f"{r1 - r2:+.2f}")
    if a[0] == "k":
        na, nb = sum(a[1].values()), sum(b[1].values())
        if na < 10 or nb < 10:
            return (None, None, None)
        cats = set(a[1]) | set(b[1])
        tvd = 0.5 * sum(abs(a[1].get(c, 0) / na - b[1].get(c, 0) / nb) for c in cats)
        # chi-square over categories with 5+ in all, the rest pooled
        big = [c for c in cats if a[1].get(c, 0) + b[1].get(c, 0) >= 10]
        rows = [[a[1].get(c, 0), b[1].get(c, 0)] for c in big]
        rest = [na - sum(r[0] for r in rows), nb - sum(r[1] for r in rows)]
        if sum(rest) > 0:
            rows.append(rest)
        tot = na + nb
        x2 = 0.0
        for r in rows:
            for j, nn in enumerate((na, nb)):
                e = (r[0] + r[1]) * nn / tot
                if e > 0:
                    x2 += (r[j] - e) ** 2 / e
        return (tvd, chi2_sf(x2, len(rows) - 1), f"TVD {tvd:.2f}")


def short(o):
    s = summarize(o)
    if o[0] == "d":
        return f"{s.get('p50', '-')} [{s.get('p10', '-')}-{s.get('p90', '-')}] n{s['n']}"
    if o[0] == "s":
        return f"{100 * s['share']:.1f}%+-{100 * (s['ci95'] or 0):.1f} n{s['n']}" if s["n"] else "n0"
    if o[0] == "m":
        return f"{s['mean']} [{s['p10']}-{s['p90']}] {s['minutes']}min" if s["minutes"] else "-"
    if o[0] == "c":
        return f"r {s['r']} n{s['n']}"
    if o[0] == "k":
        return " ".join(f"{k}:{100 * v:.0f}" for k, v in list(s["mix"].items())[:4]) + f" n{s['n']}"


# ===================================================================== main
def swing_fn(cap, state, casts2):
    no, up = SWING[state]
    boosts = sorted(casts2)

    def f(t):
        if not boosts:
            return no
        if t < boosts[0]:
            return up            # before the first cast seen: taken as up (the user re-buffs every ~106 s)
        i = bisect.bisect_right(boosts, t) - 1
        return up if t - boosts[i] <= BOOST_S else no
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    buffs = json.loads((out / "buffs.json").read_text(encoding="utf-8"))
    segs, extra = {}, {"booster_casts": {}, "ngrams": {}, "parts": {}}
    for name, cap in CAPS.items():
        d, stay = stay_dir(cap)
        keys = [e for e in load_keys(d) if e["key"] not in ("f7", "f8")]
        t0, t1 = stay["t"]
        keys = [e for e in keys if t0 <= e["t"] <= t1]
        pr = {k: [tuple(x) for x in v] for k, v in presses(keys).items()}
        roles = ROLE_SP if name == "SP" else ROLE_A
        if name == "SP":
            sfn = None
        elif name == "JJ2":
            sfn = swing_fn(cap, "JJ2", [])
        else:
            # Claw Booster casts: key 2 with an MP fall of 25+ and an HP fall (Haste's 15 falls on key 2 when 1 + 2
            # are pressed together); two presses on one fall counted once
            c2 = sorted(x[0] for x in buffs[cap]["2"]["casts"] if x[1] >= 25 and x[2])
            c2 = [t for i, t in enumerate(c2) if i == 0 or t - c2[i - 1] > 2]
            extra["booster_casts"][name] = c2
            sfn = swing_fn(cap, "REF" if name == "REF" else "M", c2)
        if name == "REF":
            iv_all = [(t0, REST[0]), (REST[1], t1 + 1e-6)]
        else:
            iv_all = [(t0, t1 + 1e-6)]
        segs[name] = Seg(name, cap, roles, pr, keys, iv_all, sfn)
        if name == "REF":
            tot = sum(b - a for a, b in iv_all)
            L = tot / NPARTS
            bounds = []          # cut the active time into NPARTS equal parts
            acc, cuts = 0.0, []
            for a_, b_ in iv_all:
                s = a_
                while True:
                    need = L * (len(cuts) + 1) - acc
                    if len(cuts) < NPARTS - 1 and s + need < b_:
                        cuts.append(s + need)
                        acc += need
                        s += need
                    else:
                        acc += b_ - s
                        break
            edges = [t0] + cuts + [t1 + 1e-6]
            for i in range(NPARTS):
                lo, hi = edges[i], edges[i + 1]
                iv = [(max(lo, a_), min(hi, b_)) for a_, b_ in iv_all if min(hi, b_) > max(lo, a_)]
                segs[f"P{i + 1}"] = Seg(f"P{i + 1}", cap, roles, pr, keys, iv, sfn)
                extra["parts"][f"P{i + 1}"] = [[round(x, 1) for x in v] for v in iv]
    S_ = {n: stats(s) for n, s in segs.items()}
    for n, s in segs.items():
        extra["ngrams"][n] = {k: ngrams_top(s, k) for k in (2, 3, 4)}
        print(f"{n}: {s.minutes:.1f} min")
    # pooled Meba
    S_["Meba"] = {k: merge(S_["M1"][k], S_["M2"][k]) for k in S_["M1"] if k in S_["M2"]}
    # run-gap check: attack key-down gaps around 1 s (counts in 0.1 s bins, 0.4-2.0 s)
    extra["atk_gap_hist"] = {}
    for n in ("JJ2", "M1", "M2", "M3", "REF", "Meba"):
        g = np.asarray(S_[n]["atk.gap"][1])
        h, e = np.histogram(g, bins=np.arange(0.3, 2.01, 0.1))
        extra["atk_gap_hist"][n] = {f"{e[i]:.1f}": int(h[i]) for i in range(len(h))}
    (out / "stats.json").write_text(json.dumps({n: {k: summarize(o) for k, o in v.items()} for n, v in S_.items()},
                                               indent=1), encoding="utf-8")
    (out / "raw.json").write_text(json.dumps(S_), encoding="utf-8")

    parts = [f"P{i + 1}" for i in range(NPARTS)]
    pairs = {"M1-M2": ("M1", "M2"), "JJ2-REF": ("JJ2", "REF"), "Meba-REF": ("Meba", "REF"),
             "JJ2-Meba": ("JJ2", "Meba"), "M3-Meba": ("M3", "Meba"), "SP-REF": ("SP", "REF")}
    comp, rows = {}, []
    for stat in S_["REF"]:
        if stat not in S_["JJ2"]:
            continue
        c = {}
        for pn, (x, y) in pairs.items():
            if stat in S_[x] and stat in S_[y]:
                if pn == "SP-REF" and not any(stat.startswith(p) for p in SHARED):
                    continue
                e, p, txt = compare(S_[x][stat], S_[y][stat])
                c[pn] = {"effect": e, "p": p, "txt": txt}
        pe = [compare(S_[x][stat], S_[y][stat])[0] for i, x in enumerate(parts) for y in parts[i + 1:]]
        pe = [e for e in pe if e is not None]
        c["parts"] = {"median": float(np.median(pe)) if pe else None, "max": float(max(pe)) if pe else None,
                      "n_pairs": len(pe)}
        f1 = c.get("M1-M2", {}).get("effect")
        f2 = c["parts"]["max"]
        floor = max([f for f in (f1, f2) if f is not None], default=None)
        for pn in ("JJ2-REF", "Meba-REF", "JJ2-Meba", "M3-Meba", "SP-REF"):
            if pn in c and c[pn]["effect"] is not None and floor is not None:
                e, p = c[pn]["effect"], c[pn]["p"]
                med = c["parts"]["median"] if c["parts"]["median"] is not None else 0.0
                c[pn]["mark"] = ("X" if e > floor and p < 1e-3 else "x" if e > med and
                                 (f1 is None or e > f1) and p < 1e-2 else "")
        comp[stat] = c
        rows.append(stat)
    (out / "compare.json").write_text(json.dumps(comp, indent=1), encoding="utf-8")
    (out / "extra.json").write_text(json.dumps(extra, indent=1), encoding="utf-8")

    def fmt(c, pn):
        if pn not in c or c[pn]["txt"] is None:
            return "-"
        return f"{c[pn]['txt']}{' ' + c[pn].get('mark', '') if c[pn].get('mark') else ''}"

    def ef(x):
        return "-" if x is None else f"{x:.2f}"
    lines = ["| statistic | JJ2 | Meba (M1+M2) | M3 | REF | SP | floor M1-M2 | floor parts med / max | JJ2-REF | "
             "Meba-REF | JJ2-Meba | M3-Meba | SP-REF |", "|" + "---|" * 13]
    for stat in rows:
        c = comp[stat]
        lines.append(
            f"| {stat} | {short(S_['JJ2'][stat])} | {short(S_['Meba'][stat])} | {short(S_['M3'][stat])} | "
            f"{short(S_['REF'][stat])} | {short(S_['SP'][stat]) if stat in S_['SP'] and 'SP-REF' in c else '-'} | "
            f"{fmt(c, 'M1-M2')} | {ef(c['parts']['median'])} / {ef(c['parts']['max'])} | {fmt(c, 'JJ2-REF')} | "
            f"{fmt(c, 'Meba-REF')} | {fmt(c, 'JJ2-Meba')} | {fmt(c, 'M3-Meba')} | {fmt(c, 'SP-REF')} |")
    head = ("Distances: D = KS distance (d), the share's difference in points (s; effect = |diff| as a fraction), "
            "x ratio of the minute rates (m; effect = |ln ratio|), r difference (c), TVD (k). Floors are in the same "
            "unit (the effect). X = the effect is above BOTH floors (M1-M2 and the max over the 28 REF part pairs) "
            "and p < 0.001; x = above M1-M2 and the parts' median, p < 0.01.\n\n")
    (out / "summary.md").write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
