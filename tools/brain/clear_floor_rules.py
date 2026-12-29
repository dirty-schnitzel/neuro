"""THE RULES for clear_floor_model.py: each a subclass of the brain's Where. RULES: name -> (the class, likeness in this choice, config values changed)."""
import math

import numpy as np
from neuro.brain.utility.mover import TOL
from neuro.brain.utility.where import Pick, Where

INF = math.inf


class Fenced(Where):
    """The brain's own choice among the places `fence` names; when that leaves nothing, its own choice without a fence (as the other session's scripts do it)."""

    def fence(self, s, here):
        raise NotImplementedError

    def choose(self, s, mobs, cycle, delay, casts_of=None):
        places = self.fence(s, None if s.place == "rope" else self.P.ground_of(s.floor))
        if places is None:
            return super().choose(s, mobs, cycle, delay, casts_of)
        was, self.home_places = self.home_places, places
        try:
            got = super().choose(s, mobs, cycle, delay, casts_of)
        finally:
            self.home_places = was
        if (got is None and not self.stay) or (got is not None and got.tier == "back"):
            got = super().choose(s, mobs, cycle, delay, casts_of)
        return got


class Ring(Fenced):
    """likeness_swamp/drive_loop.py's: only our own ground or the next one of the user's ring."""
    NODES = (17, 50, 47, 43, 37, 96)
    at_ring = None

    def fence(self, s, here):
        P = self.P
        ring = [P.ground_of(n) for n in self.NODES]
        if here in ring:
            self.at_ring = here
        return None if self.at_ring is None else np.isin(P.ground, [self.at_ring, ring[(ring.index(self.at_ring) + 1) % 6]])


class Finish(Fenced):
    """likeness_swamp/drive_test.py's: our own ground only while a live mob is known there, seen in the last 15 s."""
    KNOWN_S = 15.0

    def fence(self, s, here):
        P = self.P
        known = here is not None and any(m.place is not None and int(P.ground[m.place]) == here and s.t - m.t <= self.KNOWN_S for i, m in self.known.items() if i not in self.dying)
        return P.ground == here if known else None


OPEN = frozenset({-1})                 # "the list is open", and no ground of the map counts as just left


class All(Where):
    """(f): the unseen places always in the list, at today's place values and habit; a seen place by its seen mobs."""

    def _just_left(self, t, here, seen, struck):
        return OPEN if seen.any() else frozenset()


class Thin(Where):
    """(c): the list is opened when today's own answer is another ground on which one mob at most is known (seen, or remembered there). It stays open on the way to a place chosen for what is
    believed there, as (b)'s does."""
    MOST = 1
    opens = False

    def _just_left(self, t, here, seen, struck):
        return OPEN if self.opens and seen.any() else frozenset()

    def thin(self, p, s, mobs):
        return p is not None and p.tier == "seen" and not p.own and not self.stay and self.known_on(int(self.P.ground[p.place])) <= self.MOST and not any(m.hit for m in mobs)

    def known_on(self, g):
        return sum(1 for m in self.known.values() if m.place is not None and int(self.P.ground[m.place]) == g and not self.stale(m))

    def stale(self, m):
        return False

    def choose(self, s, mobs, cycle, delay, casts_of=None):
        here = None if s.place == "rope" else self.P.ground_of(s.floor)
        if self.opens and (self.goal is None or self.goal in self.gave_up or int(self.P.ground[self.goal]) == here):
            self.opens = False
        if self.opens:                          # on the way to a believed place: asked with the list open
            got = super().choose(s, mobs, cycle, delay, casts_of)
            self.opens = got is not None and got.tier == "believed"
            return got
        kept = self.goal, self.goal_for, self.goal_x, self.margin_s, self.hz.rng.getstate()
        got = super().choose(s, mobs, cycle, delay, casts_of)
        if here is None or not self.thin(got, s, mobs):
            return got
        self.goal, self.goal_for, self.goal_x, self.margin_s = kept[:4]
        self.hz.rng.setstate(kept[4])
        self.opens = True
        got = super().choose(s, mobs, cycle, delay, casts_of)
        self.opens = got is not None and got.tier == "believed"
        return got


class Both(Thin):
    """(b) or (c): (b)'s own opening, else (c)'s."""

    def _just_left(self, t, here, seen, struck):
        return super()._just_left(t, here, seen, struck) or Where._just_left(self, t, here, seen, struck)


