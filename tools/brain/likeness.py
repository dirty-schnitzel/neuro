"""PLAN-motor.md step M2 (E5): THE LIKENESS SCORE - how well a key stream of the bot's can be told from the user's.

    python tools/brain/likeness.py BOT_KEYS.jsonl USER --floor A [B ...] [--bot-grid MS] [--ticks TICKS.jsonl]

BOT_KEYS.jsonl = a run's keys.jsonl (`t`, `key`, `down`); USER, A, B = CAP[@T0-T1] of the bank (the bot's stream is
held against USER; the floor is USER against A, B ... - two stretches of the user's own). resynth.py calls the
same functions for step M2's gate.

What it measures (each function says how):
- THE HAND'S STATISTICS (`hand_table`): amend_hands.py's definitions - each key family's hold, one hold against
  the next (the correlation of the logs), the chord's offset, which of its keys comes up first, how its two holds
  move together, a change of direction's gap and its share with both keys down, the loot burst's gap and size, key
  events a second. Before they are taken EVERY STREAM IS DITHERED by a uniform +- half its own device's report
  period (the bank's keyboard 7.5 ms, the board 8 ms; a fake clock has none: 7.5), and a distribution's distance is
  Kolmogorov-Smirnov's D on a 30 ms lattice: an 8 ms poll alone moves a hold's D by up to 0.28, prepared so by at
  most 0.03 (PLAN-motor part 9) - so the hand is graded across devices. A statistic's distance is in the unit
  amend_hands.py's floors are: D, a share's difference, a correlation's difference.
- THE CLASSIFIER (`cv_auc`): a logistic regression on the statistics of 5-second windows (their key counts, each
  family's median hold, the chord's offset ...), trained to tell the windows of one stream from the other's and
  graded on windows it did not see (5 folds of 30-second blocks, taken in turn along the stream): the AUC (0.5 =
  cannot tell, 1.0 = always). The same call on two stretches of the user's own is the floor.
- THE DEVICE (`device`): the grid's period and R on the gaps, the share of events within 1 ms of another (one
  report). Reported, never gated: they describe the keyboard, not the hand.
- AGAINST THE BOT'S OWN TICKS (`tick_phase`, `blind`): the phase of each key event inside the tick it follows - R
  at most sqrt(3 / n), the 95th percentile of random phases; and blind, as another program would test it: R of the
  key times at the looking period over 60 s windows, n x R^2 over 3 in at most 10 % of them (the user's: 0-7 %).
- THE STEADY RHYTHM (`steady`): the median of the attack key-down gaps between the swing + 0.07 s and + 0.33 s.
- NOTHING REPLAYED (`replayed`): three neighbouring events of one played gesture that keep both their gaps to
  0.1 ms with a recorded instance of its kind.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
from keys_anatomy import grid_diffs, presses  # noqa: E402
from neuro.motor.gestures import family  # noqa: E402

BANK_GRID = 0.0075          # the user's keyboard reports every 7.5 ms (PLAN-motor measurement 1)
BOARD_GRID = 0.008          # the board's USB poll
WINDOW_S = 5.0
MIN_EVENTS = 4              # a 5 s window with fewer key events is not play
BLOCK = 6                   # windows a block (30 s): a fold's unit
FOLDS = 5
# E5's hand statistics, by amend_hands.py's names
HAND = ("hold.jump", "hold.attack", "hold.loot", "hold.walk", "hold.updown", "hold.hp", "hold.mp", "hold.buff",
        "lag1.jump", "lag1.attack", "lag1.loot", "lag1.walk",
        "chord.offset", "chord.attack_up_first", "chord.corr_holds",
        "turn.gap", "turn.overlap", "loot.burst_gap", "loot.burst_size", "ev.per_sec")
# the fewest cases a side needs for a statistic to be judged (fewer: printed, not judged) - step M1b's rule for its
# rows ("10 or more cases"), fixed before any graded number was seen
MIN_N = {"d": 10, "s": 10, "c": 10}
AH_ROLE = {"attack": "attack", "jump": "jump", "loot": "loot", "buff": "buff", "hp": "hp", "mp": "mp",
           "left": "walk", "right": "walk", "up": "updown", "down": "updown"}


def ah_roles(key_role: dict) -> dict:
    """key -> amend_hands.py's role name, from key -> role (gestures.roles_of turned round)."""
    return {k: AH_ROLE[r.split(":")[0]] for k, r in key_role.items() if r.split(":")[0] in AH_ROLE}


