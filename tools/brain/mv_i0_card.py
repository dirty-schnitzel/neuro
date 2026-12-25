"""Movement plan, item 0: THE CARD CAPTURES GIVEN TO THE FIRST WAVE'S LIBRARIES, which know only their own capture lists.
Import and call `register()` BEFORE loading a capture; nothing of theirs is edited, nothing is written in their folders.

    import mv_i0_card as I;  I.register("K1", "K2")          # K3, K4 when their kept replays hold meta.json
    from mv_a_lib import A;       a = A("K1")                 # its files are made on the first call (I0/lib_aligned)
    from mv_e_lib import load;    u = load("K1")
    import mv_h_lib as H;         s = H.load("K1")
    from mv_g_model import Track1; tr = Track1("K1")          # and mv_g_eval.track("K1") (G/events_K1.json made too)
    import mv_b_data as B; I.steps5(); d = B.load("K1")       # needs `python tools/brain/mv_i0_card.py mobs K1` first

What is put right (each one a silent error or a crash without it):
  capture lists     amend_move_lib.CAPS, amend_rests.SHORT / PROF, mv_a_lib / mv_e_lib.CAPS, mv_h_lib.USER, mv_b_data.CAPS,
                    mv_g_model.ATTACK
  C.tier            an unknown name gets attack speed 3 (November's claw): Beeperz of December wears a 4
  files             <short>.npz / .json (amend_move_dump), ev_<short>.pkl (amend_rests), hits_5.json (here: the hits of
                    mv_g_events.knockbacks), the step-5 mob cache: made here, in I0/lib
  assets/scene      not in this worktree: the step-5 cache's front planes are read from the main folder
  int keys          dropped (Cap.keys, Cap.pr)
  frames.clip       refuses a card stay unless asked with card=True: asked so here (tools/perc/track's load / dump)
  the pet's potions drunk in the very frame of a hit or a cast: HP goes UP by 250 - the hit (K1 7 of 27 hits, K2 29 of 93), MP
                    by 150 - 16 (3 and 6 casts): C.hpch / C.mpch / C.l7 get the hidden fall back (align=True only)
                    K3 on: by the potion slot's count (healed()): K3's potion gives 160, its hits are up to 208, so a hit with a
                    potion shows as a fall of 15-48 or a rise of 61-76
  the keys' clock   `register(...)` (align=True) moves a card capture's key times LATER by the card's own delay, the part of
                    key -> picture that is longer than REF's (delay(s): from the level jumps' parabolas, as mv_i0_lag.py;
                    K1 0.051 s, K2 0.053 and from 1545.62 s on 0.0655; K4 0.049 and from 1260.02 s on 0.068): then every window and constant measured on
                    REF holds, `cap.pr`, `cap.keys`, `cap.held` and the places read with the keys included. align=False:
                    the keys as recorded. One mode a process.

    python tools/brain/mv_i0_card.py mobs K1        the real mob tracker over the kept replay (CPU, minutes) + its events
    python tools/brain/mv_i0_card.py players K1     other players' tracks (mv_h_players_run's way) -> I0/players
"""
import json
import pickle
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT / "tools" / "nav", ROOT / "tools" / "perc" / "track", HERE, ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
WORK = Path(r"F:\dev\maple-corpus\work")
SCENE = Path(r"C:\Users\Yoav\dev\neuro\assets\scene")
OUT = WORK / "movement-plan" / "I0"
LIB = OUT / "lib"
CARD = {"K1": "20261222_163004_card#0", "K2": "20261222_173034_card#0", "K3": "20261222_205124_card#0",
        "K4": "20261222_230306_card#0", "N5": "20261222_235309_card#0",
        "H2": "20261224_094232_card#0",          # MV-1's hunt 2: the BOT's play (utility brain), Neuralz on N5's map
        "A1": "20261225_092856_card#0", "A2": "20261225_094537_card#0"}        # Q8: Ant Tunnel IV, platform mode / roamed
