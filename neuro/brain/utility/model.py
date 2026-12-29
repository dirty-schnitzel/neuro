"""OUR BODY IN THE HUNT (PLAN-movement V8, step MV-3): the body model (nav/body.py) run beside the tracker, one `look` a tick, on the keys the Motor sent.

    m = Model(terrain, registry, acts)      m.look(s, keys)     s: this tick's Situation; keys: our key events since the last one
    m.at(s, log)      our body at the state's time, with the keys of `log` = m.plan(what the Motor has yet to tell): where the mover begins. None: unknown
    m.flag            the two parted on this look: a lost key, an ignored jump, a throw by a mob - an event, no certainty (1 to 2.6 false ones a minute)
    m.lag             the seconds from a key of ours to its effect in the picture

THE KEYS are the walk, up, down and jump keys by role; a cast the keys began (Situation.casts) and a buff's own action pin the body.
A PAUSE (`reset`) let go of them all, on looks we did not see: a key still down in our log comes up at our last look. Its real key-up is always later than that look and
earlier than the next press, so told late it changes nothing.
THE DELAY is the run's own: the median of its last level jumps (body.Delay) from the registry's start value; before the first no flag counts.
HIDDEN: our tag not seen for up to config `hidden_s` with no change of HP, the model's place is ours (`at`); then nobody knows it.
`acts` False (`--body-logs`): the model only logs - `at` is the picture's place and the start delay, a hidden tag is no place, no flag is acted on.
"""
from collections import deque

from ...nav.body import AIR, MOVES, ROPE, STAND, Body, Delay, Follow, KeyLog, motion_of

PLACE = {"stand": STAND, "air": AIR, "rope": ROPE}
KEPT = 1500                     # key events kept (a copy of the last seconds is all that is ever asked for)
JUDGED_S = 1.1                  # a level jump is over this long after its key