# ==================================================================================================== streams
def dither(events: list, grid_s: float, rng: np.random.Generator) -> list:
    """Each event's time moved by a uniform +- half the device's period; a key's own events keep their order."""
    t = np.array([e["t"] for e in events], float) + rng.uniform(-grid_s / 2, grid_s / 2, len(events))
    by = {}
    for i, e in enumerate(events):
        by.setdefault(e["key"], []).append(i)
    for idx in by.values():
        t[idx] = np.sort(t[idx])
    out = [{"t": float(t[i]), "key": e["key"], "down": e["down"]} for i, e in enumerate(events)]
    return sorted(out, key=lambda e: e["t"])


def clip(events: list, intervals: list) -> list:
    return [e for e in events if any(a <= e["t"] < b for a, b in intervals)]


def seg(name: str, events: list, intervals: list, key_role: dict):
    """amend_hands.Seg of a stream: its statistics are amend_hands.stats(seg)."""
    ev = [e for e in events if e["key"] not in ("f7", "f8")]
    pr = {k: [tuple(x) for x in v] for k, v in presses(ev).items()}
    return AH.Seg(name, name, ah_roles(key_role), pr, ev, intervals, None)


def stats(events: list, intervals: list, key_role: dict, grid_s: float, seed: int = 0) -> dict:
    """The hand statistics of one stream, dithered by its own device's period."""
    return AH.stats(seg("s", dither(events, grid_s, np.random.default_rng(seed)), intervals, key_role))


def merge(a: dict, b: dict) -> dict:
    return {k: AH.merge(a[k], b[k]) for k in a if k in b}


def count(o) -> int:
    return len(o[1]) if o[0] in ("d", "c", "m") else o[2] if o[0] == "s" else sum(o[1].values())


def hand_table(bot: dict, user: dict, floor: dict, before: dict | None = None, slack: float = 0.05) -> list:
    """One row a hand statistic: the bot's and the user's value, the bot's distance to the user's stretch, the
    floor (the user's stretch against their fitted ones) and whether distance <= floor + `slack`. `before`:
    today's KeyDriver's statistics, its distance beside. A statistic with too few cases on a side is not judged."""
    rows = []
    for name in HAND:
        if name not in user or name not in bot:
            continue
        kind = user[name][0]
        d, _, _ = AH.compare(bot[name], user[name])
        f, _, _ = AH.compare(user[name], floor[name]) if name in floor else (None, None, None)
        kd = AH.compare(before[name], user[name])[0] if before and name in before else None
        n = (count(bot[name]), count(user[name]), count(floor[name]) if name in floor else 0)
        judged = d is not None and f is not None and min(n) >= MIN_N[kind]
        rows.append({"stat": name, "bot": AH.short(bot[name]), "user": AH.short(user[name]),
                     "fitted": AH.short(floor[name]) if name in floor else "-", "dist": d, "floor": f,
                     "before": kd, "n": n, "judged": judged, "met": None if not judged else bool(d <= f + slack)})
    return rows


