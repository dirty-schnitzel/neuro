"""NOTHING TO SHOOT: what `linger` does (PLAN-movement V6; step MV-4, part d). On its marks with nothing on them the user first moves, then stops: legs of about a third of
the reach that turn well inside the platform, a change to the other marked platform about five times a minute, mostly short stands. So the acts are DRAWN ONE AFTER ANOTHER
from the user's own (the style's `idle`, tools/brain/idle_fit.py): the next one by the act before it, its length from their instances.

    pace     a leg on our own floor, walking or in running hops. Its length in reaches. After another leg it turns round; else it goes toward the floor's middle as often as
             theirs; it ends `to_end` reaches before the floor's end at the latest, and with no room for one on either side we stand.
    change   to the nearest other marked ground, by the mover like any way (Where.change; only on marks, and only when there is one)
    stand    no key, for as long as one of theirs. Never twice running.
A long wait of the user's hangs on a rope: that is a rest, the Rest goal's, and no act here.
THE ANSWER to something to do (a shot, a place worth going to) comes `answer_s` after it came on offer, drawn from the user's; till then the act goes on (`holds`) - when
there has been nothing for `EMPTY_S`: the user's delays are from such stretches, and a look or two between two shots is none.
ON THE MARKS ONLY (Combat asks): roaming, the user waits under 1 % of the time. A new stretch begins with `reset`. At likeness 0, with humanizing off or a style without `idle` we stand; between, an act is the user's with the dial's chance, else a stand.

    i = Idle(style, hz, likeness)
    i.step(s, other, hop_ok) -> ("stand", None) / ("walk", side) / ("hop", side) / ("go", the Pick)     one look with the body free
    i.holds(t, offered)      is what came on offer not answered yet;   i.arrived()  the change's way is over
"""
EMPTY_S = 0.5                   # s with nothing to do from which on it is an empty stretch
LEFT_PX = 6.0                   # a leg is over this near its end
LEAST_R = 0.075                 # reaches: with less room than this there is no leg that way
HOP_SHARE = 0.6                 # a hop is made while this much of one is left of the leg, and all of it fits in before the floor's end


class Idle:
    def __init__(self, style, hz, likeness: float):
        self.st, self.hz, self.L = (style.combat or {}).get("idle"), hz, likeness
        self.reset()

    def reset(self) -> None:
        self.before, self.act, self.side, self.pick, self.answer, self.since = "start", None, 0, None, None, None

    @property
    def on(self) -> bool:
        return bool(self.st) and self.L > 0 and self.hz.jitter > 0

    def _one(self, rows, weight):
        u = self.hz.rng.random() * sum(map(weight, rows))
        for r in rows:
            u -= weight(r)
            if u < 0:
                return r
        return rows[-1]

    def _room(self, s) -> dict:
        """How far a leg may go to each side, px."""
        end = self.st["to_end"] * s.f.reach
        return {-1: s.x - s.floor_lo - end, 1: s.floor_hi - s.x - end}

    def begin(self, what: str, s, other) -> bool:
        """An act of this kind from here; False: there is none."""
        if what == "change":
            self.pick = other()
            if self.pick is None:
                return False
            self.act = {"do": what}
        elif what == "pace":
            if s.floor_lo is None or not s.f.walk_speed:
                return False
            R, room = s.f.reach, self._room(s)
            mid = 1 if s.x < (s.floor_lo + s.floor_hi) / 2 else -1
            side = -self.side if self.before == "pace" and self.side else mid if self.hz.rng.random() < self.st["middle"] else -mid
            if room[side] < LEAST_R * R:
                side = -side
            if room[side] < LEAST_R * R:
                return False
            how, length, _ = self._one(self.st["legs"], lambda r: r[2])
            px = min(length * R, room[side])
            self.side, self.act = side, {"do": what, "x": s.x + side * px, "hops": how == "hops", "until": s.t + 1.5 * px / s.f.walk_speed + 1.0}
        else:
            self.act = {"do": "stand", "until": s.t + self._one(self.st["stands"], lambda r: r[1])[0]}
        return True

    def _next(self, s, other) -> None:
        n = dict(self.st["next"][self.before])
        while n:
            what = self._one(list(n), n.get) if self.hz.rng.random() < self.L else "stand"
            if self.begin(what, s, other):
                return
            n.pop(what, None)
        self.begin("stand", s, other)

    def _over(self) -> None:
        self.before, self.act, self.pick = self.act["do"], None, None

    def arrived(self) -> None:
        if self.pick is not None:
            self._over()

    def step(self, s, other, hop_ok) -> tuple:
        if not self.on:
            return "stand", None
        if self.since is None:
            self.since = s.t
        for _ in range(2):
            if self.act is None:
                self._next(s, other)
            a = self.act
            if a["do"] == "change":
                return "go", self.pick
            if a["do"] == "stand":
                if s.t < a["until"]:
                    return "stand", None
            else:
                left = (a["x"] - s.x) * self.side
                if left > LEFT_PX and s.t < a["until"]:
                    hop = a["hops"] and s.f.hop_px and left >= HOP_SHARE * s.f.hop_px and self._room(s)[self.side] >= s.f.hop_px and hop_ok(self.side)
                    return "hop" if hop else "walk", self.side
            self._over()
        return "stand", None

    def holds(self, t: float, offered: bool) -> bool:
        if not offered or self.act is None or not self.on or self.since is None or t - self.since < EMPTY_S and self.answer is None:
            self.answer = None
            return False
        if self.answer is None:
            v = self.st["answer_s"]
            self.answer = t + self.L * v[self.hz.rng.randrange(len(v))]
        return t < self.answer
