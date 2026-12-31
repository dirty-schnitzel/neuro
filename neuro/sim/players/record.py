"""WHAT THE BRAIN DID IN A RUN, written down beside it: the numbers its gates are judged on (`floors`, `report`), its log's lines, and a hunt's record (`film`). Everything is made from the
world's events, the brain's own log and the keys as sent; nothing here is read by the brain or the world. Kills, casts, touches and hits are measures.py's counts, the figures of any player.
NOT ITS DEFINITION, and left as its users read it: `grounds` (a kill counts for the ground of the last cast at the mob, there for the one that killed it); `buffs` (as the bot believes them to
run, there as they did); `air` (below).

`floors()`  a hunt on a whole map (PLAN-movement's gate): kills by the ground thrown from, stuck, the ways taken and failed, off the marks and home again, a choice of an unmarked place
`report()`  the rhythm and what Combat promises (PLAN-utility's gate):
  rhythm     the cast -> cast gaps of a run (between the swing + 0.07 s and the swing + 0.33 s), by the second shot's kind, against the rule's cycle with the style's own gaps for that
             kind (OurFacts.cycle: the later of the swing's end and the landing + the gap)
  jumps      `early`: a gesture's own first jump key-down that found the body in a swing or in the air by more than the Motor can know - but for the ones in a hit's flight (`knocked`)
  touches    the touches, `hits_taken` the hits among them, `touches_a_kill` (None: no kill)
  dead       THE DEAD ZONE: the seconds we stood with the body free, no walk key asked down, no shot on offer and a mob on our floor within DEAD_PX of us
  steps      the steps away and the jumps over a mob: how far, how long held, how many begun in a swing, the forecast's clearing, the ones with a touch before the next cast
  buffs      (options.buffs) each buff's share of the run and its longest gap, the leads before its end, the casts asked for with a mob in the box
  falls      the landings off the floors we hunt on, a hit's flights apart; `fell`: the run ended out of the map. (A rope caught is no landing)
  air        the casts with no mob in the star's band where the game took the key, as a share of the casts. One that a star in the air will kill and that still stands is a mob here
             (the user, 2026-12-28), though the star passes it over: `passed`, so many casts; measures.py's "casts that hit nothing" has them
  back       the backward jump-shots and where they landed
  approach   the walks up to a mob: let go for nothing (`to_wait`), swapped for the other side (`sides`), its key's holds and why the short ones were let go (`_ending`)
`film`      set to a list before the run: a row a look as card/hunt.py writes ticks.jsonl; `exp_steps`: when the EXP number changes on a recording after the killing key, by how much"""
import math
import random
import statistics
from collections import Counter

from ...motor import gestures as G
from ...nav.body import AIR
from ..measures import counted

DEAD_PX = 90.0
EXP_AFTER_KEY = (0.44, 0.47, 0.49, 0.50, 0.52, 0.54, 0.55, 0.56, 0.58, 0.60, 0.61, 0.63, 0.64, 0.66)      # s, the killing key -> the EXP number (a recording's)
WALKED_S = 0.05                         # a walk key's up -> where our way of it is measured to
KNOWS_S = 1 / 60                        # `early`: a landing is told by the world's grid, so the free moment is known this finely, beside half a look
HOME_S = 15.0                           # `late_home`: this much later than the leash and the way home (None: a way home of the run is not known, so neither is what came late)
SIDES = {"left": -1, "right": 1}


def _name(a) -> str:
    return type(a).__name__


