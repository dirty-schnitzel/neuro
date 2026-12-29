"""HOW OFTEN THE USER STEPS AWAY FROM A MOB, BY ITS DISTANCE (the clearing loop's round 4: docs/plans/movement/clear-loop.md): the habit of the step away in the brain's style, fitted and graded.
No game, no video: the real Combat over the kept replays with the user's keys as ours (mv4_c_replay.py's run), idle priority, one process a recording, one after the other.

    python tools/brain/clear_step_habit.py read [NAME ...]      Combat's options on every look -> OUT\\looks_<NAME>.pkl (1-2 minutes each)
    python tools/brain/clear_step_habit.py check                this file's steps away beside the list the present number was fitted on (damage_spacing_q3.py's q3d.json) on the host captures
    python tools/brain/clear_step_habit.py table                the forms fitted on FIT, each graded on every recording of GRADE by itself; prints
    python tools/brain/clear_step_habit.py fit [--dry]          the one number on FIT, at the price a touch has now -> styles/user.brain.json, combat.step_refit (config `step_refit`)
    python tools/brain/clear_step_habit.py more                 what the answer rests on: the price of a touch, a wider definition of a step, the recordings the present number came from

THE RECORDINGS   K3t and CFt are K3 and CF on the replays that know our place behind the grass (cf_swamp_lib.py). FIT K1, K3t; GRADE CFt, K2, K4, REF, N5
A CHOICE         as replay_combat.py's `step_recs`, by which the present number was fitted: a cast of the user's whose own shot was on offer at its decision moment, or one of their steps away with that
                 step on offer, STEP_S before its walk key went down; at a cast that ends a step the step is no option. Only choices with a step on offer say anything about its habit
A STEP AWAY      damage_spacing_q3.py's definition, on mv_s2_lib's casts: before a shot back at a mob (not one we had come past, no backward shot) the walk key away from it, no tap, let go in the 1.2 s
                 before the shot, no cast inside, 10 px or more walked, the mob's body within 150 px at the key's down, off no rope
THE DISTANCE     of the mob the option steps from: its body's near edge from where the cast would find us (`x_cast`), px, 0 inside it - what config `step_near_px` is held against
THE LIKELIHOOD   u = V / tau_s + kappa x log(habit) over the options, all but the step's habit as the brain has it now (a touch at `touch_s` x `touch_times`); the choices of FIT weigh the same each
READ 2026-12-29  no distance term is supported (OUT\\table.txt, more.txt): on K1 + K3t one number, 0.040, does as well as any form with the distance in it, and foretells the graded recordings' steps by
                 distance. The present 0.285 was fitted when a touch cost 1.38 s (this file gives 0.282 at that price on the same recordings); a touch costs 9.6 s now. That is only a part of it: M1, M2, M3 and
                 JJ2, in neither FIT nor GRADE, give 0.286 at 9.6 s too - the user steps away far less in the newer recordings (the five graded 0.038)"""
import argparse
import bisect
import ctypes
import json
import math
import pickle
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\r4")
FIT, GRADE, HOST, LEFT = ("K1", "K3t"), ("CFt", "K2", "K4", "REF", "N5"), ("REF", "M1", "M2", "M3", "JJ2"), ("M1", "M2", "M3", "JJ2")
STEP_S, NEAR_PX, TAP_S, TAP_PX, MOVED_PX = 0.05, 150.0, 0.12, 5.0, 10.0
BINS = ((0, 30), (30, 60), (60, 100), (100, 151))