class Model:
    def __init__(self, terrain, registry, acts: bool = True, profile=None):
        self.map, self.reg, self.c, self.acts = terrain, registry, terrain.cfg, acts
        self.log = KeyLog()
        self.start = float(registry.get("us.takeoff_lag_s") or 0.0)
        self.follow = Follow(terrain, self.log, motion_of(registry), self.start, self.c)
        self.delay = Delay(self.start, self.c)
        self.looks: deque = deque(maxlen=90)
        self.value = round(self.start, 4)   # the delay, for the log
        self.jumps: list = []               # our jump keys whose take-off is not judged yet
        self.last = None                    # what the last look said (body.Seen)
        self.flag, self.flags, self.said = False, 0, 0          # `said`: all of them, before the delay is known too
        self.hp = None
        self.facts = -1                     # the registry's count of changes when our speeds were read
        self.set_profile(profile)

    def set_profile(self, profile) -> None:
        """Which key is which: the walk, up and down keys their own names, the jump key's the profile's; the buffs' actions."""
        self.role = {k: k for k in MOVES if k != "jump"}
        jump = (profile.roles() if profile is not None else {}).get("jump") or self.reg.get("key.role.jump")
        if jump:
            self.role[jump] = "jump"
        self.busy = {} if profile is None else {
            k.key: float(self.reg.get(f"skill.{k.name}.action_s") or 0.0) for k in profile.skills if k.key and k.use in ("buff", "hide")}

    @property
    def lag(self) -> float:
        return self.delay.value if self.acts else self.start

    # ---- once a tick --------------------------------------------------------------------------------------------------
    def look(self, s, keys) -> None:
        f, n = self.follow, self.reg.changes
        if n != self.facts:                     # (a fact changed: is it one of ours?)
            self.facts, now = n, motion_of(self.reg)
            if now != f.motion:
                f.set(motion=now)
        for e in keys or ():
            role = self.role.get(e["key"])
            if role is not None:
                self.log.key(e["t"], role, e["down"])
                if role == "jump" and e["down"]:
                    self.jumps.append(e["t"])
            elif e["down"] and self.busy.get(e["key"]) and self.log.swing(e["t"]) is None:
                self.log.hold(e["t"], e["t"] + self.busy[e["key"]])
        if s.place != "rope" and s.f.swing_s:
            for when, _, _ in s.casts:
                self.log.hold(when, when + s.f.swing_s)
        if len(self.log.ev) > KEPT:
            self._trim()
        if s.hp is not None:
            if self.hp is not None and s.hp != self.hp:
                f.hurt()
            self.hp = s.hp
        place = PLACE.get(s.place, AIR)
        seen = s.seen and s.x is not None
        self.last = f.look(s.t, (s.x, s.y) if seen else None, place, int(s.node) if place != AIR else 0)
        self.said += self.last.flag
        self.flag = self.last.flag and self.delay.n > 0
        self.flags += self.flag
        if seen:
            self.looks.append((s.t, s.x, s.y, place, int(s.node) if place != AIR else 0))
        while self.jumps and s.t >= self.jumps[0] + JUDGED_S:
            k = self.jumps.pop(0)
            if self.delay.jump(k, [q for q in self.looks if q[0] >= k - 0.1]) is not None:
                f.set(lag=self.delay.value)
                self.value = round(self.delay.value, 4)

    def reset(self) -> None:
        """After a pause: nothing is known of where we are, no key of ours is down; what the run has measured stays."""
        for k in self.log.at(self.follow.t):
            self.log.key(self.follow.t, k, False)
        self.follow.copies, self.follow.hidden, self.follow.over = [], None, 0
        self.follow.old.clear()
        self.looks.clear()
        self.jumps, self.flag, self.last = [], False, None

    def forget(self) -> None:
        """The two have parted and nothing says so (mover.py, REFUSED AGAIN AND AGAIN): our body is taken from the picture again, its keys from our log."""
        self.follow.forget()

    def _trim(self) -> None:
        del self.log.ev[:-300]
        for v in self.log.by.values():
            del v[:-200]
        del self.log.holds[:-50]

    # ---- asked by the mover -------------------------------------------------------------------------------------------
    def plan(self, ahead, s=None, more=()) -> KeyLog:
        """Our keys with the ones the brain has not been told of (`Motor.planned`) and `more`; the swing the Motor has planned."""
        holds = ()
        if s is not None and s.f.swing_s and s.swing_until > s.t:
            holds = ((s.swing_until - s.f.swing_s, s.swing_until),)
        return self.log.plan([e for e in (*ahead, *more) if e[1] in MOVES], holds)

    def at(self, s, log) -> Body | None:
        f = self.follow
        if self.acts and f.copies and (s.seen or f.where() is not None):
            return f.copies[1].clone(log)
        if not s.seen or s.x is None:
            return None
        b, place = Body(self.map, log, f.motion, self.lag, self.c), PLACE.get(s.place, AIR)
        b.sync(s.t)
        w = f.motion.walk
        vx = max(-w, min(w, s.vx))
        if place == STAND and int(s.node) in self.map.floors:
            n = int(s.node)
            q = self.map.floors[n]
            b.put(STAND, min(max(s.x, q.left), q.right), 0.0, vx, node=n)
            b.y = q.y(b.x)
        elif place == ROPE and int(s.node) < 0:
            r = self.map.ropes[-1 - int(s.node)]
            b.put(ROPE, r.x, min(max(s.y - self.c.feet_px, r.top + 1.0), r.bottom), node=int(s.node))
        else:
            b.put(AIR, s.x, s.y - self.c.feet_px, vx, min(self.c.fall_cap, s.vy))
        return b

    @property
    def hidden(self) -> float:
        """How long our tag has not been seen, s."""
        f = self.follow
        return 0.0 if f.hidden is None else f.t - f.hidden

    def terms(self) -> dict:
        q, w = self.last, self.follow.where()
        return {"at": None if w is None else [round(w.x, 1), round(w.y, 1), w.place, w.node], "gap": None if q is None or q.gap is None else round(q.gap, 1), "flag": self.flag,
                "flags": self.flags, "lag": self.value, "jumps": self.delay.n, "hidden": round(self.hidden, 2)}
