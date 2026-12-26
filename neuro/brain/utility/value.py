"""One currency: EXP (PLAN-utility.md B3). An option is worth what it earns minus what its time costs at our
current EXP a second, `rho`. Step 1 builds rho and the net value; a cast's worth, the chance a shot lands and a
node's worth come with the goals that price them (steps 2 and 3).

RHO = our EXP a second on this map: the average over the last `window_s` (120 s) of the HUD's EXP steps. Until the
run is that old the part of the window it has not seen counts at the START value - the style file's EXP a second for
that recorded character on that map, or with none half the map's best platform rate (`start_rate`). It is what a
second is worth: every comparison scales with the map by it.
  A WINDOW THAT HOLDS NO EXP STEP says nothing of what a second is worth here (a long lull, a walk, the run's
  start): rho is the start value then, not 0 - at 0 the brain priced neither a touch nor a second until the next EXP
  (PLAN-damage D-2; measured there beside "never under the start value").
  The HUD's EXP points only rise. A fall is a level-up (the points start again: nothing gained, nothing lost) - or
  a misread: a rise taken back in full within MISREAD_S is dropped again.
THE PRICE OF AN URGE (`price`): an urge says what EXP does not show (HP is low). It is priced at rho, but never
under the start value: standing still makes a second cheap, not a death.
"""
import math
from collections import deque

import numpy as np

MISREAD_S = 0.25                # a rise the HUD takes back in full this soon was a misread, not EXP


class Rho:
    def __init__(self, start: float, window_s: float = 120.0):
        self.start, self.window_s = float(start), float(window_s)
        self.t0 = self.t = None
        self.last = None                        # the HUD's EXP points as last read
        self.steps = deque()                    # (t, EXP gained)
        self.gained = 0.0                       # their sum
        self.value = self.start

    def update(self, t: float, exp) -> float:
        """One tick: `exp` = the HUD's EXP points (None: not read) -> rho."""
        if self.t0 is None:
            self.t0 = t
        self.t = t
        if exp is not None:
            if self.last is not None and exp != self.last:
                d = exp - self.last
                if d > 0:
                    self.steps.append((t, d))
                    self.gained += d
                elif self.steps and self.steps[-1][1] == -d and t - self.steps[-1][0] <= MISREAD_S:
                    self.gained -= self.steps.pop()[1]          # the rise before it was a misread
            self.last = exp
        while self.steps and self.steps[0][0] <= t - self.window_s:
            self.gained -= self.steps.popleft()[1]
        unseen = max(0.0, self.window_s - (t - self.t0))
        self.value = (self.gained + self.start * unseen) / self.window_s if self.steps else self.start
        return self.value

    def price(self) -> float:
        """What a second is worth to an urge: rho, never under its start value (and never nothing)."""
        return max(self.value, self.start) or 1.0


def net(gain: float, secs: float, rho: float) -> float:
    """An option's net value: what it earns minus what its time costs, EXP."""
    return gain - rho * secs


CASTS = 2.0                     # the casts a kill of a kind nobody has killed yet


def casts_left(per_kill: float | None, hp_share: float | None) -> int:
    """The casts a mob still needs (B3): the kind's casts a kill (None: not known -> 2) x its HP meter's share (None
    or NaN: no meter read -> not hit yet), rounded up, at least 1 - a mob already hit is worth more a cast."""
    k = CASTS if per_kill is None else float(per_kill)
    share = 1.0 if hp_share is None or hp_share != hp_share else min(max(float(hp_share), 0.0), 1.0)
    return max(1, math.ceil(k * share - 1e-9))


def chance(d: float, half: float, reach: float, far: float, depth: float, band: float) -> float:
    """THE CHANCE A SHOT LANDS on the nearest seen live mob of a side (B3): 1 well inside the star's band, falling to
    0 over the margin `far` (px) at its far end - the mob's body (`half`: its half width) leaving the reach - and over
    `band` (px) at the band's upper and lower edges (`depth`: how deep the mob's body is inside the band up and down,
    from our feet where the game takes the attack key - situation.band_depth). Both margins are the style's; the
    band itself has none (PLAN-utility 2b-0, line 7)."""
    c = min(1.0, max(0.0, (reach + half - d) / far)) if far > 0 else float(d <= reach + half)
    if band > 0:
        c *= min(1.0, max(0.0, depth / band))
    return c


def start_rate(style, character: str, map_id, graph, facts, round_s: float) -> tuple:
    """(where rho starts in EXP a second, how it is known): the style file's value for that recorded character on
    that map, else half the map's best platform rate - a platform's rate = the EXP of the mobs its spawn points
    bring in one spawn round (the registry's `mob.<kind>.exp`, the graph's spawn points) / the round."""
    v = style.rho_for(character, map_id)
    if v is not None:
        return v, f"the style {style.name!r}: {character} on map {map_id}"
    best = 0.0
    if graph is not None and len(graph.spawn_kind):
        exp = np.array([float(facts.get(f"mob.{int(k)}.exp") or 0.0) for k in graph.spawn_kind])
        for node in np.unique(graph.spawn_node):
            best = max(best, float(exp[graph.spawn_node == node].sum()))
    return 0.5 * best / round_s, (f"half the map's best platform rate ({best:.0f} EXP a round of {round_s:g} s): the "
                                  f"style {style.name!r} has no recording of {character} on map {map_id}")
