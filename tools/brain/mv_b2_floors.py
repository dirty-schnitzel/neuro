"""Movement plan, B2: what each floor of a map is worth to one character alone on it (N5: Henesys Hunting Ground II, Neuralz).

    python tools/brain/mv_b2_floors.py N5       (after mv_b2_belief.py N5)      -> B2/floors.json
  floors    points by kind; the floor's share of the map's births (its free points / the map's, simulated at capacity with the
            user's kills a round spread over the living); EXP and blows of a mean birth there -> EXP a blow, EXP a second of
            swinging (0.75 s a swing, no walking, no missed swing); beside it the footage: time, kills, EXP, births seen, live mobs
  kinds     kills, births seen, the share of the living (in view) against their share of the points
  policies  upper bounds: a player with the user's casts a play minute who always has a target ALLOWED by the policy at once (no
            travel, no search), the map answering by the waiting round; the EXP a minute after a 5 minutes' run-in
"""
import json
from collections import Counter, defaultdict

import numpy as np

import mv_b2_lib as L

NAMES = L.args(("N5",))
import mv_b_data as B  # noqa: E402
from mv_a2_lib import load  # noqa: E402
from mv_b_model import A, DT, SPEED, Map, Sim  # noqa: E402
from mv_b2_kinds import kills_by_kind  # noqa: E402

BLOWS = {"N5": {3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 9: 2.07, 13: 2.89}}       # the brief, N5.4
SWING = {"N5": .75}
SPEED.update({3: 62., 4: 88., 5: 62., 6: 44., 7: 100., 9: 124., 13: 100.})
P7 = 7.083

