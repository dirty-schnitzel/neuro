"""Shared loading for the brain plan's measurements (tools/brain/): a capture's kept replay as compact arrays, the
user's keys, and OUR PLACE per frame by the tracker's own rule with our keys known (track/us.Place: a rope is a grab
only with up or down down). Nothing decoded: no video, no GPU.

    cap = Cap("20261126_200826_2#0")
    cap.T[i], cap.me[i], cap.place[i] ("stand" ...), cap.node[i], cap.hp[i], cap.mp[i], cap.exp[i]
    cap.mobs[i]   [(id, kind, x, y, node, state, hp)]  the shadow tracker's mobs (map px)
    cap.drops[i]  [(x, y, cls)]                         resting drops (map px) when the replay holds them
    cap.players[i] [(id, x, y, node)]                  other players (map px) when the replay holds them
    cap.pr[key]   [[t_down, t_up or None]]             the user's presses; cap.held(t) the keys down at t
    cap.profile   the character AS RECORDED (profiles/recorded/<character>-<date>.toml names the capture), or None;
    cap.facts(active=("Haste",))                       its calculated facts with these buffs running (track/facts.py)
"""
import bisect
import glob
import os
import json
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from neuro.config import CORPUS, Track  # noqa: E402
from keys_anatomy import load_keys, presses, stay_dir  # noqa: E402

LIVE = ("live", "hit", "tentative")
CACHE = Path(CORPUS) / "work" / "utility-plan" / "amend" / "cache"
CACHED = ("T", "me", "cam", "hp", "mp", "exp", "hp_max", "mp_max", "mobs", "drops", "players", "events", "mpos",
          "n", "place", "node", "vx", "vy")


