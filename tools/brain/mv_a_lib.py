"""Movement plan, measurement A (where the user's time and EXP go): the shared pieces - one capture turned into
per-frame classes, floor stays, transitions between floors, casts with their kills, hits, failures. Nothing decoded.

    from mv_a_lib import A;  a = A("REF")        # REF, M1, M2, M3

Reused: capload.Cap (place, node, mobs, drops), amend_move_lib.C (MP falls = casts, buffs up, the swing),
amend_rests' pickles (rest runs, buff casts), damage\\hits\\hits_5.json (the hits with their knockback's onset).

DEFINITIONS
  floor     a graph node id; two chains the graph calls one floor share the smaller id. A rope is its own id (< 0).
  stay      an unbroken stand on one floor; air / rope between two stands on the SAME floor do not end it. A stand
            run shorter than 5 frames counts only when we fell onto it (a jump's apex at a platform's level reads as
            a stand for 2-4 frames) .
  transition the last standing frame of a stay -> the first standing frame of the next stay (another floor).
  cast      an MP fall of Lucky Seven's cost; its key-down = the attack press up to 0.35 s before the fall, else
            (the key held) the fall - 0.10 s.
  kill      an EXP step; its cast = the one nearest to 0.55 s before it within 0.08-0.9 s. Measured: 167 of REF's 179
            casts with no other within 2.2 s gave one step, 0.40 / 0.55 / 0.65 s after the key (the server pays at the
            hit, before the star and the die pose are drawn); the all-pairs histogram is empty at 0.75-1.0 s.
  cycle     from the jump key of the chord (a jump press up to 0.35 s before the cast's key) or the cast's key, to the
            key + the swing (0.60 s with Claw Booster on REF, 0.70 without), cut by the next cycle's start.
  shootable a live mob (live / hit / tentative) within R = 400 px sideways, on any floor, and in height: on a floor
            (or a hop over it) -130..+80 px of the ground we stood on, i.e. what a shot from the ground or from a jump
            reaches; between floors -100..+70 px of our feet. Measured on the mobs the user killed (`victims`): REF's
            1,146 kills cast on a floor -125..+61 (p3..p99), its 293 cast between floors -79..+69 of the feet.
            "own floor": a live mob whose node is our floor. A mob is counted until the key of the cast that kills it
            (it is drawn alive for ~0.85 s more).
  still     our feet moved <= 12 px sideways over the 0.5 s around the frame (and <= 6 px up / down on a rope).

THE CLASSES (one per frame; the first that fits)
  rest      no play key for 2 s or more, hanging still on a rope with only up / down counted as none (amend_rests)
  knock     a hit threw us: the onset -> the first stand or rope after it (>= 0.2 s)
  unmeant   left a floor and came straight back: A -> B (.. C) -> A, every floor between B and C not higher than
            A at the leaving, no cast begun after leaving and no loot press there, back within 6 s.
  redo      a rope or platform move that failed, up to the start of the move that worked (see `redos`)
  buff      a run of buff presses with gaps < 3 s, + 0.6 s
  trip+     a transition with a cast begun in it (or its cycle still running for half of it)
  trip-     a transition without
  shoot     a cast's cycle on a floor
  loot      a run of loot presses with gaps < 0.4 s, + 0.1 s
  and what is left, on a floor, by what comes NEXT on that stay:
  runup     nothing more is cast or looted on this stay (the way to its exit); pass = the same on a stay with no cast
            and no loot at all (a floor only crossed)
  approach  a later cast / loot on this stay, a mob to go for (live and shootable, or held anywhere on our floor)
  search    the same with none, moving
  wait      (cuts runup, pass, approach, search) still, for 0.3 s or more; wait0 = nothing shootable, wait1 = a mob
            shootable
  lost      our place not known for over 1 s
"""
import bisect
import collections
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import amend_rests  # noqa: E402
from amend_move_lib import C  # noqa: E402
from capload import Cap, LIVE, CORPUS  # noqa: E402
from goal_timeline import runs  # noqa: E402