# ---- a recording's looks ----------------------------------------------------------------------------------------------------
def read(s: str) -> None:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    if s in ("CFt", "K3t"):
        import cf_swamp_lib  # noqa: F401      (first: it says where these two are)
    import mv4_c_replay as C
    import mv_s2_lib as L
    import replay_brain
    import replay_combat as RC
    looks, real = [], RC.replay

    def replay(name, style, hands, on_tick, **k):
        def tick(t, brain):
            on_tick(t, brain)
            c, z = brain.combat, brain.situation
            at = {int(i): n for n, i in enumerate(z.mob_id)}
            row = []
            for o in c.opts:
                d, n = o.data, at.get(o.data.get("target"))
                row.append(dict(do=d["do"], side=d.get("side"), row=d["shot"].row if d["do"] == "shot" else None, gain=o.gain, gain0=d.get("gain0"), secs=o.secs, touch=d.get("touch"), habit=o.habit,
                                target=d.get("target"), gap=None if n is None or z.x_cast is None else max(0.0, abs(float(z.mob_x[n]) - z.x_cast) - float(z.mob_half[n]))))
            looks.append((t, z.rho, row))
        return real(name, style, hands, tick, **k)
    RC.replay = replay
    (OUT / "c").mkdir(parents=True, exist_ok=True)
    C.OUT = OUT / "c"
    C.run(s, "live")
    recs = pickle.loads((C.OUT / f"dec_{s}_live.pkl").read_bytes())["recs"]
    cp, d = replay_brain.cap_of(s), L.load(s, need_a=False)
    reg = replay_brain.registry_of(cp)
    box = {k: reg.get(f"mob.{k}.body_box") for k in {m[1] for ms in cp.mobs for m in ms}}
    body = {k: (float(v[0]), float(v[2])) if v else (0.0, 0.0) for k, v in box.items()}
    (OUT / f"looks_{s}.pkl").write_bytes(pickle.dumps(dict(
        s=s, looks=looks, steps=steps_of(cp, recs, d.root, body), wide=steps_of(cp, recs, d.root, body, True),
        recs=[{k: r.get(k) for k in ("t", "t_dec", "kind", "f", "ok", "out", "x", "tj")} for r in recs]), 4))


def steps_of(cp, recs, root, box, wide: bool = False) -> list:
    """The user's steps away (the module's text): [{"t": the shot back's key, "t_dec", "f": its side, "press", "walked", "gap": at the key's down, "mob"}]. `wide`: whatever the shot back is at
    and however far it was - any such walk away from the side of the next shot (the brain's own offer then says whether there was a mob to step from)."""
    T, rid = cp.T, lambda k: root.get(k, k)                                                 # noqa: E731
    W, A = cp.walk_presses(), sorted(p[0] for p in cp.pr.get(cp.profile.roles()["attack"], []))

    def x_at(t):
        i = cp.at(t)
        for d in range(7):
            for k in (i - d, i + d):
                if 0 <= k < cp.n and not np.isnan(cp.me[k, 0]):
                    return float(cp.me[k, 0])
        return None

    def mob(r, t, tol):
        i = cp.at(t)
        for d in range(int(tol * 60) + 1):
            for k in (i - d, i + d):
                if 0 <= k < cp.n:
                    m = next((m for m in cp.mobs[k] if rid(m[0]) == r), None)
                    if m is not None:
                        return m
        return None

    def gap(x, m):
        lt, rb = box.get(m[1], (0.0, 0.0))
        return max(0.0, m[2] + lt - x, x - m[2] - rb)
    out, C = [], [r for r in recs if r["ok"] and not r["out"]]
    for n, c in enumerate(C):
        f, t, ta = c["f"], c["t"], c["tj"] if c["tj"] is not None else c["t"]
        r = c["tg"]
        x = x_at(t)
        if x is None or not f or c["kind"] == "back":
            continue
        if r is None and not wide:
            near = sorted((gap(x, m), rid(m[0])) for m in cp.mobs[cp.at(t)] if m[5] in ("live", "hit", "tentative") and (m[2] - x) * f >= 0 and -72 <= m[3] - c["gy"] <= 35 and gap(x, m) <= NEAR_PX)
            if not near:
                continue
            r = near[0][1]
        m = None if wide else mob(r, t, 0.3)
        if m is not None and (m[2] - x) * f > 0:                                            # come past it: it was behind the shot's side
            past = False
            for i in range(cp.at(ta - 3.0), cp.at(ta) + 1):
                q = next((q for q in cp.mobs[i] if rid(q[0]) == r), None) if not np.isnan(cp.me[i, 0]) else None
                past |= q is not None and (q[2] - cp.me[i, 0]) * f < -2
            if past:
                continue
        lo = C[n - 1]["t"] if n else ta - 3.0
        for a, b, key in reversed([w for w in W if lo <= w[0] < ta + 0.05]):
            if (1 if key == "right" else -1) != -f or b is None or not ta - 1.2 <= b <= ta + 0.05:
                continue
            xa, xb, q = x_at(a), x_at(b + 0.05), None if wide else mob(r, a, 0.5)
            if xa is None or xb is None or (q is None and not wide) or (b - a < TAP_S and abs(xb - xa) < TAP_PX) or (xb - xa) * -f < MOVED_PX:
                continue
            j = bisect.bisect_right(A, a + 0.02)
            if j < len(A) and A[j] < b - 0.02 or (cp.place[cp.at(a - 0.3):cp.at(b) + 1] == cp.ROPE).any() or q is not None and (gap(xa, q) > NEAR_PX or (q[2] - xa) * f < -2):
                continue
            out.append({"t": t, "t_dec": a - STEP_S, "f": f, "press": (a, b), "walked": abs(xb - xa), "gap": None if q is None else gap(xa, q), "mob": r})
            break
    return out


