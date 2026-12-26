"""PLAN-movement MV-4, measurement D, question 2: IS THE PACING A FEW NUMBERS? A table draws the next act, the user's own instances its length; run over
the real empty stretches (start floor, x, seconds) on the two platforms' geometry and held against the user.

    python tools/brain/mv4_d_model.py       -> mv4/d/model.json, mv4/d/pool.json (the instances and the table), prints

  acts      pace (one leg on the platform: walk or running hops), change (its walk to the rope / the drop included: a leg that ends in a change or on
            the rope is its way, not pacing), stand. Hang, climbs, casts, buffs, falls: taken out of the stretch (`out`) or, for the hang, given to the acts (`given`).
  next      drawn at an act's end by the act before (start, pace, change, stand) and, in `bins`, the time empty (< 2, 2-5, > 5 s; two pseudo-counts of
            the row without bins); `flat` = the same shares always. No pace -> pace the same way: it turns.
  a leg     px and speed of one instance (Kaplan-Meier weights: a leg cut by a mob is not a short leg); its way after a pace: back; else to the
            platform's middle with the user's share; cut 60 px before the platform's end. A stand: seconds of one instance, the same weights.
  change    194 > 231: walk to the rope (40 px short of it), then the seconds of a real climb; 231 > 194: the way as made: a rope or a drop where he stands.
"""
import collections
import json
import sys

import numpy as np

from mv4_d_acts import D, HOME, OUT, ROPE_X

W = 161.9
ACTS = ("pace", "change", "stand")


def simple(d, st, acts):
    """the stretches as [(floor, x, seconds without the rope, seconds with, [act rows])]"""
    out = []
    for r in st:
        A, seq = [z for z in acts if z["id"] == r["id"]], []
        other = sum(z["s"] for z in A if z["act"] in ("buff", "shot", "land", "knock", "off", "unseen", "hop0"))
        rope = sum(z["s"] for z in A if z["act"] in ("hang", "climb"))
        clock = 0.
        for k, z in enumerate(A):
            nx = A[k + 1]["act"] if k + 1 < len(A) else z["ended"]
            c = z["ended"] in ("mob", "end", "off")
            if z["act"] in ("walk", "hops"):
                way = nx in ("change", "climb")
                seq.append(dict(a="way" if way else "pace", mode=z["act"], s=z["s"], px=z["px"], cut=c, after=clock, d=z["d"], to_mid=z["to_mid"], x0=z["x0"], mid=z["mid_x"], f=z["floor"], air=z["air"] * z["s"], nx=nx))
            elif z["act"] == "change":
                seq.append(dict(a="change", s=z["s"], px=z["px"], cut=c, after=clock, d=0, f=z["floor"], air=.35 * z["s"]))
            elif z["act"] == "stand":
                seq.append(dict(a="stand", s=z["s"], px=z["px"], cut=c, after=clock, d=0, f=z["floor"], air=0))
            elif z["act"] in ("hang", "climb"):
                seq.append(dict(a="rope", s=z["s"], px=z["px"], cut=c, after=clock, d=0, f=z["floor"], air=0))
            if z["act"] not in ("buff", "shot", "land", "knock", "off", "unseen", "hop0", "hang", "climb"):
                clock += z["s"]
        # one crossing that a hang cut in two is one change; a trip to the rope to hang there, with no crossing after it, is the Rest goal's: neither it nor its way is an act here
        m = []
        for z in seq:
            if z["a"] == "change" and len(m) > 1 and m[-1]["a"] == "rope" and m[-2]["a"] == "change" and z["f"] == m[-2]["f"]:
                m[-2]["s"] += z["s"]
                m[-2]["air"] += z["air"]
                m.append(dict(z, a="part"))
                continue
            m.append(z)
        seq = [z for z in m if z["a"] != "part"]
        for k, z in enumerate(seq):
            if z["a"] == "way" and k + 1 < len(seq) and seq[k + 1]["a"] == "rope":
                z["hangway"] = not any(q["a"] == "change" for q in seq[k + 1:k + 3])
        # the way belongs to the change after it (or to the rope)
        out.append(dict(id=r["id"], f=r["floor"], x=r["x"], out=max(r["s"] - other - rope, 0), given=max(r["s"] - other, 0), t=r["t"], seq=seq))
    return [z for z in out if z["out"] >= .3]


