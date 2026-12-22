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
  the keys' clock   `register(...)` (align=True) moves a card capture's key times LATER by the card's own delay, the part of
                    key -> picture that is longer than REF's (delay(s): from the level jumps' parabolas, as mv_i0_lag.py;
                    K1 0.051 s, K2 0.053 and from 1545.62 s on 0.0655): then every window and constant measured on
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
        "K4": "20261222_230306_card#0"}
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
    capload.Cap.__init__ = init
    capload.Cap._i0 = True


def delay(s):
    """[(from t, seconds)]: the card's own delay of a capture, measured on it once -> OUT/delay.json. The level jumps
    (amend_move_lib.C.jumps, RMS < 1.5 px): the median of key -> rise less REF's; cut in two where the two sides' means
    differ by t >= 5 and >= 8 ms (a frame slipped in the card's path: K2 at 1545.6 s, on a 36.6 ms gap), the cut put on the longest
    frame gap within 60 s of it."""
    f = OUT / "delay.json"
    known = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if s not in known:
        import amend_move_lib as L
        was, ALIGN[0] = ALIGN[0], False
        try:
            c = L.C.__new__(L.C)
            from capload import Cap
            k = Cap(CARD[s])
            c.T, c.me, c.place, c.node, c.n, c.STAND, c.AIR, c.ROPE = k.T, k.me, k.place, k.node, k.n, k.STAND, k.AIR, k.ROPE
            c.pr = {a: sorted([x, y if y is not None else x + 0.1] for x, y in v) for a, v in k.pr.items()}
            z = np.array([(j["t"], j["to_fit"]) for j in c.jumps() if j.get("fit") and j["rms"] < 1.5 and j["to_fit"] > -0.02])
        finally:
            ALIGN[0] = was
        lag = z[:, 1]
        out = [(0.0, float(np.median(lag)) - REF_LAG)]
        best = max((abs(lag[:i].mean() - lag[i:].mean()) / np.sqrt(lag[:i].var() / i + lag[i:].var() / (len(z) - i)), i)
                   for i in range(20, len(z) - 20))
        i = best[1]
        if best[0] >= 5 and abs(lag[:i].mean() - lag[i:].mean()) >= 0.008:
            a, b = np.searchsorted(k.T, z[i, 0] - 60), np.searchsorted(k.T, z[i, 0] + 5)
            cut = float(k.T[a + int(np.argmax(np.diff(k.T[a:b])))])
            out = [(0.0, float(np.median(lag[z[:, 0] < cut])) - REF_LAG), (cut, float(np.median(lag[z[:, 0] >= cut])) - REF_LAG)]
        known[s] = [[round(t, 2), round(v, 4)] for t, v in out]
        known[s + " jumps"], known[s + " best t"] = len(z), round(float(best[0]), 1)
        f.write_text(json.dumps(known, indent=1), encoding="utf-8")
    return known[s]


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
        old_falls(self)
        if self.s in CARD and ALIGN[0]:
            for a, lo, hi, full in ((self.hpch, 100, 250, 250), (self.mpch, 130, 140, 150), (self.mpch, 180, 190, 200)):
                a += [(m, w, z - full, i) for m, w, z, i in a if lo < z < hi]
                a.sort()
            self.l7 = [z for z in self.mpch if -z[2] in self.l7sizes]
            self.l7t = [z[0] for z in self.l7]
    L.C._falls = falls

    def tier(self, t, booster_tiers=2):
        if self.s in CARD:
            return 4 - (booster_tiers if self.up("booster", t) else 0)
        return old_tier(self, t, booster_tiers)
    L.C.__init__, L.C.tier = init, tier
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
        G.ATTACK[s] = ("space", "c")
        H.USER[s] = (cap, "claw", 400, ("space",), 16)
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
            hj.write_text(json.dumps(h), encoding="utf-8")
        _DONE.add(s)


def steps5():
    """replay_events + mv_b_data on I0's own folders"""
    import mv_b_data as B
    import replay_events as RE
    allow_card_clips()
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
    if not d.get("keys_moved"):                               # the throw's flight windows count from the key: the keys on REF's delay
        z = delay(s)
        d["keys"] = [dict(e, t=e["t"] + [v for t0, v in z if e["t"] >= t0 or t0 == 0][-1]) for e in d["keys"]]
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
