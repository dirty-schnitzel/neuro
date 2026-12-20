"""PLAN-damage D-6: HOW FAR A STANDING JUMP TRAVELS SIDEWAYS WITH A WALK KEY (THE TURN TAP) AROUND THE JUMP KEY.
Reads the kept replays and keys only (capload); no GPU.

    python tools/brain/damage_d6_hop.py extract   -> <OUT>/user_jumps.json   (the user's 60 fps jumps, per-frame x)
    python tools/brain/damage_d6_hop.py fit       -> <OUT>/fit.txt, fit.json  (the models on the user's jumps, LOO)
    python tools/brain/damage_d6_hop.py check     -> <OUT>/check.txt          (the chosen model on D-4's 36 + the 15)
    OUT = F:/dev/maple-corpus/work/utility-plan/damage/d6/hop

A JUMP = a jump key-down made standing (our place `stand` at the key) that takes off within 0.2 s and lands on the
same height (12 px) within 1.2 s. THE TAP = the walk key (left / right) pressed last among those whose press touches
[key - 0.35 s, key + 0.15 s]; at most one other (the away key, opposite side) may touch it, and it must be up before
the take-off frame (OTHER_UP = its up less the jump key). Jumps with no walk key in 0.5 s around are the null class. Per jump: LEAD = the walk key's
down before the jump key (s; < 0 pressed after it); UP = its key-up less the jump key (s; None = past the landing);
V_KEY = our x speed toward the key's side over the 3 frames (50 ms) before the jump key; V_AIR = the least-squares
slope of x on t over the air frames (the first and last air frame left out); V_EARLY / V_LATE = the same over the air
time's first / second half (does the speed change in the air?); HOP = x at the landing less x at the jump key's
frame, toward the side (as D-4's `hop_cause.json`); GROUND = x at the take-off frame less x at the key's; HIT = our
HP fell between 0.1 s before the key and the landing (a knock-back); DT_ATT = the jump key less the attack key-down before.
"""
import bisect
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "d6" / "hop"
D4 = corpus_root() / "work" / "utility-plan" / "damage" / "d6" / "replay" / "hop_cause.json"
CAPS = ("JJ2", "M1", "M2", "M3", "REF")


def slope(t, x):
    if len(t) < 3:
        return None
    return float(np.polyfit(t, x, 1)[0])


def extract():
    import replay_brain as rb
    out = []
    for name in CAPS:
        cp = rb.cap_of(name)
        f = cp.facts(active=("Haste", "Claw Booster") if name == "REF" else ())
        walk, air = float(f["us.walk_speed"]), float(f["us.air_s"])
        T, me, place = cp.T, cp.me, cp.place
        roles = cp.profile.roles()
        W = cp.walk_presses()
        att = sorted(x[0] for x in cp.pr.get(roles["attack"], []))
        n0 = len(out)
        for td, _ in sorted((x[0], x[1]) for x in cp.pr.get(roles["jump"], [])):
            i = cp.at(td)
            if i < 4 or place[i] != cp.STAND or np.isnan(me[i, 0]) or place[i - 3] != cp.STAND:
                continue
            a = i
            while a < cp.n - 1 and place[a] == cp.STAND and T[a] - td < 0.2:
                a += 1
            if place[a] in (cp.STAND, cp.ROPE) or place[a] < 0:
                continue
            b = a
            while b < cp.n - 1 and place[b] not in (cp.STAND, cp.ROPE) and T[b] - td < 1.2:
                b += 1
            if place[b] != cp.STAND or np.isnan(me[b, 0]) or abs(me[b, 1] - me[i, 1]) > 12:
                continue
            if not np.isfinite(me[i - 3:b + 1, 0]).all():
                continue
            ks = [w for w in W if w[0] <= td + 0.15 and (w[1] is None or w[1] >= td - 0.35)]
            near = [w for w in W if w[0] <= td + 0.5 and (w[1] is None or w[1] >= td - 0.5)]
            if not ks and near:
                continue
            other = None
            if ks:                                      # the tap = the walk key pressed last; the other its away key
                w = max(ks, key=lambda k: k[0])
                rest = [k for k in ks if k is not w]
                if any(k[2] == w[2] for k in rest) or len(rest) > 1:
                    continue
                if rest:
                    other = rest[0]
                    if other[1] is None or other[1] >= T[a]:  # both down at the take-off: A4's "nowhere"
                        continue
                    other = float(other[1] - td)
                sd = 1 if w[2] == "right" else -1
                lead, up = float(td - w[0]), (None if w[1] is None or w[1] > T[b] else float(w[1] - td))
            else:
                sd, lead, up = 1, None, None
            x0 = me[i, 0]
            v_key = float((me[i, 0] - me[i - 3, 0]) * sd / (T[i] - T[i - 3]))
            ta, xa = T[a + 1:b - 1] - td, (me[a + 1:b - 1, 0] - x0) * sd
            h = len(ta) // 2
            hs = [v for v in cp.hp[max(0, i - 6):b + 2] if v is not None]
            hit = bool(hs) and min(hs[1:] or hs) < hs[0]           # our HP fell around the jump: a knock-back
            k = bisect.bisect_left(att, td) - 1
            out.append({"hit": hit, "dt_att": None if k < 0 else float(td - att[k]), "cap": name, "t": float(td), "side": sd, "lead": lead, "up": up, "other_up": other if ks else None, "v_key": v_key,
                        "takeoff_dt": float(T[a] - td), "land_dt": float(T[b] - td), "walk": walk, "air_s": air,
                        "hop": float((me[b, 0] - x0) * sd), "ground": float((me[a, 0] - x0) * sd),
                        "v_air": slope(ta, xa), "v_early": slope(ta[:h], xa[:h]), "v_late": slope(ta[h:], xa[h:]),
                        "xs": [[round(float(T[k] - td), 4), float((me[k, 0] - x0) * sd), cp.PLACES[place[k]]]
                               for k in range(max(0, min(i - 15, cp.at(td - max(lead or 0.0, 0.0) - 0.12))),
                                              min(cp.n, b + 4))]})
        print(name, "jumps", len(out) - n0, "walk", walk, "air", air, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "user_jumps.json").write_text(json.dumps(out), encoding="utf-8")


