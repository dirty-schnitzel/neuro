"""ONE RUN: a player in a world, from its settings. No window, no picture; the same settings give the same run, to the last event.

    r = Run(Settings(map=10001011, character=Character("Neuralz"), fill=13, seed=3, player=Player("brain", {"marks": [16, 58]})))
    r.film = []                             (kept for `save`: a row a look)
    r.run(600.0).floors()                   -> the numbers of a hunt on a whole map; `report()`: the rhythm and what Combat promises (players/record.py says what each is)
    r.save(folder)                          a hunt's folder, as tools/brain/sim_exam.py and sim_clocks.py read one
    r = Run(...).watch();  r.run().measures()       the figures of measures.py, one definition for every player
Many runs, and two settings compared: experiment.py (python -m neuro sim run | compare).

THE FOLDER, a live hunt's (ticks.jsonl, keys.jsonl, log.txt) and what no hunt has: settings.json, the whole run; events.jsonl, everything the world told; looks.jsonl (measures.Track's,
when it was watched); and MARK, which says that all of it is simulated, and holds the run's digest. The log's first line says it too. tools/data/corpus.py refuses such a folder: nothing simulated is ever filed as a recording.

WHAT IS READ OF A RUN: kills, casts, touches, hits_taken, sent, landings, exp_steps, film,
lines, events_log, stop, fell, died, late_stop, seconds, mobs, body, graph, reg, brain, motor, cfg, cap, hp, mp, wt, node, picture, let_go."""
import functools
import hashlib
import json
import math
import subprocess
from pathlib import Path

from . import measures as M
from .events import row
from .look import Eye
from .settings import ASSETS, Settings
from .world import Fell, World

MARK = "simulated.json"
REPO = Path(__file__).resolve().parents[2]


class Unknown(ValueError):
    """Settings.player names nobody who plays by himself."""


