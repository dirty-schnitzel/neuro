"""WHAT A PLAYER SEES OF A WORLD, as the bot sees the game: its camera, a picture that comes late through the capture card, two numbers told later still, our name tag lost
behind the scenery, and our place as the tracker's own code makes it out of that. (The user in the window sees the world as it is now: draw/show.py.)

    eye = Eye(world)                        the world run on with the game's camera after it; everybody who watches one world shares one eye
    eye.run(t);  eye.key(t, role, down);  eye.corner()
    look = Look(eye, keys, cfg)
    while look.due <= until: eye.run(look.due); look.take()          the pictures, taken when the card takes them
    look.arrive(n / fps)                    the next of them is here; the bot's belief of the card's lateness, `look.L`, goes on
    seen = look.tell(n / fps, events)       what the tracker makes of it, with our own key events up to it -> Seen

THE TIMES (17 live card hunts: a jump key -> the first look in the air 107 ms). A picture is PICTURE_S old when it arrives (Settings.delays.picture); the brain's keys go out HANDS_S
after that. A look is dated ITS ARRIVAL LESS L, as card/hunt.py dates it: L begins at the two together and is learned from our own jumps by the real card/lateness.py.
TOLD LATE  our HP falls HP_S after the hit (12 hits); a new mob is told, and is news, BORN_S after its birth, while it still fades in. (A death is told when it is seen: the mob falls at the second star.) A mob's HP
           is what its meter shows: a whole cast in one step, by a clock of its own (World._tell); one step in 140 (UNREAD) is not read at all, for something lies over it, and the mob
           has the HP it had until its next.
OUT OF VIEW a mob is remembered where it was told last for as long as the tracker does it (config Track.offscreen_s) and then let go: seen again it has another number. One that was never in the
           picture is not told at all (`Remembered`).
THE PICTURE'S MOMENT wanders: what moves is seen where it is WANDER_S (sd) earlier or later than the pictures' even beat says, by nearly the same as in the last picture (WANDER_KEEP). It is a fit on the
           Swamp hunts, not an explained cause; it gives the walk speeds the live tracker reads and the spread of jump key -> first look in the air on the other maps too (PLAN-simulator 7e). The
           bot's lateness takes no notice of it. PLACES come in whole px, ours and the mobs', as the tracker hands them on.
A MOB'S SPEED (`vx`) is the tracker's: its way over its last sightings (`Walked`), held while it is not seen; never the world's own.
IN VIEW    a mob whose middle is in the picture's 700 px over the HUD's bar and under none of the windows over it (WINDOWS).
THE NAME TAG is hidden where a recording of the map lost it (data/tag_holes.json: how often in each cell of 60 px, and for how long), by the reader the bot's code has: the whole tag or nothing, or,
           since 2026-12-27 (config `hidden`), what is seen of it and of our body: that one loses us on 0.3 to 1.6 % of the looks. A map with no recording hides it nowhere.
A MOB THAT IS THERE AND NOT TOLD (data/mob_holes.json, `Covers`). Behind the grass, in a portal's light, under us or another mob the tracker loses one for a while, one Jr. Necki of The Murky Swamp II
           in one look of five, a Ligator in one of sixty. Where and for how long a hole begins is drawn from the recordings, for each kind its own; in it the mob is remembered where it was told last ("hidden", not seen) or forgotten, and comes
           back as a new one. One that falls in a hole is told falling only if the hole ends first; and the fall itself of a small kind is lost now and then, for good (its `falls` there). A mob just thrown at
           is covered no oftener than any other. A map with no such recording tells every mob in the picture.
OUR PLACE  track/us.py's Place, fed the feet in whole px (or nothing) and our own keys: standing, in the air or on a rope, on what, how fast.

Nothing here changes the world: it is only run on, as anybody's clock would."""
import functools
import json
import math
from collections import deque
from typing import NamedTuple