# ------------------------------------------------------------------------------------------------- the model
# The registry's numbers (neuro/track/facts.py: game.walk_force, game.drag, game.walk_start_s) and RU's kick (0.8)
F_WALK, DRAG, START, KAPPA = 1400.0, 800.0, 0.04, 0.8
MIN_GAP = 0.012                      # neuro/motor/gestures.py (Combat.tap's clamp of the tap's up)
DT = 0.0005


def vel(xs, t0, win):
    """x speed (toward the side) by least squares over the points of `xs` in [t0 - win, t0]."""
    p = [(t, x) for t, x, _ in xs if t0 - win - 1e-6 <= t <= t0 + 1e-6 and x == x]
    if len(p) < 2:
        return None
    t, x = np.array(p).T
    return float(np.polyfit(t, x, 1)[0])


def ground(v, t0, tau, lead, up, oth, W, F=F_WALK, D=DRAG, start=START):
    """The body on the ground from t0 to tau (s, the jump key = 0), arrays over jumps: the tap pushes F toward its side
    from its down + `start` while it is down AND the away key is up; the away key down pushes F away; no key: the walk
    drag D toward 0; a push stops at the walk speed W. -> (the speed at tau, px moved between 0 and tau)."""
    v = np.array(v, float)
    x = np.zeros_like(v)
    n = int(round((tau - t0) / DT))
    for s in range(max(n, 0)):
        t = t0 + s * DT
        tap = (t >= -lead) & (t < up)
        aw = t < oth
        pt = tap & (t >= -lead + start) & ~aw
        acc = np.where(pt, F, np.where(aw, -F, -np.sign(v) * D))
        nv = v + acc * DT
        dr = ~pt & ~aw
        nv = np.where(dr & (np.sign(nv) != np.sign(v)), 0.0, nv)
        nv = np.where(pt, np.minimum(nv, np.maximum(W, v)), nv)
        nv = np.where(aw, np.maximum(nv, np.minimum(-W, v)), nv)
        if t >= 0:
            x = x + (v + nv) / 2 * DT
        v = nv
    return v, x


def model(v_at, t0, tau, lead, up, oth, W, air, kappa=KAPPA):
    """THE HOP: the ground speed at the jump moment tau (`ground`), then the jump's kick - while the tap is down at tau
    and the away key is up, + kappa x W, capped at W (a speed already above W is kept) - and that speed is kept
    through the air (no air control). -> (v_air, hop from the jump key's x = ground px + v_air x air)."""
    v, x = ground(v_at, t0, tau, lead, up, oth, W)
    kick = (up > tau) & (lead > -tau) & (oth <= tau)
    va = np.where(kick, np.maximum(v, np.minimum(W, v + kappa * W)), v)
    return va, x + va * air


