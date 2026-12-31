"""THE BOT AS A PLAYER: the utility brain (brain/utility), the Motor with the hands' style (motor/), the Door between them (runtime/door.py), all as they are in a live hunt, on a
world of the simulator. The Motor's keys go into that world and nowhere else: what it is given to press with is `Brain._send`, and nothing that could press a real key is loaded.

    b = Brain(Eye(world), seed, {"marks": [16, 58], "buffs": True})
    b.step() -> bool        one look (30 a second): on to it, what it shows, what the brain does about it; False: the brain stopped, `b.stop` says why
    b.to(t)                 every look due by t, and the world to t itself (a window's way; the run is the same however it is cut)

A LOOK, as card/hunt.py has it: the picture taken look.PICTURE_S ago arrives at n / fps; TICK_S later the Motor's tick hands our keys so far out; HANDS_S after the arrival the tracker has told us and
the mobs, the brain decides, the Door hands it to the Motor. Between them the Motor's key clock runs on the world's time: each key at its own due time.
ITS FACTS (`reg`, a registry of its own: the character's, the map's mobs') are the tracker's, so what a tracker measures in a hunt is made here from what the world tells: `_facts`; what it measures
of us - the lags from our keys to the picture, our walk, what a potion gives - by its own code out of what the bot is told: `Measured`.

THE OPTIONS (Settings.player.options; `Options`): marks, likeness, buffs, rests, style, humanize, trust, fps, tune."""
import functools
import json
from dataclasses import dataclass, field, fields
from pathlib import Path
from types import SimpleNamespace

from ...brain.utility import Utility
from ...brain.utility import style as styles
from ...config import Config
from ...humanize import Humanizer
from ...motor import gestures as G
from ...motor.library import Library
from ...motor.motor import Motor
from ...nav.body import motion_of
from ...nav.links import Nets
from ...runtime.door import Door, Expected
from ...track import facts as F
from ...track.kinds import kinds
from ...track.measure import CAST_STEP_S, SelfMeasure, casts_a_kill
from ..look import HANDS_S, Eye, Look
from ..world import ASSETS


TICK_S = 0.001                          # s: a picture's arrival -> the Motor's tick (card/hunt.py `_loop`: before the picture is read. The Motor takes what it measures there off every reaction of the hand)


class Wrong(ValueError):
    """Options that cannot be."""


@dataclass
class Options:
    marks: list | None = None                                   # platform mode: the floors it stays on; None: it roams the map
    likeness: float = 1.0                                       # how near to the player's habits it chooses
    buffs: bool = False                                         # it casts its buffs itself (else the ones of Settings.character run all the time, or none)
    rests: bool = False
    style: str = "user"                                         # styles/<name>.brain.json
    humanize: bool = True
    trust: bool = True                                          # Combat trusts the facts it was given
    fps: float = 30.0                                           # looks a second
    tune: dict = field(default_factory=dict)                    # any other config value of this run: {"utility.walk_on": False}

    @classmethod
    def of(cls, d: dict) -> "Options":
        known = [f.name for f in fields(cls)]
        for k in d:
            if k not in known:
                raise Wrong(f"player.options.{k}: no such option of the brain ({', '.join(known)})")
        return cls(**d)

    def config(self) -> Config:
        cfg = Config()
        cfg.utility.rest = self.rests
        cfg.utility.safe_end = False                            # (a run ends at the brain's own stop; `tune` "utility.safe_end": it goes to a safe place first)
        for k, v in self.tune.items():
            part, _, name = k.lower().partition(".")
            if not hasattr(getattr(cfg, part, None), name):
                raise Wrong(f"player.options.tune: no config value {k}")
            setattr(getattr(cfg, part), name, v)
        return cfg


@functools.lru_cache(16)
def _mobs(map_id: int) -> dict:
    """{kind: its client file} of every kind the map's file names."""
    m, out = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8")), {}
    for s in m.get("mobs") or []:
        p = ASSETS / "mobs" / str(s["id"]) / "mob.json"
        if s["id"] not in out and p.exists():
            out[s["id"]] = json.loads(p.read_text(encoding="utf-8"))
    return out


BUILT_S = 1.5                           # s: a hunt's child process has a new table of links after 1.0, 1.4, 1.8 s (the three maps, 2026-12-26)


class Tables(Nets):
    """THE MOVER'S TABLES OF LINKS, one for each state of our facts (Haste on, off). In a hunt a new one is built beside it by a child process while the old one serves on, and is there when
    that PC is done. Here it is there BUILT_S of the RUN'S time after it was asked for: the same seed gives the same run on any PC. Built once a process, then kept for every run."""
    built: dict = {}

    def __init__(self, nets: Nets, map_id: int, clock):
        self.map, self.hand, self.points, self.now, self.failed = nets.map, nets.hand, nets.points, nets.now, None
        self._kept, self._thread, self._asked = {nets.now.net.motion: nets.now}, None, None
        self._of, self._clock = (map_id, repr(nets.map.cfg), tuple(nets.points)), clock

    def table(self, motion):
        key = (*self._of, motion)
        if key not in self.built:
            self.built[key] = self._build(motion)
        return self.built[key]

    def follow(self, motion) -> None:
        while motion != self.now.net.motion:
            if motion in self._kept:
                self.now = self._kept[motion]
            elif self._asked is None:
                self._asked = motion, self._clock() + BUILT_S
            elif self._clock() >= self._asked[1]:
                self._kept[self._asked[0]], self._asked = self.table(self._asked[0]), None
            else:
                return