def totals(rows, key="out"):
    """rows [(seconds, seq)] -> the figures; `turn` = a leg the other way than the leg before it"""
    T = sum(t for t, _ in rows)
    s = collections.Counter()
    n = collections.Counter()
    px = 0.
    for t, seq in rows:
        last = 0
        for z in seq:
            if z["a"] == "rope":
                continue
            s[z["a"]] += z["s"]
            s["air"] += z["air"]
            px += z["px"]
            if z["a"] == "change":
                n["change"] += 1
            if z["d"]:
                n["turn"] += bool(last and z["d"] != last)
                last = z["d"]
        n["none"] += not any(z["a"] != "stand" for z in seq)
    m = max(T, 1e-9) / 60
    return dict(minutes=round(m, 2), stand=round(100 * s["stand"] / T, 1), legs=round(100 * (s["pace"] + s["way"]) / T, 1), change=round(100 * s["change"] / T, 1), air=round(100 * s["air"] / T, 1),
                turns_min=round(n["turn"] / m, 1), changes_min=round(n["change"] / m, 1), px_s=round(px / T, 0), no_act=round(100 * n["none"] / len(rows), 1))


def weights(v, cut):
    """Kaplan-Meier's mass on each instance; what is left goes to the longest"""
    o = np.argsort(v, kind="stable")
    w, s, n = np.zeros(len(v)), 1.0, len(v)
    for k, i in enumerate(o):
        if not cut[i]:
            w[i] = s / (n - k)
            s -= w[i]
    w[o[-1]] += s
    return w / w.sum()


