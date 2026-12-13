"""Shared pieces of the RETREAT measurement (retreat_*.py; a planner's questions R1-R6: does the user step away from a
near mob and shoot back, when, and what does the bot do in the same situations). Builds on threat_lib.py (the gap,
the floor band, the closing speed, the facing belief, the hits on us) and replay_combat.user_casts (the user's casts).
Reads only; writes nothing itself. No GPU.

SOURCES. A Src wraps a user capture (a Cap) or a bot run (threat_lib.Run) behind one layout: T, me (our feet, map px),
place (strings "stand" / "air" / "rope" / None), mobs per frame [(id, kind, x, y, node, state, hp)], the presses
`pr`, `at(t)`, `walk_presses()`. MOBS FROM: "track" = the shadow tracker's mobs (the user's kept replay `shadow`,
bot2's `timings.track`), "world" = world.py's (the kept replay's `mobs`, both runs' `obs.mobs`). Bot1 logged no place
of ours: it is INFERRED (rope: obs.rope set; stand / air: the graph's placement rule on our feet alone, graph.place
with no step); bot2's own track place is compared with the same inference in retreat_exposure.py. A bot's floor node
for the room behind us is always the inferred one.

SURVIVES (one rule for user and bot): a mob SURVIVES at t when it is not seen `dying` (and its track does not end)
within SURV_S after t. At a cast this counts a mob our stars in flight are about to kill as not surviving; the threat
measurement's need-based rule (the cast's target needs 2 casts or more) is reported beside it for the user's casts.

THE RETREAT (threat_casts Q6, "def0"): a walk key-down not on a rope, the nearest seen live mob in the floor band
within 150 px gap closing at >= 10 px/s (its own track), the key pointing away from it, no attack key-down while held.
CLASSES of such a key-down (retreat_define.py tells them apart, in this order):
  backshot_walk   its press holds the jump key-down of the next cast and that cast is a backward jump-shot ("back")
  turn_tap        a press under TAP_S that moved us under TAP_PX
  to_drop         a loot key-down during it or within 1 s after, with a resting drop within 60 px of us there
  to_other_mob    the next cast (within 2 s of its end) goes to the walk's side at another mob than the one stepped from
  shoot_back      the next cast (within 2 s) is toward the mob stepped from (its target that mob, or that side)
  other           none of these
"""
import bisect
import json
import math
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import threat_lib as tl  # noqa: E402
import replay_brain as rb  # noqa: E402
import replay_combat as rc  # noqa: E402
from capload import LIVE  # noqa: E402
from neuro.config import CORPUS  # noqa: E402

OUT = tl.OUT / "retreat"
CACHE = OUT / "cache"
SURV_S = 1.3
TAP_S, TAP_PX = 0.12, 5.0
NEXT_S = 2.0
USER_SPECS = tl.ALL + ("BK",)
JJ2_SPECS = ("JJ2:1", "JJ2:2", "JJ2:3")


def who_of(spec):
    return "bot" if spec.startswith("bot") else tl.character(spec)