OUT = Path(CORPUS) / "work" / "movement-plan" / "A"
CAPS = {"REF": "20261210_103325_2#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2"}
R, UP, DOWN, AUP, ADOWN = 400.0, -130.0, 80.0, -100.0, 70.0
HELD = ("live", "hit", "tentative", "hidden", "offscreen")
CLASSES = ("rest", "knock", "unmeant", "redo", "buff", "trip+", "trip-", "shoot", "loot", "runup", "pass",
           "approach", "search", "wait0", "wait1", "lost")


def q(v, nd=2):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v):
        return {"n": 0}
    p = np.percentile(v, [0, 10, 50, 90, 100])
    return {"n": int(len(v)), **{k: round(float(x), nd) for k, x in zip(("min", "p10", "p50", "p90", "max"), p)},
            "mean": round(float(v.mean()), nd), "sum": round(float(v.sum()), 1)}


def qs(d):
    return "n 0" if not d.get("n") else (f"n {d['n']}: {d['min']} | {d['p10']} / {d['p50']} / {d['p90']} | {d['max']}"
                                         f"  (mean {d['mean']}, sum {d['sum']})")


class _U(pickle.Unpickler):
    def find_class(self, m, n):
        return amend_rests.Ev if n == "Ev" else super().find_class(m, n)


