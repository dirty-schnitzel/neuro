"""Movement plan, measurement G: a forward model of our body from the keys held (a prototype, REWORKS.md "2. Execution").

`Track1(short)` loads one capture (amend_move_dump's arrays + capload's graph and facts). `Body` is the model: ground /
air / rope, stepped with the keys the game has taken. Its numbers and whose they are:
  facts registry (per character, per running buff)   walk, climb, jump speed; game: walk force 1400, drag 800, gravity
  Physics.img / docs/game_rules.md                   fall cap 670; a leap off a rope 0.5 x jump up, 1.3 x walk sideways;
                                                     take-off sideways = the speed + 0.8 x walk to the held side, capped
                                                     at the walk; no air control
  measured here (mv_g_calib.py, REF's first half)    a drop starts with a hop of 10.5 px up and no sideways speed; a rope
                                                     is caught in the air only from the apex on, with up held, no
                                                     swing running, within 25 px of its x (HC: 10 px); a
                                                     landing halves the sideways speed; a held jump key jumps again
  the capture's own                                  the lag key -> picture (the median take-off, as the bot measures it),
                                                     our feet's offset from the floor (1 px / 2 px)
`observe(tr, ...)` runs the model along a capture as the bot would: each tick predict -> compare with the tracker's feet
-> correct softly; three copies at the lag and +- `spread` (the game polls keys once a frame), the gap = the nearest
copy's. A gap over `limit` on `runs` ticks in a row is a flag; the body is then taken from the picture again.
"""
import bisect
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain"))
from amend_move_lib import C  # noqa: E402
from capload import Cap  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\G")
FALL = 670.0
DROP_HOP = 10.5
LAND_KEEP = 0.5
GRAB_AIR, GRAB_GROUND, GRAB_UP = 24.0, 22.0, 16.0        # px (measured, REF's first half + JJ2, M1-M3)
SNAP = 700.0
TOP_OUT = 0.0                   # px under a rope's top where the climb ends (HC: 5; 0 flags least, scanned 0-7)
TOP_S = 0.06                    # s after climbing out at a rope's top in which a jump key is lost (5 of 5)
HOLE_S = 0.3                     # s our tag may be hidden with the model running on (a hit's number hides it 0.05-0.25 s)
KV = 4.0                        # 1/s: the flight's sideways speed corrected by the gap (a turn's take-off)
NOGRAB = 0.0                    # v83's 1 s is refuted: leaps rope -> rope catch after 0.2-0.4 s
AIRK = 0.8                      # RU: a held direction adds 0.8 x walk at a take-off
S, A, R = 0, 1, 3               # stand, air, rope (the tracker's own numbers)
ATTACK = {"JJ2": ("space", "q"), "REF": ("space", "c"), "M1": ("space", "c"), "M2": ("space", "c"),
          "M3": ("space", "c")}
BUFF_PIN = 0.47                 # s a buff cast on the ground pins an assassin (measured 0.44-0.50; the thief's two: none)
MOVE = ("left", "right", "up", "down", "shift")


