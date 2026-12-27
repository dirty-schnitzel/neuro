"""THE ARENA (PLAN-utility.md B13): a closed-loop test world for the utility brain - a test fixture, NOT the
simulator engine. It answers logic questions only (the rhythm, no jump key before the body is free, no cast at
nothing, no stuck, the tick's cost); ITS EXP IS NOT A PREDICTION OF THE GAME'S and is never reported (stop rule 9).

    a = Arena("recorded/JenkinsJob2-2026-12-10", power=48).run(240.0)
    a.report()      -> the numbers of step 2's arena gate (below)

WHAT IS REAL: the brain (neuro/brain/utility: the Situation, both tiers, Combat, Potion), the Door and `Expected`
(runtime/hunt_utility.py), the Motor with the hands' real style file on a fake clock (neuro/motor: every key at its
due time, no thread), the character's facts from its profile (track/facts.py - the walk, the jump, the swing, the
reach: `active` = the buffs running), the map's graph and floor (Perion Street Corner's long floor by default), the
mob kinds' facts (EXP, body box, speed).
WHAT IS MADE UP, as simply as the questions allow:
- OUR BODY: neuro/nav/body.py, the game's rules as measured (config `Body`; docs/game_rules.md A1-A9, B2) with the
  character's facts, on the map's graph. Every motion key and a swing's hold act on it `takeoff_lag` after the hand, at
  the key's down and at its up, from rest as in a run (PLAN-movement MV-2; until then nav/sim.py moved us: a walk key from
  rest came 0.04 s late, a jump key still down after a swing or a landing took off). `sim.b` = the body under the names of
  before (`Us`).
- THE GAME'S RULES for our keys (rules/brain.md; PLAN-motor E4): an attack key-down with no swing running casts, never on a
  rope (its target fixed where the game takes the key, `takeoff_lag` after the key-down - the same lag on both keys of a
  chord: PLAN-utility "2b-0, the build", the user's answers -; the MP step `cast_lag` after the key-down) and a
  held attack key casts again at each swing's end; a walk key down outside a swing (or still down at its end) turns us at
  once - in the air the one pressed last turns us even while the other is still down, and the hop keeps the walk direction
  of its take-off (docs/game_rules.md A4, measured 2026-12-12: the backward jump-shot); a potion's step 0.5 s after its key.
- THE MOBS: points on the floor, one a spawn point of the map (the graph's), walking about their spawn point at
  their kind's speed; A SHOT HITS THE NEAREST IN THE STAR'S BAND (the registry's `us.throw_band` from our x and our
  feet where the game takes the attack key, the mob's body box overlapping it: `_in_band`; until PLAN-utility "2b-0,
  the close" the tracker's rectangle `us.throw_box` at the release - the user, 2026-12-14: "yes, band") that THE LIP
  does not hide (the registry's `us.throw_lip`, PLAN-damage D-5: a mob up a slope behind its edge; `_lip` - since
  2b-2's offline pass, the user 2026-12-21; before it the arena hit such a mob) after the
  flight line's time (config Events.flight); a mob dies
  after its hits (its kind's HP / `power`, rounded up) and shows its HP meter from the first hit; it stops for
  0.5 s at a hit and then walks on as before - one hit in ten (CHASE) brings it after us. None stops on us: a chaser
  within 60 px keeps its way and walks through, a walk that ends with its body on us is drawn on. Every 7.1 s each
  empty spawn point gets its mob back.
  A mob farther than half a screen from us is not seen (remembered, as the tracker has it). From the 3rd kill of a kind
  (config Events.hits_first) the registry gets its `hits.<kind>.<skill>` fact, as the tracker's own measure gives it in a live run.
- A TOUCH, AS MEASURED (PLAN-damage.md 1 and D1): a live mob whose body box holds our feet's x with our feet from its
  top to 20 px under its own (a slope) touches us; the next touch, any mob's, comes TOUCH_S later at the earliest. One
  touch in three (HIT_SHARE, seeded) is a hit, the rest a MISS that costs nothing. A HIT costs HP and throws us away
  from the mob (the body's `throw`: about 75 px in 0.28 s) from the ground and from the air alike, NOT OFF A ROPE (the
  user's OK, 2026-12-24); a take-off under way is dropped, a jump key pressed in that flight is
  lost (but for one still down 0.4 s later at the landing: the body's rule), an attack key works. The floor's end holds a
  thrown body, never a hop. Which way it throws is not settled on the recordings (away from the mob 81 of 117).
- A BUFF (`live_buffs`; PLAN-utility step 3a), as measured on the reference: a buff key-down with the body standing and
  no swing running casts - the body stands for the buff's own action (`skill.<name>.action_s`); its MP and HP step comes
  BUFF_LAG later (the user's own steps), and with it the tracker's word that it runs (the real `track/facts.Buffs`: Speed, Jump, the
  swing move in the registry, and our body with them) until its length is over; a key-down inside a swing, a flight or
  another buff's action does nothing. Without `live_buffs` the buffs `active` run for the whole run and nobody tells the brain of any.

THE GATE'S NUMBERS (`report`):
  rhythm     the cast -> cast gaps of a run (between the swing + 0.07 s and the swing + 0.33 s: PLAN-utility Words),
             by the second shot's kind, against the rule's cycle with the style's own gaps for that kind
             (OurFacts.cycle: the later of the swing's end and the landing + the gap)
  early      a gesture's own (first) jump key-down that found the body in a swing or in the air - but for the ones
             that fell in a hit's flight, which no plan can know (`knocked`: how many)
  touches    the touches, `hits_taken` the hits among them, `touches_a_kill` (None: no kill)
  dead       THE DEAD ZONE: the seconds we stood with the body free, no walk key asked down, no shot on offer and a
             mob at the floor's height within DEAD_PX of us: `s` together, `longest`, `stretches` each
  steps      (PLAN-damage D-3) THE STEP AWAY and the jump over a mob: `n` / `crossings`; of the steps whose walk key went down
             and came up at the step's end (not held on into a walk: `went_on`), `px` = our way from its down to 0.05 s after
             its up (as the user's recorded steps were measured) and `hold`, p10 / p50 / p90, `in_swing` = the share whose
             key went down inside a swing; `clear` = by how much
             each crossing was forecast to clear the mob's body, px; `touched` = the steps and the crossings with a touch
             before the next cast. Their walk key is no approach's
  buffs      (`live_buffs`, PLAN-utility step 3a) `up` = each buff's share of the run's time running, its casts, and the longest
             stretch without it after its first cast; `late_max` = the longest a recast came after its end; `leads` = the
             recasts' leads before the end; `with_a_mob_in_the_box` = the casts asked for with a live mob in the box
             (`Situation.box`) while no due buff's end had come; `pairs` = [the casts of a second buff within 2 s of the
             first's, the press to press p50]; `unconfirmed` = the casts asked for with no HUD step; `taps` = the taps a cast
  falls      the landings off the floor we hunt on, a hit's flights apart (`fell`: the run ended out of the map)
  air        the casts that found no live mob's body in the star's band in front where the game took the attack
             key, as a share of the casts
  back       (step 2a) the backward jump-shots: their share of the casts, and every landing whose jump was one's:
             `off_floor` = landed off the floor we hunt on (another surface, or past its ends); `landings_off` = any
             jump's
  approach   (step 2's second close: the live run's walk taps) `to_wait` / `sides` = the walk key of an approach let
             go for nothing / swapped for the other side's while its mob was still seen, alive and beyond the distance
             drawn for it; `drawn_again` = a new distance drawn for the mob we were already walking up to; `presses` =
             the approach's own walk key presses with their hold (a press is the approach's when the last intent for
             that key before its key-down was a `Walk`, and not a step away's), and for each under 0.2 s WHY it was let go (`short_why`:
             "new shot" = the rule's own case, readings (a) and (b) of 2026-12-12; "at its distance" = the
             approach's own arrival, allowed by the user 2026-12-12; `_approach`); `px_s` = our way
             over the approaches' time, an approach
             running from its first `Walk` intent to the next shot handed over or to the first tick with no approach
             offered and none under way
"""
import math
import random
import statistics
from collections import Counter
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from neuro import profile
from neuro.brain.utility import Utility
from neuro.brain.utility import style as styles
from neuro.config import Config, Events
from neuro.humanize import Humanizer
from neuro.motor import gestures as G
from neuro.motor.library import Library
from neuro.motor.motor import Motor
from neuro.nav.body import AIR, ROPE, STAND, Body, KeyLog, Terrain, motion_of
from neuro.nav.navmap import NavMap
from neuro.runtime.hunt_utility import Door, Expected
from neuro.track import facts as F
from neuro.track.graph import Graph
from neuro.track.measure import casts_a_kill

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "mcw"
DT = 0.005
SCREEN = 650.0                  # a mob farther than this from us is off the screen: not seen
ROUND_S = 7.1
POTION = {"hp": 100, "mp": 200}
# a touch (PLAN-damage.md 1: 13 captures, 6 bot runs)
VX_S = 0.25                     # a mob's speed as the tracker tells it: over its last 0.25 s of sightings (config Track.vx_s)
TOUCH_S = 1.5                   # from a touch, a hit or a MISS, to the next one at the earliest
HIT_SHARE = 1 / 3               # of the touches
CHASE = 0.1                     # a mob our star hits comes after us
DEAD_PX = 90.0
BUFF_LAG = (0.10, 0.29)         # a buff's key-down -> its HUD step: the user's p10 .. p90 on the reference (79 casts)


