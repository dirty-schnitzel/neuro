"""TODAY'S SIMULATOR'S RULES, FOR THE GATES' TOOLS ALONE: two stand-ins with the rules of tests/arena_floors.py, so that the engine can still be held against it. Nothing in neuro/ knows
them; they go with tests/world/ (step 11).

    OldWorld(settings)                                neuro/sim/world.py's World with the rules it had until step 5, and with Old for its character
    Run(settings, world=OldWorld(settings))           a run of the bot in it
    Old(name, buffs, damage=True, touches=True)       sheet.py's Sheet as it was until step 4; with one of the two False that half is the calculated one: what each is worth apart (step 4 (c))

A mob's "HP" are the casts it takes, drawn from the character's recordings (tests/world/blows.json); a cast takes one of them at its first star, the second nothing; one cast in 38 does
nothing. Of the touches 24 % hit, each for 1.15 x the kind's PADamage; 532 HP, 422 MP, a potion +100 HP or +200 MP."""
import json
import math
from pathlib import Path

from neuro.nav.body import Body
from neuro.sim import rules as R
from neuro.sim import world as W
from neuro.sim.sheet import Potion, Sheet, _kind

BLOWS = Path(__file__).resolve().parents[2] / "tests" / "world" / "blows.json"
SAME_AS = {"Neuralz": "recorded/Neuralz-2026-12-22", "Beeperz": "recorded/Beeperz-2026-12-22", "JenkinsJob2": "recorded/JenkinsJob2-2026-12-10"}     # as he is now: his last recording's
MISS_SHARE, TOUCH_HITS, UNKNOWN = 0.026, 0.24, 2
HP, MP, GIVES = 532, 422, {"hp": (100, 0), "mp": (0, 200)}


class Old(Sheet):
    def __init__(self, name: str, buffs=(), damage: bool = True, touches: bool = True):
        super().__init__(name, None, buffs)
        self.old_damage, self.old_touches, self.pet = damage, touches, {}               # (no pet)
        if touches:
            self.hp, self.mp = HP, MP
            self.potions = {role: Potion(q.name, *GIVES[role.split(":")[0]], q.many) for role, q in self.potions.items()}
        row = json.loads(BLOWS.read_text(encoding="utf-8")).get(SAME_AS.get(name, name))
        kinds = {int(k): {int(n): c for n, c in v.items()} for k, v in row["blows"].items()} if row else {}
        self._casts = {}
        for k, v in kinds.items():
            total, up, self._casts[k] = sum(v.values()), 0, []
            for casts, n in v.items():
                up += n
                self._casts[k].append((up / total, casts))
        self._power = max((_kind(k)["maxHP"] / max(v, key=v.get) for k, v in kinds.items()), default=None)

    def mob_hp(self, kind, hp_x=1.0, luck=None) -> int:
        if not self.old_damage:
            return super().mob_hp(kind, hp_x, luck)
        u, seen = luck().random(), self._casts.get(kind)
        if seen:
            n = next((casts for up, casts in seen if u < up), seen[-1][1])
            return n if hp_x == 1.0 else max(1, math.ceil(n * hp_x - 1e-9))
        n = UNKNOWN if self._power is None else _kind(kind)["maxHP"] / self._power
        return max(1, math.ceil(n * hp_x - 1e-9))

    def blows(self, kind, star, r) -> tuple:
        if not self.old_damage:
            return super().blows(kind, star, r)
        return ((None, False),) * 2 if r.random() < MISS_SHARE else ((1, False), (0, False))

    def touch(self, kind, r) -> int | None:
        if not self.old_touches:
            return super().touch(kind, r)
        return round(1.15 * float(_kind(kind).get("PADamage") or 1)) if r.random() < TOUCH_HITS else None


COMES_SHARE, COME_S, COME_PAST_PX = 0.97, (0.7, 1.1, 1.6, 2.2, 3.0, 4.0), 60.0


