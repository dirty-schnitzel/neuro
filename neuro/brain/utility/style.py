"""The player's style, the BRAIN's part (PLAN-utility.md B14; PLAN-motor.md E7, 3): what is the user's and no
character's - how low they let HP and MP fall before a potion, how long a goal is kept, what a second was worth to
them on a map. One JSON file per player, `styles/<name>.brain.json`, written by `tools/brain/replay_brain.py fit`
from the recordings; the brain reads it and holds no such number itself.

It stands BESIDE the Motor's style file (`styles/<name>.json`, PLAN-motor step M2's `tools/brain/style_fit.py`: the
hands - gestures, holds, gaps) while that step is built in another branch; PLAN-utility B14 means the two to be one
file, which is a merge of two dicts once both exist.

    v            the file's version (1)
    name         the player's name for it
    likeness     the dial's default, 0..1 (`--likeness` replaces it for a run; PLAN-utility B11)
    tier1        margin_s [lo, hi]: by how many seconds of rho another goal must lead the active one;
                 stay_s [lo, hi]: a goal's minimum stay, s - each drawn anew at every change of goal (B4)
    choice       {goal: {"tau": EXP of difference that matter, "kappa": the habit's weight}} for tier 2's choice
                 rule (B5); a goal not named: 1 and 1 (fitted per goal by the step that builds the goal)
    rho          [{"character", "map", "exp_s", ...}]: the EXP a second the user made with that recorded character
                 on that map - where rho starts (B3)
    potion       urge_s: the urge's scale, seconds of rho at a full need; hold_s [lo, hi]: the potion key's hold;
                 again_s [lo, hi]: the gap before one more press when no HUD step came;
                 hp / mp: {"shares": the user's HP / MP shares at their presses (hp: the ones above the critical
                 line), sorted - a line is drawn from them per episode (B8)}; mp also "keys": the user's share of
                 presses on the profile's first, second ... MP item (Two keys: "at the user's ratio")
    buff         (step 3a; None in a file fitted before it - the Buff goal then does not exist) - `tools/brain/
                 replay_buff.py fit` writes it:
                 lead_s [lo, hi]: how long before a buff's end its recast is due, drawn evenly an episode (decided, not
                   the user's own: they recast late - question 5)
                 gap_s: the body free after a pair's first cast -> the tap that casts the second, s, the user's, sorted
                 first: the share of the user's pairs cast in the profile's order
    combat       (step 2; None in a file fitted before it - the Combat goal then does not exist, and a hunt with
                 this brain is refused by name) - `tools/brain/shot_habit.py fit` writes it (approach_R, step_*: replay_combat.py):
                 habit {"rows", "most_blows", "weights"}: THE HABIT OF THE KIND OF SHOT (B5; PLAN-movement MV-4, part c) - the
                   user's share of each kind in a situation: a row's score = the sum of its weights[input] over the
                   inputs below, its share = exp(score) over the rows' sum, at least `LEAST` (`habit()`). A row is named per option (B16: the skill's `use`; in a jump or not; moving
                   or not; held): single.jump.moving, single.jump.place, single.jump.back, single.ground, single.hold. The
                   situation: after a ground shot = the cast before was one or a hold's and its
                   swing still runs; moving = a walk key was down in the second before;
                   first = a target not shot at yet; band = the target's distance in
                   fifths of the reach (0..4; beyond: no input); log blows = of the casts a kill of the TARGET's kind takes,
                   counted to `most_blows`. Fitted by tools/brain/shot_habit.py on ten recordings of three characters; that the user stays on the spot for a
                   tough mob is in it: after a standing kind the next cast comes from the same place, after a moving one it does not.
                 keep: the user's share of casts to the side already faced when both sides held a mob (B6, the side)
                 approach_R: the user's first casts after an approach whose walk began with the target beyond the
                   reach, the target's distance in units of the reach, sorted - a shooting distance is drawn from
                   them per approach (B6; replay_combat.py `approach` refits it alone)
                 touch_s: what a touch by a mob that survives the cast costs, in seconds (fitted: B6); touch_px: how
                   near its body's edge counts as a touch; turn_s: a turn's time; far_R, band_px, punch_px, edge_px:
                   the margins of B3's chance (far_R x the reach at the band's far end, band_px at its upper and
                   lower edges - the star's band itself has none), of the punch zone and of the floor's end; again_s [lo, hi]: the wait before a gesture
                   nobody played is asked again; air_share: the user's share of casts with no mob in the box
                 step_habit: the habit of a step away from a mob too close, beside the most usual shot's 1 (fitted on
                   the user's own steps and casts: PLAN-damage D4); step_px: the steps themselves, px walked, sorted
                 step_refit {"habit", "touch_cost_s", "fitted"}: step_habit fitted again at `touch_cost_s`, s, what a touch cost then: `touch_s` x config `touch_times` (tools/brain/clear_step_habit.py
                   fit; read with config `step_refit`); it holds at that price and for the character of its recordings only, and a test says when the price is another; None in a file fitted before it: `step_habit`
                 casts_a_kill: [{"character", "kind", "casts"}]: the casts a kill took that recorded character, by
                   mob kind (B3: until this run's own `hits` fact exists)
                 back {near_px, px, habit}: BACKING OFF from a surviving mob whose body is under near_px from us: how far, sorted, and its
                   habit beside the most usual shot's 1 (tools/brain/mv4d_away.py fit); None in a file fitted before it: the step
                 changes {"step": [[change, whole, hold], ...]}: the user's own moments at the end of a step away walked on the ground, s: the walk key away from the mob up -> the one
                   toward it down (under 0: both down for a moment), -> the attack key, how long the one toward it is down (None: it was kept down); by `whole` (tools/brain/clear_change.py;
                   combat.py, THE END OF A STEP); None in a file fitted before it: that end is answered like a surprise
                 leash: how long after a fall off their marked floors the user's last shot came, s, sorted (tools/brain/mv4b_leash.py fit; combat.py, OFF THE
                   MARKS); leash_left: how many seconds of the way home they still had then; None in a file fitted before it: config `leash_s`
                 behind {"own floor", "another floor", "backward"}: how often the user shoots at a mob they have come past, their walk going on (combat.py, A MOB
                   BEHIND US), by the floor it stands on; "backward": where only a backward shot reaches it, how often they make one. Fitted on Line 1's two
                   recordings (tools/brain/shot_habit.py behind); None in a file fitted before it: every one is shot at
                 idle {"next", "legs", "middle", "to_end", "stands", "answer_s"}: the user's acts with nothing to shoot on their platforms (idle.py; fitted by
                   tools/brain/idle_fit.py on Ant Tunnel IV); None in a file fitted before it: we stand
                 choice.where: the same two numbers for the choice of a PLACE (where.py), as they stood when its habit was fitted and passed (MV-1 to MV-3)
                 choice.combat: {"tau_s", "kappa"} - tau in SECONDS of rho (an EXP of difference means another thing
                   on every map: tau = tau_s x rho), so the fit holds no character and no map
    where        (PLAN-movement MV-1; None in a file fitted before it - Combat then has no `go`) - `tools/brain/
                 replay_where.py fit` writes it, on the captures K1 and K3 (graded on the others):
                 habit_s {"seen", "number", "onward", "fresh"}: THE HABIT OF THE CHOICE OF A PLACE in seconds of travel
                   (where.py's text): what the user goes further for - a live mob in view there, each doubling of their
                   number, a place on the side they last moved to, a place they cast from within `fresh_s` (negative)
                 left {"habit_s", "rounds"} (None in a file fitted before it: that rule is not there): THE GROUND JUST LEFT (where.py): what a place on a ground we
                   stood on less than `rounds` respawn rounds ago weighs, in seconds of travel, where it is weighed at all; `replay_where.py left` writes it
                 fresh_s: "within the last ..."; margin_s [lo, hi]: how many seconds of travel another place must be
                   better by to be gone to instead (decided, V3: the potion's own scale of tier 1)
    rest         (step 5, B10; None in a file fitted before it - the Rest goal then does not exist) - `tools/brain/
                 rest_fit.py` writes it from the user's 27 rests:
                 length_ln [mean, sd] of ln(a rest's seconds): the lengths are drawn from that lognormal, drawn again
                   when outside config `rest_length_s`
                 top_px: how far under the rope's top the user's feet hung, px, sorted
                 cheapest: how often the cheapest of the near places is taken, else the second
Units: shares of the HP / MP max, seconds, fractions of the reach - none holds a character (PLAN-motor E7).
"""
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