class Track1:
    def __init__(self, short):
        self.s = short
        c = self.c = C(short)
        self.cap = Cap(c.m["cap"])
        g = self.g = self.cap.g
        self.T, self.me, self.place, self.node, self.n = c.T, c.me, c.place, c.node, c.n
        st = np.nonzero(self.place == S)[0][::7]
        self.off = float(np.nanmedian(self.me[st, 1] - g.surface_y(self.node[st], self.me[st, 0])))
        fits = [j for j in c.jumps() if j.get("fit") and j["to_fit"] > -0.02]
        self.lag = float(np.median([j["to_fit"] for j in fits]))
        # the map
        self.nodes = []
        for k in range(g.n_chains):
            nid = int(g.ids[k])
            o = g.outline(nid)
            self.nodes.append((nid, float(g.left[k]), float(g.right[k]), o[3], o[4], bool(g.open_left[k]),
                               bool(g.open_right[k])))
        self.byid = {n[0]: n for n in self.nodes}
        self.ropes = [(float(a), float(b), float(d)) for a, b, d in zip(g.rope_x, g.rope_top, g.rope_bottom)]
        self.topnode = [int(v) for v in g.rope_top_node]
        self.walls = [(w.x1, w.y1, w.y2) for w in g.walls]
        # the facts, plain and with the speed buff
        name = "Haste" if short != "JJ2" else "Nimble Feet"
        self.facts = []
        for act in ((), (name,)):
            f = self.cap.facts(active=act)
            if f is None:
                from capload import ROOT  # noqa: F401
                raise SystemExit("no recorded profile")
            self.facts.append((f.get("us.walk_speed"), f.get("us.climb_speed"), f.get("us.jump_speed")))
        self.force, self.drag, self.grav = 1400.0, 800.0, float(self.cap.facts().get("game.gravity"))
        if short == "JJ2":
            self.speedup = [(d, d + 30.0) for d, u in c.pr.get("1", [])
                            if any(d - .02 < z[1] <= d + 1.6 and -z[2] in (10, 7) for z in c.mpch)]
        else:
            self.speedup = [(d, d + 100.0) for d in c.buff["haste"]]
        # key events (time, key, down) and the pins (casts by the swing rule, buff casts)
        ev = []
        for k in MOVE:
            for a, b in c.pr.get(k, []):
                ev += [(a, k, True), (b, k, False)]
        self.ev = sorted(ev)
        self.shift0 = [a for a, _ in c.pr["shift"]]
        pins = [(t, t + c.swing(t)) for t in self.casts()]
        for k in ATTACK[short][1:]:
            pins += [(a, a + c.swing(a)) for a, b in c.pr.get(k, [])]
        for name, k in (("haste", "1"), ("booster", "2")):
            pins += [(t, t + BUFF_PIN) for t in c.buff[name]]
        pins.sort()
        out = []
        for a, b in pins:
            if out and a < out[-1][1] - 1e-6:
                continue
            out.append((a, b))
        self.pins = out
        self.pin0 = [p[0] for p in out]

    def casts(self):
        """a cast starts when the attack key is down, no swing runs and we are not on a rope (the picture `lag` later);
        a key held through a swing's end casts again then (amend_move_lib.simulate, the rope read with the lag)."""
        c, free, out = self.c, -1e9, []
        for d, u in c.pr.get("space", []):
            t = max(d, free)
            while t <= u and self.place[c.at(t + self.lag + 0.02)] != R:
                out.append(t)
                free = t + c.swing(t)
                t = free
        return out

    def speeds(self, t):
        for a, b in self.speedup:
            if a + 0.3 <= t < b + 0.3:
                return self.facts[1]
        return self.facts[0]

    def pinned(self, t):
        k = bisect.bisect_right(self.pin0, t) - 1
        return k >= 0 and t < self.pins[k][1]


def y_at(nd, x):
    xs, ys = nd[3], nd[4]
    k = min(max(bisect.bisect_right(xs, x) - 1, 0), len(xs) - 2)
    return ys[k] + (ys[k + 1] - ys[k]) * (x - xs[k]) / (xs[k + 1] - xs[k])


