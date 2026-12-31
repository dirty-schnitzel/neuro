"""PART B's alternatives, written into a throwaway side folder (never into the repo): each behind a switch of config Utility, all off = the base to the last event.

    python tools/brain/stall_patch.py DIR

stall_turn    A SHOT THAT TURNS, chosen inside the swing, is handed over at once and timed from the body's free moment by one of the user's own turned answers (stalls/user_answers.json `turn`: 157 of
              CF and K3, p50 0.20 s), its walk key after the swing's end. (Base: it waits for the swing's end, is chosen anew there and is answered after the reaction to a surprise.)
stall_top     AT A ROPE'S TOP the first shot is timed from the exit by one of the user's own (`top`: 73, p50 0.20 s), never under what the look allows. (Base: the reaction to a surprise, after the
              look at which the way may be left.)
stall_plant   THE HOLD may be planted by a ground shot handed over in the air before its landing. (Base: only one handed over standing: half of them never can.)
stall_exit_s  up held this long after the exit at a rope's top, and the way left no sooner (mover.OUT_S, 0.1 s)
"""
import json
import sys
from pathlib import Path

D = Path(sys.argv[1])
U = json.loads(Path(r"F:\dev\maple-corpus\work\movement-plan\stalls\user_answers.json").read_text())


def put(rel, *pairs):
    p = D / rel
    s = p.read_bytes().decode("utf-8")
    crlf = "\r\n" in s
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:80])
        s = s.replace(a, b)
    p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


put("neuro/config.py", ("    lead_s: float = 0.2             # tier 2 chooses", f"""    stall_turn: bool = False
    stall_top: bool = False
    stall_plant: bool = False
    stall_exit_s: float = 0.1
    stall_answers: tuple = ({tuple(U['turn'])!r}, {tuple(U['top'])!r})
    lead_s: float = 0.2             # tier 2 chooses"""))
put("neuro/brain/utility/tiers.py",
    ("    gap: tuple | None = None\n\n    def as_dict", "    gap: tuple | None = None\n    at: float | None = None         # (stall_*: the attack key this long after the moment `ref`, the brain's clock)\n    ref: float | None = None\n\n    def as_dict"))
put("neuro/brain/utility/combat.py",
    ("        if d[\"turn\"] and not shot.back and s.t < s.swing_until:     # a turn", "        early = self.cfg.stall_turn and d[\"turn\"] and not shot.back and s.now < s.free_at\n        if d[\"turn\"] and not shot.back and s.t < s.swing_until and not early:     # a turn"),
    ("        self.drawn = (option.name, d[\"target\"])\n        self.hold_planned, self.hold_done = (casts", """        if early:
            self.last.ref, self.last.at = s.free_at, self._answer(0)
        elif self.cfg.stall_top and self.topped is not None and s.t - self.topped < 0.35 and s.now >= s.free_at:
            self.last.ref, self.last.at = self.topped - 0.015, self._answer(1)
        self.topped = None
        self.drawn = (option.name, d["target"])
        self.hold_planned, self.hold_done = (casts"""),
    ("    def _on_marks(self, s) -> bool:", """    def _answer(self, k: int) -> float:
        v = self.cfg.stall_answers[k]
        if self.hz.jitter <= 0:
            return v[len(v) // 2]
        i = self.hz.rng.randrange(len(v) - 1)
        return v[i] + self.hz.rng.random() * (v[i + 1] - v[i])

    def _on_marks(self, s) -> bool:"""),
    ("        if self.hold_shot is None or s.place != \"stand\":\n            return False\n        if self._left", "        if self.hold_shot is None or s.place != \"stand\" and not (self.cfg.stall_plant and s.place == \"air\" and s.t < s.free_at):\n            return False\n        if self._left"),
    ("        self._track(s)\n        self.opts = []\n        f, w = s.f", "        self._track(s)\n        if s.seen and s.place == \"stand\" and self.was_on == \"rope\" and abs(s.vy) < 400:\n            self.topped = s.t\n        self.was_on = s.place if s.seen else self.was_on\n        self.opts = []\n        f, w = s.f"),
    ("    def reset(self) -> None:\n", "    topped = was_on = None\n\n    def reset(self) -> None:\n"))
put("neuro/runtime/door.py",
    ("                a.handle = m.play(intent, (\"free\", None) if a.anchor == \"free\" else None)\n", """                if a.at is not None:                # (the chord's jump key: the player's median offset before its attack key; both on the run's clock)
                    a.handle = m.play(intent, ("at", m.t0 + a.ref + a.at - (0.06 if a.what == "jump_shot" else 0.0), a.anchor == "free"))
                else:
                    a.handle = m.play(intent, ("free", None) if a.anchor == "free" else None)
"""))
put("neuro/motor/motor.py",
    ("            if after is None and not named:                # a reaction", """            if named == "at" and len(anchor) > 2 and body and ex.swing_until > now:       # (stall_turn: the turn's walk key after the swing's end)
                first = min((T + t for t, r, up in G.events(intent, d, swing, None) if r in G.WALK and not up), default=None)
                if first is not None and first < ex.swing_until + EPS:
                    by = ex.swing_until + EPS + self._dither() - first
                    T += by
                    for e in ev:
                        e[0] += by
            if after is None and not named:                # a reaction"""))
put("neuro/brain/utility/mover.py",
    ("OUT_S = 0.1  ", "OUT_S = 0.1  "),
    ("s.t < q.said.t + OUT_S):", "s.t < q.said.t + self.ways.cfg.stall_exit_s):"),
    ("self.up_until = out - self.lag + OUT_S", "self.up_until = out - self.lag + self.ways.cfg.stall_exit_s"))
print("patched", D)