STYLES = Path(__file__).resolve().parents[3] / "styles"
SUFFIX = ".brain.json"
VERSION = 1
INPUTS = ("one", "after a ground shot", "moving", "first", "moving x first", "after a ground shot x moving",       # of the kind of shot's habit
          *(f"band {i}" for i in range(5)), "log blows", "log blows x moving")
LEAST = 1e-3                    # no kind on offer is less of the user's than this


class StyleError(ValueError):
    pass


@dataclass(frozen=True)
class Style:
    name: str
    likeness: float
    margin_s: tuple
    stay_s: tuple
    potion: dict
    choice: dict = field(default_factory=dict)
    rho: tuple = ()
    path: Path | None = field(default=None, compare=False)
    raw: dict = field(default_factory=dict, compare=False, repr=False)
    combat: dict | None = field(default=None, compare=False)
    buff: dict | None = field(default=None, compare=False)
    where: dict | None = field(default=None, compare=False)
    rest: dict | None = field(default=None, compare=False)
    _habit: dict = field(default_factory=dict, compare=False, repr=False)

    def tau(self, goal: str, rho: float = 0.0) -> float:
        """How many EXP of difference matter to tier 2's choice among that goal's options: `tau`, or - a goal
        fitted in seconds of rho - `tau_s` x rho (never nothing)."""
        c = self.choice.get(goal) or {}
        if "tau_s" in c:
            return max(float(c["tau_s"]) * rho, 1e-9)
        return float(c.get("tau", 1.0))

    def habit(self, row: str, prev: str, moving: str, first: str, band: int, blows: float = 2.0) -> float:
        """The user's share of the shot `row` in that situation (the module's text). prev: "g" after a ground shot, else "-"; moving: "m" / "s";
        first: "f" / "l"; `blows`: the casts a kill of the target's kind takes."""
        h = self.combat["habit"]
        blows = min(max(float(blows), 1.0), float(h["most_blows"]))
        key = (prev, moving, first, band, blows)
        v = self._habit.get(key)
        if v is None:
            g, m, f, lb = prev == "g", moving == "m", first == "f", math.log(blows)
            x = dict(zip(INPUTS, (1, g, m, f, m * f, g * m, *(band == i for i in range(5)), lb, lb * m)))
            u = [sum(float(x[k]) * w[i] for k, w in h["weights"].items() if x[k]) for i in range(len(h["rows"]))]
            e = [math.exp(q - max(u)) for q in u]
            v = self._habit[key] = {r: max(q / sum(e), LEAST) for r, q in zip(h["rows"], e)}
        return v.get(row, LEAST)

    def approach_R(self, u: float) -> float:
        """The shooting distance of an approach at the quantile u of the user's own, in units of the reach."""
        v = self.combat["approach_R"]
        return float(np.interp(u * (len(v) - 1), np.arange(len(v)), v))

    def casts_a_kill(self, character: str, kind: int) -> float | None:
        for r in self.combat.get("casts_a_kill") or ():
            if r.get("character") == character and int(r.get("kind", -1)) == int(kind):
                return float(r["casts"])
        return None

    def kappa(self, goal: str) -> float:
        return float((self.choice.get(goal) or {}).get("kappa", 1.0))

    def rho_for(self, character: str, map_id) -> float | None:
        """The user's EXP a second with that character on that map; None: no recording of it was fitted."""
        for r in self.rho:
            if r.get("character") == character and int(r.get("map", -1)) == int(map_id):
                return float(r["exp_s"])
        return None

    def quantile(self, use: str, u: float) -> float:
        """The user's share at a press of a `use` potion at the quantile u (0..1) of their own presses: the
        empirical quantile function, straight lines between the sorted shares."""
        v = self.potion[use]["shares"]
        return float(np.interp(u * (len(v) - 1), np.arange(len(v)), v))

    def key_habit(self, use: str, n: int) -> float:
        """The user's share of presses on the profile's n-th item of that use (1.0: no ratio fitted)."""
        k = self.potion[use].get("keys") or ()
        return float(k[n]) if n < len(k) and k[n] > 0 else (1.0 if not k else 1e-6)