from ..card.lateness import Lateness
from ..nav.camera import TICK_S, VIEW, Camera
from ..track.graph import PLACES
from ..track.us import GRAB, Place
from .rules import shown
from .sheet import DATA
from .world import World

PICTURE_S, HANDS_S = 0.040, 0.027
WANDER_S, WANDER_KEEP = 0.010, 0.95     # (KEEP: from one look to the next at 30 a second)
W, H = 1366.0, 700.0
MINIMAP = (0.0, 0.0, 215.0, 195.0)
WINDOWS = (MINIMAP, (1140.0, 45.0, 1366.0, 160.0), (930.0, 620.0, 1085.0, 705.0))       # over the picture: the minimap's, the game's own at the right, the hotkeys (perception/hud.py, which the bot's Situation.view has)
MIDDLE_PX = 20.0                        # a mob's middle over its feet
BORN_S, HP_S = 0.18, 0.42               # (409 births on K3, N5 and K1: first found at 18 % of its fading in, 0.82 s long, and confirmed 0.03 s later)
ICON_S = 0.35                           # Dark Sight's icon is on the picture this long after its MP are gone (five casts: 0.5-0.75 s after the key, the MP 0.17-0.31)
UNREAD = 0.007                          # of the steps of a mob's HP meter: 18 of 2,524 casts whose mob was told all through (two Swamp hunts, hunts 1, 2, a, Ant Tunnel IV, eight recordings; docs/game_rules.md F2 says why it was 0.062)
CELL_PX = 60
SEEN_X = 1.6                            # the cells' shares are of the user's own path on that recording: x this for ours
STAYS = 0.5                             # a cell that hid the tag at least so often hides it for as long as we are in it
BLINK = {"air": 0.010}                  # a look on its own with no tag: this share in the air ...
BLINK_ELSE = 0.0026                     # ... and standing or on a rope (only where the map has a recording)
WALKS = {"left": -1, "right": 1}
ON_US, ON_MOB = (30.0, 60.0), (35.0, 25.0)              # px sideways and in height: what lies so near is over a mob (tools/sim/s7d_unseen.py, which measured with the same)
COVERS = True                           # are the mobs hidden that data/mob_holes.json says? (A world's own `COVERS` comes before it: the tests', tools/sim/s7d_runs.py's)
NEW_NAME = 1_000_000                    # a mob that was forgotten comes back under a number from here on; one that was let go out of the picture under one from twice that on


def view_at(corner: tuple, windows: tuple = WINDOWS) -> tuple:
    """(left, top, right, bottom) of the picture with that corner on the map, and the windows over it alike."""
    x, y = corner
    return (x, y, x + W, y + H), tuple([(x + a, y + b, x + c, y + d) for a, b, c, d in windows])


def in_view(x: float, y: float, view: tuple) -> bool:
    """Is that point of the map in the picture (`view_at`), under none of its windows?"""
    (x0, y0, x1, y1), windows = view
    return x0 <= x < x1 and y0 <= y < y1 and not any(a <= x < c and b <= y < d for a, b, c, d in windows)