# ---- the choices ------------------------------------------------------------------------------------------------------------
ROWS = {"jump": "single.jump.moving", "place": "single.jump.place", "back": "single.jump.back", "ground": "single.ground", "held": "single.hold"}


def choices(s: str, touch_s: float | None = None, wide: bool = False) -> tuple:
    """([{"t", "u0": each option's u without a step's habit, "step": which are steps, "gap": theirs, "touch", "mine": the user's}] with a step on offer, {how many of what})."""
    from neuro.brain.utility import style as styles
    ch = styles.load("user").choice["combat"]
    d = pickle.loads((OUT / f"looks_{s}.pkl").read_bytes())
    T, n, out, S = [q[0] for q in d["looks"]], Counter(), [], d["wide" if wide else "steps"]
    ends = [r["t"] for r in S]
    worth = lambda o: o["gain"] if touch_s is None else o["gain0"]                                                                                                            # noqa: E731

    def take(t_dec, pick, keep, what):
        i = bisect.bisect_left(T, t_dec - 1e-6)
        n[what] += 1
        if i == len(T) or T[i] > t_dec + 0.2:
            n[what + ", nothing on offer"] += 1
            return
        t, rho, opts = d["looks"][i]
        opts = [o for o in opts if o["do"] == "shot" or (o["do"] == "step" and keep)]
        mine = next((k for k, o in enumerate(opts) if pick(o)), None)
        if mine is None:
            n[what + ", not on offer"] += 1
            return
        n[what + ", a choice"] += 1
        step = np.array([o["do"] == "step" for o in opts])
        if step.any():
            u = np.array([(worth(o) / max(rho, 1e-9) - o["secs"] - (touch_s or 0.0) * (o["touch"] or 0)) / ch["tau_s"] for o in opts]) + ch["kappa"] * np.array([0.0 if o["do"] == "step" else math.log(max(o["habit"], 1e-9)) for o in opts])
            out.append(dict(s=s, t=t, u0=u, step=step, gap=np.array([o["gap"] if o["do"] == "step" and o["gap"] is not None else 0.0 for o in opts]), touch=np.array([float(o["touch"] or 0) for o in opts]), mine=mine))
    for r in d["recs"]:
        if r["ok"] and not r["out"] and r["kind"] in ROWS:
            take(r["t_dec"], lambda o: o["do"] == "shot" and o["row"] == ROWS[r["kind"]] and o["side"] == r["f"], not any(abs(r["t"] - e) < 0.05 for e in ends), "cast")      # noqa: B023
    for r in S:
        take(r["t_dec"], lambda o: o["do"] == "step" and o["side"] == -r["f"], True, "step")                                                                                  # noqa: B023
    return out, n


# ---- the fit ----------------------------------------------------------------------------------------------------------------
FORMS = {"one": lambda g: np.stack([np.ones_like(g)], 1),                                   # log habit = a
         "line": lambda g: np.stack([np.ones_like(g), g / 100], 1),                         # a + b x distance / 100 px
         "curve": lambda g: np.stack([np.ones_like(g), g / 100, (g / 100) ** 2], 1),
         "bins": lambda g: np.stack([((g >= a) & (g < b)).astype(float) for a, b in BINS], 1)}      # a habit of each distance's own: the shape left free


def chance(r, form, th, kappa) -> np.ndarray:
    u = r["u0"] + np.where(r["step"], kappa * (FORMS[form](r["gap"]) @ th), 0.0)
    e = np.exp(u - u.max())
    return e / e.sum()


def loglik(R, form, th, kappa) -> np.ndarray:
    return np.array([math.log(max(chance(r, form, th, kappa)[r["mine"]], 1e-300)) for r in R])


