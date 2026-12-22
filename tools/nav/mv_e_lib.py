"""Movement plan, measurement E (the user's side): every move of the user between two floor nodes, from the kept replay
(tools/brain/capload.Cap) and the buffs / casts of tools/brain/amend_move_lib.C. Shared by mv_e_*.py and mv_f_*.py.

    from mv_e_lib import load
    u = load("REF")          # REF, M1, M2, M3
    u.runs                   # supports in time order: dict(k 'stand' | 'rope', node, i0, i1) frame indices, inclusive
    u.steps                  # single steps support -> support (what the graph calls a link), with their kind
    u.moves                  # floor -> floor (ropes in between are part of the move), with their kind

SUPPORTS. A run of frames placed on one node. Unplaced frames (our tag not read): a gap <= GAP_S keeps the support when
it is the same on both sides, a longer one also when a standing thing could have walked it; else it is air and the step
carries `gap` seconds. Dropped as not real: a short standing run while the feet pass a surface at a jump's top (then
they go down through it, no key), and a rope run whose feet go on falling (up / down down while passing a ladder).

THE STEP'S KIND (the way support A was left; B = the next support):
  walk    A's floor meets B's, at most 2 frames of air, no jump key
  drop    jump key with down down, then a fall
  jump    the jump key: up / across / off by the landing's height against the take-off's (+-4 px)
  fall    no jump key, the feet leave A's end (or an HP loss threw us: `knock`)
  grab    rope B caught in the air after a jump key; step_on: caught standing, no jump (up at a rope's foot, down at
          its top); catch: caught in the air without a jump key (a fall, a drop)
  exit    left at the rope's top on to a floor; let_go: off its bottom; leap: the jump key on the rope
"""
import bisect
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT / "tools" / "brain", ROOT):
    sys.path.insert(0, str(p))
import amend_move_lib as L  # noqa: E402
from capload import Cap  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan")
CAPS = {k: L.CAPS[k] for k in ("REF", "M1", "M2", "M3")}
GAP_S = 0.1
JUMP_WIN = 0.25                 # a jump key this long before the first air frame made the jump
SEEN_LATE = 0.027               # a landing is first seen standing this long after gravity puts us there (mv_e_check.py)
REST_S = 2.0                    # no play key for this long = a rest (the brief)
PLAY = ("left", "right", "up", "down", "shift", "space", "z", "c", "1", "2")