class Eye:
    """A world and the game's camera on it, which moves every 30 ms (nav/camera.py): whoever runs the world on, does it here, so the camera sees every one of its moments. The world
    goes on the same however it is cut into steps."""

    def __init__(self, world: World):
        self.w, self.camera, self._read = world, Camera(shown(world.map.graph.bounds, *VIEW)), len(world.events)
        self.track = None                       # who writes down what is where, 30 times a second (measures.Track), or None
        self.camera.t = world.t
        self._follow(world.t)

    @property
    def t(self) -> float:
        return self.w.t

    def corner(self) -> tuple:
        """The picture's left top corner on the map."""
        return self.camera.x, self.camera.y

    def run(self, t: float) -> None:
        q = self.track
        while q is not None and q.due <= t + 1e-9:
            self._run(q.due)
            q.take(self)
        self._run(t)

    def _run(self, t: float) -> None:
        w, c = self.w, self.camera
        while c.t + TICK_S <= t + 1e-9:
            w.run(c.t + TICK_S)
            self._follow(c.t + TICK_S)
        w.run(t)
        self._again()

    def key(self, t: float, role: str, down: bool) -> None:
        self.run(t)
        self.w.key(t, role, down)
        if self.track is not None:
            self.track.key(t, role, down)
        self._again()

    def _follow(self, t: float) -> None:
        self._again()
        b = self.w.body_now()
        self.camera.run(t, b.x, b.y)

    def _again(self) -> None:
        """Another place after a death: the camera is there at once, as on a new map; its beat goes on."""
        ev = self.w.events
        if self._read != len(ev):
            back, self._read = any(e.what == "back" for e in ev[self._read:]), len(ev)
            if back:
                b, self.camera.x = self.w.body_now(), None
                self.camera.run(self.camera.t, b.x, b.y)


class Mob(NamedTuple):
    """A mob as the tracker tells it."""
    id: int
    kind: int
    x: float
    y: float
    node: int
    state: str                          # "live", "hit", "dying"; "offscreen": out of view, remembered; "hidden": in the picture and not found (`Covers`), remembered
    seen: bool                          # in view, and alive as far as one can see
    hp: float | None                    # the share left; None: never hit
    confirmed: bool = True
    vx: float = 0.0                     # px/s sideways over its last sightings (`Walked`)


class Seen(NamedTuple):
    t: float                            # the look's time as the bot dates it
    arrival: float
    us: dict                            # the tracker's record of us
    mobs: list
    news: list                          # its events: {"ev": "mob_new", ...}
    view: tuple                         # what of the map the picture shows: (left, top, right, bottom), (the windows over it, alike)
    at: tuple | None                    # our feet as the name tag gives them, whole px; None: hidden