# N5 is another character: Neuralz, a thief (Lucky Seven 9: 10 MP; the claw's attack speed 5, no Booster; Nimble Feet on
# `home`, 30 s, takes Haste's place in every library: C.buff["haste"], cap.facts(("Haste",)))
THIEF = {"N5": dict(cost=10, tier=5, haste_key="home", haste="Nimble Feet", haste_s=30.0, reach=250, plain="q")}
THIEF["H2"] = THIEF["N5"]
# The reach: the profile gives 200, the footage 250 = Keen Eyes at level 1 (mv_i0_reach.py), so N5's profile gets that skill here
# THIEF's plain throw is on another key: Cap gives its presses under `c`, Beeperz's plain throw, which every library knows (the
# real `c` presses, 3 on N5, are dropped); mv_a_lib.R (400 px, the reach in `shootable`) is the thief's while its A is built.
REF_LAG = 0.0817                 # REF's own key -> first rise, the median of 770 level jumps
STEP = LIB                       # the step-5 mob cache and mv_b_data's files (keys play no part in the mobs)
ALIGN = [False]
_DONE = set()
_PATCHED = []


def _clean_cap():
    """Cap without the int keys (a VK code forward has no name for)."""
    import capload
    if getattr(capload.Cap, "_i0", False):
        return
    old = capload.Cap.__init__
    import copy
    from neuro import profile
    rec, thieves = profile.recorded, {CARD[k] for k in THIEF}

    def recorded(cap, *a, **kw):
        p = rec(cap, *a, **kw)
        if p is None or cap not in thieves or any(k.name == "Keen Eyes" for k in p.skills):
            return p
        p, seen = copy.deepcopy(p), next(k for k in rec("20261210_001917_1#0").skills if k.name == "Keen Eyes")
        k = copy.deepcopy(seen)
        object.__setattr__(k, "level", 1)
        object.__setattr__(p, "skills", type(p.skills)([*p.skills, k]))
        return p
    profile.recorded = recorded

    def init(self, cap, need_state=True):
        old(self, cap, need_state)
        if ALIGN[0] and cap in CARD.values():
            self.shift_steps = d = delay(next(k for k, v in CARD.items() if v == cap))
            add = lambda t: t + [v for t0, v in d if t >= t0 or t0 == 0][-1]  # noqa: E731
            for e in self.keys:
                e["t"] = add(e["t"])
            for k in self.pr:
                self.pr[k] = [[add(a), None if b is None else add(b)] for a, b in self.pr[k]]
            if self.has_state:
                f = LIB / "place" / f"{cap.replace('#', '_')}.npz"
                if not f.exists():
                    self._place()
                    f.parent.mkdir(parents=True, exist_ok=True)
                    np.savez_compressed(f, **{k: getattr(self, k) for k in ("place", "node", "vx", "vy")})
                z = np.load(f)
                for k in z.files:
                    setattr(self, k, z[k])
        self.odd_keys = [e for e in self.keys if not isinstance(e["key"], str)]
        self.keys = [e for e in self.keys if isinstance(e["key"], str)]
        for k in [k for k in self.pr if not isinstance(k, str)]:
            del self.pr[k]
        for q in [THIEF[k]["plain"] for k in THIEF if CARD[k] == cap]:
            self.keys = [dict(e, key="c") if e["key"] == q else e for e in self.keys if e["key"] != "c"]
            self.pr["c"] = self.pr.pop(q, [])
    capload.Cap.__init__ = init
    old_facts = capload.Cap.facts
    thief = {CARD[k]: v["haste"] for k, v in THIEF.items()}

    def facts(self, active=()):
        return old_facts(self, tuple(thief[self.cap] if a == "Haste" else a for a in active) if self.cap in thief else active)
    capload.Cap.facts = facts
    capload.Cap._i0 = True


def split(z, T):
    """The one step in a capture's jump delays. z = [(key time, delay)]: every cut in two (20 jumps or more a side; those over 40 ms from the median left out), the least
    squares within the sides = the best split; its 95 % range = the cuts whose likelihood is within 1.92 of the best.
    The cut = the middle between the best split's two jumps; a frame gap over 25 ms INSIDE the 95 % range decides instead (K2: a slipped
    frame, 36.6 ms at 1545.62 s). No gap is needed: K4 stepped at about 1260 s with none near (found by G2; the first rule took
    the longest gap within 60 s, 1347 s, which was wrong). -> dict(t = the t-statistic, cut, range, ms = (before, after))"""
    z = z[np.abs(z[:, 1] - np.median(z[:, 1])) <= 0.04]          # two misread jumps (3 and 4 ms, at 1360 s) moved K4's split by 100 s
    t, lag, n = z[:, 0], z[:, 1], len(z)
    ks = np.arange(20, n - 20)
    sse = np.array([lag[:i].var() * i + lag[i:].var() * (n - i) for i in ks])
    b = int(ks[np.argmin(sse)])
    ok = ks[n / 2 * np.log(sse / sse.min()) <= 1.92]
    lo, hi = float(t[ok.min() - 1]), float(t[ok.max()])
    cut = float(t[b - 1] + t[b]) / 2
    i, j = np.searchsorted(T, lo), np.searchsorted(T, hi)
    g = np.diff(T[i:j + 1])
    if len(g) and g.max() > 0.025:
        cut = float(T[i + int(np.argmax(g))])
    x, y = lag[:b], lag[b:]
    return dict(t=float(abs(x.mean() - y.mean()) / np.sqrt(x.var() / len(x) + y.var() / len(y))), cut=cut, best=[float(t[b - 1]), float(t[b])],
                range=[lo, hi], ms=[float(np.median(lag[t < cut])) * 1000, float(np.median(lag[t >= cut])) * 1000])


