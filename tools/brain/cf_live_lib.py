"""One face for the bot's hunt on The Murky Swamp II (SW) and the user's two recordings there (CF careful, K3 normal): cf_bot_lib.S with these three registered (its docstring: HIT,
FLIGHT, CAST, the situations). ALL THREE by the same rule. The user's hits, their contact and eye codes come from careful/swamp/hits_eye.json; SW's from the HUD (a fall that is not Claw
Booster's 30; a rise short of the Meat's 160 = a hit the pet's potion hid), checked against the log's `hit on us` in cf_live_hits.py.

    import cf_live_lib as V;  z = V.S("SW")        # needs cf_live_dump.py's files
"""
import ctypes
import json
import pickle
import re
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
import cf_bot_lib as B  # noqa: E402
import numpy as np  # noqa: E402

LIVE_DIR = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\live")
B.OUT = LIVE_DIR
for _s in ("SW", "CF", "K3"):
    B.MAP[_s], B.HOP[_s] = 10003111, 91.0
B.WHO.update(SW="bot, MV-4b", CF="user, careful", K3="user, normal")
B.HALF.update({29: 43.0, 18: 14.0})
KIND = {29: "Ligator", 18: "Jr. Necki"}
FULL = 160
CARD = "20261227_144405_card#0"


class _Name(str):
    """cf_bot_lib asks `s in ("L1", "HH")` for a bot and `s == "L1"` for the pet's 160: SW answers as L1, prints and keys as SW"""
    def __eq__(self, o):
        return str.__eq__(self, o) or o == "L1"
    __hash__ = str.__hash__


class S(B.S):
    def __init__(self, s):
        B.S.__init__(self, _Name(s) if s == "SW" else s)
        self.s = s
        self.die = {}
        for i, q in enumerate(self.mobs):
            for m in q:
                if m[5] == "dying" and m[0] not in self.die:
                    self.die[m[0]] = float(self.T[i])

    def _user(self, d):
        B.S._user(self, d)
        e = json.loads((LIVE_DIR.parent / "swamp" / "hits_eye.json").read_text(encoding="utf-8"))[self.s + "t"]
        self.hits = [dict(hud=h["t"] + B.CONTACT, size=float(h["size"]), hidden=False, eye=h["eye"], ewho=h["ewho"], move=h["move"], ekind=h["kind"]) for h in e["hits"]]

    def _one(self, h):
        B.S._one(self, h)
        if self.s != "SW":
            h["kind"] = h["ekind"]


def loghits(z):
    return [(float(a), int(b), int(c), "hidden" in r) for a, b, c, r in re.findall(r"hit on us at ([\d.]+) s: HP (\d+) -> (\d+)([^\n]*)", z.log)]
