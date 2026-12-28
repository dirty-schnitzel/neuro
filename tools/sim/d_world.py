"""Letter d: w_world.py's world with what a player looks for: `Play(setup).reset(seed)`; the rules of w_world.World stay, by a subclass (that file is not touched).

ADDED, each with its source
  damage      every star draws its number: the clean normal numbers of the character's own recordings on that kind (n/stars.csv), or, for a kind they never hit 30 times, an even draw
              between the least and the most of his best known kind, corrected by 100 / (100 + PDDamage); a critical (his own share) = x 1.21. The mob dies when the sum has reached
              its HP, at the SECOND star's number. No star misses (N: none of 7,180). HP of a mob = the client's maxHP.
  the lines   the first star lands a(swing) + 1.3 ms a px after the key, a = 0.42 s at a swing of 0.6 s, + 0.4 x (swing - 0.6): d_flight.py (w_world has 0.57 x swing = 0.34 s)
  hops        a kind with a `jump` picture: on 25 % of its decisions after a walk, 78 px high, 0.56 s, at its walking speed; hit in the air it hangs there while it is held, then falls;
              killed in the air it stays there (seen on K1, casts 0 and 131)
  the punch   a cast from the ground with a live mob's middle -11..87 px in front and its body at our height: no star, no MP, one number 0.36 s after the key (F3)
  buffs       track/facts.Buffs, as the simulator of before did it: the action holds the body, the MP / HP step 0.10-0.29 s after the key; cooldowns from the client; Recovery's HP in six steps
  the plain throw   role `basic`: one star, no MP
  HP and MP   the recordings' own maxima; the potions' amounts seen on them; at HP 0 he lies dead 5 s and is put back on the start floor with everything full
MADE UP: the punch's damage (0.5 of a star), the plain throw's (0.6 of a star), a hit on us (w_world's 1.15 x PADamage), death's 5 s.
Left out: Dark Sight, HP / MP coming back by themselves, loot, levels, the slide on steep slopes, other players."""
import csv
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w_world as W  # noqa: E402
from w_world import AIR, ASSETS, COME, DYING, HELD, HELD_S, INF, KNOCK_PX, KNOCK_S, ROPE, SLIDE, STAND, WALK  # noqa: E402
from neuro import profile  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.nav.body import motion_of  # noqa: E402
from neuro.track import facts as F  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan")
MAPS = {"L1": 10003061, "AT4": 10005063, "HHG2": 10001011}
WHO = {"Beeperz": dict(caps=("REF", "K1", "K4"), crit=0.070, hp=1232, mp=1021, potion={"hp": 160, "mp": 150, "mp:2": 200}),
       "Neuralz": dict(caps=("N5",), crit=0.043, hp=532, mp=431, potion={"hp": 100, "mp": 200}),
       "JenkinsJob2": dict(caps=("JJ2",), crit=0.050, hp=510, mp=414, potion={"hp": 100, "mp": 200})}
HOP = 6
HOP_V, HOP_S, HOP_P = 555.0, 0.562, 0.25
HOP_G = 2 * HOP_V / HOP_S
STAR2_S, PUNCH, PUNCH_S, CRIT = 0.12, (-11.0, 87.0), 0.36, 1.21
FADE_S, DEAD_S = 0.82, 5.0


def line(swing: float) -> float:
    """Key -> the first star on a mob at 0 px."""
    return 0.42 + 0.4 * (swing - 0.6)