def delay(s):
    """[(from t, seconds)]: the card's own delay of a capture, measured on it once -> OUT/delay.json. The level jumps
    (amend_move_lib.C.jumps, RMS < 1.5 px): the median of key -> rise less REF's; in two parts, cut by `split`, where they
    differ by t >= 5 and >= 8 ms."""
    f = OUT / "delay.json"
    known = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if s not in known:
        z, T = jump_lags(s)
        out = [(0.0, float(np.median(z[:, 1])) - REF_LAG)]
        b = split(z, T)
        if b["t"] >= 5 and abs(b["ms"][0] - b["ms"][1]) >= 8:
            out = [(0.0, b["ms"][0] / 1000 - REF_LAG), (b["cut"], b["ms"][1] / 1000 - REF_LAG)]
        known[s] = [[round(t, 2), round(v, 4)] for t, v in out]
        known[s + " jumps"], known[s + " split"] = len(z), json.loads(json.dumps(b), parse_float=lambda v: round(float(v), 2))
        f.write_text(json.dumps(known, indent=1), encoding="utf-8")
    return known[s]


def jump_lags(s):
    """([(key time as recorded, key -> rise)] of the level jumps, the frame times)"""
    import amend_move_lib as L
    from capload import Cap
    was, ALIGN[0] = ALIGN[0], False
    try:
        c, k = L.C.__new__(L.C), Cap(CARD[s])
        c.T, c.me, c.place, c.node, c.n, c.STAND, c.AIR, c.ROPE = k.T, k.me, k.place, k.node, k.n, k.STAND, k.AIR, k.ROPE
        c.pr = {a: sorted([x, y if y is not None else x + 0.1] for x, y in v) for a, v in k.pr.items()}
        return np.array([(j["t"], j["to_fit"]) for j in c.jumps() if j.get("fit") and j["rms"] < 1.5 and j["to_fit"] > -0.02]), k.T
    finally:
        ALIGN[0] = was


def slots(s):
    """[(t, key, old, new)]: every change of a hotkey slot's reading (item, id, count) -> OUT/slots_<s>.pkl"""
    f = OUT / f"slots_{s}.pkl"
    if not f.exists():
        cur, log = {}, []
        for p in sorted((WORK / CARD[s] / "track").glob("rows_*.pkl")):
            with open(p, "rb") as fh:
                rows = pickle.load(fh)
            for r in rows:
                for k, v in (r["facts"].get("slots") or {}).items():
                    v = tuple(v) if v else None
                    if cur.get(k) != v:
                        log.append((r["t"], k, cur.get(k), v))
                        cur[k] = v
        f.write_bytes(pickle.dumps(log))
    return pickle.loads(f.read_bytes())


def drunk(s):
    """{(slot, item): [times its count fell]}"""
    last, out = {}, {}
    for t, k, _, v in slots(s):
        if v and v[0] == "item" and v[2] is not None:
            if k in last and last[k][0] == v[1] and v[2] < last[k][1]:
                out.setdefault((k, v[1]), []).append(t)
            last[k] = (v[1], v[2])
    return out


GIVES = {2010003: 160, 2000001: 250}      # HP a potion gives, seen: K3 / REF (160), K1 / K2 (Orange Potion)


