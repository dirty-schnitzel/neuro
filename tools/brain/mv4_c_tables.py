"""PLAN-movement MV-4, measurement C, part 4: the tables of mv4_c_fit's forms. No replay.

    python tools/brain/mv4_c_tables.py base            -> mv4/c/base.json      question 1: today's style file, as it is, on every capture
    python tools/brain/mv4_c_tables.py forms [--ci]    -> mv4/c/forms.json     question 2 and 3: every form, the graded capture's family left out

MEASURES, on the casts of a kind (no shot during a move between floors) at whose decision moment the brain had a shot on offer:
  mix     the choice rule's probabilities summed over the kinds [moving jump, in place, ground, held, backward], %; miss = half the sum of
          |predicted - real|; miss4 = the same with a backward jump counted a moving one (mv_s2_rule's four kinds)
  loss    -log p of the user's own shot (kind and side) a cast, among the shots offered, where theirs was offered
  spot    the share of casts made from the last cast's place (30 px, the same floor): each option's chance by its kind and by how far its
          cast place lies from the last one's (CAL: the user's own shots of the other families), weighed with its probability
  chain   spot, two casts on: P(this cast's kind is a standing one) x the brain's spot share after the user's standing casts + P(moving) x
          ... after their moving ones. `spot` takes the user's cast before as it was; `chain` lets the brain choose it
  free    first order, the brain's own history: P(standing kind | the cast before standing), P(... | moving) -> its steady share of
          standing casts, and the spot share that gives with the brain's own spot after each; the user's by the same sum
  hop     a moving jump that ends on a mob that survives on offer: [casts, taken by the user, expected]
  turn    shots to both sides on offer: the share of shots to the side not faced, user / expected
  hurt    a wounded and an unhurt target on offer: the share of the wounded, user / expected; tough: targets of different blows a
          kill on offer: the share of the tougher, user / expected
  far     the user's shots by the target's blows: the kinds' shares, user / expected (cls)
"""
import argparse
import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_c_fit as F  # noqa: E402

STAND = ("place", "ground", "held")
NEED = ("K1", "K2", "K3", "K4", "N5", "REF", "JJ2")
IS_STAND = np.array([k in STAND for k in F.KINDS])


def cal(D, fam):
    """{(kind, bin): the chance}: from the user's own shots offered, of the other families"""
    T = defaultdict(list)
    for s in F.S:
        if F.FAMILY[s] == fam:
            continue
        for r in D[s]:
            if r["y"] is not None and r["spot_prev"] is not None:
                o = r["shots"][r["y"]]
                T[o["ri"], bin_(r, o)].append(r["spot_prev"])
    return {k: float(np.mean(v)) for k, v in T.items()}


def bin_(r, o):
    p = r["pv"]
    if r["sit"]["floor_y"] is None or abs(r["sit"]["floor_y"] - p["gy"]) > 30:
        return 99
    d = abs(o["x"] - p["x"])
    return next((i for i, x in enumerate((10, 20, 30, 40, 60)) if d < x), 5)