def final_profile():
    """The final state (PLAN-motor E7's last column): Speed 140, Jump 120 with Haste running, the reference's
    weapon with the Booster - the reference's recorded character with its base Speed / Jump raised to the caps."""
    p = profile.load("recorded/Beeperz-2026-12-10")
    f = F.base(Config())
    F.add_profile(f, p, active=("Haste", "Claw Booster"))
    return replace(p, speed=p.speed + 140 - int(f["us.speed"]), jump=p.jump + 120 - int(f["us.jump"]))


class Us:
    """The body (neuro/nav/body.py) under the names the arena, its tests and its tools use: x, y, vx, vy, `state` "ground" / "air" /
    "rope", `platform` (the floor stood on; None), `rope` (the rope's node; None), `through` (the floor dropped through; None)."""
    STATES = {STAND: "ground", AIR: "air", ROPE: "rope"}

    def __init__(self, body: Body):
        self.__dict__["q"] = body

    def __getattr__(self, k):
        q = self.__dict__["q"]
        if k == "state":
            return self.STATES[q.mode]
        if k == "platform":
            return q.node if q.mode == STAND else None
        if k == "rope":
            return q.node if q.mode == ROPE else None
        if k == "through":
            return q.through or None
        return getattr(q, k)

    def __setattr__(self, k, v):
        q = self.__dict__["q"]
        if k == "state":
            q.mode = next(m for m, s in self.STATES.items() if s == v)
            q.wall = 0
        elif k in ("platform", "rope"):
            q.node = q.node if v is None and q.mode != AIR else int(v or 0)
        else:
            setattr(q, k, (v or 0) if k == "through" else float(v))