@functools.lru_cache(1)
def commit() -> str | None:
    """The engine's commit, for what is saved; "-dirty": with changes that are in no commit."""
    try:
        return subprocess.run(["git", "describe", "--always", "--dirty", "--abbrev=40", "--exclude=*"], cwd=REPO, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip() or None
    except OSError:
        return None


# ---- what a run is made of --------------------------------------------------------------------------------------------------
DOOR = "neuro/runtime/door.py"              # the classes between brain and Motor
OWN = ("neuro/brain", "neuro/motor", "neuro/track", "neuro/config.py", "neuro/humanize.py", "neuro/card/lateness.py", "neuro/nav/links.py", "neuro/nav/navmap.py", "neuro/nav/selfstate.py",
       "neuro/nav/sim.py", DOOR, "styles")  # what a hunt brings of its own (nav/navmap.py: its brain reads a number there; nav/selfstate.py: the mover's of before 2026-12-25 did; nav/sim.py: until
#                                             2026-12-28 its track/facts.py read two)
NOT_ENGINE = ("app", "draw", "exam.py", "tape.py", "experiment.py", "maps.py", "hunts.json", "recordings.json", "sim_seen.json", "offer.json")


def engine_files() -> list:
    """All that makes a run of this engine but the brain's side (`OWN`), and what reads its figures (hunt.py, measures.py: a kept forecast holds them)."""
    sim = Path(__file__).resolve().parent
    files = [p for p in sorted(sim.rglob("*")) if p.suffix in (".py", ".json") and p.relative_to(sim).parts[0] not in NOT_ENGINE and p.name not in NOT_ENGINE]
    files += [REPO / "neuro" / p for p in ("nav/body.py", "nav/camera.py", "facing.py", "profile.py", "gamedata.py")]
    return files + sorted((REPO / "profiles").rglob("*.toml")) + [ASSETS / "manifest.json"]


def own_files() -> list:
    """The brain's side of this folder (`OWN`): what a run of the present bot is made of beside the engine's files."""
    out = []
    for o in OWN:
        p = REPO / o
        out += [q for q in sorted(p.rglob("*") if p.is_dir() else [p]) if q.suffix in (".py", ".json", ".toml") and q.is_file()]
    return out


def _digest(files: list) -> str:
    h = hashlib.sha256()
    for p in files:
        h.update(p.relative_to(REPO).as_posix().encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:10]


def fingerprint() -> str:
    """Of the engine's files: a forecast made by the same ones is the same. What a hunt brings of its own is not in it: no run of a hunt loads the present one's."""
    return _digest(engine_files())


def code() -> str:
    """Of all a run of the present bot is made of, as it lies there now: what `commit` cannot tell apart, two states with changes that are in no commit. (Not cached: the files may change.)"""
    return _digest(engine_files() + own_files())


def player_of(eye: Eye, settings: Settings, record=None):
    """Settings.player, on that world. (The brain is loaded only here: a world played by hand needs none of it.)"""
    p = settings.player
    if p.name != "brain":
        raise Unknown(f"player.name = {p.name!r}: only \"brain\" plays by himself")
    from .players.brain import Brain
    return Brain(eye, settings.seed, p.options, record)


class Run:
    def __init__(self, settings: Settings, world: World | None = None):
        """`world`: one of those settings ready made (a tool's or a test's own class of world), instead of the engine's."""
        from .players.record import Record
        self.settings = settings
        self.world = world or World(settings)
        self.eye = Eye(self.world)
        self.record = Record()
        self.player = player_of(self.eye, settings, self.record)
        self.seconds = 0.0

    def run(self, seconds: float | None = None) -> "Run":
        """On to that time, to the player's own stop, to a death that is the end (Settings.again_s), or to a fall out of the map."""
        end = self.settings.seconds if seconds is None else seconds
        while self.goes_on(end):
            self.step()
        return self

    def goes_on(self, end: float) -> bool:
        """Is there another look before `end`?"""
        p = self.player
        return p.n / p.fps < end and (self.settings.again_s is not None or self.world.dead == math.inf) and p.stop is None and self.fell is None

    def step(self) -> None:
        """One look."""
        p = self.player
        try:
            p.step()
        except Fell as e:
            self.record.fell = f"{e}, the last landing {self.record.landings[-1:]}"
        self.seconds = p.n / p.fps

    def let_go(self) -> list:
        """The end: every key up; -> what is still down half a second later. Nothing goes on after it."""
        return self.player.let_go()

    def close(self) -> None:
        self.player.close()

    def floors(self) -> dict:
        return self.record.floors(self.seconds)

    def report(self) -> dict:
        return self.record.report(self.seconds)

    # ---- its figures ----------------------------------------------------------------------------------------------------
    def watch(self) -> "Run":
        """Before the run: a look 30 times a second and every key are written down, for `measures`. The run stays the same."""
        self.eye.track = M.Track(self.eye)
        return self

    def measures(self) -> dict:
        """The figures of the hunt so far (measures.py says what each is)."""
        q = self.eye.track
        return M.measure(self.world.events, M.facts(self.world, self.seconds), None if q is None else q.looks, () if q is None else q.keys, self.lines)

    def digest(self) -> str:
        """Two runs with the same one are the same, to the last event and key."""
        h = hashlib.sha256()
        for e in self.world.events:
            h.update(json.dumps(row(e)).encode())
        h.update(json.dumps([(x["t"], x["role"], x["down"]) for x in self.sent]).encode())
        return h.hexdigest()

    # ---- the folder -----------------------------------------------------------------------------------------------------
    def save(self, folder) -> Path:
        r, folder = self.record, Path(folder)
        if r.film is None:
            raise ValueError("nothing was filmed: set `film` to a list before the run")
        folder.mkdir(parents=True, exist_ok=True)
        s = Settings.from_dict({**self.settings.to_dict(), "engine": commit()})
        mark = {"simulated": True, "by": "neuro/sim (python -m neuro sim)", "engine": s.engine, "changed": s.changed(), "marks": self.world.sheet.marks, "seconds": self.seconds, "stop": self.stop, "fell": self.fell,
                "events": len(self.world.events), "digest": self.digest()}
        (folder / MARK).write_text(json.dumps(mark, indent=1) + "\n", encoding="utf-8", newline="\n")              # (first: no moment without it)
        s.save(folder / "settings.json")
        steps, exp, k = sorted(r.exp_steps), 0, 0
        with open(folder / "ticks.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for q in r.film:
                while k < len(steps) and steps[k][0] <= q["obs"]["t"]:
                    exp, k = exp + steps[k][1], k + 1
                q["obs"]["exp_points"] = exp
                f.write(json.dumps(q) + "\n")
        with open(folder / "keys.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for x in r.sent:
                f.write(json.dumps({"t": round(x["t"], 4), "key": x["key"], "down": x["down"], "role": x["role"]}) + "\n")
        with open(folder / "events.jsonl", "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"head": M.facts(self.world, self.seconds)._asdict()}) + "\n" + "".join(json.dumps(row(e)) + "\n" for e in self.world.events))
        if self.eye.track is not None:
            with open(folder / "looks.jsonl", "w", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps({"head": M.Look._fields}) + "\n" + "".join(json.dumps(q) + "\n" for q in self.eye.track.looks))
        with open(folder / "log.txt", "w", encoding="utf-8", newline="\n") as f:
            f.write(f"0.00s SIMULATED, not the game: {s.character.profile}, seed {s.seed}, engine {s.engine}{''.join(f'; {x}' for x in s.changed())}\n"
                    f"0.00s map recognised: {s.map}\n0.00s reach {float(self.reg['us.throw_px'])} px\n")
            for t, x in r.lines:
                f.write(f"{t:8.2f}s {x}\n")
        return folder

    # ---- what is read of it ---------------------------------------------------------------------------------------------
    film = property(lambda s: s.record.film, lambda s, v: setattr(s.record, "film", v))
    casts = property(lambda s: s.record.casts)
    sent = property(lambda s: s.record.sent)
    kills = property(lambda s: s.record.kills)
    touches = property(lambda s: s.record.touches)
    hits_taken = property(lambda s: s.record.hits_taken)
    landings = property(lambda s: s.record.landings)
    exp_steps = property(lambda s: s.record.exp_steps)
    firsts = property(lambda s: s.record.firsts)
    lines = property(lambda s: s.record.lines)
    events_log = property(lambda s: s.record.events_log)
    died = property(lambda s: s.record.died)
    fell = property(lambda s: s.record.fell)
    stop = property(lambda s: s.player.stop)
    late_stop = property(lambda s: s.player.look.stop)
    L = property(lambda s: s.player.look.L)
    brain = property(lambda s: s.player.brain)
    motor = property(lambda s: s.player.motor)
    reg = property(lambda s: s.player.reg)
    cfg = property(lambda s: s.player.cfg)
    graph = property(lambda s: s.world.map.graph)
    body = property(lambda s: s.world.body_now())
    cap = property(lambda s: s.world.fill)
    wt = property(lambda s: s.world.t)
    node = property(lambda s: s.world.node)
    hp, hp_max = property(lambda s: s.world.hp), property(lambda s: s.world.hp_max)
    mp, mp_max = property(lambda s: s.world.mp), property(lambda s: s.world.mp_max)

    @property
    def mobs(self) -> list:
        """Every mob now, a table each (read it, never write it). `hits` and `left` count its HP, not the casts it takes."""
        kinds = self.world.kinds
        return [{**m._asdict(), "hits": m.hp_max, "left": m.hp, "body": kinds[m.kind].box, "fly": kinds[m.kind].flies} for m in self.world.state().mobs]

    def picture(self) -> tuple:
        return self.player.look.view()


__all__ = ["Run", "MARK", "OWN", "Unknown", "code", "commit", "engine_files", "fingerprint", "player_of"]