class Model:
    def __init__(self, S, how, climbs, bins=((0, 2), (2, 5), (5, 1e9))):
        self.how, self.bins, self.climbs = how, bins, climbs
        self.c = collections.defaultdict(collections.Counter)
        self.pace, self.stand, self.mid = [], [], []
        for z in S:
            prev = "start"
            seq = z["seq"]
            for k, q in enumerate(seq):
                if q["a"] == "rope" or q.get("hangway"):
                    prev = "change"
                    continue
                if q["a"] == "change" and k and (seq[k - 1]["a"] == "way" or seq[k - 1]["a"] == "rope" and k > 1 and seq[k - 2]["a"] == "way"):
                    prev = "change"
                    continue                                   # counted at its way
                a = {"way": "change"}.get(q["a"], q["a"])
                for lo, hi in bins:
                    if lo <= q["after"] < hi:
                        self.c[prev, lo][a] += 1
                self.c[prev][a] += 1
                self.c["all"][a] += 1
                if a == "pace":
                    self.pace.append(q)
                    if prev != "pace":
                        self.mid.append(q["to_mid"])
                elif a == "stand":
                    self.stand.append(q)
                prev = "change" if q["a"] == "way" else a
        self.wp = weights([q["px"] for q in self.pace], [q["cut"] for q in self.pace])
        self.ws = weights([q["s"] for q in self.stand], [q["cut"] for q in self.stand])
        self.pm = float(np.mean(self.mid))

    def next(self, prev, t, rng):
        if self.how == "flat":
            c = self.c["all"]
            p = np.array([c[a] for a in ACTS], float)
        else:
            c = self.c[prev]
            p = np.array([c[a] for a in ACTS], float)
            if self.how == "bins":
                lo = next(lo for lo, hi in self.bins if lo <= t < hi)
                b = self.c[prev, lo]
                p = np.array([b[a] for a in ACTS], float) + 2 * p / p.sum()
        if prev == "stand":
            p[2] = 0
        return ACTS[rng.choice(3, p=p / p.sum())]

    def run(self, f, x, T, geo, rng):
        t, prev, d, seq = 0., "start", 0, []
        add = lambda a, s, px, d_, air: seq.append(dict(a=a, s=min(s, T - t), px=px * min(1, (T - t) / max(s, 1e-6)), d=d_, air=air * min(1, (T - t) / max(s, 1e-6))))  # noqa: E731
        while t < T - 1e-6:
            a = self.next(prev, t, rng)
            l, r = geo[f]
            if a == "stand":
                q = self.stand[rng.choice(len(self.stand), p=self.ws)]
                add("stand", q["s"], 0, 0, 0)
                t += q["s"]
            elif a == "pace":
                q = self.pace[rng.choice(len(self.pace), p=self.wp)]
                m = 1 if x < (l + r) / 2 else -1
                d = -d if prev == "pace" and d else m if rng.random() < self.pm else -m
                room = (r - 60 - x) if d > 0 else (x - l - 60)
                if room < 30:
                    d, room = -d, (r - 60 - x) if d < 0 else (x - l - 60)
                px = min(q["px"], room)
                s = q["s"] * px / max(q["px"], 1)
                add("pace", s, px, d, q["air"] * px / max(q["px"], 1))
                x += d * px
                t += s
            else:
                ropeway = f == HOME[0] or rng.random() < self.climbs["down_rope"]
                if ropeway:
                    way = max(abs(x - ROPE_X) - 40, 0)
                    if way > 12:
                        d = int(np.sign(ROPE_X - x))
                        add("way", way / W + .1, way, d, 0)
                        t += way / W + .1
                        x = ROPE_X
                        if t >= T:
                            break
                s = rng.choice(self.climbs["up" if f == HOME[0] else "down"])
                add("change", s, 40 if ropeway else 10, 0, .35 * s)
                t += s
                f = HOME[1] if f == HOME[0] else HOME[0]
                x = min(max(x, geo[f][0] + 5), geo[f][1] - 5)
            prev = a
        return seq


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ds = {s: D(s) for s in ("K4", "A1")}
    geo = {f: ds["K4"].a.outl[f][:2] for f in HOME}
    S = {s: simple(d, [r for r in d.st if r["kind"] == "both"], d.acts) for s, d in ds.items()}
    # the climbs and drops of the whole of K4 between the two
    X = [x for x in ds["K4"].a.X if x["a"] in HOME and x["b"] in HOME and x["rest"] == 0 and x["s"] < 4]
    climbs = dict(up=[x["s"] for x in X if x["a"] == HOME[0]], down=[x["s"] for x in X if x["a"] == HOME[1]], down_rope=float(np.mean([bool(x["ropes"]) for x in X if x["a"] == HOME[1]])))
    print("changes on K4: up", np.percentile(climbs["up"], (10, 50, 90)).round(2), len(climbs["up"]), "down", np.percentile(climbs["down"], (10, 50, 90)).round(2), len(climbs["down"]), "by rope", round(climbs["down_rope"], 2))
    half = len(S["K4"]) // 2
    sets = {"K4": S["K4"], "K4 1st half": S["K4"][:half], "K4 2nd half": S["K4"][half:], "A1": S["A1"]}
    R = {"user": {}, "model": {}}
    F = ("stand", "legs", "change", "air", "turns_min", "changes_min", "px_s", "no_act")
    rng = np.random.default_rng(1)
    for k, v in sets.items():
        u = totals([(z["out"], z["seq"]) for z in v])
        bs = [totals([(v[i]["out"], v[i]["seq"]) for i in rng.integers(0, len(v), len(v))]) for _ in range(1000)]
        R["user"][k] = dict(u, n=len(v), spread={f: [round(float(x), 1) for x in np.percentile([b[f] for b in bs], (10, 90))] for f in F})
        print("USER", k, len(v), {f: (u[f], R["user"][k]["spread"][f]) for f in F}, u["minutes"], "min")
    b5 = collections.defaultdict(list)
    for z in S["K4"]:
        b5[int(z["t"] // 300)].append((z["out"], z["seq"]))
    R["user"]["K4 by 5 min"] = {b: totals(v) for b, v in b5.items()}
    for b, v in b5.items():
        print("   block", b, len(v), totals(v))
    for fit, test in (("K4", "K4"), ("K4 1st half", "K4 2nd half"), ("K4 2nd half", "K4 1st half"), ("K4", "A1")):
        for how in ("flat", "before", "bins"):
            m = Model(sets[fit], how, climbs)
            for key in ("out", "given") if test in ("K4", "A1") else ("out",):
                v = sets[test]
                o = [totals([(z[key], m.run(z["f"], z["x"], z[key], geo, rng)) for z in v]) for _ in range(300)]
                r = {f: [round(float(x), 1) for x in np.percentile([z[f] for z in o], (10, 50, 90))] for f in F}
                R["model"][f"{fit} -> {test}, {how}, rope {key}"] = r
                u = R["user"][test]
                miss = [f for f in F if not r[f][0] <= u[f] <= r[f][2]]
                print(f"MODEL {fit} -> {test}, {how}, rope {key}:", {f: r[f] for f in F}, "outside its 10-90 %:", miss if key == "out" else "-")
    m = Model(S["K4"], "bins", climbs)
    js = lambda z: z.item() if hasattr(z, "item") else str(z)  # noqa: E731
    table = {str(k): dict(v) for k, v in m.c.items()}
    (OUT / "pool.json").write_text(json.dumps(dict(table=table, to_mid=m.pm, pace=[dict(q, w=round(float(w), 4)) for q, w in zip(m.pace, m.wp)], stand=[dict(q, w=round(float(w), 4)) for q, w in zip(m.stand, m.ws)]), indent=0, default=js), encoding="utf-8")
    (OUT / "model.json").write_text(json.dumps(R, indent=1, default=js), encoding="utf-8")
    print("table", table, "to mid", m.pm, len(m.mid))
    for nm, v, w, k in (("pace px", m.pace, m.wp, "px"), ("pace px walk", [q for q in m.pace if q["mode"] == "walk"], None, "px"), ("pace px hops", [q for q in m.pace if q["mode"] == "hops"], None, "px"), ("stand s", m.stand, m.ws, "s")):
        w = weights([q[k] for q in v], [q["cut"] for q in v])
        o = np.argsort([q[k] for q in v])
        c = np.cumsum(w[o])
        print(nm, len(v), "cut", sum(q["cut"] for q in v), "whole p10/50/90", [v[o[min(np.searchsorted(c, p), len(v) - 1)]][k] for p in (.1, .5, .9)])


if __name__ == "__main__":
    main()