class Body:
    __slots__ = ("tr", "lag", "mode", "x", "y", "vx", "vy", "node", "through", "nograb", "held", "k", "t", "jumpq",
                 "sp", "why", "slope", "fresh", "tout", "naive", "skip")

    def __init__(self, tr, lag, slope=True):
        self.tr, self.lag = tr, lag
        self.mode, self.x, self.y, self.vx, self.vy, self.node = A, 0.0, 0.0, 0.0, 0.0, 0
        self.through, self.nograb = 0, -9.0
        self.held, self.k, self.t = set(), 0, None
        self.jumpq, self.fresh, self.tout = None, False, -9.0
        self.why, self.slope, self.naive, self.skip = "", slope, 1e18, None
        self.sp = tr.facts[0]

    def keys_to(self, tk):
        """take the key events up to tk (the keys' clock); a jump key-down counts even if it is up again."""
        ev = self.tr.ev
        while self.k < len(ev) and ev[self.k][0] <= tk:
            tk1, k, d = ev[self.k]
            if self.skip is not None and k == self.skip[0] and self.skip[1] - 1e-6 <= tk1 <= self.skip[2] + 1e-6:
                self.k += 1                                 # this press is kept from the model (a lost key, made up)
                continue
            (self.held.add if d else self.held.discard)(k)
            if d and k == "shift":
                self.jumpq = tk1
            self.k += 1

    def put(self, mode, x, y, vx, vy, node):
        self.mode, self.x, self.y, self.vx, self.vy, self.node, self.through = mode, x, y, vx, vy, node, 0

    def run(self, t0, t1):
        """step from picture time t0 to t1"""
        n = max(1, int(np.ceil((t1 - t0) / 0.0085)))
        h = (t1 - t0) / n
        self.sp = self.tr.speeds(t1 - self.lag)
        for i in range(n):
            t = t0 + (i + 1) * h
            self.keys_to(t - self.lag)
            self.step(t, h, t < self.naive and self.tr.pinned(t - self.lag))

    # ------------------------------------------------------------------ one step
    def step(self, t, h, pin):
        held = self.held
        walk, climb, jump = self.sp
        d = ("right" in held) - ("left" in held)
        press, self.jumpq = self.jumpq, None
        fresh, self.fresh = self.fresh, False
        # a press on the ground is taken unless a swing runs AT THE PRESS (then it is lost, held or not); a key held
        # through a landing jumps again at once
        jumping = press is not None and (
            t >= self.naive or not self.tr.pinned(press) and t - self.tout > TOP_S) or fresh and "shift" in held and not pin
        if self.mode == S:
            if jumping:
                if "down" in held:
                    if self._below():
                        self.why = "drop"
                        self.mode, self.vx, self.through = A, 0.0, self.node
                        self.vy = -(2 * self.tr.grav * DROP_HOP) ** 0.5
                        return self._air(t, h, pin)
                else:
                    self.why = "jump"
                    self.mode, self.vy = A, -jump
                    if d:
                        v = self.vx + AIRK * walk * d
                        self.vx = max(-walk, min(walk, v))
                    self.through = 0
                    return self._air(t, h, pin)
            if not pin and ("up" in held or "down" in held) and self._grab(t):
                return
            self._ground(h, 0 if pin else d, walk)
        elif self.mode == R:
            r = self.tr.ropes[-1 - self.node]
            if press is not None and d and "down" not in held:            # measured: down held refuses the leap, always
                self.why = "leap"
                self.mode, self.vx, self.vy = A, 1.3 * walk * d, -0.5 * jump
                self.nograb, self.through = t + NOGRAB, 0
                return self._air(t, h, pin)
            dx = r[0] - self.x                           # the catch pulls us in over ~2 frames
            self.x += max(-SNAP * h, min(SNAP * h, dx))
            if abs(dx) > SNAP * h:                       # still being pulled in: the flight's fall goes on
                self.y += self.vy * h
                return
            v = ("down" in held) - ("up" in held)
            self.y += v * climb * h
            self.vx, self.vy = 0.0, v * climb
            if self.y <= r[1] + TOP_OUT and v < 0 or self.y <= r[1]:
                top = self.tr.topnode[-1 - self.node]
                if top:
                    nd = self.tr.byid[top]
                    self.mode, self.node, self.vy, self.tout = S, top, 0.0, t
                    self.y = y_at(nd, min(max(self.x, nd[1]), nd[2]))
                else:
                    self.y = r[1]
            elif self.y > r[2] and "down" not in held:           # caught from under its end: pulled up to it
                self.y = max(r[2], self.y - SNAP * h)
            elif self.y > r[2] + 1:
                self.why = "off the rope's end"
                self.mode, self.vy, self.through = A, 0.0, 0
        else:
            self._air(t, h, pin)

    def _below(self):
        for nd in self.tr.nodes:
            if nd[0] != self.node and nd[1] <= self.x <= nd[2] and self.y + 4 < y_at(nd, self.x) < self.y + 600:
                return True
        return False

    def _grab(self, t):
        if t < self.nograb:
            return False
        up = "up" in self.held
        air = self.mode == A
        if air and self.vy < 0 and t < self.naive:                          # measured: a jump's grab waits for the apex
            return False
        reach = GRAB_AIR if air else GRAB_GROUND
        yq = self.y - (5 if air else GRAB_UP) if up else self.y + 5
        for i, (rx, top, bot) in enumerate(self.tr.ropes):
            if abs(rx - self.x) <= reach and top <= yq <= bot:
                if self.mode == S and up and self.y <= top + 6:      # standing at its top: up does nothing
                    continue
                self.mode, self.node, self.vx = R, -1 - i, 0.0
                self.vy = max(0.0, self.vy) if air else 0.0
                if self.y < top:
                    self.y = top + 1
                self.why = "grab"
                return True
        return False

    def _ground(self, h, d, walk):
        tr = self.tr
        v0 = self.vx
        if d:
            if v0 * d > walk:
                v = d * max(walk, v0 * d - tr.drag * h)
            else:
                v = v0 + d * tr.force * h
                if v * d > walk:
                    v = d * walk
        else:
            dec = tr.drag * h
            v = 0.0 if abs(v0) <= dec else v0 - dec * (1 if v0 > 0 else -1)
        self.vx, self.vy = v, 0.0
        nd = tr.byid.get(self.node)
        if nd is None:
            return
        dx = (v0 + v) / 2 * h
        if self.slope and dx:
            a = y_at(nd, min(max(self.x + (2 if dx > 0 else -2), nd[1]), nd[2])) \
                - y_at(nd, min(max(self.x, nd[1]), nd[2]))
            dx /= (1 + (a / 2) ** 2) ** 0.5
        x = self.x + dx
        if x < nd[1] or x > nd[2]:
            right = x > nd[2]
            e = nd[2] if right else nd[1]
            ye = y_at(nd, e)
            for q in tr.nodes:
                if q[0] != nd[0] and q[1] <= x <= q[2] and abs(y_at(q, x) - ye) <= 4:
                    self.node, self.x, self.y = q[0], x, y_at(q, x)
                    return
            if not nd[6 if right else 5]:
                self.x, self.vx = e, 0.0
                return
            self.why = "edge"
            self.mode, self.x, self.y, self.vy, self.through = A, x, ye, 0.0, 0
            return
        self.x, self.y = x, y_at(nd, x)

    def _air(self, t, h, pin):
        tr = self.tr
        if ("up" in self.held or "down" in self.held) and not pin and not (self.through and "down" in self.held) \
                and self._grab(t):
            return
        vy0 = self.vy
        self.vy = min(FALL, vy0 + tr.grav * h)
        nx, ny = self.x + self.vx * h, self.y + (vy0 + self.vy) / 2 * h
        if self.vx:
            lo, hi = min(self.x, nx), max(self.x, nx)
            for wx, w1, w2 in tr.walls:
                if lo <= wx <= hi and self.x != wx and w1 < ny < w2:
                    nx, self.vx = self.x, 0.0
                    break
        if self.vy > 0:
            best = None
            for nd in tr.nodes:
                if nd[1] <= nx <= nd[2] and nd[0] != self.through:
                    ys = y_at(nd, nx)
                    if self.y - 1.0 - abs(nx - self.x) <= ys <= ny and (best is None or ys < best[1]):
                        best = (nd[0], ys)
            if best is not None:
                self.mode, self.node, self.y, self.x = S, best[0], best[1], nx
                self.vx, self.vy, self.through = self.vx * LAND_KEEP, 0.0, 0
                self.why, self.fresh = "landed", True
                return
        self.x, self.y = nx, ny