class Arena:
    EXP_S, DEAD_LOOK_S = 0.1, 0.0           # a killing star's landing -> the EXP number; -> the dying state seen
    HIT_SHARE = None                        # another share of the touches than the module's

    def __init__(self, character, power: float, active=(), map_id=10004040, node=54, x=0.0, seed=1,
                 likeness: float = 1.0, humanize=True, style="user", fps=30, trust=True, live_buffs=False, tune=None):
        """`character`: a profile's name, or a Profile; `power`: the damage of one cast (a mob's hits = its HP /
        power, rounded up); `active`: the buffs running; `node`, `x`: the floor and where we start; `tune`: other config
        values for this run, {"utility.walk_on": False}."""
        cfg = self.cfg = Config()
        cfg.utility.rest = False                # (no rests unless a run asks for them - `tune`: PLAN-utility step 5)
        for k, v in (tune or {}).items():
            sec, field = k.lower().split(".")
            assert hasattr(getattr(cfg, sec), field), k
            setattr(getattr(cfg, sec), field, v)
        self.prof = prof = character if not isinstance(character, str) else profile.load(character)
        self.reg = reg = F.base(cfg)
        F.add_profile(reg, prof, active=tuple(active))
        self._kinds(map_id)
        self.graph = Graph.for_map(map_id, ASSETS, edges=False)
        self.nav = NavMap.for_map(map_id, ASSETS)
        self.node, self.fps, self.power = node, fps, power
        self.rng = random.Random(seed)
        self.now = [0.0]
        hands = ROOT / "styles" / f"{cfg.motor.style or cfg.utility.hands}.json"
        self.lib = Library.load(hands, seed=seed, humanize=humanize)
        hz = Humanizer(0.25 if humanize else 0.0, seed)
        self.roles = G.roles_of(prof)
        self.key_role = {k: r for r, k in self.roles.items()}
        attack = next(s for s in prof.skills if s.key == self.roles["attack"])
        self.cost, self.holds, self.skill = int(reg[f"skill.{attack.name}.mp"]), bool(attack.hold), attack.name
        self.killed: dict = {}                  # mob kind -> the hits each kill took
        self.motor = Motor(self._send, lambda: True, hz, cfg.humanize, clock=lambda: self.now[0], style=self.lib,
                           roles=self.roles, facts=reg, period=1.0 / fps, attack_holds=self.holds)
        self.motor.keys.repeat = None
        self.style = styles.load(style)
        self.brain = Utility(cfg, reg, prof, self.style, hz, map_id, self.graph, likeness, hands=self.lib)
        self.brain.combat.trust = trust
        self.door = Door(self.motor, self.style, hz, cfg.utility, self.graph)
        self.expected = Expected(self.motor)
        # ---- the world
        self.log = KeyLog()                     # our motion keys and swings, on the hand's clock
        self.body = Body(Terrain(self.graph), self.log, motion_of(reg), float(reg["us.takeoff_lag_s"]))
        x = self.nav.platforms[node].clamp(x)
        self.body.put(STAND, x, self.nav.platforms[node].y_at(x), node=node)
        self.sim = SimpleNamespace(b=Us(self.body), nav=self.nav)
        self.wt = 0.0
        self.down: set = set()                  # our keys down, by role
        self.swing_until = -math.inf
        self.takeoff_at = None                  # a take-off under way: when
        self.facing = self.belief = 1
        self.hp_max, self.mp_max = 532, 422
        self.hp, self.mp, self.exp = self.hp_max, self.mp_max, 0
        self.left = {"hp": 200, "mp": 200}
        self.safe_until = 0.0
        self.todo: list = []                    # (when, n, what) to come
        self._n = 0
        self.mobs: list = []
        self.next_id = 1
        self.next_round = ROUND_S
        k = self.graph.index[node]
        self.lo, self.hi = float(self.graph.left[k]), float(self.graph.right[k])
        segs = self.nav.platforms[node].segs                    # the floor's corners, left to right (THE LIP: `_lip`)
        self.ground = (np.array([segs[0].x1] + [s.x2 for s in segs], float),
                       np.array([segs[0].y1] + [s.y2 for s in segs], float))
        self.spawns = [(float(sx), int(kind)) for sx, kind, nd in
                       zip(self.graph.spawn_x, self.graph.spawn_kind, self.graph.spawn_node) if int(nd) == node]
        for sp in range(len(self.spawns)):
            self._spawn(sp)
        # ---- the record
        self.casts: list = []
        self.jumps: list = []                   # (when, the body free then) of every jump key-down
        self.firsts: list = []                  # every jump and attack key-down: was the body free, by how long not
        self._early: list = []
        self.sent: list = []
        self.plays: list = []
        self.intents: list = []                 # (when, the intent) of every Walk and Play
        self.flips = Counter()
        self.steps: list = []                   # every step away and crossing (the module's text, `steps`)
        self.approaches: list = []              # [from, x then, until, x then] of each approach (the module's text)
        self._ap = None
        self.endings: dict = {}                 # tick -> why an approach's walk key was let go there (`_approach`)
        self.landings: list = []                # every landing: {"t", "x", "floor": on the floor we hunt on, "what"}
        self._jump_what = None                  # the body gesture whose jump key went down last
        self._last_walk = None                  # the walk key pressed last
        self.touches: list = []                 # (when, a hit) of every touch
        self.thrown = False                     # in a hit's flight
        self.dead = [0.0]                       # the stretches of the dead zone, s (the last one may still run)
        self.fell = None                        # why the run ended out of the map
        self.hits_taken = self.kills = self.ticks = 0
        self.stop = None
        self.buffs = F.Buffs(reg, prof) if live_buffs else None
        self.buff_casts: list = []              # {"name", "t", "was": its end before} of every buff cast
        self.buff_asks: list = []               # {"t", "name", "late", "box"} of every cast the brain asked for
        self.buff_runs: list = []               # (when, the buffs running) at every change

    def _kinds(self, map_id) -> None:
        import json
        from neuro.track.kinds import kinds
        m = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
        mobs = {}
        for s in m.get("mobs") or []:
            p = ASSETS / "mobs" / str(s["id"]) / "mob.json"
            if s["id"] not in mobs and p.exists():
                mobs[s["id"]] = json.loads(p.read_text(encoding="utf-8"))
        kinds(mobs, [], self.reg)

    # ---- the mobs ------------------------------------------------------------------------------------------------
    def _spawn(self, sp: int) -> None:
        x, kind = self.spawns[sp]
        hits = max(1, math.ceil(float(self.reg.get(f"mob.{kind}.hp") or 1) / self.power))
        b = self.reg.get(f"mob.{kind}.body_box") or [-25, -40, 25, 0]
        self.mobs.append({"id": self.next_id, "kind": kind, "sp": sp, "x": x, "home": x, "hits": hits, "left": hits,
                          "state": "live", "until": 0.0, "dir": self.rng.choice((-1, 1)), "walk_until": 0.0,
                          "aggro": False, "half": float(max(-b[0], b[2], 0)),
                          "body": (float(b[0]), float(b[1]), float(b[2])),      # its left edge, top, right edge
                          "v": float(self.reg.get(f"mob.{kind}.speed") or 60.0)})
        self.next_id += 1

    def _floor_y(self, x: float) -> float:
        return self.nav.platforms[self.node].y_at(min(max(x, self.lo), self.hi))

    def _mobs_step(self, t: float, dt: float) -> None:
        me = self.sim.b
        for m in self.mobs:
            if m["state"] == "dying":
                continue
            if m["state"] == "hit":
                if t >= m["until"]:
                    m["state"] = "live"
                continue
            if m["aggro"]:
                d = me.x - m["x"]
                if abs(d) > 60 or not m["dir"]:
                    m["dir"] = 1 if d > 0 else -1
            elif t >= m["walk_until"]:
                on_us = m["dir"] and m["x"] + m["body"][0] <= me.x <= m["x"] + m["body"][2]
                m["dir"] = m["dir"] if on_us else self.rng.choice((-1, 0, 1))
                m["walk_until"] = t + self.rng.uniform(0.6, 3.0)
            nx = m["x"] + m["dir"] * m["v"] * dt
            if not m["aggro"] and abs(nx - m["home"]) > 250:
                m["dir"] = -m["dir"]
                continue
            m["x"] = min(max(nx, self.lo + 30), self.hi - 30)
        if t >= self.safe_until:
            m = next((m for m in self.mobs if m["state"] != "dying" and self._on_us(m)), None)
            if m is not None:
                self._touch(t, m)

    def _on_us(self, m) -> bool:
        """Its body box holds our feet's x, our feet from its top to 20 px under its own."""
        me, (left, top, right) = self.sim.b, m["body"]
        return m["x"] + left <= me.x <= m["x"] + right and -20 <= self._floor_y(m["x"]) - me.y <= -top

    def _touch(self, t: float, m) -> None:
        """A touch, and one in three times a hit: the module's text, A TOUCH, AS MEASURED."""
        self.safe_until = t + TOUCH_S
        hit = self.rng.random() < (HIT_SHARE if self.HIT_SHARE is None else self.HIT_SHARE)
        self.touches.append((t, hit))
        if not hit:
            return
        self.hits_taken += 1
        self.hp = max(0, self.hp - round(1.15 * float(self.reg.get(f"mob.{m['kind']}.touch_damage") or 1)))
        if self.sim.b.state != "rope":
            self.body.throw(1 if self.sim.b.x >= m["x"] else -1)
            self.takeoff_at, self.thrown = None, True

    # ---- the game's rules for our keys ---------------------------------------------------------------------------
    def _later(self, when: float, what) -> None:
        self._n += 1
        self.todo.append((when, self._n, what))

    def _in_band(self, facing: int):
        """The nearest live mob whose body overlaps THE STAR'S BAND in front (the registry's `us.throw_band`: its
        start and end in front of our x, its centre line above our feet, its half height at the start, px a px
        forward), from our x and our feet now; None. The band's height is taken at the farthest x the body reaches
        inside it (PLAN-utility "2b-0, measured": the grade's own test) - written out here, not the brain's code."""
        me = self.sim.b
        x0, x1, up, half, widen = self.reg["us.throw_band"]
        best = None
        for m in self.mobs:
            if m["state"] == "dying":
                continue
            d = (m["x"] - me.x) * facing
            left, top, right = m["body"]
            lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
            if hi < x0 or lo > x1:
                continue
            h = half + widen * (min(hi, x1) - x0)
            feet = self._floor_y(m["x"]) - me.y         # the mob's feet from ours, + = lower
            if (feet + top <= -up + h and feet >= -up - h and (best is None or abs(d) < best[1])
                    and not self._lip(m)):
                best = (m, abs(d))
        return best

    def _lip(self, m) -> bool:
        """THE LIP (the registry's `us.throw_lip`, PLAN-damage D-5; the brain's text: situation.py): the ground of the
        floor under us hides mob m from a throw taken from our x and our feet now - its floor (its surface at its x)
        more than lip[2] px higher than ours (at our x), and the line from lip[0] px above our feet to its body's
        middle (its feet + half its body's top) passing less than -lip[1] px over that ground somewhere (+ = under
        it), sampled every 2 px as measured; off the floor's ends the line is not judged. A hidden mob is not hit: the
        star goes to the nearest the lip does not hide, as the brain's box has it. No fact: no lip. Written out here
        on the map's own footholds (nav), not the brain's code."""
        lip = self.reg.get("us.throw_lip")
        if lip is None:
            return False
        hand, theta, higher = (float(v) for v in lip)
        me = self.sim.b
        floor = self._floor_y(m["x"])
        if self._floor_y(me.x) - floor <= higher:
            return False
        ax, ay, bx, by = me.x, me.y - hand, m["x"], floor + m["body"][1] / 2.0
        n = max(2, int(abs(bx - ax) / 2.0))
        k = np.arange(1, n) / n
        gx, gy = self.ground
        v = ay + (by - ay) * k - np.interp(ax + (bx - ax) * k, gx, gy, left=np.nan, right=np.nan)
        v = v[~np.isnan(v)]
        return bool(len(v) and v.max() > theta)

    def _swing(self, t: float, seconds: float) -> None:
        self.swing_until = t + seconds
        self.log.hold(t, t + seconds)

    def _cast(self, t: float, held: bool) -> None:
        swing = float(self.reg["us.swing_s"])
        self._swing(t, swing)
        if self.mp < self.cost:
            return
        p = self.brain.combat.last
        rec = {"t": t, "held": held, "air": self.sim.b.state != "ground", "facing": self.facing,
               "belief": self.belief, "what": None if p is None else p.what, "moving": bool(p and p.moving),
               "target": None}
        self.casts.append(rec)

        def take():                             # the game takes the key: the target is fixed here
            hit = self._in_band(rec["facing"])
            if hit is None:
                return
            m, d = hit
            rec["target"] = m["id"]
            share, per_px = (self.cfg.events.flight.get(self.reg.get("us.weapon_class")) or {}).get("hit", (0.57, 0.0013))
            self._later(t + share * swing + per_px * d, lambda: self._land(m))
        # a key-down's cast: the path's lag later, the one the jump key waits before its take-off; the held key's
        # next cast: at the swing's end itself (no key travels)
        self._later(t + (0.0 if held else float(self.reg["us.takeoff_lag_s"])), take)
        self._later(t + float(self.reg["us.cast_lag_s"]), lambda: setattr(self, "mp", self.mp - self.cost))

    def _buff(self, t: float, name: str) -> None:
        """The module's text, A BUFF."""
        mp, hp = (int(self.reg.get(f"skill.{name}.{k}") or 0) for k in ("mp", "hp"))
        if self.mp < mp or self.hp <= hp:
            return
        self._swing(t, float(self.reg[f"skill.{name}.action_s"]))

        def step():
            self.mp, self.hp = self.mp - mp, self.hp - hp
            ends = {c["name"]: c["end"] for c in self.buff_casts}
            self.buffs.on_cast(t, name, self.wt)
            self.buff_casts.append({"name": name, "t": t, "was": ends.get(name), "end": self.buffs.until[name]})
            self._body()
        self._later(t + self.rng.uniform(*BUFF_LAG), step)

    def _body(self) -> None:
        """Our body's speeds are the registry's, now."""
        self.body.motion = motion_of(self.reg)
        if self.buffs is not None and (not self.buff_runs or self.buff_runs[-1][1] != self.buffs.active):
            self.buff_runs.append((self.wt, self.buffs.active))

    def _land(self, m) -> None:
        if m["state"] == "dying":
            return
        m["left"] -= 1
        m["aggro"] = m["aggro"] or self.rng.random() < CHASE
        if m["left"] <= 0:
            m["state"] = "dying"
            self.kills += 1
            done = self.killed.setdefault(m["kind"], [])
            done.append(m["hits"])
            ev = Events()                       # the tracker's `hits` fact (track/measure.Hits): its window and rule
            if len(done) >= ev.hits_first:
                self.reg.put(f"hits.{m['kind']}.{self.skill}", casts_a_kill(done, ev.hits_rank, ev.hits_window),
                             "casts a kill", "the arena")
            self._later(self.wt + self.EXP_S, lambda: setattr(self, "exp", self.exp + int(self.reg.get(f"mob.{m['kind']}.exp") or 0)))
            self._later(self.wt + 0.6 + self.DEAD_LOOK_S, lambda: self.mobs.remove(m))
        else:
            m["state"], m["until"] = "hit", self.wt + 0.5

    def _key(self, role: str, down: bool) -> None:
        t = self.wt
        self.log.key(t, role, down)
        (self.down.add if down else self.down.discard)(role)
        if role in G.WALK and down:
            self.belief = 1 if role == "right" else -1
            self._last_walk = role
        if not down:
            return
        b = self.sim.b
        free = b.state == "ground" and self.takeoff_at is None and t >= self.swing_until
        if role in ("jump", "attack"):
            rec = {"t": t, "role": role, "free": free, "swing": t < self.swing_until, "by": 0.0,
                   "knocked": self.thrown}
            self.firsts.append(rec)
            if not free:
                self._early.append(rec)
        if role == "jump":
            self.jumps.append((t, free))
            p = self.brain.combat.last
            self._jump_what = None if p is None else p.what
            if free or b.state == "rope":
                self.takeoff_at = t + float(self.reg["us.takeoff_lag_s"])
        elif role == "attack" and t >= self.swing_until and b.state != "rope":
            self._cast(t, False)
        elif role.startswith("buff:") and self.buffs is not None and free:
            self._buff(t, role.split(":", 1)[1])
        elif role.split(":")[0] in POTION and self.left[role.split(":")[0]] > 0:
            use = role.split(":")[0]
            self.left[use] -= 1
            self._later(t + 0.5, lambda: setattr(self, use, min(getattr(self, use + "_max"), getattr(self, use) + POTION[use])))

    def _send(self, key, up) -> None:
        self._world(self.now[0])
        role = self.key_role[key]
        rec = {"t": self.now[0], "role": role, "down": not up, "x": self.sim.b.x, "swing": self.now[0] < self.swing_until}
        self.sent.append(rec)
        self._key(role, not up)
        if up and role in G.WALK:
            self._later(self.now[0] + 0.05, lambda: rec.update(x=self.sim.b.x))

    def _move(self, t: float) -> None:
        """Our facing and our body on to t."""
        walk = [k for k in G.WALK if k in self.down]
        if walk and self.wt >= self.swing_until:
            if len(walk) == 1:
                self.facing = 1 if walk[0] == "right" else -1
            elif self.sim.b.state == "air" and self._last_walk in walk:
                self.facing = 1 if self._last_walk == "right" else -1           # (A4: the one pressed last)
        self.body.run(t)
        if self.takeoff_at is not None and t >= self.takeoff_at:
            self.takeoff_at = None
        if self.body.y > 5000:
            raise RuntimeError("fell out of the map")

    def _world(self, until: float) -> None:
        """The world up to `until`, in steps of DT at most."""
        while self.wt < until - 1e-12:
            t = min(until, self.wt + DT)
            dt = t - self.wt
            b = self.sim.b
            was_air = b.state == "air"
            self._move(t)
            if self.thrown and b.state == "air":                # the floor's end holds a thrown body
                b.x = min(max(b.x, self.lo + 5), self.hi - 5)
            if was_air and b.state != "air":
                self.landings.append({"t": t, "x": round(b.x, 1), "what": "hit" if self.thrown else self._jump_what,
                                      "floor": b.state == "ground" and b.platform == self.node and self.lo <= b.x <= self.hi})
                self.thrown = False
            self._mobs_step(t, dt)
            self.wt = t
            if b.state == "ground" and self.takeoff_at is None and t >= self.swing_until:
                for rec in self._early:         # the body is free now: by how long that key came before it
                    rec["by"] = t - rec["t"]
                self._early = []
            if self.holds and "attack" in self.down and self.swing_until <= t and self.swing_until > -math.inf:
                self._cast(self.swing_until, True)
            if self.todo:
                due = sorted(x for x in self.todo if x[0] <= t)
                if due:
                    self.todo = [x for x in self.todo if x[0] > t]
                    for _, _, what in due:
                        what()
            if t >= self.next_round:
                self.next_round += ROUND_S
                have = {m["sp"] for m in self.mobs}
                for sp in range(len(self.spawns)):
                    if sp not in have:
                        self._spawn(sp)

    def _advance(self, until: float) -> None:
        while True:
            nxt = self.motor.keys.pump(self.now[0])
            if nxt is None or nxt > until:
                break
            self.now[0] = max(self.now[0], nxt)
        self._world(until)
        self.now[0] = until

    # ---- what the tracker would hand the brain -------------------------------------------------------------------
    def _view(self) -> tuple:
        b = self.sim.b
        slots = {}
        for use in POTION:
            if use in self.roles:
                n = self.left[use]
                slots[self.roles[use]] = {"kind": "item" if n else "empty", "id": 1 if n else None, "amount": n or None}
        us = {"seen": True, "x": b.x, "y": b.y, "place": "stand" if b.state == "ground" else "air", "node": self.node,
              "from_node": self.node, "facing": self.belief, "act": "stand", "vx": b.vx, "vy": b.vy,
              "hp": [self.hp, self.hp_max], "mp": [self.mp, self.mp_max], "exp": self.exp, "slots": slots}
        mobs = []
        for m in self.mobs:
            seen = abs(m["x"] - b.x) <= SCREEN
            state = m["state"] if seen else "offscreen"
            mobs.append(SimpleNamespace(id=m["id"], kind=m["kind"], x=m["x"], y=self._floor_y(m["x"]), node=self.node,
                                        state=state, confirmed=True, seen=seen and state in ("live", "hit"),
                                        hp=None if m["left"] == m["hits"] else m["left"] / m["hits"], vx=self._speed(m, seen)))
        return us, mobs

    def _speed(self, m, seen: bool) -> float:
        """The mob's speed as the tracker's record holds it (`vx`): its way over its last VX_S of sightings; not seen: the last value."""
        h = m.setdefault("sights", [])
        if seen:
            while len(h) > 2 and self.wt - h[0][0] > VX_S:
                del h[0]
            h.append((self.wt, m["x"]))
            if self.wt - h[0][0] >= 0.05:
                m["vx"] = (m["x"] - h[0][1]) / (self.wt - h[0][0])
        return m.get("vx", 0.0)

    def tick(self) -> bool:
        tk = self.ticks / self.fps
        self.ticks += 1
        self._advance(tk)
        us, mobs = self._view()
        self._advance(tk + 0.020)               # the tick's own time: the frame -> the brain
        keys = self.motor.tick(tk)
        if self.buffs is not None:
            self.buffs.update(tk)
            self._body()
        c = self.brain.combat
        was_walk, was_ap, was_passed, was_step, was_priced = c.walk, c.approach, set(c.passed), c.step, c.priced
        acts, stop = self.brain.step(tk, us, mobs, keys, [], None if self.buffs is None else self.buffs.until,
                                     self.expected)
        for a in acts:
            if type(a).__name__ == "Cast":
                s = self.brain.situation
                self.buff_asks.append({"t": tk, "name": a.role.split(":", 1)[1], "late": self.brain.buff.late,
                                       "box": len(s.box[-1]) + len(s.box[1]), "play": a})
        if c.step is not None and c.step is not was_step:
            o = next(o for o in c.opts if o.data["do"] in ("step", "cross") and o.data["side"] == c.step["side"])
            self.steps.append({"t": tk, "x": us["x"], **{k: o.data.get(k) for k in ("do", "side", "touch", "px", "clear", "lead", "target")}})
        elif was_step is not None and c.step is None and self.steps:
            self.steps[-1]["over"] = tk
        self._approach(tk, us["x"], acts, was_walk, was_ap, was_passed, was_priced)
        self._dead_zone(self.brain.situation)
        if stop is not None:
            self.stop = stop
            self.motor.release_all()
            return False
        self.door.see(self.brain.situation)
        self.door.do(acts, self.brain.situation)
        self.plays += [(tk, a) for a in acts if type(a).__name__ == "Play"]
        return True

    def _dead_zone(self, s) -> None:
        """The module's text, `dead`."""
        c = self.brain.combat
        if (s is not None and s.place == "stand" and s.t >= s.free_at and not c.walk
                and not any(o.data["do"] == "shot" for o in c.opts)
                and any(abs(float(s.mob_x[j]) - s.x) < DEAD_PX for j in s.level)):
            self.dead[-1] += 1.0 / self.fps
        elif self.dead[-1]:
            self.dead.append(0.0)

    def _approach(self, tk: float, x: float, acts, was_walk: int, was_ap, was_passed=frozenset(), was_priced=0) -> None:
        """The approach's record (the module's text, `approach`). `endings`: at a tick whose intents can let an
        approach's walk key go (a shot handed over, or a Walk to another side or none), WHY - "new shot" = a shot
        at a mob other than the approach's was offered that the approach had not been weighed against (`passed`:
        PLAN-utility step 2's second close, readings (a) and (b)); "its walk grew" = the approach's walk, priced from
        the places as they are now, reaches more surviving mobs than it was chosen with (`priced`: 2b-2, an approach
        whose target walks away); "let go for nothing" / "side change" = a flip
        while its mob was still valid; "at its distance" = the approach's own arrival AS THE BRAIN JUDGES IT - its
        mob no longer beyond the distance drawn from `x_cast`, where the cast will find us, or a shot at the
        approach's own mob handed over (the user, 2026-12-12); "its mob gone" = no longer seen, alive or on our
        floor; "other"."""
        c, s = self.brain.combat, self.brain.situation
        names = [type(a).__name__ for a in acts]
        self.intents += [(tk, a) for a in acts if type(a).__name__ in ("Walk", "Play")]
        k = None if was_ap is None else next((k for k, m in enumerate(s.mob_id) if int(m) == was_ap[0]), None)
        here = (k is not None and bool(s.mob_seen[k]) and bool(s.mob_live[k]) and int(s.mob_node[k]) == int(s.floor)
                and s.x_cast is not None)
        over = (float(s.mob_x[k]) - s.x_cast) * was_walk - float(s.mob_half[k]) - was_ap[1] * s.f.reach if here else None
        valid = bool(here and was_walk and over > 0)
        ends = [a for a in acts if type(a).__name__ == "Play" or (type(a).__name__ == "Walk" and a.side != was_walk)]
        if was_ap is not None and was_walk and ends:
            new = any(o.data["do"] == "shot" and o.data["target"] not in was_passed and o.data["target"] != was_ap[0]
                      for o in c.opts)
            grew = any(o.data["do"] == "approach" and o.data["touch"] > was_priced for o in c.opts)
            flip = next((a for a in ends if type(a).__name__ == "Walk"), None)
            ch = next((x["chosen"] for x in self.brain.log.get("choices", ()) if x["goal"] == "combat"), None)
            took = next((o for o in c.opts if o.name == ch), None)
            own = ("Play" in names and took is not None and took.data["do"] == "shot"
                   and took.data["target"] == was_ap[0])                # a shot at its own mob: it arrived
            why = ("let go for nothing" if flip.side == 0 else "side change") if valid and "Play" not in names \
                and flip is not None else "new shot" if new else "its walk grew" if grew and valid and not own \
                else "at its distance" if own or (here and not valid) \
                else "its mob gone" if not here else "other"
            if k is None:
                how = "gone from the state"
            elif not here:
                how = (f"seen {bool(s.mob_seen[k])}, live {bool(s.mob_live[k])}, on our floor "
                       f"{int(s.mob_node[k]) == int(s.floor)}")
            else:
                how = f"{over:+.1f} px beyond the distance drawn ({was_ap[1]:.3f} R), from x_cast"
            self.endings[tk] = (why, f"mob {was_ap[0]}: {how}; chosen: {ch}; intents: "
                                     + ", ".join(f"{type(a).__name__}({getattr(a, 'what', '')}{getattr(a, 'side', '')})" for a in ends))
        if valid and "Play" not in names:
            for a in acts:
                if type(a).__name__ == "Walk" and a.side != was_walk:
                    self.flips["to_wait" if a.side == 0 else "sides"] += 1
            if c.approach is not None and c.approach[0] == was_ap[0] and c.approach[1] != was_ap[1]:
                self.flips["drawn_again"] += 1
        offered = any(o.data["do"] == "approach" for o in c.opts)
        if self._ap is None:
            if c.approach is not None and any(type(a).__name__ == "Walk" and a.side for a in acts):
                self._ap = [tk, x, None, None]
        elif "Play" in names or not (offered or (c.walk and c.approach is not None)):
            self._ap[2:] = [tk, x]
            self.approaches.append(self._ap)
            self._ap = None

    def steps_report(self) -> dict:
        side, q = {"left": -1, "right": 1}, lambda v: [round(float(x), 3) for x in sorted(v)]
        away, cross = ([x for x in self.steps if x["do"] == k] for k in ("step", "cross"))
        for x in away:
            d = next((e for e in self.sent if e["t"] >= x["t"] and e["down"] and side.get(e["role"]) == x["side"]), None)
            u = d and next((e for e in self.sent if e["t"] > d["t"] and not e["down"] and e["role"] == d["role"]), None)
            x["went_on"] = not (u and u["t"] <= x.get("over", -1.0) + 0.15)
            if not x["went_on"] and d["t"] - x["t"] < 0.2:      # (its key was not down already: a step on from a walk)
                x.update(walked=abs(u["x"] - d["x"]), hold=u["t"] - d["t"], in_swing=d["swing"])
        for x in self.steps:
            nxt = next((c["t"] for c in self.casts if c["t"] > x["t"]), math.inf)
            x["touched"] = any(x["t"] <= t < nxt for t, _ in self.touches)
        made = [x for x in away if "walked" in x]
        at = lambda k: [q(x[k] for x in made)[round(p * (len(made) - 1))] for p in (0.1, 0.5, 0.9)] if made else None      # noqa: E731
        return {"n": len(away), "went_on": sum(x["went_on"] for x in away), "crossings": len(cross), "px": at("walked"), "hold": at("hold"),
                "in_swing": round(sum(x["in_swing"] for x in made) / len(made), 3) if made else None,
                "clear": [round(x["clear"], 1) for x in cross], "touched": [sum(x["touched"] for x in away), sum(x["touched"] for x in cross)],
                "touch_forecast": [sum(x["touch"] >= 1 for x in away), sum(x["touch"] >= 1 for x in cross)]}

    def approach_report(self) -> dict:
        side = {"left": -1, "right": 1}
        presses, down, short = [], {}, []
        away = {x["t"] for x in self.steps}
        ends = sorted(self.endings)
        for e in self.sent:
            if e["role"] not in side:
                continue
            if e["down"]:
                down[e["role"]] = e["t"]
            elif e["role"] in down:
                t0 = down.pop(e["role"])
                last = next(((t, a) for t, a in reversed(self.intents) if t <= t0 and (
                    type(a).__name__ == "Play" or a.side == side[e["role"]])), (None, None))
                if type(last[1]).__name__ == "Walk" and last[0] not in away:
                    presses.append(round(e["t"] - t0, 4))
                    if e["t"] - t0 < 0.2:       # why it was let go: the last ending after its own Walk, before its up
                        tk = next((t for t in reversed(ends) if last[0] < t <= e["t"]), None)
                        why, how = self.endings[tk] if tk is not None else ("no ending found", "")
                        short.append({"t": round(t0, 3), "hold": round(e["t"] - t0, 4), "why": why, "how": how,
                                      "tick": tk})
        presses.sort()
        secs = sum(a[2] - a[0] for a in self.approaches)
        px = sum(abs(a[3] - a[1]) for a in self.approaches)
        return {"to_wait": self.flips["to_wait"], "sides": self.flips["sides"], "drawn_again": self.flips["drawn_again"],
                "presses": {"n": len(presses), "min": presses[0] if presses else None,
                            "median": round(statistics.median(presses), 4) if presses else None,
                            "max": presses[-1] if presses else None, "under_0.2": sum(1 for h in presses if h < 0.2),
                            "short_why": dict(Counter(x["why"] for x in short)), "short": short},
                "approaches": len(self.approaches), "seconds": round(secs, 1),
                "px_s": round(px / secs, 1) if secs else None, "walk_speed": float(self.reg["us.walk_speed"])}

    def buffs_report(self) -> dict | None:
        """The module's text, `buffs`."""
        if self.buffs is None:
            return None
        up, casts = {}, self.buff_casts
        ends = [t for t, _ in self.buff_runs[1:]] + [self.seconds]
        for name in {c["name"] for c in casts}:
            runs = [(t0, t1) for (t0, on), t1 in zip(self.buff_runs, ends) if name in on]
            holes = [b[0] - a[1] for a, b in zip(runs, runs[1:])]
            up[name] = {"share": round(sum(b - a for a, b in runs) / self.seconds, 4),
                        "casts": sum(c["name"] == name for c in casts), "longest_without": round(max(holes, default=0.0), 2)}
        lead = sorted(round(c["was"] - c["t"], 2) for c in casts if c["was"] is not None)
        pair = sorted(b["t"] - a["t"] for a, b in zip(casts, casts[1:]) if a["name"] != b["name"] and b["t"] - a["t"] < 2.0)
        downs = {n: [e["t"] for e in self.sent if e["down"] and e["role"] == f"buff:{n}"] for n in up}
        return {"up": up, "late_max": round(max((-x for x in lead), default=0.0), 2), "leads": lead,
                "with_a_mob_in_the_box": sum(1 for a in self.buff_asks if a["box"] and not a["late"]),
                "urgent": sum(1 for a in self.buff_asks if a["late"]), "asked": len(self.buff_asks),
                "pairs": [len(pair), round(statistics.median(pair), 3) if pair else None],
                "unconfirmed": sum(1 for a in self.buff_asks if not a["play"].over and a["t"] < self.seconds - 2.0),
                "taps": round(sum(map(len, downs.values())) / max(len(casts), 1), 2)}

    def run(self, seconds: float) -> "Arena":
        self._body()
        try:
            while self.ticks / self.fps < seconds and self.tick():
                pass
        except RuntimeError as e:
            if "out of the map" not in str(e):
                raise
            self.fell = f"{e} at {self.wt:.2f} s, the last landing {self.landings[-1:]}"
        self.seconds = self.ticks / self.fps
        return self

    # ---- the gate's numbers --------------------------------------------------------------------------------------
    def report(self) -> dict:
        f = self.brain.situation.f
        c = self.brain.combat
        g = c.gaps(f)
        sw = f.swing_s
        # each cast's own gesture: the Motor's handle that planned it (its draw says which of the style's gaps it took)
        planned = sorted(((ct, p, p.handle) for _, p in self.plays if p.handle is not None for ct in p.handle.casts),
                         key=lambda x: x[0])
        for x in self.casts:
            k = min(range(len(planned)), key=lambda k: abs(planned[k][0] - x["t"]), default=None)
            x["play"], x["h"] = (planned[k][1], planned[k][2]) if k is not None and abs(planned[k][0] - x["t"]) < 0.1 else (None, None)
        names = {"jump-shot, a walk key down": ("jump_shot", 1, f.cycle(g["off"], g["move"])),
                 "jump-shot, standing": ("jump_shot", 0, f.cycle(g["off"], g["stand"])),
                 "ground shot": ("ground_shot", None, sw + g["ground"])}
        by, resid = {k: [] for k in names}, []
        held = []
        for a, b in zip(self.casts, self.casts[1:]):
            gap = b["t"] - a["t"]
            if b["held"]:
                held.append(gap)
                continue
            p, h = b["play"], b["h"]
            if (p is None or p.anchor != "free" or not sw + 0.07 <= gap <= sw + 0.33 or a["play"] is None
                    or a["held"] or a["play"].what != p.what):
                continue                        # a run's gap: two shots of one kind, the second placed on the free moment
            for k, (what, walk, target) in names.items():
                if p.what == what and (walk is None or int((h.draw or {}).get("walk", 0)) == walk):
                    by[k].append(gap)
                    resid.append(gap - target)
        rhythm = {k: {"n": len(v), "median": round(statistics.median(v), 4) if v else None, "target": round(names[k][2], 4),
                      "apart": round(abs(statistics.median(v) - names[k][2]), 4) if v else None} for k, v in by.items()}
        rhythm["all"] = {"n": len(resid), "apart": round(abs(statistics.median(resid)), 4) if resid else None}
        rhythm["hold"] = {"n": len(held), "median": round(statistics.median(held), 4) if held else None, "target": sw}
        # a gesture's FIRST action key-down (the jump key - or the attack key of a chord that begins with it, as 2 % of
        # the user's do) must find the body free: no swing of the shot before, no flight
        # THE RULE'S ROW: no jump key-down before the body is free. Judged on each gesture's own FIRST jump key-down
        # (a second press in mid-flight is the instance's own, made to do nothing: PLAN-motor M2) unless the chord
        # began with its attack key (2 % of the user's do: that jump press falls in its own swing). `raw`: the body
        # was not free at that key-down; `early`: by more than the Motor can know - half a frame period (a landing
        # is the first air FRAME less half a period + the air time: E7) + this world's step.
        jk, ak = self.roles["jump"], self.roles["attack"]
        own = set()
        for _, p in self.plays:
            ds = sorted((e[0], e[4]) for e in getattr(p.handle, "presses", ()) if e[4] in (jk, ak))
            if ds and p.what in ("jump_shot", "back_shot") and ds[0][1] == jk:
                own.add(round(ds[0][0], 4))
        first = [r for r in self.firsts if r["role"] == "jump" and any(abs(r["t"] - o) < 0.002 for o in own)]
        knocked, first = sum(1 for r in first if r["knocked"]), [r for r in first if not r["knocked"]]
        tol = 0.5 / self.fps + DT
        air = sum(1 for x in self.casts if x["target"] is None)
        kinds = Counter(("hold" if x["held"] else "backward jump-shot" if x["what"] == "back_shot" else
                         "ground shot" if x["what"] != "jump_shot" else
                         "moving jump-shot" if x["moving"] else "jump-shot in place") for x in self.casts)
        backs = [x for x in self.casts if x["what"] == "back_shot" and not x["held"]]
        ms = sorted(self.brain.ms)
        dead = [round(x, 2) for x in self.dead if x]
        return {"seconds": round(self.seconds, 1), "casts": len(self.casts), "kinds": dict(kinds), "rhythm": rhythm,
                "jumps": {"keys": len(self.jumps), "own": len(first), "raw": sum(1 for r in first if not r["free"]),
                          "early": sum(1 for r in first if not r["free"] and r["by"] > tol),
                          "early_by_max": round(max((r["by"] for r in first if not r["free"]), default=0.0), 4),
                          "knocked": knocked},
                "air": {"n": air, "share": round(air / max(len(self.casts), 1), 4),
                        "habit": self.style.combat["air_share"]},
                "wrong_way": sum(1 for x in self.casts if x["belief"] != x["facing"]),
                "back": {"n": len(backs), "share": round(len(backs) / max(len(self.casts), 1), 4),
                         "wrong_way": sum(1 for x in backs if x["belief"] != x["facing"]),
                         "landings": sum(1 for x in self.landings if x["what"] == "back_shot"),
                         "off_floor": sum(1 for x in self.landings if x["what"] == "back_shot" and not x["floor"]),
                         "landings_off": sum(1 for x in self.landings if not x["floor"])},
                "kills": self.kills, "hits_taken": self.hits_taken, "hp": self.hp, "stop": self.stop,
                "touches": len(self.touches),
                "touches_a_kill": round(len(self.touches) / self.kills, 4) if self.kills else None,
                "dead": {"s": round(sum(self.dead), 2), "longest": max(dead, default=0.0), "stretches": dead},
                "falls": sum(1 for x in self.landings if x["what"] != "hit" and not x["floor"]) + (self.fell is not None),
                "fell": self.fell,
                "stuck": c.stats["stuck"], "stats": dict(c.stats), "refused": self.door.refused,
                "buffs": self.buffs_report(), "approach": self.approach_report(), "steps": self.steps_report(),
                "confirmed": dict(self.door.confirmed), "missed": self.door.missed,
                "late_landings": self.door.late_landings,
                "down_at_end": sorted(self.motor.held()),
                "ms": {"p50": round(ms[len(ms) // 2], 4), "p90": round(ms[int(0.9 * (len(ms) - 1))], 4)} if ms else {}}