def _need(d, k, where, kind=None):
    if not isinstance(d, dict) or k not in d:
        raise StyleError(f"{where}: `{k}` is missing")
    v = d[k]
    if kind is not None and not isinstance(v, kind):
        raise StyleError(f"{where}: `{k}` = {v!r} is not {kind if isinstance(kind, tuple) else kind.__name__}")
    return v


def _range(d, k, where) -> tuple:
    v = _need(d, k, where, list)
    if len(v) != 2 or not all(isinstance(x, (int, float)) for x in v) or v[0] > v[1] or v[0] < 0:
        raise StyleError(f"{where}: `{k}` = {v!r} is not [low, high]")
    return float(v[0]), float(v[1])


def parse(d: dict, path: Path | None = None) -> Style:
    """A style from its parsed JSON; what it lacks is refused by name (no default stands in for a player's number)."""
    where = str(path or "style")
    if _need(d, "v", where, int) != VERSION:
        raise StyleError(f"{where}: version {d['v']}, this code reads {VERSION}")
    t1 = _need(d, "tier1", where, dict)
    pot = _need(d, "potion", where, dict)
    potion = {"urge_s": float(_need(pot, "urge_s", where + " potion", (int, float))),
              "hold_s": _range(pot, "hold_s", where + " potion"), "again_s": _range(pot, "again_s", where + " potion")}
    for use in ("hp", "mp"):
        p = _need(pot, use, where + " potion", dict)
        sh = _need(p, "shares", f"{where} potion.{use}", list)
        if not sh or not all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in sh):
            raise StyleError(f"{where} potion.{use}: `shares` is not a list of shares 0..1")
        potion[use] = {"shares": tuple(sorted(float(x) for x in sh)), "keys": tuple(float(x) for x in p.get("keys") or ())}
    combat = d.get("combat")
    if combat is not None:
        cw = where + " combat"
        h = _need(combat, "habit", cw, dict)
        for k, kind in (("rows", list), ("weights", dict), ("most_blows", (int, float))):
            _need(h, k, cw + ".habit", kind)
        for k in INPUTS:
            w = _need(h["weights"], k, cw + ".habit.weights", list)
            if len(w) != len(h["rows"]) or not all(isinstance(x, (int, float)) for x in w):
                raise StyleError(f"{cw}.habit.weights: `{k}` = {w!r} is not a weight for each of the {len(h['rows'])} rows")
        ap = _need(combat, "approach_R", cw, list)
        if not ap or not all(isinstance(x, (int, float)) and x >= 0 for x in ap):
            raise StyleError(f"{cw}: `approach_R` is not a list of distances in units of the reach")
        for k in ("keep", "touch_s", "touch_px", "turn_s", "far_R", "band_px", "punch_px", "edge_px", "air_share",
                  "step_habit"):
            _need(combat, k, cw, (int, float))
        for k in ("own floor", "another floor", "backward") if combat.get("behind") else ():
            v = _need(combat["behind"], k, cw + ".behind", (int, float))
            if not 0 <= v <= 1:
                raise StyleError(f"{cw}.behind: `{k}` = {v!r} is not a share 0..1")
        for k, v in (_need(combat, "answers", cw, dict) if combat.get("answers") else {}).items():
            if k != "fitted" and (not isinstance(v, list) or len(v) < 2 or not all(isinstance(x, (int, float)) and x > 0 for x in v) or v != sorted(v)):
                raise StyleError(f"{cw}.answers: `{k}` is not a sorted list of seconds")
        if combat.get("changes"):
            v = _need(_need(combat, "changes", cw, dict), "step", cw + ".changes", list)
            num = lambda x: isinstance(x, (int, float)) and abs(x) < 1                          # noqa: E731
            if len(v) < 2 or not all(isinstance(q, list) and len(q) == 3 and num(q[0]) and num(q[1]) and 0 < q[1] > q[0] and (q[2] is None or num(q[2]) and q[2] > 0) for q in v) or all(q[2] is None for q in v):
                raise StyleError(f"{cw}.changes: `step` is not a list of moments [change, whole, hold], s")
        lh = combat.get("leash")
        if lh is not None and (not isinstance(lh, list) or len(lh) < 2 or not all(isinstance(x, (int, float)) and x > 0 for x in lh) or lh != sorted(lh)):
            raise StyleError(f"{cw}: `leash` is not a sorted list of seconds")
        if combat.get("idle"):
            for k, kind in (("next", dict), ("legs", list), ("stands", list), ("answer_s", list), ("middle", (int, float)), ("to_end", (int, float))):
                if not _need(combat["idle"], k, cw + ".idle", kind) and k != "to_end":
                    raise StyleError(f"{cw}.idle: `{k}` is empty")
            for k in ("start", "pace", "change", "stand"):
                _need(combat["idle"]["next"], k, cw + ".idle.next", dict)
        if combat.get("back"):
            b, bw = combat["back"], cw + ".back"
            for k in ("near_px", "habit"):
                _need(b, k, bw, (int, float))
            v = _need(b, "px", bw, list)
            if not v or not all(isinstance(x, (int, float)) and x > 0 for x in v) or v != sorted(v):
                raise StyleError(f"{bw}: `px` is not a sorted list of distances, px")
        if combat.get("step_refit"):
            for k in ("habit", "touch_cost_s"):
                if not _need(combat["step_refit"], k, cw + ".step_refit", (int, float)) > 0:
                    raise StyleError(f"{cw}.step_refit: `{k}` is not over 0")
        px = _need(combat, "step_px", cw, list)
        if not px or not all(isinstance(x, (int, float)) and x > 0 for x in px):
            raise StyleError(f"{cw}: `step_px` is not a list of distances, px")
        combat = {**combat, "approach_R": sorted(float(x) for x in ap), "step_px": sorted(float(x) for x in px), "again_s": _range(combat, "again_s", cw)}
        _need(_need(d, "choice", where, dict), "combat", where + " choice", dict)
    buff = d.get("buff")
    if buff is not None:
        bw = where + " buff"
        gaps = _need(buff, "gap_s", bw, list)
        if not gaps or not all(isinstance(x, (int, float)) and x >= 0 for x in gaps):
            raise StyleError(f"{bw}: `gap_s` is not a list of gaps, s")
        buff = {"lead_s": _range(buff, "lead_s", bw), "gap_s": sorted(float(x) for x in gaps),
                "first": float(_need(buff, "first", bw, (int, float)))}
    place = d.get("where")
    if place is not None:
        ww = where + " where"
        h = _need(place, "habit_s", ww, dict)
        place = {"habit_s": {k: float(_need(h, k, ww + ".habit_s", (int, float))) for k in ("seen", "number", "onward", "fresh")},
                 "fresh_s": float(_need(place, "fresh_s", ww, (int, float))), "margin_s": _range(place, "margin_s", ww),
                 "left": None if place.get("left") is None else {
                     k: float(_need(_need(place, "left", ww, dict), k, ww + ".left", (int, float))) for k in ("habit_s", "rounds")}}
    rest = d.get("rest")
    if rest is not None:
        rw = where + " rest"
        ln, px = _need(rest, "length_ln", rw, list), _need(rest, "top_px", rw, list)
        if len(ln) != 2 or not all(isinstance(x, (int, float)) for x in ln) or ln[1] <= 0:
            raise StyleError(f"{rw}: `length_ln` = {ln!r} is not [mean, deviation]")
        if not px or not all(isinstance(x, (int, float)) and x > 0 for x in px):
            raise StyleError(f"{rw}: `top_px` is not a list of distances, px")
        rest = {"length_ln": (float(ln[0]), float(ln[1])), "top_px": sorted(float(x) for x in px),
                "cheapest": float(_need(rest, "cheapest", rw, (int, float)))}
    like = float(_need(d, "likeness", where, (int, float)))
    if not 0 <= like <= 1:
        raise StyleError(f"{where}: `likeness` = {like} is not 0..1")
    return Style(str(_need(d, "name", where, str)), like, _range(t1, "margin_s", where + " tier1"),
                 _range(t1, "stay_s", where + " tier1"), potion, dict(d.get("choice") or {}),
                 tuple(d.get("rho") or ()), path, d, combat, buff, place, rest)


def path_of(name) -> Path:
    p = Path(name)
    return p if p.suffix == ".json" else STYLES / f"{name}{SUFFIX}"


def load(name) -> Style:
    """The style `name` (styles/<name>.brain.json, or a path to such a file)."""
    p = path_of(name)
    if not p.exists():
        have = sorted(x.name[:-len(SUFFIX)] for x in STYLES.glob("*" + SUFFIX)) if STYLES.exists() else []
        raise StyleError(f"no style {p} - the styles there are: {', '.join(have) or 'none'} "
                         f"(tools/brain/replay_brain.py fit writes one)")
    try:
        return parse(json.loads(p.read_text(encoding="utf-8")), p)
    except json.JSONDecodeError as e:
        raise StyleError(f"{p}: {e}") from None
