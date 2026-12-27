"""A hit on us, live: the rule tools/brain/threat_lib.py's `hp_falls` applies to a finished run, as a forward scan.

A HIT = a fall of the HUD's HP between two readings (falls that follow each other within MERGE_S are one) that is
  - not a MISREAD: the HP back at or above its value before the fall within MISREAD_S, with no HP potion's key-down
    from 0.3 s before the fall to MISREAD_S after it (it never rises by itself that fast) and none drunk by the pet,
  - not the COST of a buff of ours: a buff skill's key-down in the BUFF_S before it.
So a hit is said MISREAD_S after it fell. It reads nothing new: the HP the Perceiver has, the keys the Motor sent.

THE HITS THE PET'S POTION HIDES (PLAN-movement MV-4b; 54 of 78 in one hunt): the pet drinks as the hit lands, one reading holds both and the HP
only rises. So with a pet that drinks HP the hotkey bar's count is read too (`drunk`: an item's count went down with no key of ours): the HP's
rise next to it (within DRINK_S, the count is drawn a little before or after) that is SMALLER THAN THE POTION GIVES is a hit of the difference -
but for LEAST of what it gives (the HP that comes back by itself, a repaint), a rise up to the maximum (the rest was lost) and a buff's cost.
WHAT IT GIVES is no constant: the registry's (`item.<key>.gives`, handed in) or, when larger, THE LARGEST RISE THE RUN HAS SEEN - a rise is never
larger than the potion gives, so every one clearly smaller than another hid a hit, whatever the potion is. The damage said is then the least it can
have been, until a potion with no hit beside it has come (minutes); whenever the largest grows, the rises that said nothing are judged again: a hit
can be said late. Without a pet that drinks HP `drunk` is None, and the rule is the one above."""
MERGE_S, MISREAD_S, BUFF_S, POTION_S = 0.25, 0.5, 1.5, 0.3
DRINK_S = 0.6                   # the HP's step and the count's lie this near each other at most (seen: 0 to 0.25 s, once 0.53)
LEAST = 0.1
OURS_S, MOST = 1.5, 3           # a count that falls this soon after our own key on that slot is our potion; more than MOST at once is no drinking


class PetSlots:
    """The potions the pet drinks, off the hotkey bar (track/us.Slots: exact readings alone). Any item of the bar can be the pet's - its potion need not be
    in the character's file -, but not one the file says is for MP."""

    def __init__(self, prof, registry):
        self.on = prof.pet is not None and "hp" in prof.pet.drinks
        self.registry = registry
        self.mp = {i.key for i in prof.items if i.use == "mp"}
        self.was, self.ours = {}, {}            # key -> (item, count); key -> our last press

    def update(self, t: float, slots, downs) -> list | None:
        """`slots`: Us.slots.keys; `downs`: our key-downs [(when, key)]. -> HitWatch's `drunk`."""
        if not self.on:
            return None
        for at, key in downs:
            self.ours[key] = at
        out = []
        for key, s in slots.items():
            if s.kind != "item" or s.amount is None or key in self.mp:
                continue
            item, n = self.was.get(key, (None, 0))
            if (item, n) == (s.id, s.amount):
                continue
            self.was[key] = (s.id, s.amount)
            if item == s.id and 0 < n - s.amount <= MOST and t - self.ours.get(key, -1e9) > OURS_S:
                out.append((item, n - s.amount, self.registry.get(f"item.{key}.gives")))
        return out


