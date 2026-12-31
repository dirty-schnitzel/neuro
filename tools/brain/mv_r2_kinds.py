"""Movement plan, wave 2, R2 on K3 (The Murky Swamp II: Jr. Necki 1 blow / 39 EXP, Ligator 3 blows / 58 EXP). Run mv_r2_choice.py K3 first.

    python tools/brain/mv_r2_kinds.py [K3]        -> R2/kinds_K3.json

ring     the steps between floors stood on 1 s or more, against the ring 43 -> 47 -> 50 -> 17 (ground) -> 96 -> 37 -> 43
kinds    the choice model of mv_r2_more.py with "a mob in view" and "their number" for each kind apart; which floor is gone to when the
         kinds are in view on different floors; how often a visible mob of each kind is passed over
leaving  what is alive on the floor left, by kind, and the blows it had taken: the step-5 tracker's mob_hit events seen up to 0.5 s
         after the leaving (a star in the air then still counts); its ids are matched to the kept replay's by kind and place (<= 60 px)
Everything twice: all journeys, and without those that start or end on the ground floor (half blind: grass hides our tag and mobs).
"""
import bisect
import collections
import json
import pickle
import sys

import numpy as np

import mv_r2_lib as L
import mv_r2_more as M
from mv_r2_loop import RNG, markov, sequence

RING = [43, 47, 50, 17, 96, 37]
NECKI, LIGATOR = 18, 29
NAME = {NECKI: "Jr. Necki", LIGATOR: "Ligator"}