class User:
    def __init__(self, s):
        self.s = s
        self.c = c = Cap(CAPS[s])
        self.d = L.C(s)
        self.g = c.g
        self.T, self.n = c.T, c.n
        self.f = c.facts()
        self.fh = c.facts(("Haste",))
        self.pr = {k: v for k, v in self.d.pr.items()}
        self.jd = np.array([a for a, _ in self.pr.get("shift", [])])
        self.plays = np.array(sorted(a for k in PLAY for a, _ in self.pr.get(k, [])))
        self.casts = [p["d"] for p in self.d.press_casts() if p["fi"] is not None]
        self._fill()
        self._runs()
        self._steps()
        self._moves()

    # ------------------------------------------------------------------ basics
    def at(self, t):
        return max(0, min(self.n - 1, bisect.bisect_right(self.T, t) - 1))

    def held(self, t, k):
        return self.d.held(t, k)

    def haste(self, t):
        return self.d.up("haste", t)

    def walk_v(self, t):
        return (self.fh if self.haste(t) else self.f)["us.walk_speed"]

    def climb_v(self, t):
        return (self.fh if self.haste(t) else self.f)["us.climb_speed"]

    def between(self, arr, a, b):
        i, j = bisect.bisect_left(arr, a), bisect.bisect_right(arr, b)
        return arr[i:j]

    def presses(self, k, a, b):
        return [(d, u) for d, u in self.pr.get(k, []) if a <= d <= b]

    def _fill(self):
        c = self.c
        ok = np.isfinite(c.me[:, 0]) & (c.place != -1)
        idx = np.arange(self.n)
        self.ok = ok
        self.x = np.interp(idx, idx[ok], c.me[ok, 0])
        self.y = np.interp(idx, idx[ok], c.me[ok, 1])
        # support id per frame: a floor node > 0, a rope < 0, 0 air
        lab = np.where((c.place == c.STAND) | (c.place == c.ROPE), c.node, 0).astype(int)
        lab[~ok] = 0
        b = np.flatnonzero(np.diff(np.r_[0, ~ok, 0].astype(int)))
        for a, e in zip(b[::2], b[1::2]):                   # the gap is a .. e-1
            if a == 0 or e >= self.n:
                continue
            la, lb = lab[a - 1], lab[e]
            dt, dx = self.T[e] - self.T[a - 1], abs(self.x[e] - self.x[a - 1])
            if la != 0 and la == lb and (dt <= GAP_S or (dx <= 170 * dt + 5 and not len(
                    self.between(self.jd, self.T[a - 1] - 0.2, self.T[e])))):
                lab[a:e] = la
        # the jump key held down bounces us: a landing with no standing frame (down fast, then up fast, at a surface)
        y = self.y
        self.bounces = 0
        for i in range(4, self.n - 4):
            if lab[i] == 0 and y[i] >= y[i - 1] and y[i] > y[i + 1] - 0.01 and y[i] - y[i - 3] > 10 and y[i] - y[i + 3] > 10 \
                    and not lab[i - 3:i + 4].any() and ok[i - 3:i + 4].all():
                nid, sy = self.g.nearest([self.x[i]], [y[i] + 4], 9.0)
                if nid[0] > 0:
                    lab[i] = int(nid[0])
                    self.bounces += 1
        self.lab = lab
        vy = np.zeros(self.n)
        vy[2:-2] = (self.y[4:] - self.y[:-4]) / np.maximum(1e-3, self.T[4:] - self.T[:-4])
        vx = np.zeros(self.n)
        vx[3:-3] = (self.x[6:] - self.x[:-6]) / np.maximum(1e-3, self.T[6:] - self.T[:-6])
        self.vx, self.vy = vx, vy

    def _runs(self):
        lab, T, y = self.lab, self.T, self.y
        ed = np.r_[0, np.flatnonzero(np.diff(lab)) + 1, self.n]
        runs = []
        self.dropped = []
        for a, e in zip(ed[:-1], ed[1:]):
            if lab[a] == 0:
                continue
            b = e - 1
            if lab[a] > 0 and b - a < 7 and a > 6 and e + 6 < self.n and lab[e] == 0 and not (runs and runs[-1]["i1"] >= a - 1):
                # a jump's top at a surface, or the small hop of a drop coming down again through its own floor:
                # afterwards the feet fall through it, no key, not at its end
                k = self.g.index[int(lab[a])]
                inside = self.g.left[k] + 6 < self.x[b] < self.g.right[k] - 6
                key = len(self.between(self.jd, T[a] - 0.03, T[e])) > 0
                if inside and not key and self.ok[a:e + 6].all() and y[e + 5] > y[b] + 4:
                    self.dropped.append(("top", a, b))
                    continue
                if b - a < 4 and (y[a] - y[a - 5]) / (T[a] - T[a - 5]) < -120 and y[e + 3] < y[b] - 4 \
                        and self.ok[a - 5:a + 1].all():
                    self.dropped.append(("on the way up", a, b))        # rising before and after
                    continue
            if lab[a] < 0 and b - a >= 1 and np.median(np.abs(self.vy[a:e])) > 250:
                self.dropped.append(("rope passed", a, b))
                continue
            if lab[a] < 0 and b == a:
                self.dropped.append(("rope 1 frame", a, b))
                continue
            node = int(lab[a])
            if runs and runs[-1]["node"] == node and T[a] - T[runs[-1]["i1"]] < 0.05:
                runs[-1]["i1"] = b
                continue
            runs.append(dict(k="stand" if node > 0 else "rope", node=node, i0=int(a), i1=int(b)))
        self.runs = runs
        self._landings()

    def ballistic(self, x, y, vx, vy, t, t_end, skip=None):
        """fall from (x, y) with the game's gravity 2000 px/s^2 and cap 670 px/s (docs/game_rules.md A4), vx kept: the
        first surface met -> (time, node, x, y) or None"""
        g, dt = self.g, 1 / 240
        while t < t_end:
            v2 = min(670.0, vy + 2000 * dt)
            y2, x2 = y + (vy + v2) / 2 * dt, x + vx * dt
            if v2 > 0:
                k = np.flatnonzero((g.seg_x1 <= x2) & (g.seg_x2 >= x2))
                ys = g.seg_y1[k] + (x2 - g.seg_x1[k]) * (g.seg_y2[k] - g.seg_y1[k]) / (g.seg_x2[k] - g.seg_x1[k])
                hit = [(yy, int(g.seg_node[j])) for yy, j in zip(ys, k) if y - 1.5 <= yy <= y2 and g.seg_node[j] != skip]
                if hit:
                    yy, nid = min(hit)
                    return t + dt, nid, x2, yy
            x, y, vy, t = x2, y2, v2, t + dt
        return None

    def _landings(self):
        """Our tag is often not read at the end of a long fall (the camera still moves), so a landing can hide in an
        unplaced gap. The fall is carried on from the last seen frame; when it lands inside the gap, the run on that
        floor starts there. When the feet were in the air again after the gap, a jump key in it ended that run."""
        T, new = self.T, []
        self.syn = 0
        for j, R in enumerate(self.runs):
            new.append(dict(R, syn=R.get("syn", False)))
            if j + 1 >= len(self.runs):
                break
            Q = self.runs[j + 1]
            a, b = R["i1"], Q["i0"]
            m = ~self.ok[a:b + 1]
            e = np.flatnonzero(np.diff(np.r_[0, m, 0].astype(int)))
            for p, q in zip(e[::2] + a, e[1::2] + a):       # unplaced p .. q-1
                if q - p < 3 or q >= self.n:
                    continue
                l = p - 1
                w0 = max(a + 1, l - 5)
                if l - w0 >= 3:
                    tt = T[w0:l + 1] - T[l]
                    vx = float(np.polyfit(tt, self.x[w0:l + 1], 1)[0])
                    c = np.polyfit(tt, self.y[w0:l + 1] - 1000 * tt ** 2, 1)
                    vy = float(min(670, np.polyfit(tt, self.y[w0:l + 1], 1)[0] if c[0] > 640 else c[0]))
                elif R["node"] > 0 and not len(self.between(self.jd, T[a] - 0.15, T[l] + 0.1)):
                    vx, vy = float(self.vx[max(0, a - 4)]), 0.0
                else:
                    continue
                h = self.ballistic(float(self.x[l]), float(self.y[l]), vx, vy, float(T[l]), float(T[q]) + 0.02,
                                   skip=R["node"] if l - a < 12 and R["node"] > 0 else None)
                if h is None or h[1] <= 0:
                    continue
                tl, nid, xl, yl = h
                tl += SEEN_LATE
                il = min(int(np.searchsorted(T, tl)), q)
                stood = Q["i0"] <= q + 1 and Q["node"] == nid
                jk = self.between(self.jd, tl - 0.12, T[q] + 0.02)
                if stood:
                    Q["i0"], Q["syn"] = min(il, Q["i0"]), True
                    ie = q
                elif len(jk) and nid > 0:
                    ie = max(il, min(q - 1, self.at(jk[0] + 0.06)))
                    new.append(dict(k="stand", node=nid, i0=il, i1=ie, syn=True))
                else:
                    continue
                self.syn += 1
                n1 = il - l
                if n1 > 0:                                  # the path in the gap, for the pictures and distances
                    u = np.arange(1, n1 + 1) / 60
                    self.x[l + 1:il + 1] = self.x[l] + vx * u
                    self.y[l + 1:il + 1] = np.minimum(yl, self.y[l] + np.where(u < (670 - vy) / 2000, vy * u + 1000 * u ** 2,
                                                      vy * u + 1000 * u ** 2 - 1000 * np.maximum(0, u - (670 - vy) / 2000) ** 2))
                x_e = self.x[q] if stood else xl + vx * (T[ie] - tl)
                self.x[il:ie + 1] = np.linspace(xl, x_e, ie + 1 - il)
                self.y[il:ie + 1] = yl
                if ie < q:
                    k = np.arange(ie, q + 1)
                    self.x[k] = np.interp(k, [ie, q], [x_e, self.x[q]])
                    self.y[k] = np.interp(k, [ie, q], [yl, self.y[q]])
                break
        self.runs = [r for r in new if r["i1"] >= r["i0"]]

    # ------------------------------------------------------------------ steps
    def _gap(self, a, b):
        """the longest unplaced stretch between two frames, seconds"""
        m = ~self.ok[a:b + 1]
        if not m.any():
            return 0.0
        e = np.flatnonzero(np.diff(np.r_[0, m, 0].astype(int)))
        return float(max(e[1::2] - e[::2])) / 60

    def _steps(self):
        T, steps = self.T, []
        for A, B in zip(self.runs[:-1], self.runs[1:]):
            a, b = A["i1"], B["i0"]                         # last frame on A, first on B
            t0, t1 = T[a], T[b]
            s = dict(src=A["node"], dst=B["node"], a=a, b=b, t0=float(t0), t1=float(t1), air=float(t1 - t0),
                     x0=float(self.x[a]), y0=float(self.y[a]), x1=float(self.x[b]), y1=float(self.y[b]),
                     gap=self._gap(a, b), A=A, B=B)
            late = t0 + 0.05
            if a + 1 < self.n and not self.ok[a + 1]:       # our place was lost as we left: the key may be in the gap
                k = a + 1
                while k < b and not self.ok[k]:
                    k += 1
                late = max(late, min(T[k], t0 + 0.4))
            jd = self.between(self.jd, t0 - JUMP_WIN, min(late, t1))
            s["jk"] = float(jd[-1]) if len(jd) else (float(t0) if self.held(t0, "shift") and self.y[min(a + 4, b)]
                                                     < s["y0"] - 8 else None)       # held: a bounce
            s["jumps_in"] = int(len(self.between(self.jd, t0 + 0.05, t1)))
            hp = [c for c in self.d.hpch if c[2] < 0 and t0 - 0.15 <= c[1] <= t1]
            s["hit"] = bool(hp)
            s["vx0"] = float(self.vx[max(0, a - 3)])
            tj = s["jk"]
            if tj is not None:
                s["down"] = any(self.held(t, "down") for t in (tj, min(tj + 0.03, t0)))
                s["dir"] = (1 if self.held(tj + 0.02, "right") else 0) - (1 if self.held(tj + 0.02, "left") else 0)
            else:
                s["down"] = self.held(t0, "down")
                s["dir"] = int(np.sign(s["x1"] - s["x0"]))
            s["kind"], s["sub"] = self._kind(s, a, b)
            s["haste"] = bool(self.haste(t0))
            steps.append(s)
        self.steps = steps

    def _kind(self, s, a, b):
        src, dst, tj = s["src"], s["dst"], s["jk"]
        air_n = b - a - 1
        g = self.g
        if src < 0:                                         # off a rope
            r = g.ropes[-1 - src]
            if s["y0"] <= r.top + 14 and dst > 0 and abs(s["y1"] - r.top) <= 10 and abs(s["x1"] - r.x) <= 14 \
                    and s["air"] < 0.3:
                return "exit", ""
            if tj is not None and (s["dir"] != 0 or abs(s["x1"] - s["x0"]) > 15):
                return "leap", ""
            if s["y0"] >= r.bottom - 25:
                return "let_go", ""
            return ("leap", "no dir") if tj is not None else ("off_rope?", "")
        rise = s["y0"] - s["y1"]                            # + = higher
        if dst < 0:
            if tj is not None and not s["down"]:
                return "grab", ""
            top = g.ropes[-1 - dst].top
            if s["down"] and tj is None and s["y0"] <= top + 14:
                return "step_on", "top"
            if air_n <= 6 and tj is None:
                return "step_on", "top" if s["y0"] <= top + 14 else "foot"
            return "catch", "drop" if s["down"] and tj is not None else ("hit" if s["hit"] else "fall")
        if tj is None and air_n <= 2 and abs(s["y1"] - s["y0"]) <= 5:
            return "walk", ""
        if tj is not None and s["down"]:
            # up is the test's second half: a drop never rises
            if np.min(self.y[a:b + 1]) > s["y0"] - 12:
                return "drop", ""
        e = min(b, a + 15)
        if tj is not None and self.ok[a:e + 1].all() and np.min(self.y[a:e + 1]) > s["y0"] - 8 and rise < -4:
            return "fall", "late jump"                      # the key came after the floor's end: no rise
        if tj is not None:
            return "jump", "up" if rise > 4 else ("off" if rise < -4 else "across")
        if np.min(self.y[a:b + 1]) < s["y0"] - 6:
            return ("knock", "") if s["hit"] else ("jump?", "")    # rose with no jump key seen
        return ("knock", "") if s["hit"] and src == dst else ("fall", "hit" if s["hit"] else "")

    # ------------------------------------------------------------------ floor to floor
    def _moves(self):
        moves, cur = [], None
        for s in self.steps:
            if s["src"] > 0:
                cur = [s]
            elif cur is not None:
                cur.append(s)
            if cur and s["dst"] > 0:
                moves.append(self._move(cur))
                cur = None
        self.moves = moves

    def _move(self, ss):
        f, e = ss[0], ss[-1]
        m = dict(src=f["src"], dst=e["dst"], steps=ss, a=f["a"], b=e["b"], t0=f["t0"], t1=e["t1"], x0=f["x0"],
                 y0=f["y0"], x1=e["x1"], y1=e["y1"], haste=f["haste"], gap=max(s["gap"] for s in ss),
                 hit=any(s["hit"] for s in ss))
        ropes = [s["dst"] for s in ss if s["dst"] < 0]
        m["ropes"] = ropes
        if not ropes:
            m["kind"] = f["kind"] + (":" + f["sub"] if f["kind"] == "jump" else "")
        else:
            how = {"grab": "jump", "step_on": "step", "catch": "air"}.get(f["kind"], f["kind"])
            net = ss[0]["y1"] - ss[-1]["y0"]                # + climbed up
            m["kind"] = f"rope:{how}>{'up' if net > 8 else 'down' if net < -8 else 'flat'}>{e['kind']}"
        # the commitment
        if f["kind"] in ("jump", "drop", "grab") or (f["kind"] == "catch" and f["jk"] is not None):
            m["tc"] = f["jk"]
        elif f["kind"] == "step_on":
            ks = [d for k in ("up", "down") for d, u in self.pr.get(k, []) if f["t1"] - 0.5 <= d <= f["t1"] and u >= f["t0"] - .02]
            m["tc"] = max(ks) if ks else f["t0"]
        else:
            m["tc"] = f["t0"]
        m["secs"] = m["t1"] - m["tc"]
        # a rest inside: a stretch without a play key (none down either) of REST_S or more
        m["rest"] = self.rest_in(m["tc"], m["t1"])
        return m

    def rest_in(self, a, b):
        """the longest stretch in [a, b] without a play key going down or held"""
        pts, t = [], a
        iv = sorted((d, u) for k in PLAY for d, u in self.pr.get(k, []) if u >= a and d <= b)
        best = 0.0
        for d, u in iv:
            best = max(best, d - t)
            t = max(t, u)
        return max(best, b - t)


_C = {}


def load(s):
    if s not in _C:
        _C[s] = User(s)
    return _C[s]


if __name__ == "__main__":
    import collections
    for s in CAPS:
        u = load(s)
        print(s, "runs", len(u.runs), "steps", len(u.steps), "moves", len(u.moves), "dropped",
              collections.Counter(d[0] for d in u.dropped), "landings found in gaps", u.syn, "bounces", u.bounces)
        print("  steps", collections.Counter((x["kind"], x["sub"]) for x in u.steps).most_common())
        mv = [m for m in u.moves if m["src"] != m["dst"]]
        print("  moves A != B:", len(mv), collections.Counter(m["kind"] for m in mv).most_common())
        print("  back on A:", collections.Counter(m["kind"] for m in u.moves if m["src"] == m["dst"]).most_common())