class Covers:
    """The mobs of the picture as the tracker finds them, on a map with recordings of it."""

    def __init__(self, holes: dict, luck, fps: float):
        """`holes`: the map's of data/mob_holes.json; `luck(i)`: the stream of mob i, its own whoever else is in the picture."""
        self.lost_falls = {int(i): q["falls"] for i, q in holes.items() if "falls" in q}             # {"cells", "else": how often its fall is lost where it is covered, and elsewhere; "forgot": after how many s it is forgotten}
        self.kinds = {int(i): ({tuple(map(int, k.split(","))): v for k, v in q["cells"].items()}, q["us"], q["mob"], q["else"]) for i, q in holes.items()}        # (0: a kind no recording has)
        self._luck, self.fps, self.scale = luck, fps, 30.0 / fps            # (the shares are of 30 looks a second)
        self.streams, self.names, self.new, self.n = {}, {}, NEW_NAME, 0            # `n`: the look
        self.falls: dict = {}                           # a mob that falls -> the hole it fell in, or None: it is told
        self.now, self.last, self.at = {}, {}, {}       # of a mob: the hole it is in, how it was told last, and the last look it was in the picture (another one before this: neither counts any more)

    def where(self, m, x: float, y: float, alive: list) -> list:
        """What covers it there: [looks, the holes begun]."""
        cells, us, mob, other = self.kinds.get(m.kind) or self.kinds[0]
        q = cells.get((int(m.x // CELL_PX), int(m.y // CELL_PX)))
        if q is not None:
            return q
        if abs(m.x - x) < ON_US[0] and abs(m.y - y) < ON_US[1]:
            return us
        return mob if any(o is not m and abs(o.x - m.x) < ON_MOB[0] and abs(o.y - m.y) < ON_MOB[1] for o in alive) else other

    def of(self, mobs: list, x: float, y: float) -> list:
        """What is told of a picture's mobs, with us at x, y."""
        alive, out = [m for m in mobs if m.seen], []
        self.n = n = self.n + 1
        for m in mobs:
            i = m.id
            if not m.seen:                              # (it falls, or is out of the picture)
                q = self._falling(m) if m.state == "dying" else m._replace(id=self.names[i]) if i in self.names else m
                if q is not None:
                    out.append(q)
                continue
            if self.at.get(i) != n - 1:
                self.now.pop(i, None)
                self.last.pop(i, None)
            self.at[i], h = n, self.now.get(i)
            if h is None:
                r = self.streams.get(i)
                if r is None:
                    r = self.streams[i] = self._luck(i)
                looks, holes = self.where(m, x, y, alive)
                if r.random() * looks < len(holes) * self.scale:
                    secs, forgot = r.choice(holes)
                    h = self.now[i] = [max(1, round(secs * self.fps)), None if forgot is None else round(forgot * self.fps)]
            told = m._replace(id=self.names[i]) if i in self.names else m
            if h is None:
                self.last[i] = told
                out.append(told)
                continue
            q = self._covered(i, h, told)
            if q is not None:
                out.append(q)
            if h[0] <= 0:
                del self.now[i]
        return out

    def _covered(self, i: int, h: list, told):
        """One look of mob i in the hole h -> where it is remembered; None: it is forgotten."""
        q = None
        if h[1] is not None and h[1] <= 0:
            if h[1] == 0:
                self.names[i], self.new = self.new, self.new + 1
        else:
            q = self.last.get(i, told)._replace(state="hidden", seen=False)
        h[0] -= 1
        if h[1] is not None:
            h[1] -= 1
        return q

    def _falling(self, m):
        """What is told of a mob that falls: its fall; or nothing of it, while the hole it fell in goes on or when the fall itself is lost."""
        i = m.id
        if i not in self.falls:
            here = self.at.get(i) == self.n - 1         # (it was in the picture a look ago)
            h, q = self.now.pop(i, None) if here else None, self.lost_falls.get(m.kind)
            if h is None and q is not None and here and i in self.last:
                cells, r = (self.kinds.get(m.kind) or self.kinds[0])[0], self.streams[i]
                if r.random() < q["cells" if (int(m.x // CELL_PX), int(m.y // CELL_PX)) in cells else "else"]:
                    h = [10 ** 9, round(r.choice(q["forgot"]) * self.fps)]
            self.falls[i] = h
        h = self.falls[i]
        if h is not None and h[0] > 0:
            return self._covered(i, h, m)
        return m._replace(id=self.names[i]) if i in self.names else m


class Remembered:
    """What the tracker holds of the mobs out of the picture (track/mobs.py: `out_since`)."""

    def __init__(self, keeps: float):
        """`keeps`: s, config Track.offscreen_s."""
        self.keeps, self.new = keeps, 2 * NEW_NAME
        self.last, self.names = {}, {}                  # a mob -> [since when it is out, how it was told last]; ... -> its present number

    def of(self, mobs: list, t: float) -> list:
        out, last = [], {}
        for m in mobs:
            if m.state != "offscreen":
                m = m._replace(id=self.names[m.id]) if m.id in self.names else m
                out.append(m)
                last[m.id] = [None, m]
                continue
            i = self.names.get(m.id, m.id)
            q = self.last.get(i)
            if q is None:                               # (never seen, or let go)
                continue
            q[0] = t if q[0] is None else q[0]
            if t - q[0] > self.keeps:
                self.names[m.id], self.new = self.new, self.new + 1
                continue
            last[i] = q
            out.append(q[1]._replace(state="offscreen", seen=False))
        self.last = last
        return out


class Walked:
    """How fast the tracker takes a mob to go: track/mobs.py's rule, from the places it is told at. (tests/test_sim_look.py holds the two together.)"""

    def __init__(self, cfg):
        """`cfg`: config.Track."""
        self.long, self.least, self.keeps = cfg.vx_s, cfg.vx_min_s, cfg.offscreen_s
        self.of: dict = {}                              # a mob's number -> [its sightings (t, x), its speed]

    def tell(self, mobs: list, t: float) -> list:
        """The picture's mobs of t, each with its speed."""
        out, of = [], {}
        for m in mobs:
            q = self.of.get(m.id)
            if m.state in ("offscreen", "hidden"):      # (the last one is held; the tracker lets one go that was out of the picture for so long)
                if q is not None and t - q[0][-1][0] <= self.keeps:
                    of[m.id] = q
                    m = m._replace(vx=q[1])
                else:
                    m = m._replace(vx=0.0)
            else:
                q = of[m.id] = q if q is not None and t - q[0][-1][0] <= self.keeps else [[], 0.0]
                h = q[0]
                h.append((t, m.x))
                while len(h) > 2 and t - h[0][0] > self.long:
                    h.pop(0)
                t0, x0 = h[0]
                if t - t0 >= self.least:
                    q[1] = (m.x - x0) / (t - t0)
                m = m._replace(vx=q[1])
            out.append(m)
        self.of = of
        return out


class Look:
    """`keys`: role -> the key's name, the player's; `cfg`: config.Config; `swing_s`: () -> our swing's length as the player knows it; `tag_luck`: random.Random."""

    def __init__(self, eye: Eye, keys: dict, cfg, swing_s=None, fps: float = 30.0, tag_luck=None):
        w = self.w = eye.w
        self.eye, self.keys, self.fps = eye, keys, fps
        delay = w.settings.delays.picture
        self.D = PICTURE_S if delay is None else delay
        self.late = Lateness(cfg.check, self.D + HANDS_S, keys.get("jump"), swing_s or (lambda: w.now.swing))
        self.L = self.late.L
        self.stop: list | None = None           # [when, why] the lateness ends a live hunt: whoever plays obeys it (players/brain.py)
        self.n = 0                              # the next picture's number
        self.pictures: deque = deque()          # taken, not here yet
        self._now = self._news = None
        self._read, self.births, self.hurt = 0, [], []          # [(when told, the event)], [(when told, how much)]
        self._had, self._slots = None, {}       # the potions left when the hotkeys were told last, and how
        self.icons: list = []                   # Dark Sight's icon: [(since when, is it on the picture)]
        self.track, self.held, self.facing = Place(w.map.graph, cfg.track), set(), 1
        self.whole = getattr(w, "WHOLE_TAG", not hasattr(cfg, "hidden"))        # the reader of before: the whole tag or nothing (tools/sim/old_rules.py says so)
        self.luck, self.unread = tag_luck or w.luck.of("look", "tag"), getattr(w, "UNREAD", UNREAD)                 # (tools/sim/old_rules.py has its own)
        self.meter_luck = w.luck.of("look", "meter") if self.unread else None
        self.meters: dict = {}                  # mob -> [since when its meter shows what it shows, the HP it was last read]
        holes = _holes()["whole" if self.whole else "part"].get(str(w.settings.map)) or {"cells": {}, "seconds": [0.0], "blink": {"air": 0.0, "else": 0.0}}
        self.cells, self.seconds, self.blink = {tuple(map(int, k.split(","))): v for k, v in holes["cells"].items()}, holes["seconds"], holes.get("blink")
        self.hidden, self.cell, self.hides = 0, None, False
        all_ = self.sees_all = getattr(w, "SEES_ALL", False)                    # (today's simulator, tools/sim/old_rules.py: every mob, from its birth on and always; one window)
        self.wander = 0.0 if all_ else WANDER_S                                 # (0: every picture at its beat)
        self._keep = WANDER_KEEP ** (30.0 / fps)
        self._new, self._off, self.wander_luck = self.wander * math.sqrt(1.0 - self._keep ** 2), 0.0, w.luck.of("look", "wander") if self.wander else None
        self.floors = w.map.terrain.floors if self.wander else {}
        self.walked, self.memory = getattr(w, "WALKED", Walked)(cfg.track), None if all_ else Remembered(cfg.track.offscreen_s)
        holes = None if all_ or not getattr(w, "COVERS", COVERS) else _mob_holes().get(str(w.settings.map))
        self.covers = None if holes is None else Covers(holes, lambda i: w.luck.of("look", "covered", i), fps)

    # ---- the picture, when it is taken ----------------------------------------------------------------------------------
    @property
    def due(self) -> float:
        """When the next picture is taken: the world has to be there."""
        return max(0.0, self.n / self.fps - self.D)

    def view(self) -> tuple:
        return view_at(self.eye.corner(), WINDOWS[:1] if self.sees_all else WINDOWS)

    def take(self) -> None:
        """The world as a picture of now shows it."""
        self._events()
        s, view = self.w.state(), self.view()
        off = self._wanders()
        mobs = [self._mob(m, s.t, view) for m in s.mobs if self.sees_all or m.born <= 0 or s.t >= m.born + BORN_S - 1e-9]
        mobs = mobs if self.covers is None else self.covers.of(mobs, s.us.x, s.us.y)
        mobs = mobs if self.memory is None else self.memory.of(mobs, s.t)
        self.pictures.append((self.n, self._us(s, off), self.walked.tell(mobs, s.t), view))
        self.n += 1

    def _wanders(self) -> float:
        """How much later than its beat this picture was taken, s."""
        if self.wander:
            self._off = self._off * self._keep + self.wander_luck.gauss(0.0, self._new)
        return self._off

    def _where(self, u, off: float) -> tuple:
        """Our feet `off` s from now, going on as we do."""
        if not off or u.place == "rope" or not u.vx and not u.vy:
            return u.x, u.y
        x = u.x + u.vx * off
        if u.place == "air":
            return x, u.y + u.vy * off
        f = self.floors[u.node]
        x = f.left if x < f.left else f.right if x > f.right else x
        return x, f.y(x)

    def _events(self) -> None:
        ev = self.w.events
        for e in ev[self._read:]:
            if e.what == "birth":
                if e.t > 0:
                    self.births.append((e.t + (0.9 if self.sees_all else BORN_S) + self.D, {"ev": "mob_new", "id": e.mob, "kind": e.kind, "how": "faded in"}))
            elif e.what == "touch" and e.hit:
                self.hurt.append((e.t + HP_S, e.lost))
            elif e.what == "buff" and e.name not in self.w.sheet.buffs:         # Dark Sight
                self.icons.append((e.t + ICON_S, True) if e.until else (e.t, False))
        self._read = len(ev)

    def _us(self, s, off: float = 0.0) -> dict:
        u = s.us
        x, y = self._where(u, off)
        if u.potions != self._had:                      # (told anew when one was drunk: nobody writes in it)
            self._had = dict(u.potions)
            self._slots = {self.keys[use]: {"kind": "item" if n else "empty", "id": 1 if n else None, "amount": n or None} for use, n in u.potions.items() if use in self.keys}
        hp = u.hp
        if self.hurt:
            self.hurt = [x for x in self.hurt if x[0] > s.t]
            hp = min(u.hp_max, hp + sum(x[1] for x in self.hurt))
        return {"seen": True, "x": x, "y": y, "place": u.place, "node": u.node, "from_node": u.floor, "facing": u.facing, "act": "stand", "vx": u.vx, "vy": u.vy,
                "hp": [hp, u.hp_max], "mp": [u.mp, u.mp_max], "exp": u.exp, "slots": self._slots}

    def _mob(self, m, t: float, view: tuple) -> Mob:
        x, y, state, hp = m.x, m.y, m.state, self._meter(m)
        if not self.sees_all:
            x, y = (x + m.v * self._off + 0.5) // 1.0, (y + 0.5) // 1.0
        seen = in_view(x, y - MIDDLE_PX, view)
        state = state if seen else "offscreen"
        return Mob(m.id, m.kind, x, y, m.node, state, seen and state in ("live", "hit"), hp)

    def _meter(self, m) -> float | None:
        """The share its meter was last read to show."""
        if m.meter is None or not self.unread:
            return None if m.meter is None else m.meter / m.hp_max
        q = self.meters.setdefault(m.id, [None, None])
        if q[0] != m.meter_at:                          # a step: read, or not until the next
            q[0] = m.meter_at
            if self.meter_luck.random() >= self.unread:
                q[1] = m.meter
        return None if q[1] is None else q[1] / m.hp_max

    # ---- ... and when it is here ----------------------------------------------------------------------------------------
    def arrive(self, t: float) -> None:
        """The picture that comes at t is here, before anybody has looked at it; L goes on."""
        n = round(t * self.fps)
        while self.pictures[0][0] < n:
            self.pictures.popleft()
        self._now = self.pictures.popleft()
        ids = {m.id for m in self._now[2] if m.seen}
        self._news = [e for when, e in self.births if when <= t and e["id"] in ids]
        self.births = [x for x in self.births if x[0] > t]
        self.late.step()
        self.L = self.late.L

    def tell(self, t: float, events) -> Seen:
        """What the tracker makes of the picture that came at t. `events`: our key events up to its time, {"t", "key", "down"}, as the Motor hands them out."""
        _, us, mobs, view = self._now
        for e in events:
            (self.held.add if e["down"] else self.held.discard)(e["key"])
            if e["down"] and e["key"] in GRAB:
                self.track.grab_t = max(self.track.grab_t, e["t"])
            if e["down"] and e["key"] in WALKS:
                self.facing = WALKS[e["key"]]
        at = None if self.tag_hidden(us) else (float(math.floor(us["x"] + 0.5)), float(math.floor(us["y"] + 0.5)))
        p = self.track
        seen = p.update(t - self.L, at, self.held, True)
        if p.x is None:
            us = {**us, "seen": False}
        else:
            us = {**us, "seen": seen, "x": p.x, "y": p.y, "place": PLACES[p.place], "node": p.node, "from_node": p.from_node, "vx": p.vx, "vy": p.vy, "facing": self.facing}
        why = self.late.look(t, events, us["seen"], us["place"], us["y"], us["hp"][0])
        if why and self.stop is None:
            self.stop = [round(t, 2), why]
        return Seen(t - self.L, t, us, mobs, self._news, view, at)

    def icon(self, t: float) -> bool:
        """Is Dark Sight's icon on the picture that came at t?"""
        return next((on for since, on in reversed(self.icons) if since <= t - self.D), False)

    def tag_hidden(self, us: dict) -> bool:
        """Our name tag is behind the map's scenery in this look."""
        if self.hidden > 0:
            self.hidden -= 1
            return True
        cell, luck = (int(us["x"] // CELL_PX), int(us["y"] // CELL_PX)), self.luck
        if not self.whole:
            if cell != self.cell:
                self.cell, (visits, secs) = cell, self.cells.get(cell, (1, ()))
                if luck.random() < len(secs) / visits:
                    self.hidden = max(0, round(luck.choice(secs) * self.fps) - 1)
                    return True
            return luck.random() < self.blink["air" if us["place"] == "air" else "else"]
        if cell != self.cell:
            self.cell, (looks, lost) = cell, self.cells.get(cell, (1, 0))
            hides = luck.random() < SEEN_X * lost / looks
            self.hides = hides and lost / looks >= STAYS
            if hides and not self.hides:
                self.hidden = max(0, round(luck.choice(self.seconds) * self.fps) - 2)
                return True
        return self.hides or bool(self.cells) and luck.random() < BLINK.get(us["place"], BLINK_ELSE)


def _holes() -> dict:
    return json.loads((DATA / "tag_holes.json").read_text(encoding="utf-8"))


@functools.lru_cache(1)
def _mob_holes() -> dict:
    return json.loads((DATA / "mob_holes.json").read_text(encoding="utf-8"))