def clone(b):
    q = Body.__new__(Body)
    for a in Body.__slots__:
        v = getattr(b, a)
        setattr(q, a, set(v) if isinstance(v, set) else v)
    return q


def observe(tr, idx=None, shift=0.0, noise=None, lag=None, spread=0.017, kx=0.25, ky=0.25, limit=8.0, runs=2,
            slope=True, lo=None, hi=None, copies=3,
            naive=None, skip=None, snaps=None):
    """The model along the frames `idx` (all by default) -> dict of arrays per tick: gap (the nearest copy's, px),
    gx, gy (its parts, tracked - predicted), raw (the middle copy's gap), mode (the model's before it is corrected),
    flag (bool), why. `naive` (s): from then on the model believes every key works (no swing holds us, a rope is caught
    on the way up): what the hand INTENDED. `skip` (key, down, up): a press the model is not told of. `snaps` {tick: None}
    is filled with a copy of the middle body after that tick. `noise` (per tick, s): the picture is this much later than the bot thinks."""
    lag = tr.lag if lag is None else lag
    n = tr.n
    idx = np.arange(n) if idx is None else idx
    if lo is not None:
        idx = idx[(tr.T[idx] >= lo) & (tr.T[idx] < hi)]
    m = len(idx)
    T, me, place, node = tr.T, tr.me, tr.place, tr.node
    lags = [lag] if copies == 1 else [lag - spread, lag, lag + spread]
    B = [Body(tr, L, slope) for L in lags]
    mid = len(B) // 2
    for b in B:
        b.naive = 1e18 if naive is None else naive
        b.skip = skip
    gap = np.full(m, np.nan)
    gx, gy, raw = gap.copy(), gap.copy(), gap.copy()
    mode = np.full(m, -1)
    flag = np.zeros(m, bool)
    why = [""] * m
    known, over, lost_t, hist, stood = False, 0, None, [], 0
    tp = None
    for j in range(m):
        i = int(idx[j])
        t = float(T[i]) + (0.0 if noise is None else float(noise[j]))   # when the bot thinks this picture is from
        if tp is not None and t <= tp:
            t = tp + 1e-4
        seen = place[i] >= 0
        x, y, p, nd = me[i, 0], me[i, 1] - tr.off, int(place[i]), int(node[i])
        if seen and p == S:
            stood = nd
        if seen:
            hist.append((t, x, y, p, nd))
            if len(hist) > 8:
                hist.pop(0)
        if known:
            for b in B:
                b.run(tp, t)
            mode[j] = B[mid].mode
            why[j] = B[mid].why
            if seen:
                E = []
                for b in B:
                    ey = y - b.y
                    if b.mode == S and p == S and abs(ey) <= 5:
                        ey = 0.0                                    # both stand: a slope's drawn height is 3-5 px off
                    E.append((max(abs(x - b.x), abs(ey)), x - b.x, ey))
                e = min(E)
                gap[j], gx[j], gy[j], raw[j] = e[0], e[1], e[2], E[mid][0]
                lost_t = None
                over = over + 1 if e[0] > limit else 0
                if over >= runs:
                    flag[j], known, over = True, False, 0
                    hist = hist[-min(len(hist), runs):]             # what is seen since the break
                else:
                    if e[0] <= limit and max(z[0] for z in E) > limit:      # a copy gone astray: seated on the nearest
                        near = E.index(e)
                        for q in range(len(B)):
                            if E[q][0] > limit:
                                L = B[q].lag
                                B[q], E[q] = clone(B[near]), e
                                B[q].lag = L
                    for b, (_, ex, ey) in zip(B, E):
                        b.x += kx * ex
                        if b.mode == A:
                            b.y += ky * ey
                            b.vx += KV * ex
                            if p == S and b.vy > 60 and len(hist) > 1 and hist[-2][3] == S and abs(ey) < 6:
                                b.put(S, b.x, y, b.vx * LAND_KEEP, 0.0, nd)
                        elif b.mode == R:
                            b.y += ky * ey
                            if p == S and abs(ey) < 6 and nd in tr.byid:
                                b.put(S, b.x, y, 0.0, 0.0, nd)
                        elif p == S and b.node != nd and abs(ey) <= 5 and nd in tr.byid:
                            b.node = nd
                        if b.mode == S and b.node in tr.byid:
                            q = tr.byid[b.node]
                            b.x = min(max(b.x, q[1]), q[2])
                            b.y = y_at(q, b.x)
                        elif b.mode == S and p == R and nd < 0:
                            b.put(R, tr.ropes[-1 - nd][0], y, 0.0, 0.0, nd)
            else:
                lost_t = t if lost_t is None else lost_t
                if t - lost_t > HOLE_S:
                    known = False
                    hist = []
        if not known and seen and not flag[j]:
            need = 4
            hh = hist[-need:]
            if len(hh) == need and hh[-1][0] - hh[0][0] < 0.25 and len({z[3] for z in hh[-2:]}) == 1:
                tt = np.array([z[0] for z in hh])
                xx, yy = np.array([z[1] for z in hh]), np.array([z[2] for z in hh])
                tc = tt - tt.mean()
                den = float((tc * tc).sum())
                vx = float((tc * xx).sum() / den)
                vy = float((tc * yy).sum() / den)
                if p == A:
                    vy = min(FALL, vy + tr.grav * float(tt[-1] - tt.mean()))
                for b in B:
                    b.k = bisect.bisect_right(tr.ev, (t - b.lag, "zz", True))
                    b.held = {k for k in MOVE if tr.c.held(t - b.lag, k)}
                    b.jumpq = None
                    if p == S:
                        w = b.sp[0]
                        b.put(S, x, y_at(tr.byid[nd], min(max(x, tr.byid[nd][1]), tr.byid[nd][2])),
                              max(-w, min(w, vx)), 0.0, nd)
                    elif p == R:
                        b.put(R, tr.ropes[-1 - nd][0], y, 0.0, 0.0, nd)
                    else:
                        b.put(A, x, y, vx, vy, nd)
                        if any(a <= t - b.lag and a > t - b.lag - 0.4 and tr.c.held(a, "down")
                               for a, _ in tr.c.pr["shift"][max(0, bisect.bisect_right(tr.shift0, t) - 2):
                                                            bisect.bisect_right(tr.shift0, t)]):
                            b.through = stood                       # dropping through the floor we stood on
                    b.why = "resync"
                known, over = True, 0
        if snaps is not None and j in snaps and known:
            snaps[j] = clone(B[mid])
        tp = t
    return dict(idx=idx, gap=gap, gx=gx, gy=gy, raw=raw, mode=mode, flag=flag, why=why, t=T[idx])