class A:
    def __init__(self, s):
        self.s = s
        self.cp = cp = Cap(CAPS[s])
        self.c = C(s)
        with open(Path(CORPUS) / "work" / "utility-plan" / "amend" / "rests" / f"ev_{s}.pkl", "rb") as fh:
            self.e = _U(fh).load()
            if isinstance(self.e, tuple):
                self.e = self.e[0]
            if isinstance(self.e, dict):
                self.e = SimpleNamespace(**self.e)
        self.T, self.n, self.g = cp.T, cp.n, cp.g
        self.dt = np.minimum(np.append(np.diff(cp.T), 1 / 60), 0.1)
        self.t0, self.t1 = float(cp.T[0]), float(cp.T[-1])
        self._place()
        self._stays()
        self._casts()
        self._hits()
        self.victims()
        self._mobs()
        self._classes()

    def ix(self, t):
        return int(np.clip(np.searchsorted(self.T, t), 0, self.n - 1))

    def held(self, t, k):
        return self.cp.held(t, k)

    # -------------------------------------------------------------- where we are
    def _place(self):
        cp, g = self.cp, self.g
        # one id a floor
        ids = [int(i) for i in g.ids if i > 0]
        fl = {i: int(g.floor_of([i])[0]) for i in ids}
        first = {}
        for i in ids:
            first[fl[i]] = min(first.get(fl[i], i), i)
        self.rep = {i: first[fl[i]] for i in ids}
        self.outl = {}
        for i in ids:
            o = g.outline(i)
            self.outl[i] = (float(o[0][0]), float(o[0][-1]), float(np.median(o[1])))
        pl = cp.place.copy()
        nd = np.array([self.rep.get(int(x), int(x)) for x in cp.node])
        # feet, bridged up to 1 s
        x, y = cp.me[:, 0].copy(), cp.me[:, 1].copy()
        ok = ~np.isnan(x)
        idx = np.flatnonzero(ok)
        k = np.searchsorted(idx, np.arange(self.n))
        prv = idx[np.clip(k - 1, 0, len(idx) - 1)]
        nxt = idx[np.clip(k, 0, len(idx) - 1)]
        gap = self.T[nxt] - self.T[prv]
        fill = ~ok & (gap <= 1.0) & (nxt > prv)
        allx = np.interp(self.T, self.T[ok], x[ok])
        ally = np.interp(self.T, self.T[ok], y[ok])
        x[fill], y[fill] = allx[fill], ally[fill]
        self.x, self.y, self.ok = x, y, ok
        self.lost = np.isnan(x)
        # unknown place: the place before it, up to 1 s
        last = -1
        for i in range(self.n):
            if pl[i] >= 0:
                last = i
            elif last >= 0 and self.T[i] - self.T[last] <= 1.0:
                pl[i], nd[i] = pl[last], nd[last]
        self.pl, self.nd = pl, nd
        # apex readings: a stand run under 5 frames we did not fall onto -> air
        st = pl == cp.STAND
        i = 0
        self.n_apex = 0
        while i < self.n:
            if not st[i]:
                i += 1
                continue
            j = i
            while j + 1 < self.n and st[j + 1] and nd[j + 1] == nd[i]:
                j += 1
            if j - i + 1 < 5 and i > 4 and pl[i - 1] == cp.AIR:
                fell = y[i] - y[i - 4]                   # px in 4 frames before: a landing falls >= 10
                if not fell >= 8:
                    pl[i:j + 1] = cp.AIR
                    self.n_apex += 1
            i = j + 1

    def _stays(self):
        cp = self.cp
        S = []
        for i in np.flatnonzero(self.pl == cp.STAND):
            n = int(self.nd[i])
            if S and S[-1]["node"] == n:
                S[-1]["ib"] = int(i)
            else:
                S.append(dict(node=n, ia=int(i), ib=int(i)))
        for s in S:
            s["ta"], s["tb"] = float(self.T[s["ia"]]), float(self.T[s["ib"]])
        self.S = S
        self.floor = np.zeros(self.n, np.int64)           # the floor stood on last
        self.stay = np.full(self.n, -1)
        for k, s in enumerate(S):
            e = S[k + 1]["ia"] if k + 1 < len(S) else self.n
            self.floor[s["ia"]:e] = s["node"]
            self.stay[s["ia"]:s["ib"] + 1] = k
        self.X = []
        for k, (a, b) in enumerate(zip(S, S[1:])):
            i0, i1 = a["ib"], b["ia"]
            seg = self.pl[i0:i1 + 1]
            rope = seg == cp.ROPE
            ropes = [int(r) for r in dict.fromkeys(self.nd[i0:i1 + 1][rope])]
            t0, t1 = a["tb"], b["ta"]
            jump = next((d for d, u in self.cp.pr.get("shift", []) if t0 - 0.12 <= d <= t0 + 0.05), None)
            down = self.held(jump, "down") if jump is not None else False
            if ropes:
                kind = "rope up" if self.y[i1] < self.y[i0] - 5 else "rope down"
            elif jump is not None:
                kind = "drop" if down and self.y[i1] > self.y[i0] else "jump up" if self.y[i1] < self.y[i0] - 5 \
                    else "jump down" if self.y[i1] > self.y[i0] + 5 else "jump level"
            else:
                kind = "walk off" if self.y[i1] > self.y[i0] + 5 else "other"
            self.X.append(dict(k=k, a=a["node"], b=b["node"], i0=i0, i1=i1, t0=t0, t1=t1, s=t1 - t0, ropes=ropes,
                               rope_s=float(self.dt[i0:i1][rope[:-1]].sum()), kind=kind, dy=float(self.y[i1] - self.y[i0]),
                               lost=float(self.dt[i0:i1][self.lost[i0:i1]].sum())))

    # -------------------------------------------------------------- casts, kills
    def _casts(self):
        c = self.c
        att = [d for d, _ in c.pr.get("space", [])]
        used, casts = set(), []
        for mid, show, size, i in c.l7:
            j = bisect.bisect_right(att, show + 0.02) - 1
            if j >= 0 and show - att[j] <= 0.35 and j not in used:
                used.add(j)
                casts.append(dict(t=att[j], held=False))
            else:
                # a buff's fall is another size (15, 30; 12, 27): not in l7sizes
                casts.append(dict(t=mid - 0.10, held=True))
        casts.sort(key=lambda r: r["t"])
        jumps = [d for d, _ in c.pr.get("shift", [])]
        for r in casts:
            t = r["t"]
            j = bisect.bisect_right(jumps, t) - 1
            r["start"] = jumps[j] if j >= 0 and t - jumps[j] <= 0.35 else t
            r["end"] = t + c.swing(t)
            i = self.ix(t)
            r["i"], r["floor"], r["pl"] = i, int(self.floor[self.ix(r["start"])]), int(self.pl[i])
            r["exp"], r["kill_t"] = 0.0, None
        for a, b in zip(casts, casts[1:]):
            a["end"] = min(a["end"], max(b["start"], a["t"] + 0.05))
        self.casts = casts
        ct = [r["t"] for r in casts]
        self.kills = []
        for t, v in self.e.exp_steps:
            cand = range(bisect.bisect_left(ct, t - 0.9), bisect.bisect_right(ct, t - 0.08))
            k = min(cand, key=lambda j: abs(t - ct[j] - 0.55) + (0.3 if casts[j]["kill_t"] else 0), default=None)
            r = dict(t=t, exp=v, cast=k)
            if k is not None:
                casts[k]["exp"] += v
                casts[k]["kill_t"] = t
            self.kills.append(r)
        self.exp = sum(k["exp"] for k in self.kills)

    def _hits(self):
        d = json.loads((Path(CORPUS) / "work" / "utility-plan" / "damage" / "hits" / "hits_5.json")
                       .read_text(encoding="utf-8"))
        self.hits = []
        for h in d["hits"]:
            if h["src"] != "BZ-" + self.s:
                continue
            on = (h.get("onset") or {}).get("t")
            r = dict(t_hud=h["t_hud"], onset=on, size=h["size"], place=h.get("place_at_onset"),
                     toucher=(h.get("toucher") or {}).get("name"))
            if on is not None:
                i = self.ix(on)
                j = i
                while j < self.n - 1 and (self.T[j] - on < 0.2 or self.pl[j] not in (self.cp.STAND, self.cp.ROPE)) \
                        and self.T[j] - on < 2.5:
                    j += 1
                r["back"] = float(self.T[j])
                r["f0"], r["f1"] = int(self.floor[i]), int(self.floor[j])
                r["dx"] = float(self.x[j] - self.x[i])
            self.hits.append(r)

    # -------------------------------------------------------------- the mobs over time (every 6th frame = 0.1 s)
    def _mobs(self, step=6):
        cp = self.cp
        n = self.n
        keys = ("shoot", "own", "own_live", "seen_else", "rem", "live", "players", "own_near", "own_n", "sh_near",
                "own_reach")
        M = {k: np.zeros(n) for k in keys}
        trans = np.zeros(n, bool)                         # between two floors
        for t in self.X:
            trans[t["i0"] + 1:t["i1"]] = True
        gy, last = np.full(n, np.nan), np.nan             # the ground stood on last
        for i in range(n):
            if self.pl[i] == cp.STAND and not np.isnan(self.y[i]):
                last = self.y[i]
            gy[i] = last
        pr = {e["id"]: [e["t"], self.t1] for e in cp.events if e.get("ev") == "player_new"}
        for e in cp.events:
            if e.get("ev") == "player_left" and e["id"] in pr:
                pr[e["id"]][1] = e["t"]
        doomed = {k["vic"][0]: self.casts[k["cast"]]["t"] for k in self.kills if k["vic"]}
        npl = np.zeros(n)
        for t0, t1 in pr.values():
            npl[np.searchsorted(self.T, t0):np.searchsorted(self.T, t1)] += 1
        for i in range(0, n, step):
            fl = int(self.floor[i])
            x = self.x[i]
            up, dn, fy = (AUP, ADOWN, self.y[i]) if trans[i] else (UP, DOWN, gy[i])
            v = dict.fromkeys(keys, 0)
            v["own_near"], v["sh_near"] = np.nan, np.nan
            for m in cp.mobs[i]:
                st = m[5]
                if st not in HELD or self.T[i] >= doomed.get(m[0], 1e9):
                    continue                             # not one the cast under way is about to kill
                node = self.rep.get(int(m[4]), None) if m[4] is not None else None
                lv = st in LIVE
                own = node == fl
                dx = m[2] - x
                sh = lv and abs(dx) <= R and up <= m[3] - fy <= dn
                v["shoot"] += sh
                v["own_reach"] += lv and own and abs(dx) <= R
                v["own"] += own
                v["own_live"] += own and lv
                v["live"] += lv
                v["seen_else"] += lv and not sh and not own
                v["rem"] += not lv
                if own and not abs(dx) >= abs(v["own_near"]):
                    v["own_near"] = dx
                if sh and not abs(dx) >= abs(v["sh_near"]):
                    v["sh_near"] = dx
            v["players"] = npl[i]
            for k in keys:
                M[k][i:i + step] = v[k]
        self.M = M

    def victims(self):
        """The mob each kill was: live at the cast, first seen dying -0.2..+0.9 s after the EXP step (the nearest to
        +0.3 s). -> kills' dicts get `vic` = (id, |dx| at the cast, dy to our feet, on our own floor, its floor)"""
        first = {}
        for i in range(self.n):
            for m in self.cp.mobs[i]:
                if m[5] == "dying" and m[0] not in first:
                    first[m[0]] = float(self.T[i])
        fd = sorted((t, i) for i, t in first.items())
        ft = [x[0] for x in fd]
        self.first_dying = fd
        for k in self.kills:
            k["vic"] = None
            if k["cast"] is None:
                continue
            i = self.casts[k["cast"]]["i"]
            best = None
            for t, id_ in fd[bisect.bisect_left(ft, k["t"] - .2):bisect.bisect_right(ft, k["t"] + .9)]:
                m = next((m for m in self.cp.mobs[i] if m[0] == id_ and m[5] != "dying"), None)
                if m is not None and (best is None or abs(t - k["t"] - .3) < abs(best[0] - k["t"] - .3)):
                    best = (t, m)
            if best is not None:
                m = best[1]
                f = self.rep.get(int(m[4] or 0), int(m[4] or 0))
                k["vic"] = (m[0], abs(m[2] - self.x[i]), m[3] - self.y[i], f == int(self.floor[i]), f)

    # -------------------------------------------------------------- still, failures, classes
    def _still(self):
        T, x, y = self.T, self.x, self.y
        w = 15
        n = self.n
        a, b = np.maximum(np.arange(n) - w, 0), np.minimum(np.arange(n) + w, n - 1)
        dx, dy = np.abs(x[b] - x[a]), np.abs(y[b] - y[a])
        self.mv = np.where(np.isnan(dx), 99, dx)
        still = self.mv <= 12
        rope = self.pl == self.cp.ROPE
        still[rope] &= np.nan_to_num(dy[rope], nan=99) <= 6
        # runs of 0.3 s or more
        out = np.zeros(n, bool)
        i = 0
        while i < n:
            if still[i]:
                j = i
                while j + 1 < n and still[j + 1]:
                    j += 1
                if T[j] - T[i] >= 0.3:
                    out[i:j + 1] = True
                i = j + 1
            else:
                i += 1
        return out

    def redos(self):
        """Failed moves.
        rope miss: an air stretch (from a stand or a rope) with UP down in a frame within 25 px of a rope's x and with
          the feet between its ends (-5 px above the top, 60 px under the bottom), which ends on a floor. `regrab` = we
          hang on that same rope within 4 s of the landing with no cast between; its cost = the failed take-off -> the
          take-off (or the walk) that worked. Without a regrab only the air stretch itself is the cost.
        jump short: a jump from floor A that lands on A again although its path crossed the x-extent of floor B, never
          above B's level, and a jump A -> B that arrives within 3 s, no cast between: cost = take-off -> take-off."""
        cp, T = self.cp, self.T
        g = self.g
        ropes = [(-1 - k, float(g.rope_x[k]), float(g.rope_top[k]), float(g.rope_bottom[k]))
                 for k in range(len(g.rope_x))]
        air = []
        i = 0
        while i < self.n:
            if self.pl[i] == cp.AIR:
                j = i
                while j + 1 < self.n and self.pl[j + 1] == cp.AIR:
                    j += 1
                if i > 0 and j + 1 < self.n:
                    air.append((i, j))
                i = j + 1
            else:
                i += 1
        self.air = air
        ct = [r["t"] for r in self.casts]

        def cast_in(t0, t1):
            return bisect.bisect_left(ct, t0) < bisect.bisect_left(ct, t1)
        self.grabs = [(float(T[i]), int(self.nd[i]), int(i)) for i in
                      np.flatnonzero((self.pl[1:] == cp.ROPE) & (self.pl[:-1] != cp.ROPE)) + 1]
        up = self.c.heldarr["up"]
        miss = []
        for i, j in air:
            if self.pl[j + 1] != cp.STAND or j >= len(up):
                continue
            seg = np.arange(i, j + 1)
            for rid, rx, rt, rb in ropes:
                m = up[seg] & (np.abs(self.x[seg] - rx) <= 25) & (self.y[seg] >= rt - 5) & (self.y[seg] - 60 <= rb)
                if not m.any() or (self.pl[i - 1] == cp.ROPE and self.nd[i - 1] != rid):
                    continue
                gr = next((x for x in self.grabs if x[0] > T[j]), None)
                ok = gr is not None and gr[1] == rid and gr[0] - T[j] <= 4 and not cast_in(T[i] - 0.05, gr[0])
                r = dict(t=float(T[i]), land=float(T[j]), rope=rid, x0=float(self.x[i] - rx), x1=float(self.x[j] - rx),
                         closest=float(np.min(np.abs(self.x[seg] - rx))), up_s=float(m.sum() / 60),
                         y0=float(self.y[i]), ymin=float(self.y[seg].min()), y1=float(self.y[j]), rt=rt, rb=rb,
                         src="rope" if self.pl[i - 1] == cp.ROPE else "stand", regrab=gr[0] if ok else None,
                         floor=int(self.floor[i - 1]), to=int(self.nd[j + 1]), redo_t=float(T[j + 1]))
                if ok:
                    k = gr[2] - 1
                    while k > 0 and self.pl[k] == cp.AIR:
                        k -= 1
                    r["redo_t"] = float(T[k + 1])
                r["cost"] = r["redo_t"] - r["t"]
                miss.append(r)
                break
        self.miss = miss
        short = []
        for x in self.X:
            if not x["kind"].startswith("jump"):
                continue
            ta = x["t0"]
            x0, x1, yb = self.outl.get(x["b"], (np.nan,) * 3)
            for i, j in air:
                if T[j] > ta + 0.02:
                    break
                if T[i] < ta - 3.0 or self.floor[i - 1] != x["a"] or self.pl[j + 1] != cp.STAND \
                        or self.nd[j + 1] != x["a"] or cast_in(T[i] - 0.4, ta):
                    continue
                seg = np.arange(i, j + 1)
                over = (self.x[seg] >= x0) & (self.x[seg] <= x1)
                if over.sum() >= 5 and self.y[seg][over].min() > yb - 2 and x["dy"] < -5:
                    short.append(dict(t=float(T[i]), a=x["a"], b=x["b"], redo=ta, cost=ta - float(T[i]),
                                      up=float(self.y[i] - self.y[seg].min()), need=float(-x["dy"]), kind=x["kind"]))
                    break
        self.short = short

    def _unmeant(self):
        """A -> B (-> C) -> A with nothing done there (class unmeant)."""
        out = []
        ct = [r["start"] for r in self.casts]
        lt = self.e.loots
        used = set()
        for k in range(len(self.X)):
            if k in used:
                continue
            a = self.X[k]
            for m in (1, 2):
                if k + m >= len(self.X):
                    break
                z = self.X[k + m]
                if z["b"] != a["a"]:
                    continue
                t0, t1 = a["t0"], z["t1"]
                low = all(self.y[self.X[k + r]["i1"]] >= self.y[a["i0"]] + 5 for r in range(m))
                c = bisect.bisect_left(ct, t0 + 0.02) < bisect.bisect_left(ct, t1 - 0.02)
                lo = bisect.bisect_left(lt, t0 + 0.3) < bisect.bisect_left(lt, t1 - 0.02)
                if low and not c and not lo and t1 - t0 <= 6 and a["kind"] != "drop":
                    out.append(dict(k=k, m=m, a=a["a"], via=a["b"], t0=t0, t1=t1, s=t1 - t0, kind=a["kind"],
                                    back=z["kind"], hit=any(h["onset"] and t0 - 0.5 <= h["onset"] <= t0 + 0.3
                                                            for h in self.hits)))
                    used.update(range(k, k + m + 1))
                break
        self.unmeant = out

    def _classes(self):
        cp, T, n = self.cp, self.T, self.n
        self.still = self._still()
        self.redos()
        self._unmeant()
        cl = np.full(n, "", dtype="U8")

        def paint(t0, t1, name):
            i, j = np.searchsorted(T, t0), np.searchsorted(T, t1)
            s = cl[i:j]
            s[s == ""] = name
            cl[i:j] = s
        off = 0.0
        self.rests = [(max(a, self.t0), min(b, self.t1), u) for a, b, u in self.e.rest_runs
                      if b - a >= 2 and b > self.t0 and a < self.t1]
        for a, b, _ in self.rests:
            paint(a + off, b, "rest")
        for h in self.hits:
            if h["onset"]:
                paint(h["onset"], h["back"], "knock")
        for u in self.unmeant:
            paint(u["t0"], u["t1"], "unmeant")
        for m in self.miss:
            paint(m["t"], m["redo_t"], "redo")
        for m in self.short:
            paint(m["t"], m["redo"], "redo")
        self.buffruns = runs([t for t, _ in self.e.buff_pr], 3.0, 0.6)
        for a, b, _ in self.buffruns:
            paint(a, b, "buff")
        starts = [r["t"] for r in self.casts]
        cyc = np.zeros(n, bool)
        for r in self.casts:
            cyc[np.searchsorted(T, r["start"]):np.searchsorted(T, r["end"])] = True
        self.cyc = cyc
        for x in self.X:
            a, b = bisect.bisect_left(starts, x["t0"] - 0.35), bisect.bisect_left(starts, x["t1"])
            x["casts"] = b - bisect.bisect_left(starts, x["t0"] - 0.0)
            x["cyc_s"] = float(self.dt[x["i0"]:x["i1"]][cyc[x["i0"]:x["i1"]]].sum())
            x["with"] = x["casts"] > 0 or x["cyc_s"] >= 0.5 * x["s"]
            seg = slice(x["i0"], x["i1"])
            x["rest"] = float(self.dt[seg][cl[seg] == "rest"].sum())
            x["other"] = float(self.dt[seg][np.isin(cl[seg], ("knock", "unmeant", "redo", "buff"))].sum())
            x["net"] = x["s"] - x["rest"]
            paint(x["t0"], x["t1"], "trip+" if x["with"] else "trip-")
        cl[(cl == "") & cyc] = "shoot"
        self.lootruns = runs(self.e.loots, 0.4, 0.1)
        for a, b, _ in self.lootruns:
            paint(a, b, "loot")
        cl[(cl == "") & (self.lost | (self.pl < 0))] = "lost"
        # what is left: on a floor
        M = self.M
        acts = sorted([r["start"] for r in self.casts] + [a for a, _, _ in self.lootruns])
        for k, s in enumerate(self.S):
            i0, i1 = s["ia"], s["ib"] + 1
            seg = np.arange(i0, i1)
            free = seg[cl[seg] == ""]
            a, b = bisect.bisect_left(acts, s["ta"] - 0.02), bisect.bisect_left(acts, s["tb"] + 0.05)
            s["acts"] = b - a
            last = acts[b - 1] if b > a else -1
            if not len(free):
                continue
            after = T[free] >= last
            name = np.where(after, "pass" if b == a else "runup",
                            np.where((M["shoot"][free] > 0) | (M["own"][free] > 0), "approach", "search"))
            st = self.still[free]
            name = np.where(st, np.where(M["shoot"][free] > 0, "wait1", "wait0"), name)
            cl[free] = name
        cl[cl == ""] = "lost"
        self.cl = cl

    # -------------------------------------------------------------- helpers for the tables
    def secs(self, mask=None):
        m = np.ones(self.n, bool) if mask is None else mask
        return {k: float(self.dt[m & (self.cl == k)].sum()) for k in CLASSES}

    def events(self, name, mask=None):
        """the lengths of the unbroken runs of a class"""
        c = self.cl == name
        if mask is not None:
            c = c & mask
        d = np.diff(np.concatenate([[0], c.astype(int), [0]]))
        cs = np.concatenate([[0], np.cumsum(self.dt)])
        return [(int(a), int(b), float(cs[b] - cs[a])) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1))]