class Record:
    def __init__(self, exp_luck: random.Random | None = None):
        self.exp_luck, self.film = exp_luck, None
        self.casts: list = []                   # {"t", "held", "air", "facing", "belief", "what", "moving", "target", "ground", "home"}
        self.sent: list = []                    # every key: {"t", "key", "role", "down", "x", "swing"}
        self.firsts: list = []                  # every jump and attack key-down: was the body free, by how long not
        self.jumps: list = []                   # (when, the body free then) of every jump key-down
        self.plays, self.intents = [], []       # (when, the intent) of every Play; of every Walk and Play
        self.touches: list = []                 # (when, a hit)
        self.landings: list = []                # {"t", "x", "what", "floor": on a floor we hunt on}
        self.exp_steps: list = []
        self.lines, self.events_log = [], []    # the brain's own (when, text)
        self.kills = self.hits_taken = 0
        self.by_ground = Counter()              # kills by the ground we threw from
        self.dropped: list = []
        self.died = self.fell = None
        self.steps, self.approaches, self.endings, self.flips = [], [], {}, Counter()
        self._stepped = None                    # the brain's own of the last of `steps`
        self.dead = [0.0]
        self.buff_casts, self.buff_asks, self.buff_runs = [], [], []
        self.gone_wrong: list = []              # a `go` or an approach to an unmarked place
        self.away: list = []                    # [off the marks since, until, node, the way home's seconds foretold then (None: the brain cannot tell)]
        self.where_s: Counter = Counter()       # seconds by what the goal was doing
        self.lone: list = []                    # seconds standing with nothing done, a stretch each
        self._early, self._ups, self._numbers = [], [], {}
        self._jump_what, self._ap, self._was, self._acts, self._landed = None, None, None, {}, -math.inf

    def of(self, player) -> None:
        self.p, self.b, self.w = player, player.brain, player.w
        self.exp_luck = self.exp_luck or self.w.luck.of("record", "exp")
        self._runs()

    # ---- the keys and the world -----------------------------------------------------------------------------------------
    def key(self, t: float, key: str, role: str, down: bool) -> None:
        """A key about to be sent; the world is at t."""
        w = self.w
        self._freed()
        body, swing = w.body_now(), t < w.swing_until
        rec = {"t": t, "key": key, "role": role, "down": down, "x": body.x, "swing": swing}
        self.sent.append(rec)
        if role in SIDES:
            if not down:
                self._ups.append(rec)
        if down and role in ("jump", "attack"):
            free = w.free()
            first = {"t": t, "role": role, "free": free, "swing": swing, "by": 0.0, "knocked": body.mode == AIR and body.why == "thrown"}
            self.firsts.append(first)
            if not free:
                self._early.append(first)
            if role == "jump":
                self.jumps.append((t, free))
                last = self.b.combat.last
                self._jump_what = None if last is None else last.what

    def _freed(self) -> None:
        """The body is free now: by how long the keys before came before it."""
        if self._early and self.w.free():
            for rec in self._early:
                rec["by"] = max(0.0, max(self.w.swing_until, self._landed) - rec["t"])
            self._early = []

    @property
    def due(self) -> float:
        """When it wants to see the world next: where a walk's key-up left us (`measure`)."""
        return self._ups[0]["t"] + WALKED_S if self._ups else math.inf

    def measure(self) -> None:
        self._ups.pop(0)["x"] = self.w.body_now().x

    def event(self, e) -> None:
        what, w = e.what, self.b.combat.where
        if what == "cast":
            last = self.b.combat.last
            self._numbers[e.cast] = len(self.casts)
            self.casts.append({"t": e.t, "held": e.held, "air": e.air, "facing": e.facing, "belief": SIDES.get(self.p.motor.expect.facing(e.t), 1), "what": None if last is None else last.what,
                               "moving": bool(last and last.moving), "target": None, "ground": w.P.ground_of(e.node), "home": w.home(e.node)})
        elif what == "target":
            self.casts[self._numbers[e.cast]]["target"] = e.mob
        elif what == "kill":
            self.kills += 1
            c = next(c for c in reversed(self.casts) if c["target"] == e.mob)                      # (the last one at it: one more may be in the air)
            self.by_ground[c["ground"]] += 1
            self.exp_steps.append((c["t"] + self.exp_luck.choice(EXP_AFTER_KEY), e.exp))
        elif what == "touch":
            self.touches.append((e.t, e.hit))
            self.hits_taken += e.hit
        elif what == "landing" and e.node is not None:
            self._landed = e.t
            if e.t >= self.w.swing_until:       # (free now: a cast may follow before the next look)
                for rec in self._early:
                    rec["by"] = max(0.0, e.t - rec["t"])
                self._early = []
            self.landings.append({"t": e.t, "x": round(e.x, 1), "what": "hit" if e.after == "thrown" else self._jump_what, "floor": w.home(e.node)})
        elif what == "death" and self.died is None:
            self.died = round(e.t, 2)
        elif what == "drop":
            self.dropped.append(round(e.t, 2))
        elif what == "act":
            self._acts[e.name] = e.t
        elif what == "buff" and e.until is not None:
            was = next((c["end"] for c in reversed(self.buff_casts) if c["name"] == e.name), None)
            self.buff_casts.append({"name": e.name, "t": self._acts[e.name], "was": was, "end": e.until})
            self._runs()

    def _runs(self) -> None:
        on = None if self.p.buffs is None else self.p.buffs.active
        if on is not None and (not self.buff_runs or self.buff_runs[-1][1] != on):
            self.buff_runs.append((self.w.t, on))

    # ---- a look ---------------------------------------------------------------------------------------------------------
    def before(self, seen) -> None:
        """The brain is about to be asked."""
        c = self.b.combat
        self._was = c.walk, c.approach, set(c.passed), c.step, c.priced
        self._freed()
        self._runs()
        if self.film is not None:
            self.film.append({"obs": {"t": round(seen.t, 4), "me_map": seen.at, "hp_now": seen.us["hp"][0], "mp_now": seen.us["mp"][0], "exp_points": 0, "cam": [seen.view[0][0], seen.view[0][1]],
                                      "mobs": [{"id": m.id, "mob": m.kind, "x": round(m.x, 1), "y": round(m.y, 1), "platform": m.node, "state": m.state, "unseen": 0} for m in seen.mobs]},
                              "mode": "COMBAT", "timings": {}})

    def after(self, seen, acts) -> None:
        """What it answered."""
        b, c, t, log = self.b, self.b.combat, seen.arrival, self.b.log
        walk, ap, passed, step, priced = self._was
        s = b.situation
        if self.film is not None:                                               # which goal had the look (the exam leaves the rests out), and the mover's own rows
            w = ((log.get("goals") or {}).get("combat") or {}).get("terms", {}).get("where") or {}
            self.film[-1]["timings"]["u"] = {"fg": log.get("fg"), "goals": {"combat": {"terms": {"where": {k: w[k] for k in ("moves", "body") if k in w}}}}}
        for a in acts:
            if _name(a) == "Cast":
                self.buff_asks.append({"t": t, "name": a.role.split(":", 1)[1], "late": b.buff.late, "box": len(s.box[-1]) + len(s.box[1]), "play": a})
            elif _name(a) in ("Walk", "Play"):
                self.intents.append((t, a))
                if _name(a) == "Play":
                    self.plays.append((t, a))
        if c.step is not None and c.step is not step and c.step is not self._stepped:       # (one that goes on after its shot was taken back is no new one)
            self._stepped = c.step
            side = c.step["side"] if isinstance(c.step, dict) else c.step.side                 # (a dict: the brain of a hunt of before 2026-12-29, which exam.py lets play again)
            o = next(o for o in c.opts if o.data["do"] in ("step", "cross") and o.data["side"] == side)
            self.steps.append({"t": t, "x": seen.us["x"], **{k: o.data.get(k) for k in ("do", "side", "touch", "px", "clear", "lead", "target")}})
        elif step is not None and c.step is None and self.steps:
            self.steps[-1]["over"] = t
        self._approach(t, seen.us["x"], acts, walk, ap, passed, priced)
        self._dead_zone(s)
        self._places(t, s, acts)
        self.lines += [(round(t, 2), x) for x in b.lines()]
        self.events_log += [(round(t, 2), x) for x in b.events()]

    def _places(self, t: float, s, acts) -> None:
        """Where it went: only to marked floors, home again after a fall, never idle for long."""
        c, w, log, tick = self.b.combat, self.b.combat.where, self.b.log, 1 / self.p.fps
        for ch in log.get("choices", ()):                                       # every option on offer at a choice
            if ch["goal"] == "combat":
                for o in c.opts:
                    d = o.data
                    if (d["do"] == "go" and not w.home(d["pick"].node)) or (d["do"] == "approach" and not w.home(s.floor)):
                        self.gone_wrong.append((round(t, 2), o.name))
        if self.p.marks is not None and s.seen and s.place == "stand":
            home = w.home(s.floor)
            if not home and (not self.away or self.away[-1][1] is not None):
                ways, way = getattr(w, "ways", None), None                          # (none: the brain of a hunt of before its `ways`, which exam.py lets play again)
                if ways is not None:
                    secs = ways.secs(int(s.floor), float(s.x))
                    marked = [w.home(int(n)) for n in w.P.point_node]
                    way = float(secs[marked].min())
                self.away.append([t, None, int(s.floor), way])
            elif home and self.away and self.away[-1][1] is None:
                self.away[-1][1] = t
        self.where_s[log["goals"]["combat"]["terms"]["state"] if log.get("goals") else "-"] += tick
        quiet = s.place == "stand" and s.t >= s.free_at and c.way is None and not c.walk and not acts
        if quiet:
            self.lone[-1:] = [self.lone[-1] + tick] if self.lone else [tick]
        elif not self.lone or self.lone[-1]:
            self.lone.append(0.0)

    def _dead_zone(self, s) -> None:
        c = self.b.combat
        if (s is not None and s.place == "stand" and s.t >= s.free_at and not c.walk and not any(o.data["do"] == "shot" for o in c.opts)
                and any(abs(float(s.mob_x[j]) - s.x) < DEAD_PX for j in s.level)):
            self.dead[-1] += 1.0 / self.p.fps
        elif self.dead[-1]:
            self.dead.append(0.0)

    def _approach(self, t: float, x: float, acts, was_walk: int, was, passed, priced) -> None:
        """The walks up to a mob: begun, ended, and why their key was let go."""
        c, s, names = self.b.combat, self.b.situation, [_name(a) for a in acts]
        k = None if was is None else next((k for k, m in enumerate(s.mob_id) if int(m) == was[0]), None)
        here = k is not None and bool(s.mob_seen[k]) and bool(s.mob_live[k]) and int(s.mob_node[k]) == int(s.floor) and s.x_cast is not None
        over = (float(s.mob_x[k]) - s.x_cast) * was_walk - float(s.mob_half[k]) - was[1] * s.f.reach if here else None
        valid = bool(here and was_walk and over > 0)
        ends = [a for a in acts if _name(a) == "Play" or (_name(a) == "Walk" and a.side != was_walk)]
        if was is not None and was_walk and ends:
            self.endings[t] = self._ending(was, k, here, over, valid, ends, passed, priced, "Play" in names)
        if valid and "Play" not in names:
            for a in acts:
                if _name(a) == "Walk" and a.side != was_walk:
                    self.flips["to_wait" if a.side == 0 else "sides"] += 1
            if c.approach is not None and c.approach[0] == was[0] and c.approach[1] != was[1]:
                self.flips["drawn_again"] += 1
        offered = any(o.data["do"] == "approach" for o in c.opts)
        if self._ap is None:
            if c.approach is not None and any(_name(a) == "Walk" and a.side for a in acts):
                self._ap = [t, x, None, None]
        elif "Play" in names or not (offered or (c.walk and c.approach is not None)):
            self._ap[2:] = [t, x]
            self.approaches.append(self._ap)
            self._ap = None

    def _ending(self, was, k, here, over, valid, ends, passed, priced, play: bool) -> tuple:
        """Why an approach's walk key is let go at this look: "new shot" = a shot at a mob other than its own was offered that it had not been weighed against; "its walk grew" = priced from
        the places as they are now it reaches more surviving mobs than it was chosen with; "let go for nothing" / "side change" = a flip while its mob was still valid; "at its distance" =
        no longer beyond the distance drawn, or a shot at its own mob; "its mob gone" = no longer seen, alive or on our floor; "other"."""
        c, s = self.b.combat, self.b.situation
        new = any(o.data["do"] == "shot" and o.data["target"] not in passed and o.data["target"] != was[0] for o in c.opts)
        grew = any(o.data["do"] == "approach" and o.data["touch"] > priced for o in c.opts)
        flip = next((a for a in ends if _name(a) == "Walk"), None)
        ch = next((x["chosen"] for x in self.b.log.get("choices", ()) if x["goal"] == "combat"), None)
        took = next((o for o in c.opts if o.name == ch), None)
        own = play and took is not None and took.data["do"] == "shot" and took.data["target"] == was[0]
        why = (("let go for nothing" if flip.side == 0 else "side change") if valid and not play and flip is not None else "new shot" if new else "its walk grew" if grew and valid and not own
               else "at its distance" if own or (here and not valid) else "its mob gone" if not here else "other")
        if k is None:
            how = "gone from the state"
        elif not here:
            how = f"seen {bool(s.mob_seen[k])}, live {bool(s.mob_live[k])}, on our floor {int(s.mob_node[k]) == int(s.floor)}"
        else:
            how = f"{over:+.1f} px beyond the distance drawn ({was[1]:.3f} R), from x_cast"
        return why, f"mob {was[0]}: {how}; chosen: {ch}; intents: " + ", ".join(f"{_name(a)}({getattr(a, 'what', '')}{getattr(a, 'side', '')})" for a in ends)

    # ---- a hunt on a whole map ------------------------------------------------------------------------------------------
    def floors(self, seconds: float) -> dict:
        c, w, m = self.b.combat, self.b.combat.where, counted(self.w.events)
        ms, stats = sorted(self.b.ms), c.stats
        n = Counter({"/".join(map(str, w.P.grounds[k].nodes)): v for k, v in self.by_ground.items()})
        away = [[round(a, 1), None if b is None else round(b - a, 1), x, None if y is None else round(y, 1)] for a, b, x, y in self.away]
        late = None if any(x[3] is None for x in self.away) else [a for a, (t, till, _, way) in zip(away, self.away) if (seconds if till is None else till) - t > w.cfg.leash_s[1] + way + HOME_S]
        q = lambda v, p: round(v[min(len(v) - 1, int(p * len(v)))], 3) if v else None               # noqa: E731
        lone = sorted(x for x in self.lone if x > 0)
        return {"kills": m.kills, "grounds": dict(n.most_common()), "stuck": stats["stuck"], "casts": m.casts, "touches": m.touches, "hits": m.hits,
                "fell": self.fell, "stop": self.p.stop, "died": self.died, "late_stop": self.p.look.stop, "L": round(self.p.look.L, 4),
                "go": {k[4:]: v for k, v in stats.items() if k.startswith("go: ")}, "asked": stats["where: asked"], "failed": dict(c.links), "failed_twice": stats["links that failed twice"],
                "away": away, "late_home": late, "drops": len(self.dropped), "wrong": self.gone_wrong[:5], "wrong_n": len(self.gone_wrong), "c": round(w.c, 2), "r": round(w.r, 3),
                "dry_lines": sum("dry" in x for _, x in self.lines), "ms": [q(ms, 0.5), q(ms, 0.9), q(ms, 0.99), round(ms[-1], 2) if ms else None],
                "states": {k: round(v / seconds, 3) for k, v in self.where_s.most_common()}, "quiet": [q(lone, 0.5), q(lone, 0.9), round(lone[-1], 1) if lone else None]}

    # ---- the rhythm and what Combat promises ----------------------------------------------------------------------------
    def report(self, seconds: float) -> dict:
        p, c, f = self.p, self.b.combat, self.b.situation.f
        casts, m = self.casts, counted(self.w.events)
        n, air = max(m.casts, 1), m.dry - len(self.w.passed)
        rhythm = self._rhythm(f, c.gaps(f))
        kinds = Counter(("hold" if x["held"] else "backward jump-shot" if x["what"] == "back_shot" else "ground shot" if x["what"] != "jump_shot" else
                         "moving jump-shot" if x["moving"] else "jump-shot in place") for x in casts)
        backs = [x for x in casts if x["what"] == "back_shot" and not x["held"]]
        ms, dead = sorted(self.b.ms), [round(x, 2) for x in self.dead if x]
        return {"seconds": round(seconds, 1), "casts": m.casts, "kinds": dict(kinds), "rhythm": rhythm, "jumps": self._jumps(),
                "air": {"n": air, "share": round(air / n, 4), "habit": p.style.combat["air_share"], "passed": len(self.w.passed)}, "wrong_way": sum(1 for x in casts if x["belief"] != x["facing"]),
                "back": {"n": len(backs), "share": round(len(backs) / n, 4), "wrong_way": sum(1 for x in backs if x["belief"] != x["facing"]),
                         "landings": sum(1 for x in self.landings if x["what"] == "back_shot"), "off_floor": sum(1 for x in self.landings if x["what"] == "back_shot" and not x["floor"]),
                         "landings_off": sum(1 for x in self.landings if not x["floor"])},
                "kills": m.kills, "hits_taken": m.hits, "hp": self.w.hp, "stop": p.stop, "touches": m.touches,
                "touches_a_kill": round(m.touches / m.kills, 4) if m.kills else None, "dead": {"s": round(sum(self.dead), 2), "longest": max(dead, default=0.0), "stretches": dead},
                "falls": sum(1 for x in self.landings if x["what"] != "hit" and not x["floor"]) + (self.fell is not None), "fell": self.fell, "stuck": c.stats["stuck"], "stats": dict(c.stats),
                "refused": p.door.refused, "buffs": self._buffs(seconds), "approach": self._approaches(), "steps": self._steps(), "confirmed": dict(p.door.confirmed), "missed": p.door.missed,
                "late_landings": p.door.late_landings, "down_at_end": sorted(p.motor.held()),
                "ms": {"p50": round(ms[len(ms) // 2], 4), "p90": round(ms[int(0.9 * (len(ms) - 1))], 4)} if ms else {}}

    def _rhythm(self, f, g: dict) -> dict:
        planned = sorted(((ct, p, p.handle) for _, p in self.plays if p.handle is not None for ct in p.handle.casts), key=lambda x: x[0])     # each cast's own gesture
        for x in self.casts:
            k = min(range(len(planned)), key=lambda k: abs(planned[k][0] - x["t"]), default=None)
            x["play"], x["h"] = (planned[k][1], planned[k][2]) if k is not None and abs(planned[k][0] - x["t"]) < 0.1 else (None, None)
        sw = f.swing_s
        names = {"jump-shot, a walk key down": ("jump_shot", 1, f.cycle(g["off"], g["move"])), "jump-shot, standing": ("jump_shot", 0, f.cycle(g["off"], g["stand"])),
                 "ground shot": ("ground_shot", None, sw + g["ground"])}
        by, resid, held = {k: [] for k in names}, [], []
        for a, b in zip(self.casts, self.casts[1:]):
            gap = b["t"] - a["t"]
            if b["held"]:
                held.append(gap)
                continue
            p, h = b["play"], b["h"]
            if p is None or p.anchor != "free" or not sw + 0.07 <= gap <= sw + 0.33 or a["play"] is None or a["held"] or a["play"].what != p.what:
                continue                                                        # a run's gap: two shots of one kind, the second placed on the free moment
            for k, (what, walk, target) in names.items():
                if p.what == what and (walk is None or int((h.draw or {}).get("walk", 0)) == walk):
                    by[k].append(gap)
                    resid.append(gap - target)
        out = {k: {"n": len(v), "median": round(statistics.median(v), 4) if v else None, "target": round(names[k][2], 4),
                   "apart": round(abs(statistics.median(v) - names[k][2]), 4) if v else None} for k, v in by.items()}
        out["all"] = {"n": len(resid), "apart": round(abs(statistics.median(resid)), 4) if resid else None}
        out["hold"] = {"n": len(held), "median": round(statistics.median(held), 4) if held else None, "target": sw}
        return out

    def _jumps(self) -> dict:
        """Judged on each gesture's own FIRST jump key-down, unless its chord began with the attack key (2 % of the user's do: that press falls in its own swing)."""
        jump, attack, own = self.p.roles["jump"], self.p.roles["attack"], set()
        for _, p in self.plays:
            ds = sorted((e[0], e[4]) for e in getattr(p.handle, "presses", ()) if e[4] in (jump, attack))
            if ds and p.what in ("jump_shot", "back_shot") and ds[0][1] == jump:
                own.add(round(ds[0][0], 4))
        first = [r for r in self.firsts if r["role"] == "jump" and any(abs(r["t"] - o) < 0.002 for o in own)]
        knocked, first = sum(1 for r in first if r["knocked"]), [r for r in first if not r["knocked"]]
        off = [r["by"] for r in first if not r["free"]]
        return {"keys": len(self.jumps), "own": len(first), "raw": len(off), "early": sum(1 for v in off if v > 0.5 / self.p.fps + KNOWS_S), "early_by_max": round(max(off, default=0.0), 4),
                "knocked": knocked}

    def _steps(self) -> dict:
        q = lambda v: [round(float(x), 3) for x in sorted(v)]                                       # noqa: E731
        away, cross = ([x for x in self.steps if x["do"] == k] for k in ("step", "cross"))
        for x in away:
            d = next((e for e in self.sent if e["t"] >= x["t"] and e["down"] and SIDES.get(e["role"]) == x["side"]), None)
            u = d and next((e for e in self.sent if e["t"] > d["t"] and not e["down"] and e["role"] == d["role"]), None)
            x["went_on"] = not (u and u["t"] <= x.get("over", -1.0) + 0.15)
            if not x["went_on"] and d["t"] - x["t"] < 0.2:                      # (its key was not down already: a step on from a walk)
                x.update(walked=abs(u["x"] - d["x"]), hold=u["t"] - d["t"], in_swing=d["swing"])
        for x in self.steps:
            nxt = next((c["t"] for c in self.casts if c["t"] > x["t"]), math.inf)
            x["touched"] = any(x["t"] <= t < nxt for t, _ in self.touches)
        made = [x for x in away if "walked" in x]
        at = lambda k: [q(x[k] for x in made)[round(p * (len(made) - 1))] for p in (0.1, 0.5, 0.9)] if made else None                # noqa: E731
        return {"n": len(away), "went_on": sum(x["went_on"] for x in away), "crossings": len(cross), "px": at("walked"), "hold": at("hold"),
                "in_swing": round(sum(x["in_swing"] for x in made) / len(made), 3) if made else None, "clear": [round(x["clear"], 1) for x in cross],
                "touched": [sum(x["touched"] for x in away), sum(x["touched"] for x in cross)],
                "touch_forecast": [sum(x["touch"] >= 1 for x in away), sum(x["touch"] >= 1 for x in cross)]}

    def _approaches(self) -> dict:
        presses, down, short = [], {}, []
        away, ends = {x["t"] for x in self.steps}, sorted(self.endings)
        for e in self.sent:
            if e["role"] not in SIDES:
                continue
            if e["down"]:
                down[e["role"]] = e["t"]
            elif e["role"] in down:
                t0 = down.pop(e["role"])
                last = next(((t, a) for t, a in reversed(self.intents) if t <= t0 and (_name(a) == "Play" or a.side == SIDES[e["role"]])), (None, None))
                if _name(last[1]) == "Walk" and last[0] not in away:
                    presses.append(round(e["t"] - t0, 4))
                    if e["t"] - t0 < 0.2:                                       # why it was let go: the last ending after its own Walk, before its up
                        tk = next((t for t in reversed(ends) if last[0] < t <= e["t"]), None)
                        why, how = self.endings[tk] if tk is not None else ("no ending found", "")
                        short.append({"t": round(t0, 3), "hold": round(e["t"] - t0, 4), "why": why, "how": how, "tick": tk})
        presses.sort()
        secs, px = sum(a[2] - a[0] for a in self.approaches), sum(abs(a[3] - a[1]) for a in self.approaches)
        return {"to_wait": self.flips["to_wait"], "sides": self.flips["sides"], "drawn_again": self.flips["drawn_again"],
                "presses": {"n": len(presses), "min": presses[0] if presses else None, "median": round(statistics.median(presses), 4) if presses else None,
                            "max": presses[-1] if presses else None, "under_0.2": sum(1 for h in presses if h < 0.2), "short_why": dict(Counter(x["why"] for x in short)), "short": short},
                "approaches": len(self.approaches), "seconds": round(secs, 1), "px_s": round(px / secs, 1) if secs else None, "walk_speed": float(self.p.reg["us.walk_speed"])}

    def _buffs(self, seconds: float) -> dict | None:
        if self.p.buffs is None:
            return None
        up, casts, ends = {}, self.buff_casts, [t for t, _ in self.buff_runs[1:]] + [seconds]
        for name in {c["name"] for c in casts}:
            runs = [(t0, t1) for (t0, on), t1 in zip(self.buff_runs, ends) if name in on]
            holes = [b[0] - a[1] for a, b in zip(runs, runs[1:])]
            up[name] = {"share": round(sum(b - a for a, b in runs) / seconds, 4), "casts": sum(c["name"] == name for c in casts), "longest_without": round(max(holes, default=0.0), 2)}
        lead = sorted(round(c["was"] - c["t"], 2) for c in casts if c["was"] is not None)
        pair = sorted(b["t"] - a["t"] for a, b in zip(casts, casts[1:]) if a["name"] != b["name"] and b["t"] - a["t"] < 2.0)
        downs = {n: [e["t"] for e in self.sent if e["down"] and e["role"] == f"buff:{n}"] for n in up}
        return {"up": up, "late_max": round(max((-x for x in lead), default=0.0), 2), "leads": lead, "with_a_mob_in_the_box": sum(1 for a in self.buff_asks if a["box"] and not a["late"]),
                "urgent": sum(1 for a in self.buff_asks if a["late"]), "asked": len(self.buff_asks), "pairs": [len(pair), round(statistics.median(pair), 3) if pair else None],
                "unconfirmed": sum(1 for a in self.buff_asks if not a["play"].over and a["t"] < seconds - 2.0), "taps": round(sum(map(len, downs.values())) / max(len(casts), 1), 2)}