def steady(brain: Utility, map_id: int, clock) -> Tables | None:
    """That brain's tables on the run's clock; None: it has none (one of before 2026-12-25, which exam.py lets play its own hunts again)."""
    ways = getattr(brain.combat.where, "ways", None)
    if ways is None:
        return None
    recut = ways.recut

    def anew():
        recut()
        ways.nets = Tables(ways.nets, map_id, clock)
    ways.recut, ways.nets = anew, Tables(ways.nets, map_id, clock)
    return ways.nets


class Measured:
    """track/measure.py's SelfMeasure on the player's registry, fed look by look as perception/perceiver.py `_ours` feeds it. A cast is known by its MP step: the last key-down of the attack key that can
    have made it (track/events.py's rule for a cast with a key of its own; a held key's next cast is no case)."""

    def __init__(self, reg, prof, attack: str, key: str, L: float):
        """`attack`: the skill's name, `key`: its key; `L`: the lateness the looks are dated with."""
        self.of, self.reg, self.key, self.L = SelfMeasure(reg, prof, log=lambda line: None), reg, key, L
        self.cost, self.t, self.mp, self.down = reg.get(f"skill.{attack}.mp"), 0.0, None, []

    def moved(self, L: float) -> None:
        """Before a look is told: L went on, and the cases of the lags with it."""
        if L != self.L:
            self.of.clock_moved(L - self.L, self.t)
            self.L = L

    def look(self, t: float, us: dict, place, held, keys) -> None:
        self.t = t
        self.of.update(t, SimpleNamespace(place=place, seen=us["seen"], exact=True, hp=us["hp"], mp=us["mp"], held=held), keys)
        self.down = [k for k in self.down if t - k <= CAST_STEP_S] + [k["t"] for k in keys if k["down"] and k["key"] == self.key]
        mp = us["mp"][0]
        if self.mp is not None and self.mp - mp == self.cost and self.down and self.down[-1] <= t:
            k = self.down.pop()
            self.of.cast_seen(k, t, self.key, "key", k + self.reg.get("us.swing_s"))
        self.mp = mp