def today(lead, up, W, air):
    """Combat.tap's formula (combat.py:574-580, situation.walk_on), from a standing body -> (v_air, the hop from the
    jump key's x = v_air x air: its px walked before the jump key is left out, as the measured hop starts there)."""
    out = []
    for l, u, w, a in zip(lead, up, W, air):
        u = min(0.0, max(u if np.isfinite(u) else 9.0, MIN_GAP - l))
        dt = u - (START - l)
        v = 0.0 if dt <= 0 else min(w, F_WALK * dt)
        px = 0.0 if dt <= 0 else (F_WALK * dt * dt / 2 if v < w else w * dt - w * w / (2 * F_WALK))
        if u < 0 and v > 0:
            d = min(-u, v / DRAG)
            px, v = px + v * d - DRAG * d * d / 2, v - DRAG * d
        out.append((v, v * a))
    return np.array(out).T


def stat(e):
    a = np.abs(np.asarray(e, float))
    if not len(a):
        return "n 0"
    return (f"n {len(a):3d}  mean {a.mean():5.1f}  median {np.median(a):5.1f}  p90 {np.percentile(a, 90):5.1f}  "
            f"min {a.min():4.1f}  max {a.max():5.1f}  signed median {np.median(e):+5.1f}")


def arrays(rows):
    g = lambda k, none: np.array([none if r[k] is None else r[k] for r in rows], float)  # noqa: E731
    return dict(lead=g("lead", 0.0), up=g("up", np.inf), oth=g("other_up", -np.inf), W=g("walk", 150.0),
                air=g("air_s", 0.5634), vair=g("v_air", np.nan), hop=g("hop", np.nan))


def user_rows():
    d = json.loads((OUT / "user_jumps.json").read_text(encoding="utf-8"))
    rows = [r for r in d if r["lead"] is not None and r["v_air"] is not None and r["lead"] < 0.5 and not r["hit"]]
    for r in rows:
        r["vk"] = vel(r["xs"], 0.0, 0.055)                        # 3 frames at 60 a second: centred at -0.025 s
        ts = -max(r["lead"], 0.0)                                 # (c) the speed at the tap's down, simulated on
        r["vt"] = vel(r["xs"], ts, 0.055)
        r["t0c"] = ts - 0.025
    return [r for r in rows if r["vk"] is not None and r["vt"] is not None]