def table_md(rows: list) -> str:
    f = lambda x: "-" if x is None else f"{x:.3f}"   # noqa: E731
    out = ["| statistic | the bot | the user, this stretch | the user, the fitted ones | bot - user | the floor | "
           "floor + 0.05 | | today's KeyDriver - user |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        mark = "not judged" if not r["judged"] else "met" if r["met"] else "**MISSED**"
        out.append(f"| {r['stat']} | {r['bot']} | {r['user']} | {r['fitted']} | {f(r['dist'])} | {f(r['floor'])} | "
                   f"{f(None if r['floor'] is None else r['floor'] + 0.05)} | {mark} | {f(r['before'])} |")
    return "\n".join(out)


# ==================================================================================================== the classifier
FEATURES = ("events", "n.jump", "n.attack", "n.loot", "n.walk", "n.pot", "hold.jump", "hold.attack", "hold.loot",
            "hold.walk", "spread.jump", "spread.attack", "chord.offset", "chord.attack_up_first", "turn.gap",
            "turn.overlap", "loot.gap")


def windows(events: list, intervals: list, key_role: dict, grid_s: float, seed: int = 0) -> np.ndarray:
    """One row a 5 s window with play: FEATURES (NaN where the window has no such press), from the dithered
    stream. Whole windows only, laid from each interval's start."""
    ev = dither([e for e in events if e["key"] in key_role], grid_s, np.random.default_rng(seed))
    fam = {k: family(r) for k, r in key_role.items()}
    pr = sorted((a, b, k) for k, v in presses(ev).items() for a, b in v if b is not None)
    downs = [p[0] for p in pr]
    te = [e["t"] for e in ev]
    rows = []
    for a, b in intervals:
        s = a
        while s + WINDOW_S <= b:
            e = s + WINDOW_S
            n_ev = bisect.bisect_left(te, e) - bisect.bisect_left(te, s)
            w = pr[bisect.bisect_left(downs, s):bisect.bisect_left(downs, e)]
            s = e
            if n_ev < MIN_EVENTS:
                continue
            by = {}
            for d, u, k in w:
                by.setdefault(fam[k], []).append((d, u, k))
            hold = lambda f: [u - d for d, u, _ in by.get(f, [])]     # noqa: E731
            med = lambda v: float(np.median(v)) if len(v) else np.nan  # noqa: E731
            sd = lambda v: float(np.std(v)) if len(v) >= 3 else np.nan  # noqa: E731
            J = by.get("jump", [])
            off, upf = [], []
            for d, u, _ in by.get("attack", []):
                c = [(abs(d - j[0]), j) for j in J if abs(d - j[0]) <= 0.25]
                if c:
                    j = min(c)[1]
                    off.append(d - j[0])
                    upf.append(1.0 if u < j[1] else 0.0)
            W = by.get("walk", [])
            tg = [w1[0] - w0[1] for w0, w1 in zip(W, W[1:]) if w0[2] != w1[2] and abs(w1[0] - w0[1]) < 0.5]
            Z = [d for d, _, _ in by.get("loot", [])]
            lg = [y - x for x, y in zip(Z, Z[1:]) if y - x < 0.4]
            rows.append([n_ev, len(J), len(by.get("attack", [])), len(Z), len(W), len(by.get("pot", [])),
                         med(hold("jump")), med(hold("attack")), med(hold("loot")), med(hold("walk")),
                         sd(hold("jump")), sd(hold("attack")), med(off), med(upf) if upf else np.nan,
                         med(tg), float(np.mean([x < 0 for x in tg])) if tg else np.nan, med(lg)])
    return np.array(rows, float).reshape(-1, len(FEATURES))


def _design(X: np.ndarray, mu: np.ndarray, sd: np.ndarray) -> np.ndarray:
    miss = np.isnan(X)
    Z = (np.where(miss, mu, X) - mu) / sd
    flags = miss[:, [6, 7, 8, 9, 12, 14]].astype(float)          # no jump / attack / loot / walk / chord / turn
    return np.hstack([Z, flags, np.ones((len(X), 1))])


def fit_lr(X: np.ndarray, y: np.ndarray, l2: float = 1.0, iters: int = 30) -> np.ndarray:
    """A logistic regression by Newton steps, the two classes weighted alike, an L2 penalty on all but the bias."""
    w = np.zeros(X.shape[1])
    cw = np.where(y > 0, 0.5 / max(y.sum(), 1), 0.5 / max((1 - y).sum(), 1)) * len(y)
    pen = np.eye(X.shape[1]) * l2
    pen[-1, -1] = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (cw * (p - y)) + pen @ w
        H = (X * (cw * p * (1 - p))[:, None]).T @ X + pen + 1e-9 * np.eye(X.shape[1])
        step = np.linalg.solve(H, g)
        w -= step
        if np.abs(step).max() < 1e-6:
            break
    return w


def auc(score: np.ndarray, y: np.ndarray) -> float:
    """The share of (one of each class) pairs the score orders right; ties count half."""
    order = np.argsort(score, kind="mergesort")
    rank = np.empty(len(score))
    s = score[order]
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        rank[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    n1, n0 = int(y.sum()), int(len(y) - y.sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    return float((rank[y > 0].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def _fit_score(Xtr, ytr, Xte):
    with warnings.catch_warnings():                        # (a feature no training window has: all NaN)
        warnings.simplefilter("ignore", RuntimeWarning)
        mu = np.nanmean(Xtr, axis=0)
        sd = np.nanstd(Xtr, axis=0)
    mu = np.where(np.isnan(mu), 0.0, mu)
    sd = np.where(~(sd > 1e-9), 1.0, sd)
    return _design(Xte, mu, sd) @ fit_lr(_design(Xtr, mu, sd), ytr)


def cv_auc(A: np.ndarray, B: np.ndarray) -> float:
    """How well windows of stream A are told from windows of stream B by a classifier that did not see them: 5
    folds of 30 s blocks (block i of each stream goes to fold i mod 5), the held-out scores pooled."""
    if len(A) < 2 * FOLDS or len(B) < 2 * FOLDS:
        return float("nan")
    X = np.vstack([A, B])
    y = np.concatenate([np.ones(len(A)), np.zeros(len(B))])
    fold = np.concatenate([(np.arange(len(A)) // BLOCK) % FOLDS, (np.arange(len(B)) // BLOCK) % FOLDS])
    score = np.zeros(len(y))
    for f in range(FOLDS):
        te = fold == f
        if te.sum() == 0 or y[~te].sum() == 0 or (1 - y[~te]).sum() == 0:
            continue
        score[te] = _fit_score(X[~te], y[~te], X[te])
    return auc(score, y)


def transfer_auc(A_train, B_train, A_test, B_test) -> float:
    """Trained on other stretches (A: the bot's, B: the user's), graded on this one."""
    X = np.vstack([A_train, B_train])
    y = np.concatenate([np.ones(len(A_train)), np.zeros(len(B_train))])
    Xt = np.vstack([A_test, B_test])
    yt = np.concatenate([np.ones(len(A_test)), np.zeros(len(B_test))])
    return auc(_fit_score(X, y, Xt), yt)


# ==================================================================================================== device, ticks
def device(events: list) -> dict:
    t = np.sort(np.array([e["t"] for e in events], float))
    if len(t) < 30:
        return {"n": len(t)}
    g = grid_diffs(t)[0]
    d = np.diff(t)
    near = np.zeros(len(t), bool)
    near[1:] |= d < 0.001
    near[:-1] |= d < 0.001
    return {"n": int(len(t)), "period_ms": g[1], "R_gaps": round(g[0], 3), "one_report": round(float(near.mean()), 4)}


def tick_phase(events: list, ticks) -> dict:
    """The phase of each key event inside the tick it follows (`ticks`: the ticks' start times): R, and the 95th
    percentile of random phases sqrt(3 / n)."""
    ticks = np.asarray(ticks, float)
    t = np.array([e["t"] for e in events], float)
    i = np.searchsorted(ticks, t, "right") - 1
    ok = (i >= 0) & (i + 1 < len(ticks))
    ph = 2 * np.pi * (t[ok] - ticks[i[ok]]) / (ticks[i[ok] + 1] - ticks[i[ok]])
    n = int(ok.sum())
    R = float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())) if n else float("nan")
    return {"n": n, "R": round(R, 4), "bound": round(math.sqrt(3 / max(n, 1)), 4), "met": bool(n and R <= math.sqrt(3 / n))}


def blind(events: list, period_s: float = 1 / 30, win_s: float = 60.0) -> dict:
    """As another program would test it: R of the key times at the looking period over 60 s windows; the share of
    windows with n x R^2 over 3 (random phases: 5 %; the user's keys: 0-7 %; the gate: at most 10 %)."""
    t = np.sort(np.array([e["t"] for e in events], float))
    z = []
    for w0 in np.arange(t.min(), t.max(), win_s):
        s = t[(t >= w0) & (t < w0 + win_s)]
        if len(s) < 10:
            continue
        ph = 2 * np.pi * (s % period_s) / period_s
        z.append(len(s) * float(np.cos(ph).mean() ** 2 + np.sin(ph).mean() ** 2))
    share = float(np.mean(np.array(z) > 3)) if z else float("nan")
    return {"windows": len(z), "over_3": round(share, 3), "met": bool(z and share <= 0.10)}


def steady(events: list, attack_key: str, swing_at) -> dict:
    """The steady rhythm: the median of the gaps between attack key-downs that lie between the swing + 0.07 s and
    the swing + 0.33 s (`swing_at(t)`: the swing at the first of the two)."""
    a = [e["t"] for e in events if e["key"] == attack_key and e["down"]]
    g = [y - x for x, y in zip(a, a[1:]) if swing_at(x) + 0.07 <= y - x <= swing_at(x) + 0.33]
    return {"n": len(g), "median": round(float(np.median(g)), 4) if g else None}


def replayed(played: list, style: dict) -> int:
    """`played`: [(kind, [its event times in order])] of the gestures a run played -> how many hold three
    neighbouring events whose two gaps both equal a recorded instance's of that kind to 0.1 ms."""
    cells = {}
    for kind, inst in style["gestures"].items():
        s = cells.setdefault(kind, set())
        for i in inst:
            if "jh" in i and "ah" in i:
                t = sorted((0.0, i["jh"], i.get("off", 0.0), i.get("off", 0.0) + i["ah"]))
                for n in range(len(t) - 2):
                    s.add((round((t[n + 1] - t[n]) * 1e4), round((t[n + 2] - t[n + 1]) * 1e4)))
    hits = 0
    for kind, t in played:
        s = cells.get(kind)
        if not s or len(t) < 3:
            continue
        for n in range(len(t) - 2):
            a, b = (t[n + 1] - t[n]) * 1e4, (t[n + 2] - t[n + 1]) * 1e4
            if any((round(a) + i, round(b) + j) in s and abs(a - round(a) - i) < 1.0 and abs(b - round(b) - j) < 1.0
                   for i in (-1, 0, 1) for j in (-1, 0, 1)):
                hits += 1
                break
    return hits


# ==================================================================================================== the command
def _user(spec: str):
    from style_fit import load, parse_cap
    cap, iv = parse_cap(spec)
    c, key_role, _ = load(cap)
    iv = [iv] if iv else [(c.stay["t"][0], c.stay["t"][1] + 1e-6)]
    return c.keys, iv, key_role


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bot")
    ap.add_argument("user")
    ap.add_argument("--floor", nargs="+", required=True)
    ap.add_argument("--bot-grid", type=float, default=8.0, help="the bot's device's report period, ms (the board: 8)")
    ap.add_argument("--ticks", default=None, help="the run's ticks.jsonl (obs.t): the tick-phase check")
    a = ap.parse_args()
    bot = [json.loads(s) for s in Path(a.bot).read_text(encoding="utf-8").splitlines() if s.strip()]
    uk, uiv, key_role = _user(a.user)
    bot = [e for e in bot if e["key"] in key_role]
    biv = [(min(e["t"] for e in bot), max(e["t"] for e in bot) + 1e-6)]
    S_bot = stats(bot, biv, key_role, a.bot_grid / 1000)
    S_user = stats(uk, uiv, key_role, BANK_GRID)
    S_floor, W_floor = None, []
    for spec in a.floor:
        k, iv, kr = _user(spec)
        s = stats(k, iv, kr, BANK_GRID)
        S_floor = s if S_floor is None else merge(S_floor, s)
        W_floor.append(windows(k, iv, kr, BANK_GRID))
    print(table_md(hand_table(S_bot, S_user, S_floor)))
    Wb, Wu = windows(bot, biv, key_role, a.bot_grid / 1000), windows(uk, uiv, key_role, BANK_GRID)
    print(f"\nAUC, the bot against the user: {cv_auc(Wb, Wu):.3f}; the floor (the user against their own): "
          f"{cv_auc(Wu, np.vstack(W_floor)):.3f}")
    print("device, the bot:", device(bot), "| the user:", device(clip(uk, uiv)))
    print("blind:", blind(bot))
    if a.ticks:
        tk = [json.loads(s)["obs"]["t"] for s in Path(a.ticks).read_text(encoding="utf-8").splitlines() if s.strip()]
        print("tick phase:", tick_phase(bot, tk))


if __name__ == "__main__":
    main()