class Src:
    """One stretch / run behind one layout (the module's text)."""

    def __init__(self, spec, mobs_from="track"):
        self.spec, self.mobs_from = spec, mobs_from
        self.bot = spec.startswith("bot")
        if self.bot:
            run = tl.Run(spec, mobs_from=mobs_from)
            self.run, self.cp = run, None
            self.T, self.me, self.mobs, self.n = run.T, run.me, run.mobs, run.n
            self.hp, self.hp_max = run.hp, run.hp_max
            self.pr = run.pr
            self.place, self.place_src = self._bot_place(run)
            self.iv = [(float(self.T[0]), float(self.T[-1]) + 1e-3)]
            self.reg = rb.registry_of(rb.cap_of("JJ2"))
            self.geo = tl.Geo(self, self.reg)
            self.band = rc.rows_of("JJ2")["band"]
            self.R = rc.rows_of("JJ2")["R"]
            self.graph = rb.cap_of("JJ2").g
            jr = rb.cap_of("JJ2").profile.roles()
            self.roles = {"attack": ["space", jr.get("basic_attack") or "q"], "jump": [jr["jump"]],
                          "walk": ["left", "right"], "loot": [jr["pickup"]], "hp": [jr["hp_potion"]],
                          "mp": [jr["mp_potion"]], "buff": [], "updown": ["up", "down"]}
            self.drops = None
            self.node = None
        else:
            name = spec.partition(":")[0]
            cp = rb.cap_of(name)
            self.cp = cp
            self.T, self.me, self.n = cp.T, cp.me, cp.n
            self.hp, self.hp_max = cp.hp, cp.hp_max
            self.pr = cp.pr
            self.place = [cp.PLACES[p] if p >= 0 else None for p in cp.place]
            self.place_src = "track"
            self.mobs = cp.mobs if mobs_from == "track" else world_mobs(name)
            self.iv = rb.intervals(spec)
            self.reg = rb.registry_of(cp)
            self.geo = tl.Geo(self, self.reg)
            self.band = rc.rows_of(name)["band"]
            self.R = rc.rows_of(name)["R"]
            self.graph = cp.g
            self.roles = tl.key_roles(cp)
            self.drops = cp.drops
            self.node = cp.node
        self.downs = {r: sorted(t0 for k in ks for t0, _ in self.pr.get(k, [])) for r, ks in self.roles.items()}
        W = self.walk_presses()
        self._wt = [w[0] for w in W]
        self._W = W
        self._states = None

    # ------------------------------------------------------------------ basics
    def at(self, t):
        return max(0, min(self.n - 1, bisect.bisect_right(self.T, t) - 1))

    def walk_presses(self):
        return sorted((t0, t1, k) for k in ("left", "right") for t0, t1 in self.pr.get(k, []))

    def facing(self, t):
        j = bisect.bisect_right(self._wt, t) - 1
        return (1 if self._W[j][2] == "right" else -1) if j >= 0 else 0

    def inside(self, t):
        return rb.inside(self.iv, t)

    def minutes(self):
        return sum(b - a for a, b in self.iv) / 60.0

    @staticmethod
    def _bot_place(run):
        """Bot1: inferred; bot2: the track's (the inferred one kept as `place_inf`)."""
        ropes = []
        with open(run.dir / "ticks.jsonl", encoding="utf-8") as f:
            for line in f:
                ropes.append(json.loads(line)["obs"].get("rope") is not None)
        g = rb.cap_of("JJ2").g
        ok = ~np.isnan(run.me[:, 0])
        pl = np.full(run.n, -1)
        nd = np.zeros(run.n, np.int64)
        if ok.any():
            p = g.place(run.me[ok, 0], run.me[ok, 1])
            pl[ok], nd[ok] = p.place, p.node
        from neuro.track.graph import PLACES
        inf = [("rope" if ropes[i] else None if pl[i] < 0 else "stand" if PLACES[pl[i]] == "stand" else "air")
               for i in range(run.n)]
        run.place_inf, run.node_inf = inf, nd
        if all(p is None for p in run.place):
            return inf, "inferred"
        return [p if p is not None else q for p, q in zip(run.place, inf)], "track"

    # ------------------------------------------------------------------ floor and mobs
    def floor_y(self, i):
        k = i
        while k > 0 and self.T[i] - self.T[k] < 1.0 and self.place[k] != "stand":
            k -= 1
        return self.me[k, 1] if self.place[k] == "stand" and not np.isnan(self.me[k, 1]) else self.me[i, 1]

    def floor_room(self, i, away):
        """px from our x to our floor's end on side `away` (+1 right / -1 left): the graph's platform under the last
        frame we stood within 1 s (None: unknown; a user's node or, for the bot, the nearest platform to our feet)."""
        g = self.graph
        k = i
        while k > 0 and self.T[i] - self.T[k] < 1.0 and self.place[k] != "stand":
            k -= 1
        x = self.me[i, 0]
        if np.isnan(x):
            return None
        node = self.node[k] if self.node is not None else self.run.node_inf[k]
        idx = g.index.get(int(node))
        if idx is None or idx >= len(g.left):
            return None
        return float(g.right[idx] - x) if away > 0 else float(x - g.left[idx])

    def states(self):
        """id -> (t array, state list) over every frame it is listed."""
        if self._states is None:
            d = defaultdict(lambda: ([], []))
            for i, ms in enumerate(self.mobs):
                for m in ms:
                    a = d[m[0]]
                    a[0].append(self.T[i]); a[1].append(m[5])
            self._states = {k: (np.array(a[0]), a[1]) for k, a in d.items()}
        return self._states

    def survives(self, mid, t, w=SURV_S):
        """Not seen dying within w after t, and still listed (any state but dying) at or after t + min(w, 0.6)."""
        st = self.states().get(mid)
        if st is None:
            return True
        ts, ss = st
        j0, j1 = bisect.bisect_left(ts, t), bisect.bisect_right(ts, t + w)
        if any(ss[j] == "dying" for j in range(j0, j1)):
            return False
        return True

    def near(self, i, maxgap=1e9):
        """The seen live mobs in the floor band at frame i: [{id, kind, x, gap, dx, side_s (+1 right of us), close}]."""
        x = self.me[i, 0]
        if np.isnan(x):
            return None
        gy = self.floor_y(i)
        out = []
        for m in self.mobs[i]:
            if m[5] not in LIVE or not self.band[0] <= m[3] - gy <= self.band[1]:
                continue
            g = self.geo.gap(x, m[2], m[1])
            if g > maxgap:
                continue
            s = 1 if m[2] >= x else -1
            v = self.geo.vx(m[0], self.T[i])
            out.append({"id": m[0], "kind": int(m[1]), "x": float(m[2]), "y": float(m[3]), "gap": round(float(g), 1),
                        "dx": float(m[2] - x), "s": s, "close": None if v is None else round(v * -s, 1)})
        return out

    def mob_at(self, mid, t, tol=0.25):
        """(x, y, kind) of mob `mid` at the latest frame <= t where it is listed live (within tol), else None."""
        tr = self.geo.tracks().get(mid)
        if tr is None:
            return None
        ts, xs, ys = tr
        j = bisect.bisect_right(ts, t) - 1
        if j < 0 or t - ts[j] > tol:
            return None
        return float(xs[j]), float(ys[j])

    def gap_to(self, mid, kind, t):
        i = self.at(t)
        x = self.me[i, 0]
        p = self.mob_at(mid, t)
        if p is None or np.isnan(x):
            return None
        return round(float(self.geo.gap(x, p[0], kind)), 1)

    def hits(self):
        if not hasattr(self, "_hits"):
            if self.bot:
                h, _, _ = tl.hp_falls(self.T, self.hp, self.hp_max, self.downs["hp"], [])
            else:
                h, _, _ = tl.user_hits(self.spec)
            self._hits = [x["t"] for x in h]
        return self._hits