def fit():
    rows = user_rows()
    A = arrays(rows)
    vk = np.array([r["vk"] for r in rows])
    caps = np.array([r["cap"] for r in rows])
    taus = np.arange(0.0, 0.0601, 0.0025)
    cache = {}

    def pred(tau, kappa=KAPPA):
        if (tau, kappa) not in cache:
            cache[tau, kappa] = model(vk, -0.025, tau, A["lead"], A["up"], A["oth"], A["W"], A["air"], kappa)
        return cache[tau, kappa]

    def best(m, kappas=(KAPPA,)):
        return min((float(np.mean(np.abs(pred(t, k)[0][m] - A["vair"][m]))), t, k) for t in taus for k in kappas)

    L = []
    say = lambda z="": (L.append(z), print(z, flush=True))  # noqa: E731
    allm = np.ones(len(rows), bool)
    e0, tau, _ = best(allm)
    e1, tau1, k1 = best(allm, np.arange(0.6, 1.21, 0.05))
    say(f"the user's standing jumps with a walk key, lead < 0.5 s, no HP lost (a knock-back): n {len(rows)} "
        f"({', '.join(f'{c} {int((caps == c).sum())}' for c in CAPS)})")
    say(f"fit tau (kappa = RU's 0.8): tau {tau:.4f} s -> mean |v_air err| {e0:.1f} px/s;  kappa free too: kappa {k1:.2f} "
        f"tau {tau1:.4f} -> {e1:.1f}")
    say("leave-one-capture-out (tau refitted on the other four, kappa 0.8):")
    for c in CAPS:
        _, t, _ = best(caps != c)
        say(f"  {c:4} tau {t:.4f}  v_air: {stat(pred(t)[0][caps == c] - A['vair'][caps == c])}")
    h = len(rows) // 2                                            # a held-out half by time order inside each capture
    first = np.array([i % 2 == 0 for i in range(len(rows))])
    _, th, _ = best(first)
    say(f"held-out half (alternate jumps): tau {th:.4f} on the even ones -> odd ones v_air: "
        f"{stat(pred(th)[0][~first] - A['vair'][~first])}")
    va, hop = pred(tau)
    tv, th_ = today(A["lead"], A["up"], A["W"], A["air"])
    vk0 = model(np.zeros(len(rows)), -0.025, tau, A["lead"], A["up"], A["oth"], A["W"], A["air"])
    vtc = np.array([r["vt"] for r in rows])
    t0c = np.array([r["t0c"] for r in rows])
    vc = [model(vtc[i:i + 1], max(t0c[i], -0.5), tau, A["lead"][i:i + 1], A["up"][i:i + 1], A["oth"][i:i + 1],
                A["W"][i:i + 1], A["air"][i:i + 1]) for i in range(len(rows))]
    vc = (np.array([z[0][0] for z in vc]), np.array([z[1][0] for z in vc]))
    lead, vkk = A["lead"], vk
    subsets = (("all", allm), ("tap lead < 0.2 s", lead < 0.2),
               ("  ... sliding away at the key (v_key < -30)", (lead < 0.2) & (vkk < -30)),
               ("  ... still at the key (|v_key| <= 30)", (lead < 0.2) & (np.abs(vkk) <= 30)),
               ("lead 0.2-0.5 s", lead >= 0.2))
    for lab, (pv, ph) in (("THE MODEL, v_key measured", (va, hop)), ("the model, v_key = 0", vk0),
                          ("the model, from the speed at the tap's key-down", vc), ("TODAY (Combat.tap)", (tv, th_)),
                          ("always the walk speed", (A["W"], A["W"] * A["air"]))):
        say(f"== {lab}")
        for sl, m in subsets:
            say(f"   {sl:44} v_air (px/s): {stat(pv[m] - A['vair'][m])}")
            say(f"   {'':44} hop   (px)  : {stat(ph[m] - A['hop'][m])}")
    say("the 10 largest v_air errors of the model (v_key measured):")
    for i in np.argsort(-np.abs(va - A["vair"]))[:10]:
        r = rows[i]
        say(f"   {r['cap']:4} {r['t']:8.2f} lead {r['lead']:.3f} up {A['up'][i]:.3f} away up {A['oth'][i]:+.3f} "
            f"v_key {vk[i]:+5.0f} -> model {va[i]:+5.0f}, v_air {A['vair'][i]:+5.0f}")
    (OUT / "fit.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / "fit.json").write_text(json.dumps({"tau": tau, "kappa": KAPPA, "tau_kappa_free": [tau1, k1], "F": F_WALK,
                                              "drag": DRAG, "start": START, "n": len(rows)}), encoding="utf-8")


# ------------------------------------------------------------------------------------------------- the check on D-4
TABLES = OUT.parent / "replay" / "tables.txt"
TICKS = Path("C:/Users/Yoav/dev/neuro/runs/v2/damage_d4/analyst/ticks.pkl")