def fitted(R, form, kappa, ridge=1e-6) -> tuple:
    """(theta, its covariance) by maximum likelihood (Newton: the likelihood is concave in them)."""
    q = FORMS[form](np.zeros(1)).shape[1]
    th = np.zeros(q)
    H = np.eye(q)
    for _ in range(60):
        g, H = -ridge * th, ridge * np.eye(q)
        for r in R:
            X, p = kappa * FORMS[form](r["gap"]) * r["step"][:, None], chance(r, form, th, kappa)
            m = p @ X
            g = g + X[r["mine"]] - m
            H = H + (X * p[:, None]).T @ X - np.outer(m, m)
        d = np.linalg.solve(H, g)
        d *= min(1.0, 2.0 / max(np.abs(d).max(), 1e-12))
        th = th + d
        if np.abs(d).max() < 1e-9:
            break
    return th, np.linalg.inv(H)


def drawn(R, f, n=400, seed=1) -> np.ndarray:
    """f(the choices drawn again by their minute), n times."""
    by = {}
    for r in R:
        by.setdefault((r["s"], int(r["t"] // 60)), []).append(r)
    K, rng = list(by), np.random.default_rng(seed)
    return np.array([f([r for k in rng.integers(0, len(K), len(K)) for r in by[K[k]]]) for _ in range(n)])


def by_distance(R, form, th, kappa) -> list:
    """[(choices with a step from a mob so far off on offer, the steps the user took of them, the ones expected)] of BINS"""
    out = np.zeros((len(BINS), 3))
    for r in R:
        p = chance(r, form, th, kappa)
        for k, (a, b) in enumerate(BINS):
            w = r["step"] & (r["gap"] >= a) & (r["gap"] < b)
            out[k] += (w.any(), w[r["mine"]], p[w].sum())
    return out


def lone(form, th, g) -> str:
    return " ".join(f"{x:.3f}" for x in np.exp(FORMS[form](np.array(g, float)) @ th))


def table() -> None:
    from neuro.brain.utility import style as styles
    st = styles.load("user")
    kappa, today = st.choice["combat"]["kappa"], np.array([math.log(st.combat["step_habit"])])
    D = {}
    for s in [*FIT, *GRADE, "M1", "M2", "M3", "JJ2"]:
        if (OUT / f"looks_{s}.pkl").exists():
            D[s], n = choices(s)
            print(f"{s:4s} choices with a step on offer {len(D[s]):4d}, of them a step taken {sum(bool(r['step'][r['mine']]) for r in D[s]):3d};  {dict(n)}")
    T = [r for s in FIT for r in D[s]]
    print(f"\nFITTED ON {' + '.join(FIT)}: {len(T)} choices, {sum(bool(r['step'][r['mine']]) for r in T)} steps")
    got, base = {}, loglik(T, "one", today, kappa).sum()
    for f in FORMS:
        th, cov = fitted(T, f, kappa)
        got[f] = th
        print(f"  {f:6s} log likelihood {loglik(T, f, th, kappa).sum() - base:+7.2f} over today's;  " + "  ".join(f"{x:+.3f} (se {e:.3f})" for x, e in zip(th, np.sqrt(np.diag(cov)))) + f";  the habit at 0 / 30 / 60 / 100 / 150 px {lone(f, th, (0, 30, 60, 100, 150))}")
    b = drawn(T, lambda R: fitted(R, "line", kappa)[0])
    print("  line, the minutes drawn again, 95 %: " + "  ".join(f"[{x:+.3f} {y:+.3f}]" for x, y in zip(*np.percentile(b, (2.5, 97.5), axis=0))) + f"; the slope is not under 0 in {(b[:, 1] >= 0).mean():.3f} of the draws")
    print("\nEACH RECORDING'S OWN LINE (nothing is taken from it): does the habit fall with the distance on all of them?")
    for s, R in D.items():
        if sum(bool(r["step"][r["mine"]]) for r in R) >= 5:
            th, cov = fitted(R, "line", kappa)
            o, oc = fitted(R, "one", kappa)
            print(f"  {s:4s} slope {th[1]:+.2f} (se {math.sqrt(cov[1, 1]):.2f}), one number {math.exp(o[0]):.3f} (x/ {math.exp(math.sqrt(oc[0, 0])):.2f}); the line's habit at 0 / 60 / 100 / 150 px {lone('line', th, (0, 60, 100, 150))}")
    print("\nBY THE DISTANCE: the choices with such a step on offer, the user's steps, expected by today's habit / one number refitted / the line / the curve")
    for s in [*FIT, *GRADE, "all graded"]:
        R = [r for g in GRADE for r in D.get(g, ())] if s == "all graded" else D.get(s)
        if not R:
            continue
        Q = [by_distance(R, f, th, kappa) for f, th in (("one", today), ("one", got["one"]), ("line", got["line"]), ("curve", got["curve"]))]
        d = {f: loglik(R, f, got[f], kappa) - loglik(R, "one", today, kappa) for f in ("one", "line", "curve")}
        for r, x, y in zip(R, d["line"], d["one"]):
            r["d"], r["d1"] = x, x - y
        lo, hi = np.percentile(drawn(R, lambda q: [sum(r["d"] for r in q), sum(r["d1"] for r in q)]), (2.5, 97.5), axis=0).T.tolist() if len(R) > 1 else ((0, 0), (0, 0))
        print(f"  {s:10s} log likelihood over today's: one number {d['one'].sum():+.2f}, the line {d['line'].sum():+.2f} [{lo[0]:+.2f} {lo[1]:+.2f}] (over one number {(d['line'] - d['one']).sum():+.2f} [{hi[0]:+.2f} {hi[1]:+.2f}]), the curve {d['curve'].sum():+.2f}")
        for k, (a, b) in enumerate(BINS):
            n, u = Q[0][k][:2]
            print(f"      {a:3d}-{min(b, 150):3d} px  n {n:4.0f}  user {u:3.0f} = {100 * u / max(n, 1):4.1f} %   " + "   ".join(f"{q[k][2]:5.1f} = {100 * q[k][2] / max(n, 1):4.1f} %" for q in Q))
        print(f"      all         steps {Q[0][:, 1].sum():3.0f}             " + "   ".join(f"{q[:, 2].sum():5.1f}         " for q in Q))


def more() -> None:
    """What the answer rests on: the touch's price, the definition of a step, the recordings together, where the present number came from."""
    from neuro.brain.utility import style as styles
    from neuro.config import Config
    st = styles.load("user")
    kappa, now = st.choice["combat"]["kappa"], st.combat["touch_s"] * Config().utility.touch_times
    seven, old = (*FIT, *GRADE), ("REF", "M1", "M3", "JJ2")

    def told(name, R):
        o, oc = fitted(R, "one", kappa)
        th, cov = fitted(R, "line", kappa)
        gain = loglik(R, "line", th, kappa).sum() - loglik(R, "one", o, kappa).sum()
        q = by_distance(R, "one", o, kappa)
        print(f"  {name:44s} choices {len(R):4d}, steps {sum(bool(r['step'][r['mine']]) for r in R):3d}: one number {math.exp(o[0]):.3f} [{math.exp(o[0] - 1.96 * math.sqrt(oc[0, 0])):.3f} {math.exp(o[0] + 1.96 * math.sqrt(oc[0, 0])):.3f}]; "
              f"slope a 100 px {th[1]:+.2f} (se {math.sqrt(cov[1, 1]):.2f}), 2 x log likelihood {2 * gain:.2f} (3.84 = 5 %); steps by distance, user / one number: " + "  ".join(f"{u:.0f}/{e:.1f}" for _, u, e in q))
    D = {s: choices(s)[0] for s in {*seven, *old, "M2"}}
    print(f"THE FIT AS IN THE BRAIN (a touch {now:g} s)")
    told("K1 + K3t (the fit)", [r for s in FIT for r in D[s]])
    told("the five graded together", [r for s in GRADE for r in D[s]])
    told("all seven together", [r for s in seven for r in D[s]])
    w = [(fitted(D[s], "line", kappa)) for s in ("K3t", "CFt", "K4", "REF", "N5")]
    b, v = np.array([x[0][1] for x in w]), np.array([x[1][1, 1] for x in w])
    print(f"  the slopes of K3t, CFt, K4, REF, N5: {np.round(b, 2).tolist()} (se {np.round(np.sqrt(v), 2).tolist()}); their mean {(b / v).sum() / (1 / v).sum():+.2f} (se {(1 / v).sum() ** -0.5:.2f}); do they differ: chi2 {(((b - (b / v).sum() / (1 / v).sum()) ** 2) / v).sum():.1f} on 4")
    told("the present number's: REF + M1 + M3 + JJ2", [r for s in old for r in D[s]])
    for s in ("REF", "M1", "M2", "M3", "JJ2"):
        told(f"   {s}", D[s])
    print("ANOTHER PRICE OF A TOUCH, K1 + K3t, then REF + M1 + M3 + JJ2")
    for p in (1.38, 4.8, 9.6):
        for on in (FIT, old):
            told(f"   a touch {p:g} s, {' '.join(on)}", [r for s in on for r in choices(s, p)[0]])
    print("ANY WALK AWAY FROM THE SIDE OF THE NEXT SHOT (`wide`)")
    W = {s: choices(s, None, True)[0] for s in seven}
    told("K1 + K3t", [r for s in FIT for r in W[s]])
    told("the five graded together", [r for s in GRADE for r in W[s]])
    for s in seven:
        told(f"   {s}", W[s])


def fit(dry: bool) -> None:
    from datetime import date

    from neuro.brain.utility import style as styles
    from neuro.config import Config
    st = styles.load("user")
    price, kappa = st.combat["touch_s"] * Config().utility.touch_times, st.choice["combat"]["kappa"]
    R = [r for s in FIT for r in choices(s, price)[0]]                  # (priced here, whatever the price was when the looks were read)
    th, cov = fitted(R, "one", kappa)
    a, e = float(th[0]), 1.96 * math.sqrt(cov[0, 0])
    if (OUT / "looks_K1.pkl").stat().st_mtime < styles.path_of("user").stat().st_mtime:
        print("NOTE: the looks are older than the style file: `read` again if the shots' habit, tau_s or kappa changed since")
    out = {"habit": round(math.exp(a), 4), "touch_cost_s": round(price, 4),
           "fitted": {"by": "tools/brain/clear_step_habit.py fit", "date": date.today().isoformat(), "on": list(FIT), "n": {"choices with a step on offer": len(R), "steps": sum(bool(r["step"][r["mine"]]) for r in R)},
                      "interval_95": [round(math.exp(a - e), 4), round(math.exp(a + e), 4)], "graded_on": list(GRADE), "left_out": list(LEFT), "left_out_habit": round(math.exp(float(fitted([r for s in LEFT for r in choices(s, price)[0]], "one", kappa)[0][0])), 3),
                      "note": "touch_cost_s = touch_s x config touch_times at the fit, the price it holds at. The price is only a part of the change from step_habit: the older recordings left out (left_out) give left_out_habit at this price too. The newer ones show this character's play now: to be fitted again for another"}}
    print(json.dumps(out))
    if not dry:
        p = styles.path_of("user")
        was = p.read_bytes()
        d = json.loads(was.decode("utf-8"))
        d["combat"].pop("step_refit", None)
        d["combat"] = {k: v for q, w in d["combat"].items() for k, v in ((q, w), *([("step_refit", out)] if q == "step_habit" else []))}          # (beside the number it stands for)
        p.write_bytes((json.dumps(d, indent=1) + "\n").replace("\n", "\r\n" if b"\r\n" in was else "\n").encode("utf-8"))


def check() -> None:
    old = json.loads(Path(r"F:\dev\maple-corpus\work\utility-plan\damage\spacing\v3\q3d.json").read_text(encoding="utf-8"))
    for s in HOST:
        a = sorted(r["press"][0] for r in old if r["cls"] == "step away" and r["spec"].partition(":")[0] == s)
        S = pickle.loads((OUT / f"looks_{s}.pkl").read_bytes())["steps"]
        b = sorted(r["press"][0] for r in S)
        both = sum(any(abs(x - y) < 0.05 for y in b) for x in a)
        print(f"{s:4s} the list {len(a):3d}, this file {len(b):3d}, the same steps {both}; only in the list {[round(x, 1) for x in a if not any(abs(x - y) < 0.05 for y in b)][:12]}, only here {[round(y, 1) for y in b if not any(abs(x - y) < 0.05 for x in a)][:12]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("read", "check", "table", "fit", "more"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.what == "read":
        if len(a.names) == 1:
            read(a.names[0])
        else:
            for s in a.names or [*FIT, *GRADE, "M1", "M2", "M3", "JJ2"]:
                subprocess.run([sys.executable, __file__, "read", s], check=True)
    else:
        ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
        {"check": check, "table": table, "fit": lambda: fit(a.dry), "more": more}[a.what]()