class Floor(Where):
    """(d): a FLOOR's worth. The candidates are the grounds. N of a ground = the counted mobs in view that can be shot from it + what is believed at its places out of view (a mob in view counted
    once); Gain = their EXP; Time = the way to its first place + the hands + every one's casts + the walk along the ground to the farthest place that holds something (each stretch of it by the
    chance that there is a mob on it or beyond, Poisson). The habit's five terms by ground. The place in it = today's, by today's V and habit."""
    BELIEVED = True                         # unseen grounds in the list beside seen ones; False (e): only when nothing is seen
    TRUE = False                            # (the ceiling: what really stands at each place out of view, instead of the belief; clear_floor_model.py gives `world`)
    WALK = True
    NEXT = False                            # the best ground after it counted too (one step further)
    w_way = w_seen = w_num = 1.0            # the habit's terms, times

    PLACE = False                           # the candidates are the places, as today's: (f), and with NEXT (f) and one step further

    def between(self):
        """The seconds from each place's middle to each other place's nearest standing point; made once for the links in force."""
        table = self.ways.table
        if getattr(self, "_between", (None,))[0] is not table or len(self._between[1]) != len(self.P):
            P = self.P
            mid = self._middle(np.abs(P.px - (P.lo + P.hi)[P.point_place] / 2))
            self._between = table, np.array([self._least(self.ways.secs(int(P.point_node[m]), float(P.px[m]), self.model.lag)) for m in mid])
        return self._between[1]

    def truth(self, s):
        w, P = self.world, self.P
        b, bg, shown = np.zeros(len(P)), np.zeros(len(P)), {id(m) for m, _, _ in s.rows}
        for m in w.mobs.values():
            if m.died == INF and id(m) not in shown:
                k = P.at(m.node, w.x(m, w.t))
                if k is not None:
                    b[k] += 1.0
                    bg[k] += self.pays(m.kind.id)
        return b, bg

    def choose(self, s, mobs, cycle, delay, casts_of=None):
        P, st, t = self.P, self.st, s.t
        self.rows, self.stay, self.opened = [], False, None
        if s.view is None or s.x is None:
            return None
        rope = s.place == "rope"
        node, pos = (s.node, s.y) if rope else (s.floor, s.x if s.x_cast is None else s.x_cast)
        here = None if rope else P.ground_of(node)
        if not rope and here is None:
            return None
        n, was = len(P), self.goal
        secs = self.ways.secs(int(node), float(pos), self.model.lag)
        allowed = self.home_places[P.point_place] & np.isfinite(secs)
        self.gave_up = {k: v for k, v in self.gave_up.items() if t - v < self.cfg.where_barren_s}
        if self.gave_up:
            allowed &= ~np.isin(P.point_place, list(self.gave_up))
        far_off = np.ones(len(P.px), bool)
        if here is not None:
            far_off = (P.point_node != node) | (np.minimum(np.abs(P.px - pos), np.abs(P.px - s.x)) > TOL + 2.0)
        i = np.array([m.i for m in mobs], np.int64)
        can = P.shots(s.f, s.mob_x[i], s.mob_y[i], s.mob_body[i]) if len(i) else np.zeros((len(P.px), 0), bool)
        can &= (far_off & np.isfinite(secs))[:, None]
        self.barren = {k: v for k, v in self.barren.items() if t - v < self.cfg.where_barren_s}
        for j, m in enumerate(mobs):
            for (mid, k) in self.barren:
                if mid == int(s.mob_id[m.i]):
                    can[P.point_place == k, j] = False
        if here is not None:
            mine = P.ground[P.point_place] == here
            if any(m.hit and can[mine, j].any() for j, m in enumerate(mobs)):
                self.stay = True
                allowed = allowed & mine
        can &= allowed[:, None]
        exp = np.array([self.pays(int(s.mob_kind[j])) for j in i])
        cost = np.array([m.casts for m in mobs], float) * cycle
        at = self._any(can) if len(i) else np.zeros((n, 0), bool)                  # (places, mobs)
        seen = at.sum(axis=1).astype(float)
        way_s = self._least(np.where(can.any(axis=1), secs, INF)) if len(i) else np.full(n, INF)
        to = self._middle(np.abs(P.px - (P.lo + P.hi)[P.point_place] / 2) + np.where(allowed, 0.0, INF))
        far = np.where(to >= 0, secs[to], INF)
        b, bg = self._believed(t, far) if not self.TRUE else self.truth(s)
        shown = {int(x) for x in s.mob_id[s.mob_live]}
        for mid in shown if not self.TRUE else ():            # (a mob in view on a place that still counts as out of view)
            m = self.known.get(mid)
            if m is not None and m.place is not None and b[m.place] > 0:
                less = min(1.0, b[m.place])
                bg[m.place] -= bg[m.place] * less / b[m.place]
                b[m.place] -= less
        if not self.TRUE:                       # ... and one the picture has just lost, on a place that does not count as out of view yet
            for mid, m in self.known.items():
                if mid not in shown and m.place is not None and not self.away[m.place] and t - m.t <= self.cfg.where_walk_s:
                    b[m.place] += 1.0
                    bg[m.place] += self.pays(m.kind)
        b, bg = np.where(np.isfinite(far), b, 0.0), np.where(np.isfinite(far), bg, 0.0)
        if self.stay:
            b[:], bg[:] = 0.0, 0.0
        per = 2.0 if casts_of is None else float(np.mean([casts_of(int(k)) or 2.0 for k in self.sp_kind]))
        G = P.ground
        grounds = [g for g in range(len(P.grounds)) if (seen[G == g] > 0).any() or (b[G == g] > 0).any()]
        if (seen > 0).any() and not self.BELIEVED:
            grounds = [g for g in grounds if (seen[G == g] > 0).any()]
        if not grounds:
            self.goal, self.goal_for = None, set()
            return super().choose(s, mobs, cycle, delay, casts_of) if rope else None
        h, walk = st["habit_s"], float(self.ways.net.motion.walk)
        by = "where" if "where" in self.style.choice else "combat"
        tau, kappa = self.style.tau(by, s.rho), self.L * self.style.kappa(by)
        R = []
        for k in np.flatnonzero((seen > 0) | (b > 0)).tolist() if self.PLACE else ():             # (every place by itself: today's value)
            hit = seen[k] > 0
            if np.isfinite(way_s[k] if hit else far[k]) and (hit or self.BELIEVED or not (seen > 0).any()):
                R.append((int(G[k]), k, int(seen[k]), 0.0 if hit else float(b[k]), float(at[k] @ exp) if hit else float(bg[k]), float(way_s[k] if hit else far[k]),
                          float(at[k] @ cost) if hit else float(b[k]) * per * cycle, float(seen[k] if hit else b[k])))
        for g in grounds if not self.PLACE else ():
            ks = np.flatnonzero(G == g)
            ps = P.point_place
            on = can[np.isin(ps, ks)].any(axis=0) if len(i) else np.zeros(0, bool)
            ns, nb = int(on.sum()), float(b[ks].sum())
            way = np.where(seen[ks] > 0, way_s[ks], np.where(b[ks] > 0, far[ks], INF))
            # the first place: today's value and habit among this ground's places
            gp = np.where(seen[ks] > 0, at[ks] @ exp if len(i) else 0.0, bg[ks])
            cp = np.where(seen[ks] > 0, at[ks] @ cost if len(i) else 0.0, b[ks] * per * cycle)
            cnt = np.where(seen[ks] > 0, seen[ks], np.maximum(b[ks], 2.0 ** -4))
            with np.errstate(invalid="ignore"):
                up = (gp - s.rho * (way + cp)) / tau + kappa * (-way + h["seen"] * (seen[ks] > 0) + h["number"] * np.log2(np.maximum(cnt, 1e-9)))
            up[~np.isfinite(way)] = -INF
            if ns and not self.BELIEVED:
                up[seen[ks] == 0] = -INF
            if not np.isfinite(up).any():
                continue
            j = int(np.argmax(up))
            if was is not None and was in ks and np.isfinite(up[list(ks).index(was)]) and up[list(ks).index(was)] >= up[j] - self.margin_u:
                j = list(ks).index(was)
            k = int(ks[j])
            hold = b[ks].copy()                 # what each place holds, for the walk along the ground
            if len(i):
                for q in np.flatnonzero(on):
                    m = self.known.get(int(s.mob_id[i[q]]))
                    p = None if m is None else m.place
                    hold[list(ks).index(p) if p in ks else j] += 1.0
            along = 0.0
            if self.WALK:
                w = (P.hi - P.lo)[ks] / walk
                for rng in (range(len(ks) - 1, j, -1), range(0, j)):
                    beyond = 0.0
                    for q in rng:
                        beyond += hold[q]
                        along += (1.0 - np.exp(-beyond)) * w[q]
            N = ns + nb
            R.append((g, k, ns, nb, float((exp[on].sum() if ns else 0.0) + bg[ks].sum()), float(way[j]), float((cost[on].sum() if ns else 0.0) + nb * per * cycle + along), N))
        if not R:
            self.goal, self.goal_for = None, set()
            return None
        gain, way, clear, N = (np.array([r[q] for r in R], float) for q in (4, 5, 6, 7))
        time = way + delay + clear
        price = min(s.rho, float((gain / time).max()))
        V = gain - price * time
        if self.NEXT:                           # and the best place after it: what is worth going on to from there, the mobs shot from the first one not counted again
            D, V1 = self.between(), V
            V = V1.copy()
            for q, r in enumerate(R):
                best = 0.0
                for z in R:
                    if z[1] != r[1] and (self.PLACE or z[0] != r[0]) and np.isfinite(D[r[1], z[1]]):
                        g2, c2 = z[4], z[6]
                        if z[2] and r[2] and self.PLACE:
                            both = at[r[1]] & at[z[1]]
                            g2, c2 = g2 - float(exp[both].sum()), c2 - float(cost[both].sum())
                        best = max(best, g2 - price * (D[r[1], z[1]] + delay + c2))
                V[q] += best
        ns = np.array([r[2] for r in R])
        side = np.sign(np.array([(P.lo[r[1]] + P.hi[r[1]]) / 2 for r in R]) - s.x)
        cast = np.array([self.cast_t[r[1]] if self.PLACE else self.cast_t[G == r[0]].max() for r in R])
        habit = (-way * self.w_way + self.w_seen * h["seen"] * (ns > 0) + self.w_num * h["number"] * np.log2(np.maximum(N, 2.0 ** -4)) + h["onward"] * (side * self.dir > 0) + h["fresh"] * (t - cast < st["fresh_s"]))
        u = V / tau + kappa * habit
        top, a = float(u.max()), int(np.argmax(u))
        self.margin_u = self.margin_s * (price / tau + kappa) if self.L > 0 else 0.0
        kept = [q for q, r in enumerate(R) if was is not None and (r[1] == was if self.PLACE else r[0] == int(G[was]))]
        if kept and u[kept[0]] >= top - self.margin_u:
            a = kept[0]
        else:
            self.margin_s = self.hz.between(*st["margin_s"]) if self.L > 0 else 0.0
            self.margin_u = self.margin_s * (price / tau + kappa)
            near = np.flatnonzero(u >= top - self.margin_u)
            if len(near) > 1:
                a = int(near[self.hz.rng.randrange(len(near))])
        g, place = R[a][0], R[a][1]
        self.goal = place
        self.goal_for = {int(s.mob_id[i[q]]) for q in range(len(i)) if at[place, q]}
        if seen[place] > 0:
            q = np.flatnonzero((P.point_place == place) & can.any(axis=1))
            p, tier = int(q[np.argmin(secs[q])]), "seen"
        else:
            p, tier = int(to[place]), "believed"
        self.goal_x = float(P.px[p])
        self.last = {"R": R, "u": u.tolist()}
        return Pick(place, int(P.point_node[p]), float(P.px[p]), tier, here is not None and int(G[place]) == here, float(secs[p]), float(gain[a]), float(V[a]), P.name(place), float(clear[a]), None)