class Cap:
    def __init__(self, cap, need_state=True):
        self.cap = cap
        # the character AS IT WAS in this capture (profiles/recorded/: PLAN-motor E7, step M1b) - None when no recorded
        # profile names the capture; `facts()` = its calculated facts
        from neuro import profile
        self.profile = profile.recorded(cap)
        self.dir, self.stay = stay_dir(cap)
        self.keys = [e for e in load_keys(self.dir) if e["key"] not in ("f7", "f8")]
        self.pr = presses(self.keys)
        self.dur = self.stay["t"][1] - self.stay["t"][0]
        self.has_state = False
        # the kept replay: work/<cap>/track, or another kept folder of it (BRAIN_KEPT=name, else the newest one)
        base = Path(CORPUS) / "work" / cap
        want = os.environ.get("BRAIN_KEPT")
        cands = [base / want] if want else [base / "track"] + sorted(
            (d for d in base.glob("*") if (d / "meta.json").exists()), key=lambda d: -(d / "meta.json").stat().st_mtime)
        tdir = next((d for d in cands if list(d.glob("rows_*.pkl"))), base / "track")
        self.kept = tdir.name
        files = sorted(tdir.glob("rows_*.pkl"))
        if not files or not need_state:
            return
        self.has_state = True
        # the compact arrays are kept beside the plan's outputs (an 80-minute capture: minutes to read, seconds
        # from the cache); BRAIN_NOCACHE=1 reads the kept replay again
        cf = CACHE / f"{cap.replace('#', '_')}__{tdir.name}.pkl"
        use = not os.environ.get("BRAIN_NOCACHE")
        if use and cf.exists() and cf.stat().st_mtime > max(f.stat().st_mtime for f in files):
            with open(cf, "rb") as fh:
                self.__dict__.update(pickle.load(fh))
            self._graph()
            return
        T, me, hp, mp, ex, mobs, drops, players, hpmax, mpmax, cam = [], [], [], [], [], [], [], [], [], [], []
        events, mpos = [], []
        for f in files:
            with open(f, "rb") as fh:
                rows = pickle.load(fh)
            for r in rows:
                fa = r.get("facts") or {}
                T.append(r["t"])
                me.append(r.get("me_map") or (np.nan, np.nan))
                h, m = fa.get("hp") or (None, None), fa.get("mp") or (None, None)
                hp.append(h[0]); hpmax.append(h[1]); mp.append(m[0]); mpmax.append(m[1])
                ex.append(fa.get("exp_points"))
                c = r.get("cam") or (np.nan, np.nan)
                cam.append(c)
                mpos.append(r.get("map_pos") or fa.get("map_pos"))
                mobs.append([(m_["id"], m_["mob"], m_["x"], m_["y"], m_.get("node"), m_["state"], m_.get("hp"))
                             for m_ in (r.get("shadow") or [])])
                dr = []
                for d in (fa.get("drops") or []):
                    if d.get("kind") == "rest" and d.get("feet") is not None and not np.isnan(c[0]):
                        dr.append((d["feet"][0] + c[0], d["feet"][1] + c[1], d.get("cls")))
                drops.append(dr)
                players.append([(p.get("id"), p.get("x"), p.get("y"), p.get("node")) for p in (r.get("players") or [])])
                events += [e for e in (r.get("shadow_ev") or []) if isinstance(e, dict)]
                events += [e for e in (r.get("sp_ev") or []) if isinstance(e, dict)]
            del rows
        self.T = np.array(T)
        self.me = np.array(me, float)
        self.cam = np.array(cam, float)
        self.hp, self.mp, self.exp, self.hp_max, self.mp_max = hp, mp, ex, hpmax, mpmax
        self.mobs, self.drops, self.players, self.events = mobs, drops, players, events
        self.mpos = mpos                                # the minimap's reading of our place (most frames: None)
        self.n = len(T)
        self._graph()
        self._place()
        if use:
            CACHE.mkdir(parents=True, exist_ok=True)
            tmp = cf.with_suffix(".tmp")
            with open(tmp, "wb") as fh:
                pickle.dump({k: getattr(self, k) for k in CACHED}, fh, protocol=pickle.HIGHEST_PROTOCOL)
            tmp.replace(cf)

    # ---------------------------------------------------------------- our place, with our keys
    def _graph(self):
        from neuro.track.graph import Graph, PLACES
        self.PLACES = PLACES
        self.g = Graph.for_map(self.stay["map"], ROOT / "assets" / "mcw", edges=False)
        self.STAND, self.AIR, self.ROPE = PLACES.index("stand"), PLACES.index("air"), PLACES.index("rope")

    def _place(self):
        from neuro.track.us import Place
        pl = Place(self.g, Track())
        ev = self.keys
        k, held = 0, set()
        self.place = np.full(self.n, -1)
        self.node = np.zeros(self.n, np.int64)
        self.vx = np.zeros(self.n)
        self.vy = np.zeros(self.n)
        for i in range(self.n):
            t = self.T[i]
            while k < len(ev) and ev[k]["t"] <= t:
                (held.add if ev[k]["down"] else held.discard)(ev[k]["key"])
                # a key pressed and released between two frames still counts for the grab rule
                if ev[k]["down"] and ev[k]["key"] in ("up", "down"):
                    pl.grab_t = ev[k]["t"]
                k += 1
            feet = None if np.isnan(self.me[i, 0]) else (self.me[i, 0], self.me[i, 1])
            if pl.update(t, feet, held, keys_known=True):
                self.place[i], self.node[i] = pl.place, pl.node
                self.vx[i], self.vy[i] = pl.vx, pl.vy

    # ---------------------------------------------------------------- helpers
    def facts(self, active=()):
        """The registry of the recorded character (track/facts.py: walk, air time, hop, swing, the throw's reach ...)
        with these buffs running (their names: "Haste", "Claw Booster"); None when the capture has no recorded
        character. A recording's timings are read against these, never against another character's."""
        if self.profile is None:
            return None
        from neuro.track import facts as registry
        f = registry.base()
        registry.add_profile(f, self.profile, active=tuple(active))
        return f

    def at(self, t):
        return max(0, min(self.n - 1, bisect.bisect_right(self.T, t) - 1))

    def held(self, t, k):
        return any(t0 <= t and (t1 is None or t1 >= t) for t0, t1 in self.pr.get(k, []))

    def held_set(self, t, keys=("left", "right", "up", "down")):
        return tuple(k for k in keys if self.held(t, k))

    def step(self, vals, t, win, sign):
        """The first change of `vals` (hp / mp list) of the given sign within `win` s after t: (size, lag) or None."""
        i0 = self.at(t - 0.02)
        v0 = vals[i0]
        if v0 is None:
            return None
        j = i0
        while j + 1 < self.n and self.T[j + 1] <= t + win:
            j += 1
            v = vals[j]
            if v is not None and (v - v0) * sign > 0:
                return abs(v - v0), self.T[j] - t
        return None

    def walk_presses(self):
        return sorted((t0, t1, k) for k in ("left", "right") for t0, t1 in self.pr.get(k, []))