class OldWorld(W.World):
    """A hit mob comes at us for a drawn time (kept in `gives_up`, as the moment it ends), turns 60 px past us, and then goes about on its own. A new mob is there at once. Our body
    reaches 20 px over our feet, and a mob touches us until it falls (`_doomed`)."""
    FADES_S, UNDER_PX, UNREAD, KEY_STEP_S, DROP_LATE_S, BODY, WHOLE_TAG, SEES_ALL = 0.0, 20.0, 0.0, 0.0, 0.0, Body, True, True

    def __init__(self, settings, luck=W.Luck, sheet=None, star_moments: bool = False):
        """`star_moments`: step 1's switch, the prototype's own numbers for the two stars, counted from the key."""
        c = settings.character
        self.star_moments = star_moments
        super().__init__(settings, luck, sheet or Old(c.profile, c.buffs))

    def _die(self, t):
        """At 0 HP the run goes on."""
        return self.settings.again_s is not None and super()._die(t)

    def _kind(self, k, file):
        """Every kind walks, one of speed 0 at 60 px/s; every body lies as long."""
        q = super()._kind(k, file)
        q.v, q.lies_s, q.pushed = (R.mob_speed(file.get("info") or {}, q.flies) or 60.0) * self.settings.mobs.of(k).speed, self.GONE_S, -1
        return q

    def _timed(self):
        """Every spawn point is like the others."""
        return {}

    def _joints(self):
        """A floor's end is an end, also where the client leads on to another floor."""
        return {}

    def _face(self, t):
        """A walk key turns us at once; of two, in the air, the one pressed last."""
        if self._t >= self.swing_until:
            right, left = "right" in self.down, "left" in self.down
            if right != left:
                self.facing = 1 if right else -1
            elif right and self.body.mode == W.AIR:
                self.facing = 1 if self._walk_last == "right" else -1

    def _thrown_to(self, m, t):
        """Away from the mob's middle."""
        return 1 if self.body.x >= self.x(m, t) else -1

    def _body(self, m, t):
        """The one of its first picture, always, down to its feet."""
        return (*m.kind.box, 0.0)

    def _behind_floor(self, m, t, top):
        """Nothing hides a mob below us."""
        return False

    def _doomed(self, m):
        """A mob that a star in the air will kill is taken again."""
        return False

    def _cast_held(self, t):
        """A held key casts at a swing's end on the ground alone, or where we land after it, dated back to that end, and takes its mob with no lag."""
        if "attack" in self.down and self.sheet.holds and self.body.mode == W.STAND and -W.INF < self.swing_until <= t:
            self._cast(self.swing_until, True)

    def _taken(self, t, held):
        return t + (0.0 if held else self.lag)

    def _pays(self, t, key_t):
        """The MP are gone at one time after the key, always."""
        return key_t + self.sheet.mp_lag

    def _in_reach(self, t, facing):
        """No cast is a punch."""

    def _can(self, t):
        """With no MP the body swings and no star flies; the last stack of stars never ends."""
        if self.mp < self.sheet.cost:
            self._hold(t, self.now.swing, "throw")
            return False
        return True

    def _recovers(self):
        """Nothing comes back by itself."""
        self._still = None

    def _rests(self, t):
        """ """

    def _heals(self, t, hp, until):
        """ """

    # ---- its stars arrive together, at their share of the swing after the KEY
    def _flies(self, t, key_t, far, swing):
        share, per_px = self.sheet.flight
        first = 0.42 + 0.4 * (swing - 0.6) if self.star_moments else share * swing
        lands = first + per_px * far
        return key_t + first - R.LEAVES_S, (key_t + lands, key_t + (lands + R.STAR2_S if self.star_moments else lands))

    # ---- a dead mob is told as one that is hit for a while, and its body lies as long as any other's
    DEAD_LOOK_S, GONE_S = 0.18, 0.78

    def state(self):
        s = super().state()
        return s._replace(mobs=[m._replace(state="hit", hp=m.was, meter=None if m.was == m.hp_max else m.was) if m.state == "dying" and s.t - m.died < self.DEAD_LOOK_S else m for m in s.mobs])

    # ---- its HP meter tells what each star leaves, when that is there
    def _tell(self, m, t):
        """ """

    def _meter(self, m, t):
        return (None, -W.INF) if m.hp == m.hp_max else (max(0, m.hp), m.hit_at)

    # ---- it comes at us
    def _knock(self, m, t):
        self.x(m, t)
        if m.phase == W.COME and m.v:
            m.way = 1 if m.v > 0 else -1
        super()._knock(m, t)

    def _after_us(self, m, t):
        if m.comes.random() < COMES_SHARE and self.settings.mobs.follow:
            m.gives_up = m.walk_until = t + R.HELD_S + m.comes.choice(COME_S)
        if m.gives_up > t and not m.kind.flies:
            m.turn_at = t + R.HELD_S
            if m not in self._comers:
                self._comers.append(m)

    # ---- with `hop` on a walk's end is a hop one time in four, and nothing else is
    def _hops_at(self, m, t):
        return W.INF

    def _landed(self, m, t):
        self._decide(m, t)

    def _next_leg(self, m, t):
        if m.phase == W.WALK and m.way and m.kind.hops and t >= m.walk_until:
            x = m.x + m.v * (t - m.since)
            if not (x >= m.hi - W.END_PX if m.way > 0 else x <= m.lo + W.END_PX) and m.hopping.random() < 0.25:
                m.x, m.since, m.phase, m.until = m.lo if x < m.lo else m.hi if x > m.hi else x, t, W.HOP, t + R.HOP_S
                return self._note(m, t)
        if m.phase == W.HELD and not m.kind.flies and t < m.gives_up:
            m.since = m.fell = t                        # (its way: at the next grid step, `_come`; it was held: its x is still m.x)
            m.phase, m.v, m.until, m.turn_at = W.COME, m.heading * m.kind.v, m.gives_up, t
        elif m.phase == W.COME:
            x = m.x + m.v * (t - m.since)
            m.x, m.since = m.lo if x < m.lo else m.hi if x > m.hi else x, t
            m.way, m.turn_at = 1 if m.v > 0 else -1, W.INF
            m.phase, m.until, m.walk_until = W.WALK, t, t
        else:
            return super()._next_leg(m, t)
        if m.until > t:
            self._note(m, t)

    def _come(self, t):
        keep = []
        for m in self._comers:
            if m.phase == W.DYING:
                continue
            if t >= m.until or t >= m.turn_at:
                x = self.x(m, t)
                if m.phase == W.COME:
                    self._turn(m, t, x)
                elif t < m.gives_up:
                    m.turn_at = m.until
                else:
                    continue
            keep.append(m)
        self._comers = keep

    def _turn(self, m, t, x):
        """Towards us, unless it is still walking through us, or was going past us when it was hit; and the first moment that can change."""
        d = self.body.x - x
        if abs(d) > COME_PAST_PX or not m.v:
            v = m.kind.v if d > 0 else -m.kind.v
            if v != m.v:
                if m.v and m.turn_at != m.since:
                    m.x, m.since = x, t
                m.v = v
                m.facing = 1 if v > 0 else -1
        room = COME_PAST_PX + (d if m.v > 0 else -d)
        m.turn_at = t + max(0.0, room - W.SLACK_PX) / (m.kind.v + self._fastest)
