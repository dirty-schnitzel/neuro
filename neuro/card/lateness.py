"""L in a hunt with no start jumps (PLAN-card-hunt C5b, step 2b): how much later the card shows a key's effect than this
PC's own screen grab would - begun at the last hunt's value, corrected by the bot's own jumps in play. No thread, no
game: card/hunt.py calls it once a look; `motor-check --card` keeps its twelve jumps (runtime/motor_check.py).

THE START (`start`): the last hunt's final L from a small file outside git (`LAST`: runs/card_lateness.json, one a
checkout; `keep` writes it at a hunt's end); none, unreadable or outside config `late_band_s` -> `late_start_s` (65 ms).

A CASE = one jump key of the bot, judged as tools/brain/m5_lag_check.py's strict judge does (`_judge`), on the ARRIVAL
clock - so it does not depend on the L in use:
  - the last look at or before the key, under 0.1 s old, has us seen and standing; up / down are not held; no swing runs
    (a key that is no walk key, up / down or jump went down within a swing's length before, or is held into the next
    swing: `us.swing_s`). A buff's key pressed while the picture shows us in the air starts none: the game does not take it there (a throw's it does);
  - we are seen on every look up to the first air look after a standing one, `late_takeoff_s` after the key at most;
  - the flight peaks HOP_PX above the look before within PEAK_S (else a knock-back), our HP did not fall from the look
    before the key to there (a mob's hit), and no newer jump key came before the take-off.
Its value = that air look's arrival - the key's sent time - the host's own lag (`host_takeoff_lag_s`).

L (`target`) = the median of the cases and of `late_weight` copies of the start value, kept inside the band: an average
is pulled off by the outliers. The L in use (`L`) goes there by `late_step_s` (1 ms) a look at most (`step`), so the
times handed on (arrival - L) never go back.

NOT COUNTED TWICE: the tracker's two lags (`us.takeoff_lag_s`, `us.cast_lag_s`) are measured on the moved clock and
take up an error of L by themselves. `step` returns what L moved by; the hunt gives it to track/measure.py `clock_moved`,
which moves their cases by as much: L + the lag stays what was seen.

THE TWO STOPS (`look` returns the reason; stop rule 4): the median of `late_stop_n` (12) or more cases outside the band;
two jump keys in a row, each made standing with no swing running and us seen throughout, with no take-off and no fall of
our HP (an open chat box, a key the board does not get through). A key left out for any other reason counts for neither.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

LAST = Path(__file__).resolve().parents[2] / "runs" / "card_lateness.json"
BEFORE_S = 0.1                  # the look before the key is this old at most (m5_lag_check.py)
HOP_PX, PEAK_S = 30.0, 0.5      # ... and the flight peaks this high within this long after the take-off
KEEP_S = 4.0                    # looks and keys kept (a case is judged 1.1 s after its key at the latest)
MOVE = ("left", "right", "up", "down")


def start(c, path=None) -> tuple:
    """-> (L to begin with, s; where it is from). `c`: config.MotorCheck."""
    path = Path(path or LAST)
    lo, hi = c.late_band_s
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        L = float(d["L"])
    except FileNotFoundError:
        return c.late_start_s, f"no last hunt's value in {path}"
    except (OSError, ValueError, KeyError, TypeError) as e:
        return c.late_start_s, f"the last hunt's value could not be read ({type(e).__name__}: {path})"
    if not lo <= L <= hi:
        return c.late_start_s, f"the last hunt's value {1000 * L:.1f} ms is outside {1000 * lo:.0f}-{1000 * hi:.0f}"
    return L, f"the last hunt's, {d.get('when', '?')}, {d.get('cases', '?')} jumps"


def keep(L: float, c, cases: int = 0, run: str = "", path=None) -> bool:
    """The hunt's final L for the next one (outside the band: the file stays as it is)."""
    path = Path(path or LAST)
    if not c.late_band_s[0] <= L <= c.late_band_s[1]:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"L": round(L, 5), "when": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "cases": cases,
                               "run": run}), encoding="utf-8")
    tmp.replace(path)
    return True