def healed(s, hpch):
    """K3 on: an HP potion's count falls 0-0.4 s after (0.05 s before) an HP change of z: the potion gave `full`, the hit in
    the same frame was full - z (K3: full 160, z -48..+76: hits 84-208, so most show as a SMALL fall). `full` = what the item gives (GIVES, else the largest rise at the
    falls of its count). -> (hpch with those changes replaced by their hit, the table for a report)"""
    out, tab = list(hpch), dict(refill={}, hidden=[], plain=[], alone=[])
    for (k, item), ts in drunk(s).items():
        hit = []
        for t in ts:
            c = [z for z in hpch if t - 0.4 <= z[1] <= t + 0.05 and z[2] != -30]
            if c:
                hit.append((t, c[-1]))
        up = [z[2] for _, z in hit if z[2] > 0]
        if len(hit) < 0.5 * len(ts) or not up:
            continue                                         # an MP potion
        # (the commonest rise is no guide: on K4 most potions are drunk WITH a hit of 109-133, only 5 of 60 alone)
        full = float(GIVES.get(item) or max(up))
        tab["refill"][f"{k} {item}"] = [full, len(ts)]
        for t, z in hit:
            if z[2] == full:
                before = [y for y in hpch if z[1] - 1.0 <= y[1] < z[1] and y[2] < 0 and y[2] != -30]
                tab["plain" if before else "alone"].append((float(z[1]), float(z[2])))
            elif z in out:
                out[out.index(z)] = (z[0], z[1], z[2] - full, z[3])
                tab["hidden"].append((float(z[1]), float(full - z[2]), float(z[2])))
    return sorted(out), tab


def _patch():
    if _PATCHED:
        return
    _PATCHED.append(1)
    _clean_cap()
    import amend_move_lib as L
    import amend_rests as RS
    import mv_a_lib as AL
    data0 = L.DATA
    old_c, old_tier = L.C.__init__, L.C.tier

    def init(self, s):
        L.DATA = LIB / "move" if s in CARD else data0
        try:
            old_c(self, s)
        finally:
            L.DATA = data0

    old_falls = L.C._falls

    def falls(self):
        if self.s in THIEF:
            self.cost = THIEF[self.s]["cost"]
            self.l7sizes = (self.cost, self.cost - 3, self.cost - 6)
        old_falls(self)
        if self.s in CARD and self.s not in ("K1", "K2") and ALIGN[0]:
            self.hpch, self.healed = healed(self.s, self.hpch)
            full = max((z[2] for z in self.mpch if z[2] > 100), key=[z[2] for z in self.mpch].count, default=None)
            if full:
                add = [(m, w, z - full, i) for m, w, z, i in self.mpch if full - z in self.l7sizes[:2]]
                self.mpch = sorted(self.mpch + add)
            self.l7 = [z for z in self.mpch if -z[2] in self.l7sizes]
            self.l7t = [z[0] for z in self.l7]
        elif self.s in CARD and ALIGN[0]:
            for a, lo, hi, full in ((self.hpch, 100, 250, 250), (self.mpch, 130, 140, 150), (self.mpch, 180, 190, 200)):
                a += [(m, w, z - full, i) for m, w, z, i in a if lo < z < hi]
                a.sort()
            self.l7 = [z for z in self.mpch if -z[2] in self.l7sizes]
            self.l7t = [z[0] for z in self.l7]
    L.C._falls = falls

    old_buffs, old_up = L.C._buffs, L.C.up

    def buffs(self):
        if self.s not in THIEF:
            return old_buffs(self)
        self.buff = {"haste": [], "booster": []}             # Nimble Feet: its key with an MP fall within 1.6 s
        for d, _ in self.pr.get(THIEF[self.s]["haste_key"], []):
            last = self.buff["haste"][-1] if self.buff["haste"] else -1e9
            if d - last > THIEF[self.s]["haste_s"] and any(d - 0.02 < z[1] <= d + 1.6 and z[2] < 0 for z in self.mpch):
                self.buff["haste"].append(d)

    def up(self, name, t):
        if self.s not in THIEF:
            return old_up(self, name, t)
        return any(0 <= t - d < THIEF[self.s]["haste_s"] for d in self.buff.get(name, []))
    L.C._buffs, L.C.up = buffs, up

    def tier(self, t, booster_tiers=2):
        if self.s in THIEF:
            return THIEF[self.s]["tier"]
        if self.s in CARD:
            return 4 - (booster_tiers if self.up("booster", t) else 0)
        return old_tier(self, t, booster_tiers)
    L.C.__init__, L.C.tier = init, tier
    old_a = AL.A.__init__

    def a_init(self, s, *args, **kw):
        if s not in THIEF:
            return old_a(self, s, *args, **kw)
        was, AL.R = AL.R, float(THIEF[s]["reach"])
        try:
            old_a(self, s, *args, **kw)
        finally:
            AL.R = was
    AL.A.__init__ = a_init
    # mv_a_lib finds the rests and the hits under CORPUS/work/utility-plan: a small tree of copies + the card's own
    tree = LIB / "corpus" / "work" / "utility-plan"
    for a, b in ((WORK / "utility-plan" / "damage" / "hits" / "hits_5.json", tree / "damage" / "hits" / "hits_5.json"),
                 *((f, tree / "amend" / "rests" / f.name) for f in RS.OUT.glob("ev_*.pkl"))):
        if not b.exists():
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(a, b)
    AL.CORPUS = LIB / "corpus"
    import mv_e_lib as E
    import mv_g_model as G
    import mv_h_lib as H
    import mv_g_eval as V
    import mv_g_events as GE
    E.OUT = LIB
    G.OUT = V.OUT = GE.OUT = LIB / "G"
    G.OUT.mkdir(parents=True, exist_ok=True)
    old_t = G.Track1.__init__

    def t_init(self, short):
        old_t(self, short)
        if short in THIEF:
            self.speedup = [(d, d + THIEF[short]["haste_s"]) for d in self.c.buff["haste"]]
    G.Track1.__init__ = t_init
    H.CACHE = LIB / "streams"                                 # the old streams are read from their own folder
    for f in (WORK / "movement-plan" / "H" / "streams").glob("*.pkl"):
        if f.stem in H.USER and not (H.CACHE / f.name).exists():
            H.CACHE.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, H.CACHE / f.name)
    for f in (WORK / "movement-plan" / "G").glob("events_*.json"):
        if not (G.OUT / f.name).exists():
            shutil.copyfile(f, G.OUT / f.name)