def kind(base, **k):
    return type(base.__name__, (base,), k)


ON = {"utility.where_just_left": True}
RULES = {"today": (Where, 1.0, {}), "left": (Where, 1.0, ON), "path0": (Where, 0.0, {}), "ring": (Ring, 1.0, {}), "finish": (Finish, 1.0, {}),
         "thin": (Thin, 1.0, ON), "thin2": (kind(Thin, MOST=2), 1.0, ON), "left+thin": (Both, 1.0, ON), "away": (kind(Thin, MOST=99), 1.0, ON), "all": (All, 1.0, ON),
         "floor": (Floor, 1.0, {}), "floor-seen": (kind(Floor, BELIEVED=False), 1.0, {}), "floor-nowalk": (kind(Floor, WALK=False), 1.0, {}), "floor-next": (kind(Floor, NEXT=True), 1.0, {}), "floor-L0": (Floor, 0.0, {}),
         "floor-true": (kind(Floor, TRUE=True), 1.0, {}), "floor-next-true": (kind(Floor, TRUE=True, NEXT=True), 1.0, {}), "place": (kind(Floor, PLACE=True), 1.0, {}), "next": (kind(Floor, PLACE=True, NEXT=True), 1.0, {}),
         "next-true": (kind(Floor, PLACE=True, NEXT=True, TRUE=True), 1.0, {}), "place-true": (kind(Floor, PLACE=True, TRUE=True), 1.0, {}), "next-seen": (kind(Floor, PLACE=True, NEXT=True, BELIEVED=False), 1.0, {}),
         "floor-next-seen": (kind(Floor, NEXT=True, BELIEVED=False), 1.0, {}),
         "L.5": (Where, 0.5, {}), "L2": (Where, 2.0, {}), "left-L.5": (Where, 0.5, ON), "left-L2": (Where, 2.0, ON), "floor-next-L.5": (kind(Floor, NEXT=True), 0.5, {}), "floor-next-L2": (kind(Floor, NEXT=True), 2.0, {}),
         # as built in where.py (round 3 and idea 14; a side that has the switches)
         "built one": (Where, 1.0, {"utility.where_one_list": True}), "built thin": (Where, 1.0, {"utility.where_thin": True}), "built left": (Where, 1.0, ON)}
