"""fps30: the trackers numbered as the live Perceiver numbers them - by CALL, not by the capture's frame number.

The live Perceiver calls track/players.Players without `n` (its own count: 1, 2, 3, ...), and players.py's
adjacency tests (`tr.n == n - 1`: a player's vy, its sideways step, the previous sighting for `_place`) mean "the
frame before". The replay tools pass the CAPTURE's frame number (replay_mobs.run, replay_players.run): on a half-rate
replay (frames 0, 2, 4, ...) every adjacency test would be false - a replay artefact a live bot at 30 would not have.
apply() makes every Players.update ignore the n it is given (its own count, as live) and replaces replay_players.run by
the same code with the one comparison that read the capture's n (`tr.n != n` -> `tr.n != pl.n`). At 60 this changes
nothing but an offset (the counts stay adjacent exactly when the frame numbers are).
Mob and drop trackers use n only for logs (episodes, last_n): left as they are.
"""
import json
import pickle
import time

import numpy as np


def apply():
    from neuro.track.players import Players
    if getattr(Players, "_fps30", False):
        return
    orig = Players.update

    def update(self, facts, evidence=None, ours=None, n=None, ui=None):
        return orig(self, facts, evidence, ours, None, ui)
    Players.update, Players._fps30 = update, True
    import replay_players as RP
    RP.run = run


def run(cap, port=False) -> dict:
    """replay_players.run, unchanged but for `tr.n != pl.n` (see the module doc)."""
    import replay_players as RP
    from neuro.config import Config, Track
    from neuro.nav.navmap import NavMap
    from neuro.nav.selfstate import SelfTracker
    from neuro.track.graph import PLACES, Graph
    from neuro.track.players import Players
    from neuro.track.us import Us
    import proto_players as PP
    dump = RP.dump
    mid = RP.map_of(cap)
    mj = json.loads((RP.ASSETS / "maps" / str(mid) / "map.json").read_text(encoding="utf-8"))
    cfg = Track(**RP.CFG)
    g = Graph(mj, track=cfg, edges=False)
    ui, mm = RP.minimap_ui(cap)
    mob_tags = None
    if port:
        F = PP.frames_of(cap)
        mob_tags = {k: v[:4] for k, v in PP.learn_mob_tags(F["rows"]).items()}
    pl = Players(g, cfg, ui=ui, npcs=g.npcs, keep=True, mob_tags=mob_tags)
    us = Us(g, cfg)
    proto_ours = RP.ProtoOurs() if port else None
    st = SelfTracker(NavMap.for_map(mid, RP.ASSETS, Config().nav))
    ks = sorted(RP.key_log(cap), key=lambda k: k["t"])
    ki, held = 0, set()
    d = dump.out_dir(cap)
    frames, ms, ms_us = [], [], []
    for kch in range(dump.meta(cap)["chunks"]):
        rs = pickle.loads((d / f"rows_{kch:03d}.pkl").read_bytes())
        bs = pickle.loads((d / f"bits_{kch:03d}.pkl").read_bytes())
        for r, (n, sh, wo) in zip(rs, bs):
            assert n == r["n"]
            t = r["t"]
            evs = []
            while ki < len(ks) and ks[ki]["t"] <= t:
                evs.append(ks[ki])
                held.add(ks[ki]["key"]) if ks[ki]["down"] else held.discard(ks[ki]["key"])
                ki += 1
            f = RP.Facts(r)
            ev = RP.LazyBits(sh, wo)
            a = time.perf_counter()
            us.update(f, evs)
            b = time.perf_counter()
            ours = us.box
            if port:
                tags = [tuple(x[:4]) for x in f.tags or []]
                if r["C"] is not None:
                    ours, drop = proto_ours(t, r["C"], f.tag, tags)
                    if drop:
                        f = RP.Facts(r, [x for i, x in enumerate(f.tags or []) if i not in drop])
            c0 = time.perf_counter()
            pl.update(f, ev, ours=ours, n=n)
            c1 = time.perf_counter()
            ms.append(1000 * ((b - a) + (c1 - c0)) - 1000 * ev.dec)
            ms_us.append(1000 * (b - a))
            live = {tr.id: tr for tr in pl.live}
            tplace = []
            for tid in pl.tag_track:
                tr = live.get(tid)
                tplace.append(None if tr is None or tr.n != pl.n else (PLACES[tr.place], tr.node))
            ss = st.update(t, me_map=r.get("me_map"), map_pos=r.get("map_pos"), held=set(held))
            p = us.place
            frames.append({"n": n, "t": t, "C": r["C"] is not None, "cls": pl.tag_class, "trk": pl.tag_track,
                           "tplace": tplace, "tags": [tuple(x[:4]) for x in f.tags or []],
                           "us": None if p.x is None else (us.seen, us.tag.src, round(p.x, 1), round(p.y, 1),
                                                           PLACES[p.place], p.node, p.why, round(p.vx), round(p.vy)),
                           "self": None if ss is None else (round(ss.t, 4) == round(t, 4), ss.src, ss.state, ss.platform,
                                                            ss.rope, round(ss.x, 1), round(ss.y, 1)),
                           "players": [(m.id, round(m.x, 1), round(m.y, 1), m.place, m.node, m.seen) for m in pl.records]})
    tracks = pl.finish()
    trs = [{"id": tr.id, "cls": tr.cls(cfg), "w": tr.w, "h": tr.h, "n0": tr.n0, "t0": tr.t0, "end": tr.end,
            "born": tr.born, "seen": tr.seen, "first": tr.hist[0][:4], "last": tr.hist[-1][:4], "ev": dict(tr.ev),
            "hb1": tr.hb1.copy(), "hb": tr.hb.copy(), "bseq": list(tr.bseq), "known_n": tr.known_n,
            "hist": [(h[0], round(h[2], 1), round(h[3], 1), h[4], h[5], h[6]) for h in tr.hist]} for tr in tracks]
    return {"cap": cap, "map": mid, "port": port, "frames": frames, "tracks": trs, "ms": np.array(ms),
            "ms_us": np.array(ms_us), "stats": dict(pl.stats), "us_stats": dict(us.tag.stats), "minimap": mm,
            "mob_tags": dict(pl.mob_tags)}