def allow_card_clips():
    import dump  # noqa: F401   (puts tools/perc on the path)
    import frames
    if not getattr(frames, "_i0", False):
        old = frames.clip
        frames.clip = lambda s, holdout, tool, card=True: old(s, holdout, tool, card=True)
        frames._i0 = True


def register(*names, align=True):
    global LIB
    if not _PATCHED:
        ALIGN[0] = align
        LIB = OUT / ("lib_aligned" if align else "lib")
        LIB.mkdir(parents=True, exist_ok=True)
    _patch()
    import amend_move_lib as L
    import amend_rests as RS
    import mv_a_lib as AL
    import mv_b_data as B
    import mv_e_lib as E
    import mv_g_model as G
    import mv_h_lib as H
    from capload import Cap
    for s in names:
        if s in _DONE:
            continue
        cap = CARD[s]
        if not (WORK / cap / "track" / "meta.json").exists():
            raise SystemExit(f"{s}: its kept replay is not finished")
        for d in (L.CAPS, AL.CAPS, E.CAPS):
            d[s] = cap
        RS.SHORT[cap], RS.PROF[s] = s, RS.BEEPERZ
        if s in THIEF:
            z = THIEF[s]
            RS.PROF[s] = dict(RS.BEEPERZ, cost=z["cost"], reach=z["reach"], buff=("home", "insert"), mp=("end",))
        G.ATTACK[s] = ("space", "c")
        H.USER[s] = (cap, "claw", THIEF.get(s, {}).get("reach", 400), ("space",), THIEF.get(s, {}).get("cost", 16))
        B.CAPS[s] = (cap, "events_i0")
        if not (LIB / "move" / f"{s}.npz").exists():
            c = Cap(cap)
            (LIB / "move").mkdir(parents=True, exist_ok=True)
            nan = lambda v: np.array([np.nan if x is None else float(x) for x in v])  # noqa: E731
            np.savez_compressed(LIB / "move" / f"{s}.npz", T=c.T, me=c.me, place=c.place, node=c.node, hp=nan(c.hp),
                                mp=nan(c.mp), hpmax=nan(c.hp_max), mpmax=nan(c.mp_max), vx=c.vx, vy=c.vy)
            (LIB / "move" / f"{s}.json").write_text(json.dumps(
                {"cap": cap, "short": s, "map": c.stay["map"], "dur": c.dur, "kept": c.kept, "places": list(c.PLACES),
                 "STAND": c.STAND, "AIR": c.AIR, "ROPE": c.ROPE, "pr": dict(c.pr)}), encoding="utf-8")
        tree = LIB / "corpus" / "work" / "utility-plan"
        ev = tree / "amend" / "rests" / f"ev_{s}.pkl"
        if not ev.exists():
            e, _ = RS.extract(cap)
            ev.write_bytes(pickle.dumps(e, protocol=pickle.HIGHEST_PROTOCOL))
        ge = G.OUT / f"events_{s}.json"
        if not ge.exists():
            import mv_g_events as GE
            tr = G.Track1(s)
            mi, ca, le = GE.missed(tr)
            ge.write_text(json.dumps(dict(knock=GE.knockbacks(tr), ignored=GE.ignored(tr), missed=mi, caught=ca), indent=1),
                          encoding="utf-8")
        hj = tree / "damage" / "hits" / "hits_5.json"
        h = json.loads(hj.read_text(encoding="utf-8"))
        if not any(x["src"] == "BZ-" + s for x in h["hits"]):
            for k in json.loads(ge.read_text(encoding="utf-8"))["knock"]:
                h["hits"].append(dict(src="BZ-" + s, t_hud=k["hp_t"], onset={"t": k["t"]} if k["t"] else None, size=-k["size"],
                                      place_at_onset=k["place"], toucher=None, by="mv_g_events.knockbacks"))
            tmp = hj.with_suffix(".tmp")
            tmp.write_text(json.dumps(h), encoding="utf-8")
            for _ in range(50):                              # another agent may be reading it
                try:
                    tmp.replace(hj)
                    break
                except PermissionError:
                    time.sleep(0.1)
        _DONE.add(s)


