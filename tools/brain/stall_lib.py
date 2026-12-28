"""ONE READER for the stall measurement: the bot's hunts H7, H4, H3 (stall_dump.py) and the user's recordings CF, K3 (cf_live_dump.py) on The Murky Swamp II, on cf_bot_lib.S.

ONE CLOCK, the picture's: a key counts from the moment the picture shows its effect. For each capture the lag from a jump key to the parabola's start is measured the same way (`lag`: jumps off
level ground, standing) and added to every key and cast. An event read off the picture and the answer to it are then on one clock whatever the key's path is; what the user's eye saw earlier than the
recording cancels out, for both are the recording's.

    import stall_lib as Z;  z = Z.load("H7")      # H7 H4 H3 | CF K3
z.T x y pl fl mobs hits F E as cf_bot_lib.S; z.K = [(down, up, role)] on the picture's clock, sorted; z.C = casts [(t, sw, kind, row)]; z.play a look; z.grid = the classes on a 1/60 s grid (`Grid`)
"""
import ctypes
import json
import pickle
import re
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cf_bot_lib as B  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\stalls")
LIVE = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\live")
BOTS, USERS = ("H7", "H4", "H3"), ("CF", "K3")
for _s in BOTS + USERS:
    B.MAP[_s], B.HOP[_s] = 10003111, 91.0
B.HALF.update({29: 43.0, 18: 14.0})
ROLE = {"shift": "jump", "space": "attack", "c": "attack", "left": "left", "right": "right", "up": "up", "down": "down", "1": "buff", "2": "buff", "3": "buff", "4": "buff", "insert": "buff"}
CUT = {"H4": [(2960.0, 3195.0), (3199.0, 1e9)], "H3": [(224.5, 229.5)], "H7": []}


class _Name(str):
    def __eq__(self, o):
        return str.__eq__(self, o) or o == "L1"
    __hash__ = str.__hash__


class S(B.S):
    def __init__(self, s):
        B.OUT = LIVE if s in USERS else OUT
        B.S.__init__(self, _Name(s) if s in BOTS else s)
        self.s, self.isbot = s, s in BOTS
        T = self.T
        if self.isbot:
            self.play = np.ones(len(T), bool)
            for a, b in CUT[s]:
                self.play[(T >= a) & (T < b)] = False
            fg = np.array([r["fg"] == "rest" for r in self.R])
            self.rest = fg
            self.play &= ~fg
        else:
            self.rest = ~self.play
            e = json.loads((LIVE.parent / "swamp" / "hits_eye.json").read_text(encoding="utf-8"))[s + "t"]
            self.hits = [dict(hud=h["t"] + B.CONTACT, size=float(h["size"]), hidden=False, eye=h["eye"], move=h["move"]) for h in e["hits"]]
            for h in self.hits:
                self._one(h)
        self.dt = np.diff(np.r_[T, T[-1]])
        self.dt[self.dt > 0.25] = 0
        self.min = float(self.dt[self.play].sum()) / 60
        self.lagv = lag(self)
        self.lag = float(np.median(self.lagv))
        self.K = sorted((a + self.lag, (b if b is not None else a + 0.1) + self.lag, ROLE[k]) for k, v in self.pr.items() if k in ROLE for a, b in v)
        self._buffs()
        self.C = sorted((c["t"] + self.lag, self.sw(c["t"]), c["kind"], c) for c in self.casts)
        self.ct = np.array([c[0] for c in self.C])
        self._punches()

    def _punches(self):
        """P: the user's attack presses that began a swing and were no cast (no MP fall: a claw at a mob beside us punches, 18-24 damage on the frames) - on the ground, none running, no cast within
        0.35 s after. The bot's log names every attack key it pressed as a cast. `cta`: casts and punches"""
        self.P, end, k = [], -9.0, 0
        for a, b, r in self.K:
            if self.isbot or r != "attack" or a < end:
                continue
            i = np.searchsorted(self.ct, a - 0.03)
            if i < len(self.ct) and self.ct[i] - a < 0.35 or i and a < self.ct[i - 1] + self.C[i - 1][1]:
                continue
            if self.pl[self.at(a)] != "s":
                continue
            end = a + 0.6
            self.P.append((a, 0.6))
        self.cta = np.sort(np.r_[self.ct, [p[0] for p in self.P]])

    def _buffs(self):
        """Claw Booster up (swing 0.6 s, else 0.7): the bot's from its log; the user's from the cast list itself"""
        self.boost = []
        if self.isbot:
            self.boost = [float(x) for x in re.findall(r"([\d.]+)s Claw Booster cast", self.log)]
        self.bufft = [a for a, b, r in self.K if r == "buff"]

    def sw(self, t):
        if not self.isbot:
            c = min(self.d["casts"], key=lambda c: abs(c["t"] - t))
            return float(c["sw"])
        return 0.6 if any(b <= t < b + 118 for b in self.boost) else 0.7

    def inplay(self, t):
        return bool(self.play[self.at(t)])


def lag(z):
    """jump key -> the parabola's start: jumps from a stand on level ground, the rise fitted at y = y0 - v t + g t^2 / 2 over the looks 0-0.45 s after the first rise"""
    out = []
    for a, _ in z.pr.get("shift", []):
        i, j = z.at(a - 0.05), z.at(a + 0.75)
        if j - i < 12 or z.pl[i] != "s" or not z.ok[i:j].all() or z.T[i] - z.T[max(0, i - 3)] > 0.3:
            continue
        t, y = z.T[i:j] - a, z.y[i:j] - z.y[i]
        up = np.flatnonzero(y < -12)
        if not len(up) or y.min() < -90 or y.min() > -60:
            continue
        k = int(np.argmin(y))
        w = (y < -15) & (t < t[k] + 0.2) & (t > 0)
        if w.sum() < 6:
            continue
        c = np.polyfit(t[w], y[w], 2)                       # free g and v: y = c0 t^2 + c1 t + c2, its first root of 0
        d = c[1] ** 2 - 4 * c[0] * c[2]
        if c[0] <= 0 or d <= 0:
            continue
        r = (-c[1] - np.sqrt(d)) / (2 * c[0])
        res = np.abs(np.polyval(c, t[w]) - y[w]).max()
        if res < 4 and -0.05 < r < 0.3 and 800 < c[0] < 1300:
            out.append(r)
    return np.array(out) if len(out) else np.array([0.08])


_have = {}


def load(s):
    if s not in _have:
        f = OUT / "tmp" / f"z_{s}.pkl"
        _have[s] = S(s)
    return _have[s]


if __name__ == "__main__":
    for s in BOTS + USERS:
        z = load(s)
        q = np.percentile(z.lagv, [10, 50, 90])
        ex = [(t, e) for t, e in z.exp if z.inplay(t)]
        c = [x for x in z.C if z.inplay(x[0])]
        print(s, f"min {z.min:.2f} lag n {len(z.lagv)} p10/50/90 {q.round(3)} se {z.lagv.std()/len(z.lagv)**.5:.4f} casts {len(c)} /min {len(c)/z.min:.1f} hits {len(z.hits)} EXP/h {sum(e for _, e in ex)/z.min*60:.0f} "
              f"look {np.median(np.diff(z.T)):.4f} rope% {100*z.dt[z.play&(z.pl=='r')].sum()/60/z.min:.1f} tag lost% {100*z.dt[z.play&~z.ok].sum()/60/z.min:.1f} boost% {100*np.mean([x[1]<0.65 for x in c]):.0f}")