def world_mobs(name):
    """The kept replay's world.py mobs per frame, in the Cap's frame order (cached under OUT/cache)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cp = rb.cap_of(name)
    f = CACHE / f"world_{cp.cap.replace('#', '_')}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    tdir = Path(CORPUS) / "work" / cp.cap / cp.kept
    byt = {}
    for p in sorted(tdir.glob("rows_*.pkl")):
        for r in pickle.load(open(p, "rb")):
            byt[round(float(r["t"]), 4)] = [(m["id"], m["mob"], m["x"], m["y"], None, m["state"], None)
                                            for m in r.get("mobs") or [] if m.get("kind", "mob") == "mob"]
    out = [byt.get(round(float(t), 4), []) for t in cp.T]
    miss = sum(round(float(t), 4) not in byt for t in cp.T)
    print(f"  world mobs {name}: {len(byt)} rows, {miss} frames of the Cap without one")
    pickle.dump(out, open(f, "wb"))
    return out


# ---------------------------------------------------------------------- the casts, one layout
def casts_of(src):
    """[{t, kind, f (side shot), tid, tkind, tj (jump key-down or None), need}] in time order, inside the stretch."""
    if src.bot:
        out = []
        for c in src.run.casts:
            # world.py ids only: casts.json's `target` (run 2) is in the tracker's id space, `box` / `react` in world's
            tid = c["react"][1] if c.get("react") else None
            if tid is None and c.get("box"):
                fr = [b for b in c["box"] if b["dx"] * c["side"] > 0] or c["box"]
                tid = min(fr, key=lambda b: abs(b["dx"]))["id"]
            tk = next((b["kind"] for b in c.get("box") or [] if b["id"] == tid), None)
            kind = {"moving jump-shot": "moving jump", "jump-shot in place": "jump in place", "ground shot": "ground",
                    "hold": "held", "backward jump-shot": "back"}.get(c["kind"], c["kind"])
            tj = c.get("act_t") if c.get("act") == "jump_shot" else None
            out.append({"t": c["t"], "kind": kind, "f": c["side"], "tid": tid, "tkind": tk, "tj": tj, "need": None,
                        "react": c.get("react"), "decision": c.get("decision"), "raw": c})
        return out
    out = []
    for c in rc.user_casts(src.spec):
        if not c["ok"]:
            continue
        out.append({"t": c["t"], "kind": c["kind"], "f": c["f"], "tid": c["tid"], "tkind": c.get("tkind"),
                    "tj": c.get("tj"), "need": c.get("need"), "react": None, "decision": None, "raw": None})
    return out


def kinds_name(k):
    return k


def band_gap(g):
    for hi, lab in ((30, "0-30"), (60, "30-60"), (100, "60-100"), (150, "100-150")):
        if g < hi:
            return lab
    return "150+"


GAP_BANDS = ("0-30", "30-60", "60-100", "100-150")


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    p.write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")
    print("->", p)
    return p