def measures(R, P, C, full=True):
    """R the casts with a shot on offer, P their options' probabilities, C the spot's chances"""
    n = len(R)
    M = np.zeros((n, 5))
    real = np.zeros((n, 5))
    hop, turn, hurt, tough = [0, 0, 0.0], [0, 0, 0.0], [0, 0, 0.0], [0, 0, 0.0]
    sp, spr, prev_stand, loss, ok = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, bool), [], 0
    for i, (r, p) in enumerate(zip(R, P)):
        sh, y = r["shots"], r["y"]
        for o, q in zip(sh, p):
            M[i, o["ri"]] += q
        real[i, F.KINDS.index(r["kind"])] = 1
        if y is not None:
            loss.append(-np.log(max(p[y], 1e-9)))
            ok += int(np.argmax(p)) == y
        if r["spot_prev"] is not None:
            spr[i] = r["spot_prev"]
            sp[i] = sum(q * C.get((o["ri"], bin_(r, o)), 0.0) for o, q in zip(sh, p))
            prev_stand[i] = r["pv"]["kind"] in STAND
        if y is None:
            continue

        def two(acc, flag):
            if any(flag) and not all(flag):
                acc[0] += 1
                acc[1] += bool(flag[y])
                acc[2] += float(sum(q for f, q in zip(flag, p) if f))
        on = [o["ri"] == 0 and o["touch"] >= 1 for o in sh]
        if any(on):
            hop[0] += 1
            hop[1] += on[y]
            hop[2] += float(sum(q for f, q in zip(on, p) if f))
        two(turn, [bool(o["turn"]) for o in sh])
        two(hurt, [o["hurt"] for o in sh])
        b = [o["b"] for o in sh]
        if max(b) - min(b) >= 0.5:
            two(tough, [x > min(b) + 0.4 for x in b])
    a, b = M.mean(0), real.mean(0)
    j4 = lambda v: np.array([v[0] + v[4], v[1], v[2], v[3]])  # noqa: E731
    g = np.isfinite(sp)
    out = dict(n=n, n_own=len(loss), mix=(100 * a).round(1).tolist(), real=(100 * b).round(1).tolist(), miss=round(float(abs(a - b).sum() / 2), 3),
               miss4=round(float(abs(j4(a) - j4(b)).sum() / 2), 3), loss=round(float(np.mean(loss)), 3), top=round(ok / len(loss), 3),
               spot=[round(100 * float(np.nanmean(spr)), 1), round(100 * float(np.nanmean(sp)), 1)])
    ks, km = float(sp[g & prev_stand].mean()), float(sp[g & ~prev_stand].mean())
    out["after"] = {"stand": [int((g & prev_stand).sum()), round(100 * float(spr[g & prev_stand].mean()), 1), round(100 * ks, 1)],
                    "move": [int((g & ~prev_stand).sum()), round(100 * float(spr[g & ~prev_stand].mean()), 1), round(100 * km, 1)]}
    st = M[:, IS_STAND].sum(1)
    # the chain's real share: the user's spot after the casts of this population (the next cast with a shot on offer)
    pr = [(st[i], R[i]["spot_next"]) for i in range(n) if R[i]["spot_next"] is not None and R[i]["e"].get("shots")]
    q = np.array([x[0] for x in pr])
    out["chain"] = [round(100 * float(np.mean([x[1] for x in pr])), 1), round(100 * float((q * ks + (1 - q) * km).mean()), 1)]
    # running free: the brain's own cast before, first order - P(standing | the cast before standing / moving) -> its steady share
    e = np.array([r["pv"] is not None and r["pv"]["ok"] for r in R])
    s0 = np.array([bool(r["pv"]) and r["pv"]["kind"] in STAND for r in R])
    us = real[:, IS_STAND].sum(1)
    fr = []
    for v in (us, st):
        a1, b1 = float(v[e & s0].mean()), float(v[e & ~s0].mean())
        fr += [a1, b1, b1 / max(1 - a1 + b1, 1e-9)]
    rs, rm = out["after"]["stand"][1], out["after"]["move"][1]
    out["free"] = dict(user=[round(100 * x, 1) for x in fr[:3]], brain=[round(100 * x, 1) for x in fr[3:]],
                       spot=[round(fr[2] * rs + (1 - fr[2]) * rm, 1), round(100 * (fr[5] * ks + (1 - fr[5]) * km), 1)])
    if full:
        out.update({k: [v[0], v[1], round(v[2], 1)] for k, v in (("hop", hop), ("turn", turn), ("hurt", hurt), ("tough", tough))})
        o2 = {}
        for k in (1, 2, 3):
            m = np.array([r["y"] is not None and F.cls(r["shots"][r["y"]]["b"]) == k for r in R])
            if m.sum() >= 10:
                o2[k] = [int(m.sum()), round(float(np.mean([-np.log(max(P[i][R[i]["y"]], 1e-9)) for i in np.flatnonzero(m)])), 3), (100 * real[m].mean(0)).round(0).astype(int).tolist(), (100 * M[m].mean(0)).round(0).astype(int).tolist()]
        out["by_blows"] = o2
    return out


def p_style(r, L=1.0, tau=4.0, kappa=0.9667, touch=4.8):
    rho = max(r["rho"], 1e-9)
    u = np.array([(o["gain0"] / rho - o["secs"] - touch * o["touch"]) / tau + kappa * np.log(max(o["habit"], 1e-9)) for o in r["shots"]])
    e = np.exp(u - u.max())
    return e / e.sum()


def ci(R, P, C, n=200):
    """90 % by 60-second blocks redrawn: miss4, spot predicted - real, chain predicted - real, loss"""
    blk = defaultdict(list)
    for i, r in enumerate(R):
        blk[r["blk"]].append(i)
    B, rng, V = list(blk.values()), np.random.default_rng(0), []
    for _ in range(n):
        ix = [i for j in rng.integers(0, len(B), len(B)) for i in B[j]]
        m = measures([R[i] for i in ix], [P[i] for i in ix], C, False)
        V.append([m["miss4"], m["spot"][1] - m["spot"][0], m["chain"][1] - m["chain"][0], m["loss"], m["free"]["spot"][1] - m["free"]["spot"][0]])
    lo, hi = np.percentile(np.array(V), [5, 95], axis=0)
    return {k: [round(float(a), 3), round(float(b), 3)] for k, a, b in zip(("miss4", "spot", "chain", "loss", "free"), lo, hi)}


def line(k, m):
    c = m.get("ci")
    return (f"{k:22s} n {m['n']:4d} miss4 {m['miss4']:.3f}{'' if not c else ' [%.3f-%.3f]' % tuple(c['miss4'])} miss {m['miss']:.3f} loss {m['loss']:.3f} | "
            f"{'/'.join('%.0f' % v for v in m['mix'])} real {'/'.join('%.0f' % v for v in m['real'])} | spot {m['spot'][0]}->{m['spot'][1]} "
            f"chain {m['chain'][0]}->{m['chain'][1]} free {m['free']['spot'][0]}->{m['free']['spot'][1]}" + ("" if "hop" not in m else f" | hop {m['hop']} turn {m['turn']} hurt {m['hurt']} tough {m['tough']}"))