def ring(b, out):
    v = sequence(b, "STAND")
    seq = [x[0] for x in v]
    pos = {f: i for i, f in enumerate(RING)}
    st = [{1: 1, 5: -1}.get((pos[y] - pos[x]) % 6, 0) for x, y in zip(seq, seq[1:])]

    def keep(st):
        z = [(p, q) for p, q in zip(st, st[1:]) if p and q]
        return float(np.mean([p == q for p, q in z]))
    runs = []
    i = 0
    while i < len(st):
        j = i
        while j + 1 < len(st) and st[j + 1] == st[i]:
            j += 1
        if st[i]:
            runs.append((st[i], j - i + 1, v[j + 1][1] - v[i][1]))
        i = j + 1
    mk = [keep([{1: 1, 5: -1}.get((pos[y] - pos[x]) % 6, 0) for x, y in zip(z, z[1:])]) for z in (markov(seq) for _ in range(200))]
    laps = []
    for i in range(len(st) - 5):
        if abs(sum(st[i:i + 6])) == 6:
            laps.append((v[i + 6][1] - v[i][1], st[i]))
    whole = sum(r[1] // 6 for r in runs)
    out["ring"] = d = dict(steps=len(st), forward=st.count(1), backward=st.count(-1), off=st.count(0), same_way_next=keep(st), same_way_markov=float(np.mean(mk)),
                           same_way_markov_p95=float(np.percentile(mk, 95)), run_steps=L.q([r[1] for r in runs], 0), run_list=[(r[0] * r[1], round(r[2], 1)) for r in runs],
                           lap_s=L.q([x[0] for x in laps], 1), laps_no_overlap=whole, off_steps=[(x, y) for x, y, z in zip(seq, seq[1:], st) if z == 0],
                           stay_s={str(f): L.q([x[2] - x[1] for x in v if x[0] == f], 1) for f in RING})
    print(f"ring {RING}: {len(st)} steps: forward {d['forward']}, backward {d['backward']}, off it {d['off']} {collections.Counter(d['off_steps'])}")
    print(f"  the next step goes the same way round {d['same_way_next']:.1%} (one step of memory: {d['same_way_markov']:.1%}, p95 {d['same_way_markov_p95']:.1%})")
    print(f"  runs one way (steps, seconds): {d['run_list']}; whole laps {whole}; a lap {L.qs([x[0] for x in laps], 1)} s (overlapping)")
    print("  seconds on a floor a stay:", {k: (z["p10"], z["p50"], z["p90"], z["n"]) for k, z in d["stay_s"].items()})


def kfeat(W, look, r):
    """floor -> the choice features with the kinds apart"""
    out = {}
    win = {}
    for k in (NECKI, LIGATOR):
        ms = [m for m in r["live"] if m[1] == k]
        n = L.win(W, ms).sum(1) if ms else np.zeros(W.nf, int)
        win[k] = {f: int(n[c].max()) for f, c in look.cells.items()}
    for f, z in r["feat"].items():
        a, l = win[NECKI][f], win[LIGATOR][f]
        out[f] = dict(secs=-z["secs"], necki=float(a > 0), necki_more=np.log2(max(1, a)), ligator=float(l > 0), ligator_more=np.log2(max(1, l)),
                      fresh=-1 * np.exp(-z["since"] / 40), n_necki=float(a), n_ligator=float(l), exp=(39 * a + 58 * l) / 58, casts=float(a + 3 * l), ground=float(f == 17))
    return out


def fits(rows, K, out, lab):
    F = {"kinds": ("secs", "necki", "ligator"), "kinds + number": ("secs", "necki", "necki_more", "ligator", "ligator_more"),
         "each mob": ("secs", "n_necki", "n_ligator"), "kinds + ground": ("secs", "necki", "ligator", "ground"),
         "kinds + rested": ("secs", "necki", "ligator", "fresh"), "EXP": ("secs", "exp"), "EXP and casts": ("secs", "exp", "casts")}
    for nm, fs in F.items():
        if lab != "all" and "ground" in fs:
            continue
        D = []
        for r, k in zip(rows, K):
            fl = sorted(k)
            if r["b"] in fl:
                X = np.zeros((len(fl), 7))
                X[:, :len(fs)] = [[k[f][x] for x in fs] for f in fl]
                D.append((X, fl.index(r["b"])))
        old = M.F
        M.F = tuple(fs) + tuple(f"_{i}" for i in range(7 - len(fs)))
        w, se = M.fit(D, fs)
        M.F = old
        g = M.grade(D, w)
        # spread of the weights in seconds: 300 resamples of the journeys
        bs = []
        for _ in range(300):
            Z = [D[i] for i in RNG.integers(len(D), size=len(D))]
            M.F = tuple(fs) + tuple(f"_{i}" for i in range(7 - len(fs)))
            z, _ = M.fit(Z, fs)
            M.F = old
            bs.append(z[1:len(fs)] / z[0])
        q = np.percentile(bs, [10, 90], axis=0)
        out.setdefault("fit " + lab, {})[nm] = dict(w=dict(zip(fs, w.tolist())), se=dict(zip(fs, se.tolist())), seconds={f: float(w[i] / w[0]) for i, f in enumerate(fs)},
                                                    p10_p90={f: q[:, i].tolist() for i, f in enumerate(fs[1:])}, grade=g)
        print(f"  [{lab}] {nm}: secs {w[0]:.2f}; " + ", ".join(f"{f} {w[i + 1] / w[0]:+.1f} s ({q[0, i]:+.1f}..{q[1, i]:+.1f})" for i, f in enumerate(fs[1:])) +
              f" | first {g['first']:.1%}, first two {g['first_two']:.1%}, ll {g['ll']:.2f} of {g['ll_uniform']:.2f}, n {g['n']}")


def choices(b, rows, out, lab):
    d = collections.Counter()
    pas = {k: collections.Counter() for k in NAME}
    bins = {k: collections.defaultdict(collections.Counter) for k in NAME}
    jn = {k: collections.Counter() for k in NAME}
    near = collections.Counter()
    ex = []
    for r in rows:
        on = collections.defaultdict(collections.Counter)
        for m in r["live"]:
            if m[4] in RING and m[4] != r["a"]:
                on[m[4]][m[1]] += 1
        N = {f for f, c in on.items() if c[NECKI] and not c[LIGATOR]}
        G = {f for f, c in on.items() if c[LIGATOR] and not c[NECKI]}
        X = {f for f, c in on.items() if c[LIGATOR] and c[NECKI]}
        for k in NAME:
            fl = {f for f, c in on.items() if c[k]}
            if fl:
                jn[k]["n"] += 1
                jn[k]["gone to"] += r["b"] in fl
            for f in fl:
                s = r["feat"][f]["secs"] if f in r["feat"] else None
                pas[k]["floors"] += 1
                pas[k]["chosen"] += f == r["b"]
                if s is not None:
                    z = "< 3 s" if s < 3 else "3-6 s" if s < 6 else "6 s +"
                    bins[k][z]["floors"] += 1
                    bins[k][z]["chosen"] += f == r["b"]
        if N and G:
            sn, sg = (min(r["feat"][f]["secs"] for f in q) for q in (N, G))
            d["cases"] += 1
            d["to a Jr. Necki only floor"] += r["b"] in N
            d["to a Ligator only floor"] += r["b"] in G
            d["to a floor with both"] += r["b"] in X
            d["to a floor with none"] += r["b"] not in on
            near["the Necki floor nearer"] += sn < sg
            near["the Necki floor nearer, gone to it"] += sn < sg and r["b"] in N
            near["the Ligator floor nearer"] += sg <= sn
            near["the Ligator floor nearer, gone to it"] += sg <= sn and r["b"] in G
            ex.append((round(r["t"], 1), r["a"], r["b"], {f: (dict(c), round(r["feat"][f]["secs"], 1)) for f, c in on.items()}))
    out["choices " + lab] = dict(split=dict(d), nearer=dict(near), floors={NAME[k]: dict(v) for k, v in pas.items()}, journeys={NAME[k]: dict(v) for k, v in jn.items()},
                                 by_secs={NAME[k]: {z: dict(c) for z, c in v.items()} for k, v in bins.items()}, cases=[str(e) for e in ex])
    print(f"  [{lab}] n {len(rows)}. A floor with only Jr. Neckis and a floor with only Ligators in view:", dict(d), dict(near))
    for e in ex:
        print("      ", e)
    for k in NAME:
        c, j = pas[k], jn[k]
        print(f"    {NAME[k]}: in view on another floor in {j['n']} journeys, gone to such a floor {j['gone to'] / max(1, j['n']):.0%}; by floor: {c['floors']}, "
              f"chosen {c['chosen'] / max(1, c['floors']):.0%} = passed over {1 - c['chosen'] / max(1, c['floors']):.0%}; "
              + "; ".join(f"{z}: {bins[k][z]['chosen']} of {bins[k][z]['floors']}" for z in ("< 3 s", "3-6 s", "6 s +")))


def carry(b, rows, out, lab):
    """the rule "go on round the ring the way we came", the way = the last ring step between stays of 1 s or more (or cast floors) before"""
    v = sequence(b, "STAND")
    pos = {f: i for i, f in enumerate(RING)}
    c = collections.Counter()
    turn = []
    for r in rows:
        w = 0
        past = [x[0] for x in v if x[1] < r["t"]]
        if not past or past[-1] != r["a"]:
            past.append(r["a"])
        for x, y in zip(past, past[1:]):
            w = {1: 1, 5: -1}.get((pos[y] - pos[x]) % 6, w)
        if not w:
            continue
        nx, bk = RING[(pos[r["a"]] + w) % 6], RING[(pos[r["a"]] - w) % 6]
        on = set(r["pf_node"])
        k = ("mob in view: " + ("next only" if nx in on and bk not in on else "back only" if bk in on and nx not in on else "both" if nx in on else "neither"))
        c["n"] += 1
        c["right"] += r["b"] == nx
        c[k] += 1
        c[k + ", went on"] += r["b"] == nx
        c[k + ", went back"] += r["b"] == bk
        if r["b"] != nx:
            turn.append((round(r["t"], 1), r["a"], "expected", nx, "gone to", r["b"], k, {f: (round(z[0], 1), z[1]) for f, z in r["pf_node"].items()},
                         "expected floor last seen", None if nx not in r["seen"] else [round(r["seen"][nx][0], 1), r["seen"][nx][1]]))
    out["carry " + lab] = dict(c, turns=[str(t) for t in turn])
    print(f"  [{lab}] go on round the ring: right {c['right']} of {c['n']} ({c['right'] / c['n']:.1%});", {k: n for k, n in c.items() if k.startswith("mob")})
    for t in turn:
        print("      not:", *t)


def step5(b):
    """the step-5 tracker's mobs per frame and its blows: -> match(shadow mob, t), blows id -> [t], died id -> t"""
    import mv_b_data as B
    import mv_i0_card as I
    I.steps5()
    d = B.load(b.s)
    from replay_events import path
    ev = pickle.loads(path(b.cap, "events_i0").read_bytes())["events"]
    blows, died, kind = collections.defaultdict(list), {}, {}
    for e in ev:
        if e.get("ev") == "mob_new":
            kind[e["id"]] = e["kind"]
        if e.get("ev") == "mob_hit" and e["by"] == "us":
            blows[e["id"]].append(e["t"])
            kind[e["id"]] = e["kind"]
        if e.get("ev") == "mob_died":
            died[e["id"]] = e["t"]
    kind.update({x["id"]: x["kind"] for x in d["births"].values()})
    per = collections.defaultdict(list)
    for i, (fi, x, y, seen, st) in d["tr"].items():
        for f, a, c in zip(fi, x, y):
            per[int(f)].append((i, a, c))

    def match(m, t):
        i = L.ix(b, t)
        best = None
        for j in (i, i - 1, i + 1):
            for q, x, y in per.get(j, ()):
                if kind.get(q) == m["kind"]:
                    s = abs(x - m["x"]) + abs(y - m["y"])
                    if s <= 60 and (best is None or s < best[0]):
                        best = (s, q)
            if best:
                break
        return best[1] if best else None
    return match, blows, died, kind


def leaving(b, rows, S5, out, lab):
    match, blows, died, kind = S5
    z = [r for r in rows if "left_mobs" in r]
    res = {}
    lst = []
    for name, key in (("in reach, any floor", lambda m: m["reach"]), ("on the floor left, in reach", lambda m: m["reach"] and m["own"]),
                      ("on the floor left, anywhere in view", lambda m: m["own"])):
        c = collections.Counter()
        for r in z:
            s = collections.Counter()
            for m in r["left_mobs"]:
                if not key(m):
                    continue
                i = match(m, r["t_leave"])
                n = sum(t <= r["t_leave"] + 0.5 for t in blows.get(i, ())) if i is not None else None
                if i is not None and died.get(i, 1e9) <= r["t_leave"] + 1.0:
                    s["doomed: dies within 1 s"] += 1
                    continue
                k = NAME[m["kind"]] + (" hit 1-2 times" if m["kind"] == LIGATOR and n else " not hit" if m["kind"] == LIGATOR else "")
                s[k] += 1
                s["any"] += 1
                if name.startswith("in reach"):
                    dt = died.get(i)
                    lst.append(dict(t=round(r["t_leave"], 1), a=r["a"], b=r["b"], kind=NAME[m["kind"]], blows=n, dx=round(m["dx"]), own=m["own"],
                                    died_after=None if dt is None else round(dt - r["t_leave"], 1), no_victim=r["last_kill_no_victim"]))
            for k, n in s.items():
                c[k] += 1                                      # departures with at least one
        res[name] = dict(n=len(z), **c)
        print(f"  [{lab}] {name}: of {len(z)} departures " + "; ".join(f"{k} {v} ({v / len(z):.1%})" for k, v in c.most_common()))
    out["leaving " + lab] = dict(res, mobs=lst)
    return lst


def main(s):
    b = L.bundle(s)
    W = L.world(b)
    look = L.Look(b)
    rows = pickle.loads((L.OUT / f"choice_rows_{s}.pkl").read_bytes())
    K = [kfeat(W, look, r) for r in rows]
    out = {}
    ring(b, out)
    g = L.GROUND[s]
    sub = [(r, k) for r, k in zip(rows, K) if g not in (r["a"], r["b"])]
    groups = (("all", rows, K), ("without the ground", [r for r, _ in sub], [k for _, k in sub]))
    S5 = step5(b)
    match, blows, died, kind = S5
    for lab, R, KK in groups:
        print(f"\n== {lab}")
        carry(b, R, out, lab)
        choices(b, R, out, lab)
        fits(R, KK, out, lab)
        for m in leaving(b, R, S5, out, lab) if lab == "all" else (leaving(b, R, S5, out, lab) and []):
            print("      ", m)
    # Ligators we hit and never killed
    lig = [i for i in blows if kind.get(i) == LIGATOR]
    lost = [i for i in lig if i not in died]
    out["ligators"] = dict(hit=len(lig), hit_never_died=len(lost), blows=dict(collections.Counter(len(blows[i]) for i in lost)))
    gaps = [max(np.diff(sorted(blows[i]))) for i in lig if i in died and len(blows[i]) > 1]
    out["ligators"]["longest_gap_between_blows_s"] = L.q(gaps)
    print(f"\nLigators hit by us {len(lig)}, of them never seen dying {len(lost)} (blows taken {out['ligators']['blows']}); the longest gap between two blows on a killed one {L.qs(gaps)} s")
    # who the first blow after the arrival went to
    al = sorted((t, i) for i, v in blows.items() for t in v)
    tt = [x[0] for x in al]
    c = collections.Counter()
    live = collections.Counter()
    for r in rows:
        j = bisect.bisect_left(tt, r["t2"] + 0.15)
        if j < len(al) and al[j][0] <= r["t2"] + 1.2:
            i = al[j][1]
            c[NAME[kind[i]]] += 1
            v = any(match(dict(kind=m[1], x=m[2], y=m[3]), r["t"]) == i for m in r["live"])
            live["n"] += 1
            live["was in view at the decision"] += v
    out["first_blow"] = dict(kinds=dict(c), view=dict(live))
    print("first blow after a journey lands on:", dict(c), "|", dict(live))
    (L.OUT / f"kinds_{s}.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "K3")