for n in NAMES:
    d, a, bl, sw = B.load(n), load(n), BLOWS[n], SWING[n]
    T, m = d["T"], Map(d["map"])
    info = {k: json.loads((A.parent / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8")) for k in sorted(set(m.kind.tolist()))}
    ex = {k: v["info"]["exp"] for k, v in info.items()}
    nm = {k: v["name"] for k, v in info.items()}
    floors = sorted(set(m.node.tolist()), key=lambda z: -m.y[m.node == z].mean())
    ks = kills_by_kind(d)
    mins = (T[-1] - T[0]) / 60
    play = mins - sum(x[1] - x[0] for x in a.rests) / 60
    casts = len(a.casts) / play
    per_round = len(ks) / (T[-1] / P7)
    rng = np.random.default_rng(0)
    fr = defaultdict(list)
    s = Sim(m, rng)
    for z in range(4000):
        for _ in range(14):
            s.move()
        k = min(rng.poisson(per_round), len(s.x))
        s.kill(np.isin(np.arange(len(s.x)), rng.choice(len(s.x), k, replace=False)))
        f = s.free()
        for q in floors:
            fr[q].append(f[m.node == q].sum())
        s.round()
    FA = sum(np.mean(v) for v in fr.values())
    r = dict(play_minutes=round(play, 1), casts_a_play_minute=round(casts, 1), kills_a_round=round(per_round, 2), free_points=round(FA, 1))
    de = sorted(d["deaths"], key=lambda x: x["t"])
    node = a.nd[~np.isnan(a.x)]
    pn = {p["i"]: p["node"] for p in d["pts"]}
    liv = defaultdict(list)
    F30 = np.arange(0, len(T), 30)
    from mv_b_rounds import on_screen, ui_of
    ui = ui_of(d)
    seen = {}
    for q in floors:
        lx, ly = (np.asarray(v, float) for v in a.lines[q])
        c = np.linspace(lx[0] + 10, lx[-1] - 10, 15)
        seen[q] = np.array([on_screen(d, i, c, np.interp(c, lx, ly), ui).mean() for i in F30])
    cnt = {q: np.zeros(len(F30)) for q in floors}
    kcnt = Counter()
    for i, (f, x, y, st_s, st) in d["tr"].items():
        if i in d["births"]:
            k = (f % 30 == 0) & st_s & (st != 1)
            kcnt[d["births"][i]["kind"]] += int(k.sum())
            for q in floors:
                lx, ly = a.lines[q]
                z = k & (np.abs(y - np.interp(x, lx, ly)) < 60) & (x >= lx[0] - 20) & (x <= lx[-1] + 20)
                np.add.at(cnt[q], f[z] // 30, 1)
    r["floors, ground first"] = {}
    for q in floors:
        w = m.node == q
        c = Counter(m.kind[w].tolist())
        E, H = (sum(v * u[k] for k, v in c.items()) / w.sum() for u in (ex, bl))
        lx, ly = a.lines[q]
        kl = [x for x in de if abs(x["y"] - np.interp(x["x"], lx, ly)) < 60 and lx[0] - 30 <= x["x"] <= lx[-1] + 30]
        sh = float(np.mean(fr[q]) / FA)
        t = float((node == q).mean() * mins)
        r["floors, ground first"][str(q)] = dict(y=round(float(np.median(ly))), width=round(float(lx[-1] - lx[0])), points={nm[k]: v for k, v in c.most_common()}, births_share=round(sh, 3), points_share=round(float(w.mean()), 3),
                                                 exp_a_birth=round(E, 1), blows_a_birth=round(H, 2), exp_a_blow=round(E / H, 2), exp_a_swing_second=round(E / H / sw, 2), exp_a_minute_at_the_users_kills=round(sh * per_round * 60 / P7 * E, 1),
                                                 swing_seconds_a_minute_to_clear_it=round(sh * per_round * 60 / P7 * H * sw, 1),
                                                 footage=dict(minutes_on_it=round(t, 2), kills=len(kl), exp=sum(ex[x["kind"]] for x in kl), births_seen=sum(b["point"] is not None and pn[b["point"]] == q for b in d["births"].values()),
                                                              live_when_wholly_seen=[round(float(cnt[q][seen[q] > .9].mean()), 2), int((seen[q] > .9).sum() / 2)] if (seen[q] > .9).any() else None))
    tot = sum(kcnt.values())
    kk = Counter(k for _, k in ks)
    bb = Counter(b["kind"] for b in d["births"].values() if b["point"] is not None)
    r["kinds"] = {nm[k]: dict(points=int((m.kind == k).sum()), exp=ex[k], blows=bl[k], exp_a_blow=round(ex[k] / bl[k], 2), exp_a_swing_second=round(ex[k] / bl[k] / sw, 2), kills=kk[k], births_seen=bb[k],
                              share_points=round(float((m.kind == k).mean()), 3), share_kills=round(kk[k] / len(ks), 3), share_births=round(bb[k] / sum(bb.values()), 3), share_of_the_living_seen=round(kcnt[k] / tot, 3)) for k in ex}
    h = T // 1
    r["living seen a kind, first and second half (share)"] = {}
    mid = T[-1] / 2
    for a_, b_ in ((0, mid), (mid, T[-1] + 1)):
        c = Counter()
        for i, (f, x, y, st_s, st) in d["tr"].items():
            if i in d["births"]:
                c[d["births"][i]["kind"]] += int(((f % 30 == 0) & st_s & (st != 1) & (T[f] >= a_) & (T[f] < b_)).sum())
        r["living seen a kind, first and second half (share)"][f"{a_:.0f}-{b_:.0f}"] = {nm[k]: round(c[k] / sum(c.values()), 3) for k in ex}
    # supply
    top = m.C * 3600 / P7
    Ek, Hk = np.array([ex[k] for k in m.kind]), np.array([bl[k] for k in m.kind])
    te = sum(e[1] for e in d["exp"] if e[1] and e[1] > 0)
    r["supply"] = dict(capacity=m.C, kills_h=round(top), exp_a_mean_birth=round(float(Ek.mean()), 1), exp_h=round(top * Ek.mean()), user_kills_h_play=round(len(ks) / play * 60), user_exp_h_play=round(te / play * 60), share_kills=round(len(ks) / play * 60 / top, 3),
                       share_exp=round(te / play * 60 / top / Ek.mean(), 3), swings_an_hour=round(3600 / sw), swings_needed_to_take_it_all=round(top * Hk.mean()), exp_h_swinging_all_the_time_on_the_mean_birth=round(3600 / sw * Ek.mean() / Hk.mean()),
                       casts_a_blow_needed=round(len(a.casts) / sum(bl[k] for _, k in ks), 2))
    # policies: blows a minute as the user's (casts less the wasted ones)
    blows_min = sum(bl[k] for _, k in ks) / play
    r["policies: blows a play minute"] = round(blows_min, 1)
    tops = {"any mob, at random": lambda s: np.ones(len(s.x), bool)}
    for q in floors:
        if (m.node == q).sum() >= 5:
            tops[f"only floor {q}"] = lambda s, q=q: s.nd == q
    big = [q for q in floors if (m.node == q).sum() >= 5]
    tops.update({"only the two best floors (top two)": lambda s: np.isin(s.nd, big[-2:]), "only the three upper floors": lambda s: np.isin(s.nd, big[-3:]), "all but the ground": lambda s: s.nd != big[0]})
    val = lambda s: np.array([ex[int(k)] / bl[int(k)] for k in s.k])  # noqa: E731
    out = {}
    for name, ok in [*tops.items(), ("the best EXP a blow on the whole map, always", None)]:
        E, K, alive = [], [], []
        for rep in range(12):
            rng = np.random.default_rng(rep)
            s = Sim(m, rng)
            nxt, t, busy, e, kn = rng.random() * P7, 0., 0., 0., 0
            while t < 1500:
                if t >= nxt:
                    if len(s.x) < s.C:
                        s.round()
                        nxt = t + P7
                    else:
                        nxt = t + 1.
                s.move()
                while busy <= t and len(s.x):
                    c = np.nonzero(ok(s))[0] if ok else np.nonzero(val(s) >= val(s).max() - 1e-9)[0]
                    if not len(c):
                        break
                    i = rng.choice(c)
                    k = int(s.k[i])
                    busy = max(busy, t - DT) + 60 / blows_min * bl[k]
                    if t > 300:
                        e += ex[k]
                        kn += 1
                    z = np.zeros(len(s.x), bool)
                    z[i] = True
                    s.kill(z)
                t += DT
            E.append(e / 20)
            K.append(kn / 20)
        out[name] = dict(exp_min=round(float(np.mean(E)), 1), sd=round(float(np.std(E)), 1), kills_min=round(float(np.mean(K)), 1), against_the_user=round(float(np.mean(E)) / (te / play) - 1, 2))
    r["policies (no travel, no search: upper bounds)"] = out
    r["the user, EXP a play minute"] = round(te / play, 1)
    print("==", n)
    for k, v in r.items():
        print("  ", k)
        for x in (v.items() if isinstance(v, dict) else [("", v)]):
            print("      ", *x)
    L.save("floors", n, r)