class Stars:
    """The numbers of one character's stars, by kind."""

    def __init__(self, who: str, kinds: dict):
        w, seen = WHO[who], {}
        with open(OUT / "n" / "stars.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["capture"] in w["caps"] and r["clean"] == "1" and r["critical"] == "0" and r["miss"] == "0":
                    seen.setdefault(r["kind"], []).append(int(r["number"]))
        self.crit, self.by, self.how = w["crit"], {}, {}
        info = {json.loads(p.read_text(encoding="utf-8")).get("name"): p for p in (ASSETS / "mobs").glob("*/mob.json")}
        pdd = lambda p: float(json.loads(p.read_text(encoding="utf-8"))["info"].get("PDDamage") or 0)  # noqa: E731
        ref = max((k for k in seen if k in info), key=lambda k: len(seen[k]))
        v = sorted(seen[ref])
        lo, hi = v[len(v) // 200], v[-1 - len(v) // 200]
        for k in kinds:
            m = json.loads((ASSETS / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
            q = seen.get(m["name"], [])
            c = (100 + pdd(info[ref])) / (100 + float(m["info"].get("PDDamage") or 0))
            self.by[k] = q if len(q) >= 30 else (lo * c, hi * c)
            self.how[m["name"]] = f"{len(q)} numbers of his own" if len(q) >= 30 else f"{lo * c:.0f}-{hi * c:.0f}, from {ref} by the defence"

    def draw(self, kind: int, r: random.Random, part: float = 1.0) -> tuple:
        q = self.by[kind]
        v = r.choice(q) if isinstance(q, list) else r.uniform(*q)
        crit = r.random() < self.crit
        return max(1, round(v * part * (CRIT if crit else 1.0))), crit


class PlaySetup(W.Setup):
    def __init__(self, who: str, map_id: int):
        super().__init__(who, map_id)
        self.who, self.map_id = who, map_id
        self.prof, self.reg = profile.load(who), F.base(Config())
        F.add_profile(self.reg, self.prof)
        from neuro.gamedata import load_skills
        self.skills = load_skills()
        self.stars = Stars(who, self.kinds)
        self.hops, self.maxhp, self.head = {}, {}, {}
        for k in self.kinds:
            m = json.loads((ASSETS / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
            self.head[k] = -next((f["head"][1] for a in ("stand", "move", "fly") for f in m["frames"].get(a, []) if f.get("head")), -45)
            self.hops[k], self.maxhp[k] = bool(m["frames"].get("jump")), int(m["info"]["maxHP"])
        self.fast *= 1.35                                                       # (Haste: the greatest speeds there are)
        from neuro.motor.gestures import roles_of
        self.roles = roles_of(self.prof)


class Play(W.World):
    """`numbers` = [(t, x, y the head's height, value or -1 = MISS, "red" | "cri" | "violet", which)], `shots` = the throws in the air, `puffs` = the hits' pictures, `acts` = what our
    body is seen doing: read (and never written) by d_draw."""

    def reset(self, seed: int) -> "Play":
        s, w = self.s, WHO[self.s.who]
        self.HP, self.MP = w["hp"], w["mp"]
        s.reg = F.base(Config())
        F.add_profile(s.reg, s.prof)
        self.buffs = F.Buffs(s.reg, s.prof, s.skills)
        self.numbers, self.shots, self.puffs, self.acts = [], [], [], []
        self.born, self.hung, self.meter, self.cool = {}, {}, {}, {}
        self.dead, self.plain, self.msg = None, False, ("", -9.0)
        self.damage = random.Random(seed * 7919 + 1)
        self._now()
        super().reset(seed)
        self.swing_until = -INF
        for m in self.mobs.values():
            self.born[m.id] = -9.0
        return self

    def _now(self) -> None:
        """The facts as they are with the buffs running."""
        s = self.s
        s.motion, s.swing = motion_of(s.reg), float(s.reg["us.swing_s"])
        s.flight = (line(s.swing) / s.swing, 0.0013)
        if hasattr(self, "body"):
            self.body.motion = s.motion

    # ---- the mobs
    def _round(self, t: float) -> None:
        old = set(self.mobs)
        super()._round(t)
        for i, m in self.mobs.items():
            if i not in old:
                m.hits = m.left = self.s.maxhp[m.k.id]
                self.born[i] = t

    def _at(self, m, t: float) -> float:
        while m.nt <= t:
            ph = m.ph
            if ph == HOP:                                                       # landed: the next decision
                x = m.x + m.s * (m.nt - m.t)
                m.x, m.t = min(max(x, m.lo), m.hi), m.nt
                m.ph, m.leg = WALK, m.nt
                self._decide(m, m.nt)
            elif ph == WALK and m.way not in (0, 9) and m.nt >= m.leg and self.s.hops[m.k.id] and m.r.random() < HOP_P:
                x = m.x + m.s * (m.nt - m.t)
                m.x, m.t = min(max(x, m.lo), m.hi), m.nt
                m.ph, m.nt = HOP, m.nt + HOP_S
            else:
                if ph == HELD and m.id in self.hung and self.hung[m.id][1] is None:
                    self.hung[m.id] = (self.hung[m.id][0], m.nt)                # let go: it falls
                self._one(m, t)
        x = m.x + m.s * (t - m.t)
        return m.lo if x < m.lo else m.hi if x > m.hi else x

    def _one(self, m, t: float) -> None:
        """One event of w_world's own machine: its loop run to just this event."""
        super()._at(m, m.nt)

    def _decide(self, m, te: float) -> None:
        self._leg(m, te, 0 if m.r.random() < self.s.stand_after else -m.way)

    def _y(self, m, t: float) -> float:
        y = super()._y(m, t)
        if m.ph == HOP:
            u = t - m.t
            return y - max(0.0, HOP_V * u - HOP_G * u * u / 2)
        h = self.hung.get(m.id)
        if h is not None:
            fell = 0.0 if h[1] is None else HOP_G * max(0.0, t - h[1]) ** 2 / 2
            if fell < h[0]:
                return y - h[0] + fell
            del self.hung[m.id]
        return y

    # ---- our keys
    def key(self, t: float, role: str, down: bool) -> None:
        if self.dead is not None:
            self.run(t)
            if not down:
                self.log.key(self.t, role, down)
                self.down.discard(role)
            return
        if role == "basic":
            self.plain, role = down or self.plain, "attack"
        elif role == "attack" and down:
            self.plain = False
        if role.startswith("buff:"):
            self.run(t)
            if down:
                self._buff(self.t, role[5:])
            return
        if role[:2] in W.POTION:
            self.asked = role
        super().key(t, role, down)

    def _later(self, t: float, what, *a) -> None:
        if what == self._drink:                                                 # (which of the potions: the key just pressed)
            what, a = self._gulp, (a[0], WHO[self.s.who]["potion"].get(self.asked, 100))
        super()._later(t, what, *a)

    def _gulp(self, use: str, n: int) -> None:
        setattr(self, use, min(self.HP if use == "hp" else self.MP, getattr(self, use) + n))
        self.events.append(("drink", self.t, use, n))

    asked = ""

    def _buff(self, t: float, name: str) -> None:
        s = self.s
        if self.body.mode != STAND or t < self.swing_until:
            return
        if t < self.cool.get(name, -INF):
            self.msg = (f"{name}: {self.cool[name] - t:.0f} s of its cooldown left", t)
            return
        mp, hp = (int(s.reg.get(f"skill.{name}.{k}") or 0) for k in ("mp", "hp"))
        if self.mp < mp or self.hp <= hp:
            return
        act = float(s.reg.get(f"skill.{name}.action_s") or 0.5)
        self.swing_until = t + act
        self.log.hold(t, t + act)
        self.acts.append((t, "alert2", act, self.facing, name))
        data = s.prof.skill_data(name, s.skills)["levels"][str(s.prof.skill(name).level)]
        if data.get("cooltime"):
            self.cool[name] = t + float(data["cooltime"])

        def step():
            self.mp, self.hp = self.mp - mp, self.hp - hp
            self.buffs.on_cast(t, name, self.t)
            self._now()
            self.events.append(("buff", t, name))
            if name == "Recovery":
                for i in range(1, 7):
                    self._later(t + 5.0 * i, self._gulp, "hp", int(data.get("x") or 0))
        self._later(t + self.rng.uniform(0.10, 0.29), step)

    def _cast(self, t: float, held: bool) -> None:
        s, b = self.s, self.body
        if b.mode == STAND and self._punch(t):
            return
        plain, cost = self.plain, s.cost
        if plain:
            s.cost = 0
        n = len(self.events)
        super()._cast(t, held)
        s.cost = cost
        self.acts.append((t, f"swingO{self.damage.randint(1, 3)}", s.swing, self.facing, "throw"))
        if len(self.events) > n and plain:                                      # its _pay reads s.cost later: give it back
            self._later(t + s.mp_lag, lambda: setattr(self, "mp", min(self.MP, self.mp + cost)))
        if len(self.events) > n:
            t0 = t + line(s.swing) - 0.02
            self.shots.append({"cast": t, "t0": t0, "t1": INF, "face": self.facing, "mob": None, "from": None, "stars": 1 if plain else 2, "far": s.band[1]})
            self._later(t0, self._release, self.shots[-1])

    def _release(self, shot) -> None:
        shot["from"] = (self.body.x - 35 * shot["face"], self.body.y - 28)

    def _punch(self, t: float) -> bool:
        b, best = self.body, None
        for m in self.mobs.values():
            if m.ph != DYING:
                d, y = (self._at(m, t) - b.x) * self.facing, self._y(m, t) - b.y
                if PUNCH[0] <= d <= PUNCH[1] and y + m.k.top <= -10 and y >= -45 and (best is None or abs(d) < best[0]):
                    best = abs(d), m
        if best is None:
            return False
        self.swing_until = t + self.s.swing
        self.log.hold(t, t + self.s.swing)
        self.acts.append((t, f"stabO{self.damage.randint(1, 2)}", self.s.swing, self.facing, "punch"))
        self.events.append(("punch", t, best[1].id))
        self._later(t + PUNCH_S, self._star, best[1], None, 1, 1, 0.5)
        return True

    def _take(self, tc: float, facing: int) -> None:
        n = len(self.events)
        super()._take(tc, facing)
        shot = next((q for q in self.shots if q["cast"] == tc), None)
        if shot is not None:
            q = self.s.flight
            hit = len(self.events) > n
            shot["mob"], far = (self.events[-1][3], self.events[-1][4]) if hit else (None, shot["far"])
            shot["t1"] = tc + q[0] * self.s.swing + q[1] * far
            shot["of"] = self.mobs.get(shot["mob"])

    def _land(self, m) -> None:                                                 # the first star is there
        shot = next((q for q in self.shots if q.get("of") is m and abs(q["t1"] - self.t) < 0.03), None)
        n, part = (shot["stars"], 0.6 if shot["stars"] == 1 else 1.0) if shot else (2, 1.0)
        self._star(m, shot, 1, n, part)
        if n == 2:
            self._later(self.t + STAR2_S, self._star, m, shot, 2, 2, part)

    def _star(self, m, shot, i: int, n: int, part: float) -> None:
        t = self.t
        if m.ph == DYING:
            return
        x, y = self._at(m, t), self._y(m, t)
        v, crit = self.s.stars.draw(m.k.id, self.damage, part)
        m.left -= v
        self.meter[m.id] = (t, max(0, m.left + v))
        self.numbers.append((t, x, y - self.s.head.get(m.k.id, 45) - 48, v, "cri" if crit else "red", i))
        self.puffs.append((t, m, x, y - 32))
        self.events.append(("star", t, m.id, m.k.id, v, crit, max(0, m.left), i))
        up = super()._y(m, t) - y
        if i == 1:
            if up > 0.5:
                self.hung[m.id] = (up, None)
            m.x, m.t, m.s, m.ph, m.nt = x, t, (-1 if self.body.x > x else 1) * KNOCK_PX / KNOCK_S, SLIDE, t + KNOCK_S
            if m.k.fly:
                m.held_y, m.back, m.s, m.ph, m.nt = y, m.s, 0.0, HELD, t + HELD_S
            if m.r.random() < W.COMES:
                m.come = t + HELD_S + m.r.choice(W.COME_S)
            if m.come > t and not m.k.fly:
                m.rc = t + HELD_S
                if m not in self.comers:
                    self.comers.append(m)
        if m.left <= 0 and i == n:
            if m.k.fly:
                m.held_y = y
            elif up > 0.5:
                self.hung[m.id] = (up, None)
            m.x, m.t, m.s, m.nt, m.ph, m.died = x, t, 0.0, INF, DYING, t
            self.kills, self.exp, self.live, self.deaths = self.kills + 1, self.exp + m.k.exp, self.live - 1, self.deaths + 1
            self.events.append(("kill", t, m.id, m.k.id, m.k.exp))
            self._later(t + W.GONE_S, self.mobs.pop, m.id)
            if self.waiting:
                self.waiting, self.next_round = False, t + self.rng.random()

    # ---- hits on us, death
    def _touch(self, t: float, m, x: float) -> None:
        if self.dead is not None:
            self.safe_until = t + 1.0
            return
        super()._touch(t, m, x)
        _, _, _, hit, hurt = self.events[-1]
        self.numbers.append((t, self.body.x - 10, self.body.y - 60, hurt if hit else -1, "violet", 1))
        if hit:
            self.hurt_at = t
            if self.hp <= 0:
                self.dead = t
                for k in list(self.down):
                    super().key(t, k, False)
                self.events.append(("died", t))
                self._later(t + DEAD_S, self._back)

    hurt_at = -9.0

    def _back(self) -> None:
        f = self.s.map.floors[self.s.start]
        self.dead, self.hp, self.mp = None, self.HP, self.MP
        x = (f.left + f.right) / 2
        self.body.put(STAND, x, f.y(x), node=self.s.start)
        self.body.sync()
        self.camera.x = None
        self.node, self.safe_until = self.s.start, self.t + 2.0
        self.events.append(("back", self.t))

    def run(self, until: float) -> None:
        super().run(until)
        n = self.buffs.active
        self.buffs.update(self.t)
        if self.buffs.active != n:
            self._now()
        t = self.t
        if self.shots and self.shots[0]["t1"] + 0.5 < t:
            self.shots = [q for q in self.shots if q["t1"] + 0.5 > t]
        for a, keep in (("numbers", 1.2), ("puffs", 0.6), ("acts", 6.0)):
            q = getattr(self, a)
            if q and t - q[0][0] > keep:
                setattr(self, a, [e for e in q if t - e[0] <= keep])
        if self.born and len(self.born) > 3 * len(self.mobs) + 50:
            self.born = {i: v for i, v in self.born.items() if i in self.mobs}


class Hand:
    """A stand-in for a player, for the benches and the videos: walks, throws at what stands in front, jumps, climbs a rope now and then. No model of anybody."""

    def __init__(self, w: Play, seed: int = 1):
        self.w, self.r, self.down, self.next, self.goal = w, random.Random(seed), set(), 0.0, (0, 0.0)

    def _set(self, t: float, want: set) -> None:
        for k in self.down - want:
            self.w.key(t, k, False)
        for k in want - self.down:
            self.w.key(t, k, True)
        self.down = set(want)

    def step(self, t: float) -> None:
        w, r, b = self.w, self.r, self.w.body
        w.run(t)
        if t < self.next or w.dead is not None:
            return
        self.next = t + r.uniform(0.05, 0.12)
        if "Haste" not in w.buffs.active and any(s.name == "Haste" for s in w.s.prof.skills) and b.mode == STAND and t > w.swing_until:
            self._set(t, set())
            w.key(t, "buff:Haste", True)
            return
        if w.hp < 0.5 * w.HP and r.random() < 0.1:
            w.key(t, "hp", True), w.key(t, "hp", False)
        if w.mp < 0.3 * w.MP and r.random() < 0.1:
            w.key(t, "mp", True), w.key(t, "mp", False)
        near = [((w._at(m, t) - b.x), w._y(m, t) - b.y) for m in w.mobs.values() if m.ph != DYING]
        far = w.s.band[1] - 20
        for f in (w.facing, -w.facing):
            if any(70 < dx * f < far and abs(dy) < 40 for dx, dy in near) and t >= w.swing_until and b.mode != ROPE:
                k = "right" if f > 0 else "left"
                self._set(t, {k})
                if r.random() < 0.6 and b.mode == STAND:
                    w.key(t, "jump", True), w.key(t, "jump", False)
                w.key(t + 0.02, "attack", True), w.key(t + 0.03, "attack", False)
                self.next = t + 0.12
                return
        if t > self.goal[1]:
            self.goal = r.choice((-1, 1)), t + r.uniform(1.5, 6.0)
        want = {"right" if self.goal[0] > 0 else "left"}
        rope = min(w.s.map.ropes, key=lambda q: abs(q.x - b.x) + (0 if q.top < b.y - 20 and q.bottom > b.y - 90 else 9e9))
        if b.mode == ROPE:
            want = {"up"}
        elif abs(rope.x - b.x) < 60 and rope.top < b.y - 20 and rope.bottom > b.y - 90 and r.random() < 0.5:
            want = {"right" if rope.x > b.x else "left", "up"}
            if b.mode == STAND:
                w.key(t, "jump", True), w.key(t, "jump", False)
        self._set(t, want)


if __name__ == "__main__":
    import time
    for who, mp in ((a, b) for a in WHO for b in MAPS):
        s = PlaySetup(who, MAPS[mp])
        w = Play(s).reset(3)
        h, t0 = Hand(w), time.perf_counter()
        for i in range(60 * 120):
            h.step(i / 60)
        c = {k: sum(e[0] == k for e in w.events) for k in {e[0] for e in w.events}}
        print(who, mp, f"{(time.perf_counter() - t0) / 120 * 1000:.2f} ms a simulated second,", "kills", w.kills, "exp", w.exp, "hp", w.hp, "mp", w.mp, "cap", w.cap, c, s.stars.how)