class Drinks:
    """What the pet's potion hides: the count's falls, the HP's rises beside them."""

    def __init__(self):
        self.open = []                          # the count's falls with no rise yet: [when, item, how many]
        self.rises = []                         # the HP's rises no potion is known for: (when, before, after, the maximum)
        self.pairs = []                         # rises with their potion that hid nothing we know of: (when, before, after, the maximum, item, how many)
        self.gives = {}                         # item -> what one gives, as known now
        self.at = []                            # when the pet drank, for the misread's rule

    def update(self, t: float, was, hp, top, drunk) -> list:
        """-> the hidden hits known now, [(when, before, damage)]."""
        for item, n, gives in drunk:
            self.open.append([t, item, n])
            self.at.append(t)
            self.gives[item] = max(self.gives.get(item, 0), gives or 0)
        if was is not None and hp is not None and hp > was:
            self.rises.append((t, was, hp, top))
        new = False
        for d in self.open[:]:                  # each potion takes the nearest rise, once none nearer can come
            v = min(self.rises, key=lambda r: abs(r[0] - d[0]), default=None)
            if v is not None and abs(v[0] - d[0]) <= min(DRINK_S, t - d[0] + 1e-6):
                self.rises.remove(v)
                self.open.remove(d)
                self.pairs.append((*v, d[1], d[2]))
                self.gives[d[1]] = max(self.gives[d[1]], (v[2] - v[1]) / d[2])
                new = True
            elif t - d[0] > DRINK_S:
                self.open.remove(d)
        self.rises = [r for r in self.rises if t - r[0] <= 2 * DRINK_S]
        self.at = [x for x in self.at if t - x <= 10.0]
        out = []
        for p in self.pairs[:] if new else ():
            g = self.gives[p[4]]
            lost = p[5] * g - (p[2] - p[1])
            if lost > LEAST * g and (p[3] is None or p[2] < p[3]):
                self.pairs.remove(p)
                out.append((p[0], p[1], round(lost)))
        return out


class HitWatch:
    def __init__(self):
        self.last = None                # the last reading: (t, HP)
        self.open = []                  # falls not judged yet
        self.hp_downs, self.buff_downs = [], []
        self.pet = None                 # Drinks, with a pet that drinks HP
        self.buffs = []                 # all the buffs' key-downs (a hidden hit may be judged long after it)
        self.n = 0

    def update(self, t: float, hp, hp_downs=(), buff_downs=(), drunk=None, hp_max=None) -> list:
        """One tick: the HP read (None: not), the key-downs of the HP potions / the buff skills since the last one, the potions the pet drank
        [(item, how many, what one gives as the registry knows it or None)] (None: no pet that drinks HP). -> the hits that are sure now: {"t", "before", "after", "hidden"}."""
        self.hp_downs += hp_downs
        self.buff_downs += buff_downs
        out = []
        if drunk is not None and self.pet is None:
            self.pet = Drinks()
        if self.pet is not None:
            self.buffs += buff_downs
            for at, before, lost in self.pet.update(t, None if self.last is None else self.last[1], hp, hp_max, drunk):
                if not any(0 <= at - d <= BUFF_S for d in self.buffs):
                    self.n += 1
                    out.append({"t": at, "before": before, "after": before - lost, "hidden": True})
        if hp is not None:
            if self.last is not None and hp < self.last[1]:
                if self.open and self.open[-1]["end"] == self.last[0] and t - self.last[0] <= MERGE_S:
                    self.open[-1].update(after=hp, end=t)
                else:
                    self.open.append({"t": t, "before": self.last[1], "after": hp, "end": t, "back": False})
            for f in self.open:
                f["back"] |= hp >= f["before"] and t - f["t"] <= MISREAD_S
            self.last = (t, hp)
        # (healed at once: with a pet the count may still be on its way)
        while self.open and t - self.open[0]["t"] > MISREAD_S + (MERGE_S if self.open[0]["back"] and self.pet is not None else 0.0) \
                and t - self.open[0]["end"] > MERGE_S:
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
        drunk = () if self.pet is None else self.pet.at
        potion = any(f["t"] - POTION_S <= d <= f["t"] + MISREAD_S for d in self.hp_downs) or any(
            f["t"] - POTION_S <= d <= f["t"] + MISREAD_S + MERGE_S for d in drunk)
        if (f["back"] and not potion) or any(0 <= f["t"] - d <= BUFF_S for d in self.buff_downs):
            return []
        self.n += 1
        return [{"t": f["t"], "before": f["before"], "after": f["after"], "hidden": False}]