def steps5():
    """replay_events + mv_b_data on I0's own folders"""
    import mv_b_data as B
    import replay_events as RE
    allow_card_clips()
    _clean_cap()                                              # (N5's profile with its Keen Eyes)
    RE.OUT = STEP / "step5"
    RE.OUT.mkdir(parents=True, exist_ok=True)
    if not (ROOT / "assets" / "scene").exists():               # not in git: the main folder's, read only
        from neuro.track import drops
        f = drops.Fronts.load.__func__
        drops.Fronts.load = classmethod(lambda cls, m, scene_root=None: f(cls, m, scene_root or SCENE))
    if not hasattr(B, "_i0"):
        old, home = B.load, (B.STEP5, B.OUT)
        (STEP / "B").mkdir(parents=True, exist_ok=True)

        def load(name, rebuild=False):
            B.STEP5, B.OUT = (STEP / "step5", STEP / "B") if name in CARD else home
            return old(name, rebuild and name in CARD)      # never writes over the first wave's
        B.load, B._i0 = load, True
    return RE, B


def mobs(s):
    RE, B = steps5()
    cap = CARD[s]
    if not RE.path(cap, "frames").exists():
        RE.cache(cap)
    f = RE.path(cap, "frames")
    d = pickle.loads(f.read_bytes())
    if d.get("keys_moved") != delay(s):                       # (raw, or moved by an older delay: from the log again) the throw's flight windows count from the key: the keys on REF's delay
        z = delay(s)
        import load
        d["keys"] = [dict(e, t=e["t"] + [v for t0, v in z if e["t"] >= t0 or t0 == 0][-1]) for e in sorted(load.keys(cap), key=lambda e: e["t"])]
        d["keys_moved"] = z
        f.write_bytes(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL))
    RE.run(cap, tag="_i0")
    register(s)
    d = B.load(s, rebuild=True)
    print(s, "births", len(d["births"]), "deaths", len(d["deaths"]), "players", len(d["players"]))


def players(s):
    import mv_h_players_run as PR
    allow_card_clips()
    t = time.perf_counter()
    r = PR.RP.run(CARD[s])
    (OUT / "players" / (CARD[s].replace("#", "_") + ".pkl")).write_bytes(pickle.dumps(r, protocol=pickle.HIGHEST_PROTOCOL))
    from collections import Counter
    print(s, len(r["frames"]), dict(Counter(x["cls"] for x in r["tracks"])), f"{time.perf_counter() - t:.0f} s")


if __name__ == "__main__":
    for n in sys.argv[2:]:
        {"mobs": mobs, "players": players}[sys.argv[1]](n)