def check():
    import pickle
    tau = json.loads((OUT / "fit.json").read_text(encoding="utf-8"))["tau"]
    R = json.loads(D4.read_text(encoding="utf-8"))
    PK = pickle.load(open(TICKS, "rb"))
    K, TK = sorted(PK["keys"], key=lambda e: e["t"]), PK["ticks"]
    pr, open_ = [], {}
    for e in K:
        if e["key"] in ("left", "right"):
            if e["down"]:
                open_[e["key"]] = e["t"]
            elif e["key"] in open_:
                pr.append((open_.pop(e["key"]), e["t"], e["key"]))
    pr += [(t0, None, k) for k, t0 in open_.items()]
    def build(c):
        """A turned jump-shot that hop_cause.json does not hold (a landing at another height): its jump key = the last
        jump key-down 0-0.4 s before the cast c, the tap = the last walk key-down at or before it + 0.05 s; x per tick
        from the tracked us; HOP to the first `stand` tick after the air."""
        js = [e["t"] for e in K if e["key"] == "shift" and e["down"] and c - 0.4 <= e["t"] <= c]
        if not js:
            return None
        tj = js[-1]
        ps = [p for p in pr if p[0] <= tj + 0.05 and (p[1] is None or p[1] >= tj - 0.3)]
        if not ps:
            return None
        p = max(ps, key=lambda z: z[0])
        sd = 1 if p[2] == "right" else -1
        us = [(t["t"] - tj, (t["track"] or {}).get("us")) for t in TK if tj - 0.3 <= t["t"] <= tj + 1.2]
        us = [(t, u[0], u[2]) for t, u in us if u]
        xs, seen_air = [], False
        for t, x, pl in us:
            xs.append((round(t, 3), x, pl))
            seen_air |= pl == "air" and t > 0
            if seen_air and pl == "stand":
                break
        x0 = next(x for t, x, _ in reversed(xs) if t <= 0.0)
        air = [(t, x) for t, x, pl in xs if pl == "air" and t > 0]
        return dict(t=round(tj, 3), side=sd, lead=round(tj - p[0], 3), up=None if p[1] is None else round(p[1] - tj, 3),
                    vair=float(np.polyfit(*zip(*air), 1)[0]) * sd, hop=(xs[-1][1] - x0) * sd, xs=xs,
                    dy=None, group="built from ticks.pkl")

    def row(r):
        xs = [z for z in r["xs"] if z[0] <= 0.0]
        if len(xs) < 2:
            return None
        sd, tj = r["side"], r["t"]
        side = "right" if sd == 1 else "left"
        oth = [p for p in pr if p[2] != side and p[0] <= tj + 0.05 and (p[1] is None or p[1] >= tj - 0.3)]
        o = max((9.0 if p[1] is None else p[1] - tj) for p in oth) if oth else None
        X = [(t, x * sd, pl) for t, x, pl in r["xs"]]
        x0 = next(x for t, x, _ in reversed(X) if t <= 0.0)
        X = [(t, x - x0, pl) for t, x, pl in X]
        pre = [z for z in X if z[0] <= 0.0][-2:]  # the last two ticks at or before the key (~30 a second)
        vk = (pre[1][1] - pre[0][1]) / max(pre[1][0] - pre[0][0], 1e-3)
        t0k = -(pre[1][0] - pre[0][0]) / 2 + pre[1][0]
        vt = vel(X, -r["lead"], 0.07) if r["lead"] < 0.24 else vel(X, -0.17, 0.07)
        return dict(t=tj, side=sd, lead=r["lead"], up=r["up"], other_up=o, walk=150.0, air_s=0.5634,
                    v_air=r["vair"], hop=r["hop"], vk=vk, t0k=t0k, vt=vt, t0c=(-r["lead"] if r["lead"] < 0.24 else -0.17) - 0.035)

    rows = []
    for r in R:                                   # hop_fit2's 36: lead 0..0.5, the key down at the jump key, v_air
        if r.get("lead") is None or not (0 <= r["lead"] < 0.5) or r["vair"] is None:
            continue
        up = 9.0 if r["up"] is None else r["up"]
        if up <= 0:
            continue
        z = row(r)
        if z:
            rows.append(z)
    n36 = len(rows)
    casts = []
    for line in TABLES.read_text(encoding="utf-8").splitlines():
        if "turned+walk" not in line or " | " not in line:
            continue
        ct = float(line.split()[0])
        if any(c[0] == ct for c in casts):           # tables.txt lists them twice (with and without the lip)
            continue
        kx, lx, hp = (float(z) for z in line.split(" | ")[4].split()[:3])
        js = [r for r in R if ct - 0.4 <= r["t"] <= ct]
        r = max(js, key=lambda z: z["t"]) if js else build(ct)
        k = next((i for i, z in enumerate(rows) if z["t"] == r["t"]), None) if r else None
        if r is not None and k is None:
            rows.append(row(r))
            k = len(rows) - 1
        casts.append((ct, kx, lx, hp, r, k))
    A = arrays(rows)
    vk = np.array([r["vk"] for r in rows])
    one = lambda v, t0, i: [z[0] for z in model(np.array([v]), t0, tau, A["lead"][i:i + 1], A["up"][i:i + 1],  # noqa: E731
                                                     A["oth"][i:i + 1], A["W"][i:i + 1], A["air"][i:i + 1])]
    va, hop = np.array([one(vk[i], r["t0k"], i) for i, r in enumerate(rows)]).T
    va0, hop0 = np.array([one(0.0, r["t0k"], i) for i, r in enumerate(rows)]).T
    vc = [model(np.array([r["vt"] or 0.0]), r["t0c"], tau, A["lead"][i:i + 1], A["up"][i:i + 1], A["oth"][i:i + 1],
                A["W"][i:i + 1], A["air"][i:i + 1]) for i, r in enumerate(rows)]
    vac, hopc = np.array([z[0][0] for z in vc]), np.array([z[1][0] for z in vc])
    tv, th = today(A["lead"], A["up"], A["W"], A["air"])
    L = []
    say = lambda z="": (L.append(z), print(z, flush=True))  # noqa: E731
    say(f"D-4 (runs\\v2\\damage_d4, ~30 ticks a second), hop_cause.json's standing jumps with the walk key down at the "
        f"jump key, lead 0-0.5 s: n {n36}; tau {tau:.4f} s from the user's fit, nothing refitted")
    for lab, pv, ph in (("THE MODEL, v_key measured", va, hop), ("the model, v_key = 0", va0, hop0),
                        ("the model, from the speed at the tap's key-down", vac, hopc), ("TODAY (Combat.tap)", tv, th)):
        say(f"== {lab}")
        say(f"   v_air (px/s): {stat((pv - A['vair'])[:n36])}")
        say(f"   hop   (px)  : {stat((ph - A['hop'])[:n36])}")
    say("")
    say("   t       lead    up   away_up  v_key  v_air model  | hop model today")
    for i, r in enumerate(rows):
        say(f"   {r['t']:7.2f} {r['lead']:.3f} {A['up'][i]:6.3f} {A['oth'][i]:+7.3f} {vk[i]:+6.1f} {A['vair'][i]:+6.1f} "
            f"{va[i]:+6.1f} | {A['hop'][i]:+5.0f} {hop[i]:+6.1f} {th[i]:+6.1f}")
    # the 15 turned jump-shots in place with a walk key down at the jump key (tables.txt, tag "turned+walk")
    say("")
    say("THE 15 (tables.txt, 'turned+walk'): the jump key = hop_cause's jump 0-0.4 s before the cast")
    say("   cast t   jump t  key x   land x  hop | model hop  err(model-real, toward the side) | v_key=0  err | today err")
    E, E0, Et, EV, EA = [], [], [], [], []
    for ct, kx, lx, hp, r, k in casts:
        if k is None:
            say(f"   {ct:7.2f}  no jump found")
            continue
        real = rows[k]["hop"]
        EV.append(va[k] - A["vair"][k])
        ta = [t for t, _, pl in r["xs"] if pl == "air" and t > 0]
        tl = [t for t, _, pl in r["xs"] if pl == "stand" and ta and t > ta[0]]
        air_real = (tl[0] - ta[0]) if tl else np.nan          # first air tick -> first stand tick (+-1 tick)
        EA.append(air_real)
        E.append(hop[k] - real)
        E0.append(hop0[k] - real)
        Et.append(th[k] - real)
        say(f"   {ct:7.2f} {r['t']:7.2f} {kx:7.1f} {lx:7.1f} {real:+5.0f} | {hop[k]:+7.1f} {E[-1]:+7.1f} | "
            f"{hop0[k]:+6.1f} {E0[-1]:+6.1f} | {Et[-1]:+6.1f}   (lead {rows[k]['lead']:.3f} up {A['up'][k]:.3f} "
            f"away up {A['oth'][k]:+.3f} v_key {vk[k]:+5.0f} v_air {A['vair'][k]:+5.0f} model {va[k]:+5.0f}"
            f"{'; built from ticks' if r.get('group') == 'built from ticks.pkl' else ''})")
    say(f"   the model's v_air on the 15 (px/s): {stat(np.array(EV))}")
    say(f"   their air time, first air tick -> first stand tick (s; the registry's us.air_s 0.5634): "
        f"{' '.join(f'{a:.3f}' for a in EA)}")
    for lab, e in (("the model", E), ("v_key = 0", E0), ("today", Et)):
        e = np.array(e)
        say(f"   {lab:10}: {stat(e)}; within 15 px: {int((np.abs(e) <= 15).sum())} of {len(e)}")
    (OUT / "check.txt").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "extract"
    {"extract": extract, "fit": fit, "check": check}[cmd]()