class Lateness:
    """One hunt's L (the module's text). `c`: config.MotorCheck; `jump`: the jump key; `swing_s`: () -> our swing's
    length, s; `buffs`: the keys of our buffs."""

    def __init__(self, c, L0: float, jump: str, swing_s=lambda: 0.75, buffs=()):
        self.buffs = frozenset(buffs)
        self.c, self.L0, self.jump, self.swing_s = c, L0, jump, swing_s
        self.L = self.target = L0
        self.values: list = []                  # the cases' values, s
        self.jumps: list = []                   # every judged key: {"key", "air", "lag", "v"} or {"key", "why"}
        self.left = Counter()                   # why keys were left out
        self.dead = 0                           # jump keys in a row with no take-off and no hit
        self.why: str | None = None             # the stop, once there is one (its L is not kept for the next hunt)
        self.clear()

    def clear(self) -> None:
        """The user's turn (Control) or a hole in the looks: the keys not judged yet are dropped."""
        self.looks: deque = deque()             # (arrival, seen, standing, in the air, y, hp)
        self.keys: list = []                    # the bot's key events, oldest first
        self.open: list = []                    # jump keys to judge

    # ---- once a look
    def step(self) -> float:
        """Before a look's time is made: L goes on towards its target -> what it moved by, s (0: nothing)."""
        d = max(-self.c.late_step_s, min(self.c.late_step_s, self.target - self.L))
        self.L += d
        return d

    def look(self, arrival: float, keys, seen: bool, place: str | None, y, hp) -> str | None:
        """A look at `arrival` with the bot's key events handed out with it -> why the hunt must end, or None."""
        self.looks.append((arrival, bool(seen), bool(seen) and place == "stand", bool(seen) and place == "air", y, hp))
        while arrival - self.looks[0][0] > KEEP_S:
            self.looks.popleft()
        for k in keys or ():
            self.keys.append(k)
            if k["key"] == self.jump and k["down"]:
                self.open.append(k["t"])
        if len(self.keys) > 200:
            del self.keys[:-100]
        while self.open:
            got = self._judge(self.open[0], arrival)
            if got is None:
                break
            k = self.open.pop(0)
            self.jumps.append({"key": round(k, 4), **got})
            self.why = self._take(got)
            if self.why:
                return self.why
        return None

    def _take(self, got: dict) -> str | None:
        c = self.c
        if "v" in got:
            self.dead = 0
            return self.case(got["v"])
        self.left[got["why"]] += 1
        if got["why"] == "no take-off":
            self.dead += 1
            if self.dead >= 2:
                return (f"stopped: two jump keys in a row showed no take-off in {c.late_takeoff_s:g} s and no hit (the last at "
                        f"{self.jumps[-1]['key']:.3f} s; stop rule 4) - an open chat box on the second PC? or the key does not "
                        "get through: its Device Manager setting")
        return None

    def case(self, v: float) -> str | None:
        """One more case's value (s) -> why the hunt must end, or None."""
        c, (lo, hi) = self.c, self.c.late_band_s
        self.values.append(v)
        med = statistics.median(self.values)
        if len(self.values) >= c.late_stop_n and not lo <= med <= hi:
            return (f"stopped: the card's lateness by {len(self.values)} jumps in play is {1000 * med:.1f} ms, outside "
                    f"{1000 * lo:.0f}-{1000 * hi:.0f} (stop rule 4: the hardware's state - the card's USB cable, the second "
                    "PC's settings)")
        self.target = min(hi, max(lo, statistics.median([self.L0] * c.late_weight + self.values)))
        return None

    # ---- a jump key
    def _swinging(self, k: float) -> bool:
        """A swing may run at `k`: a cast's key down before it; one kept down casts again at each swing's end."""
        s, until, down = self.swing_s() or 0.75, -1e9, {}
        spans = []
        for e in self.keys:
            if e["key"] in MOVE or e["key"] == self.jump or e["t"] > k:
                continue
            if e["key"] in self.buffs and e["down"] and self._flew(e["t"]):
                continue                        # (its key-up then finds no key-down)
            if e["down"]:
                down.setdefault(e["key"], e["t"])
            elif e["key"] in down:
                spans.append((down.pop(e["key"]), e["t"]))
        for d, u in sorted(spans + [(d, k) for d in down.values()]):
            t = max(d, until) if u > until else None    # (pressed and let go inside a swing: nothing)
            while t is not None and t <= u:
                until = t = t + s
        return until > k

    def _flew(self, t: float) -> bool:
        """Were we in the air when a key of `t` came: on the last picture before that moment is shown (L later) and on the first after it."""
        i = next((j for j, v in enumerate(self.looks) if v[0] > t + self.L), None)
        return bool(i) and self.looks[i - 1][3] and self.looks[i][3]

    def _judge(self, k: float, now: float) -> dict | None:
        """The key at `k` -> its case, {"why"} it is none, or None: not known yet."""
        c, looks = self.c, self.looks
        i = next((j for j in range(len(looks) - 1, -1, -1) if looks[j][0] <= k), None)
        if i is None or k - looks[i][0] > BEFORE_S:
            return {"why": "no look before the key"}
        if not looks[i][2]:
            return {"why": "not standing"}
        held = {}
        for e in self.keys:
            if e["t"] <= k:
                held[e["key"]] = e["down"]
        if held.get("up") or held.get("down"):
            return {"why": "up / down held"}
        if self._swinging(k):
            return {"why": "a swing running"}
        after = [looks[j] for j in range(i, len(looks))]
        hps = [v[5] for v in after if v[5] is not None]
        hit = any(b < a for a, b in zip(hps, hps[1:]))
        prev = after[0]
        for n, v in enumerate(after[1:], 1):
            if v[0] - k > c.late_takeoff_s:
                return {"why": "a mob's hit" if hit else "no take-off"}
            if not v[1]:
                return {"why": "us not seen"}
            if v[3] and prev[2]:                                            # the take-off
                if any(k < o <= v[0] for o in self.open):
                    return {"why": "a newer jump key"}
                if now < v[0] + PEAK_S:
                    return None
                ys = [w[4] for w in after[n:] if w[0] <= v[0] + PEAK_S and w[4] is not None]
                if hit:
                    return {"why": "a mob's hit"}
                if not ys or after[0][4] is None or after[0][4] - min(ys) < HOP_PX:
                    return {"why": "no jump's height"}
                lag = v[0] - k
                return {"air": round(v[0], 4), "lag": round(lag, 4), "v": lag - c.host_takeoff_lag_s}
            prev = v
        return None

    # ---- the hunt's numbers
    def median(self) -> float | None:
        return statistics.median(self.values) if self.values else None

    def numbers(self) -> dict:
        med = self.median()
        return {"start": round(self.L0, 5), "L": round(self.L, 5), "cases": len(self.values),
                "median": None if med is None else round(med, 5), "left_out": dict(self.left),
                "jumps": [{k: round(x, 4) if isinstance(x, float) else x for k, x in j.items()} for j in self.jumps]}

    def line(self) -> str:
        med = self.median()
        return (f"the card's lateness L: {1000 * self.L0:.1f} ms at the start, {1000 * self.L:.1f} at the end; "
                + (f"{len(self.values)} jumps in play, their median {1000 * med:.1f} (min {1000 * min(self.values):.0f}, max "
                   f"{1000 * max(self.values):.0f})" if self.values else "no jump in play to measure it by")
                + (f"; left out: {', '.join(f'{n} {w}' for w, n in self.left.most_common())}" if self.left else ""))
