"""A hit on us, live: the rule tools/brain/threat_lib.py's `hp_falls` applies to a finished run, as a forward scan.

A HIT = a fall of the HUD's HP between two readings (falls that follow each other within MERGE_S are one) that is
  - not a MISREAD: the HP back at or above its value before the fall within MISREAD_S, with no HP potion's key-down
    from 0.3 s before the fall to MISREAD_S after it (it never rises by itself that fast),
  - not the COST of a buff of ours: a buff skill's key-down in the BUFF_S before it.
So a hit is said MISREAD_S after it fell. It reads nothing new: the HP the Perceiver has, the keys the Motor sent."""

MERGE_S, MISREAD_S, BUFF_S, POTION_S = 0.25, 0.5, 1.5, 0.3


class HitWatch:
    def __init__(self):
        self.last = None                # the last reading: (t, HP)
        self.open = []                  # falls not judged yet
        self.hp_downs, self.buff_downs = [], []
        self.n = 0

    def update(self, t: float, hp, hp_downs=(), buff_downs=()) -> list:
        """One tick: the HP read (None: not), the key-downs of the HP potions / the buff skills since the last one.
        -> the hits that are sure now: {"t", "before", "after"}."""
        self.hp_downs += hp_downs
        self.buff_downs += buff_downs
        if hp is not None:
            if self.last is not None and hp < self.last[1]:
                if self.open and self.open[-1]["end"] == self.last[0] and t - self.last[0] <= MERGE_S:
                    self.open[-1].update(after=hp, end=t)
                else:
                    self.open.append({"t": t, "before": self.last[1], "after": hp, "end": t, "back": False})
            for f in self.open:
                f["back"] |= hp >= f["before"] and t - f["t"] <= MISREAD_S
            self.last = (t, hp)
        out = []
        while self.open and t - self.open[0]["t"] > MISREAD_S and t - self.open[0]["end"] > MERGE_S:
            out += self._judge(self.open.pop(0))
        self.hp_downs = [d for d in self.hp_downs if t - d < 10.0]
        self.buff_downs = [d for d in self.buff_downs if t - d < 10.0]
        return out

    def finish(self) -> list:
        """The run ended: the falls still open, judged by what was seen."""
        out = [h for f in self.open for h in self._judge(f)]
        self.open = []
        return out

    def _judge(self, f) -> list:
        potion = any(f["t"] - POTION_S <= d <= f["t"] + MISREAD_S for d in self.hp_downs)
        if (f["back"] and not potion) or any(0 <= f["t"] - d <= BUFF_S for d in self.buff_downs):
            return []
        self.n += 1
        return [{"t": f["t"], "before": f["before"], "after": f["after"]}]