def base():
    out = {}
    for know in ("live", "start"):
        D = {s: F.load(s, know) for s in F.S}
        print(f"\n== today's style file, the brain knows the casts a kill: {know}")
        for s in F.S:
            R = [r for r in D[s] if r["shots"]]
            P = [p_style(r) for r in R]
            C = cal(D, F.FAMILY[s])
            m = measures(R, P, C)
            m["ci"] = ci(R, P, C)
            m["casts"], m["no_shot"], m["own_not"] = len(D[s]), sum(not r["shots"] for r in D[s]), sum(r["y"] is None and bool(r["shots"]) for r in D[s])
            u = [r["kind"] for r in D[s]]
            m["user_all"] = [round(100 * u.count(k) / len(u), 1) for k in F.KINDS]
            z = [r["spot_next"] for r in D[s] if r["spot_next"] is not None]
            m["user_spot_all"] = round(100 * float(np.mean(z)), 1)
            m["own_off_by_kind"] = {k: [sum(r["kind"] == k and r["y"] is not None for r in D[s]), u.count(k)] for k in F.KINDS}
            # with the other options in: how much goes to an approach / a step / the wait while a shot is on offer
            oth = []
            for r in R:
                rho = max(r["rho"], 1e-9)
                e = np.array([((o["gain"] / rho - o["secs"]) / 4.0 + 0.9667 * np.log(max(o["habit"], 1e-9))) for o in r["opts"]])
                e = np.exp(e - e.max())
                oth.append(sum(v for v, o in zip(e / e.sum(), r["opts"]) if o["do"] != "shot"))
            m["not_a_shot"] = round(100 * float(np.mean(oth)), 1)
            out[f"{know} {s}"] = m
            print(line(s, m), "| own not offered", m["own_not"], "no shot", m["no_shot"], "of", m["casts"], "| not a shot", m["not_a_shot"], "%", flush=True)
            print("      by blows", m["by_blows"], "after", m["after"], "own/all by kind", m["own_off_by_kind"])
    (F.OUT / "base.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


FORMS = [("0", None), ("L-", None), ("A", None), ("B", None), ("B0", None), ("B2", None), ("L", None), ("L3", None), ("Lk", None), ("0", "J"), ("0", "S"), ("A", "S"), ("A", "Sw"), ("A", "J"), ("B", "S"), ("B", "Sw"),
         ("B", "J"), ("L3", "Sw"), ("L3", "J")]


def forms(with_ci, know="live", cross=False, tag="", only=None):
    """know: what the brain knew in the GRADED records; the fits are always on the `live` ones"""
    import mv_s2_stay as ST
    Q = pickle.loads((F.OUT / "moments.pkl").read_bytes())
    for f in set(F.FAMILY.values()):
        tr = [r for z in F.S if F.FAMILY[z] != f for r in Q[z]]
        F.STAY_B[f] = ST.fit(ST.X(tr, ("kmax",)), np.array([r["y"] for r in tr], float), np.array([1 / np.sqrt(len(Q[r["s"]])) for r in tr]))
    D = {s: F.load(s) for s in F.S}
    G = D if know == "live" else {s: F.load(s, know) for s in F.S}
    out = {}
    for hold, fx in (("free", None), ("decided", {0: 0.25, 1: 1.2})):
        for form, stay in FORMS:
            if only and form + ("+" + stay if stay else "") not in only:
                continue
            key = f"{form}{'+' + stay if stay else ''} {hold}"
            print(f"\n== {key}")
            for f in sorted(set(F.FAMILY.values())):
                train = [z for z in F.S if F.FAMILY[z] != f]
                hab, b = F.fit(D, train, form, stay, fx, f, cross)
                C = cal(D, f)
                for s in [z for z in F.S if F.FAMILY[z] == f and z in NEED]:
                    R = [r for r in G[s] if r["shots"]]
                    P = [F.probs(r, hab, b, stay, f) for r in R]
                    m = measures(R, P, C)
                    if with_ci:
                        m["ci"] = ci(R, P, C)
                    m["b"] = np.round(b, 3).tolist()
                    m["tau_s"], m["price"], m["kappa"] = (round(1 / b[0], 2) if b[0] > 0 else None), round(float(b[1]), 2), round(float(b[2]), 2)
                    m["keep_side"] = round(hab.keep, 3)
                    out[f"{key} {s}"] = m
                    print(line(s, m), f"| tau {m['tau_s']} price {m['price']} kappa {m['kappa']} {m['b'][3:]}", flush=True)
    (F.OUT / f"forms{tag}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("do", choices=["base", "forms"])
    ap.add_argument("--ci", action="store_true")
    ap.add_argument("--cross", action="store_true")
    ap.add_argument("--know", default="live")
    ap.add_argument("--tag", default="")
    ap.add_argument("--only", nargs="+")
    a = ap.parse_args()
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
    base() if a.do == "base" else forms(a.ci, a.know, a.cross, a.tag, a.only)