class Brain:
    def __init__(self, eye: Eye, seed: int = 1, options: dict | None = None, record=None):
        """`record`: who writes down what it does (record.Record), or None."""
        o, w = Options.of(options or {}), eye.w
        self.options, self.eye, self.w = o, eye, w
        cfg = self.cfg = o.config()
        prof = self.prof = w.sheet.prof
        self.reg = reg = F.base(cfg)
        F.add_profile(reg, prof, active=tuple(w.sheet.always))
        kinds(_mobs(w.settings.map), [], reg)
        self.graph, self.fps = w.map.graph, o.fps
        self.marks = None if o.marks is None else frozenset(o.marks)
        self.now = eye.t                        # the hand's clock: the world's, up to the look that is on
        self.lib = Library.load(Path(styles.STYLES) / f"{cfg.motor.style or cfg.utility.hands}.json", seed=seed, humanize=o.humanize)
        hz = Humanizer(cfg.humanize.jitter if o.humanize else 0.0, seed)
        self.roles = G.roles_of(prof)
        self.role_of = {k: r for r, k in self.roles.items()}
        self.motor = Motor(self._send, lambda: True, hz, cfg.humanize, clock=lambda: self.now, style=self.lib, roles=self.roles, facts=reg, period=1.0 / o.fps,
                           attack_holds=w.sheet.holds, mcfg=cfg.motor)
        self.motor.keys.repeat = None           # (Windows' own repeat of a held key: nothing here listens for it)
        self.style = styles.load(o.style)
        self.brain = Utility(cfg, reg, prof, self.style, hz, w.settings.map, self.graph, o.likeness, area=self.marks, hands=self.lib)
        self.brain.combat.trust = o.trust
        self.door = Door(self.motor, self.style, hz, cfg.utility, self.graph)
        self.expected = Expected(self.motor)
        self.look = Look(eye, self.roles, cfg, lambda: reg.get("us.swing_s"), o.fps)
        self.motor.lateness = self.brain.look.late = self.look.L
        tables = steady(self.brain, w.settings.map, lambda: self.now)
        self.buffs = F.Buffs(reg, prof) if o.buffs else None
        if o.buffs and tables is not None:      # (built now: a window's picture would wait for it later)
            names = tuple(w.sheet.buffs)
            for i in range(1, 2 ** len(names)):
                f = F.base(cfg)
                F.add_profile(f, prof, active=tuple(n for k, n in enumerate(names) if i >> k & 1))
                tables.table(motion_of(f))
        self.n, self.stop, self.running = 0, None, True         # (running: pictures are taken)
        self.measured = Measured(reg, prof, w.sheet.attack, self.roles["attack"], self.look.L)
        self._handed: list | None = None        # our keys, handed out for the look whose picture has come and that is not decided yet
        self.killed: dict = {}                  # mob kind -> the casts each kill took
        self._read, self._acts = len(w.events), {}
        self.record = record
        if record is not None:
            record.of(self)

    # ---- its keys -------------------------------------------------------------------------------------------------------
    def _send(self, key: str, up: bool) -> None:
        """The Motor presses a key: into the world, and nowhere else."""
        role, r = self.role_of[key], self.record
        self._run(self.now)
        if r is not None:
            r.key(self.now, key, role, not up)
        self.eye.key(self.now, role, not up)
        self._told()

    def _keys(self, until: float) -> None:
        """The world on to `until`, every key at its due time."""
        while (due := self.motor.keys.pump(self.now)) is not None and due <= until:
            self.now = max(self.now, due)
        self._run(until)
        self.now = until

    def _run(self, t: float) -> None:
        r = self.record
        while r is not None and r.due <= t:
            self.eye.run(r.due)
            r.measure()
        self.eye.run(t)
        self._told()

    def _advance(self, until: float) -> None:
        """... and the pictures that will be shown later taken on the way."""
        while self.running and self.look.due <= until + 1e-9:
            self._keys(max(self.look.due, self.now))
            self.look.take()
        self._keys(max(until, self.now))

    # ---- what the world tells -------------------------------------------------------------------------------------------
    def _told(self) -> None:
        ev = self.w.events
        for e in ev[self._read:] if self._read != len(ev) else ():
            self._facts(e)
            if self.record is not None:
                self.record.event(e)
        self._read = len(ev)

    def _facts(self, e) -> None:
        """What a tracker measures in a hunt: the casts a kill of a kind takes, from its first kills on (track/measure.py's own window and rule), and a buff of ours that runs."""
        if e.what == "kill":
            ev, done = self.cfg.events, self.killed.setdefault(e.kind, [])
            done.append(e.casts)
            if len(done) >= ev.hits_first:
                self.reg.put(f"hits.{e.kind}.{self.w.sheet.attack}", casts_a_kill(done, ev.hits_rank, ev.hits_window), "casts a kill", "the simulator", e.t)
        elif self.buffs is not None:
            if e.what == "act":
                self._acts[e.name] = e.t
            elif e.what == "buff" and e.until is not None:
                self.buffs.on_cast(self._acts[e.name], e.name, e.t)

    def _arrives(self) -> None:
        """The next look's picture is here, and the Motor hands out our keys up to its time."""
        t, look = self.n / self.fps, self.look
        self._advance(t)
        look.arrive(t)
        self.motor.lateness = self.brain.look.late = look.L
        self.measured.moved(look.L)
        self._advance(t + TICK_S)
        self._handed = self.motor.tick(t - look.L)

    # ---- a look ---------------------------------------------------------------------------------------------------------
    def step(self) -> bool:
        t, look, r = self.n / self.fps, self.look, self.record
        if self._handed is None:
            self._arrives()
        keys, self._handed = self._handed, None
        self.n += 1
        self._advance(t + HANDS_S)
        if self.buffs is not None:
            self.buffs.update(t)
        rest = getattr(self.brain, "rest", None)
        if rest is not None and rest.wants_icon:                                # (as runtime/hunt_utility.py `_icon`)
            rest.icon = look.icon(t)
            if self.buffs is not None:
                self.buffs.hidden(rest.icon, t)
        seen = look.tell(t, keys)
        if look.stop is not None:                                               # (card/hunt.py: before the brain sees this look)
            self.motor.release_all()
            self.stop, self.running = look.stop[1], False
            return False
        self.measured.look(seen.t, seen.us, look.track, look.held, keys)
        if r is not None:
            r.before(seen)
        acts, self.stop = self.brain.step(seen.t, seen.us, seen.mobs, keys, seen.news, None if self.buffs is None else self.buffs.until, self.expected, seen.view)
        self.stop = self.stop or getattr(self.brain, "planned", None)           # (a safe end is over: the hunt's loop would exit the game; an older hunt's own brain has none, exam.py)
        if r is not None:
            r.after(seen, acts)
        if self.stop is not None:
            self.motor.release_all()
            self.running = False
            return False
        s = self.brain.situation
        self.door.see(s)
        self.door.do(acts, s)
        return True

    def to(self, t: float, enough=lambda: False) -> None:
        """`enough()`, asked after each look: then no further this time."""
        while self.stop is None and self.n / self.fps + HANDS_S <= t + 1e-9:
            self.step()
            if enough():
                return
        self.on(t)

    def on(self, t: float) -> None:
        """His hands and the world to t, no look of his before it."""
        if self.running and self._handed is None and self.n / self.fps + TICK_S <= t:
            self._arrives()
        self._advance(t)

    def let_go(self) -> list:
        """The end: every key up; -> the roles still down half a second later. No picture is taken after it."""
        self.motor.release_all()
        self.running = False
        self._advance(self.now + 0.5)
        return sorted(self.w.down)

    def close(self) -> None:
        """The key clock's handles given back to Windows."""
        self.motor.stop()
