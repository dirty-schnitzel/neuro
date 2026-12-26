"""MV-4 T, follow-up: EVERY LOOK of a recording as Combat sees it in open loop (the user's keys as ours, 30 a second), small rows. The loading and the kills fed to
the registry are mv4_c_replay's (`--know live`).   python tools/brain/mv4_t_looks.py K1 [REF ...]   -> t\\looks_<NAME>.pkl
{rows: [(t, x, y, floor_y, place, floor, facing, walk, vx, free_at - now, [shot options: (row, side, target, turn, dx toward its side, dy, "f" first | "l" later cast)], exp, live
mobs seen, does a step / cross stand on offer)], casts: C's records (t, tj, kind, f), keys: {key: [(down, up)]}, reach, speed, map}"""
import collections, pickle, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K


def run(s):
    import mv4_c_replay as C
    import mv_i0_card as I
    import replay_brain, replay_combat as RC, mv_s2_lib as L
    from neuro.brain.utility import style as styles
    from neuro.config import Events
    from neuro.track.measure import casts_a_kill
    if s in I.CARD:
        I.register(s); replay_brain.CAPS[s] = I.CARD[s]
    else: I.register()
    cp = replay_brain.cap_of(s); cp.stay["map"] = int(cp.stay["map"])
    plain = cp.facts
    cp.facts = lambda active=C.BUFFS.get(s, ("Haste", "Claw Booster")): plain(active=active)
    W = cp.walk_presses(); cp.walk_t, cp.walk_side = [w[0] for w in W], [1 if w[2] == "right" else -1 for w in W]
    d = L.load(s, need_a=False); L.drop_fakes(cp, d.info["KD"])
    kills = sorted((k["td"], int(k["ekind"]), int(k["sure"])) for k in d.kills if k["mob"] is not None and k["chain"] and k["ekind"] is not None and k["sure"])
    ev, st, attack = Events(), {"k": 0, "win": {}}, cp.profile.roles()["attack"]
    skill = next(k.name for k in cp.profile.skills if k.key == attack and k.use == "single")
    rows, info = [], {}

    def on_tick(t, brain):
        c, z = brain.combat, brain.situation
        while st["k"] < len(kills) and kills[st["k"]][0] <= t:
            _, kind, n = kills[st["k"]]; st["k"] += 1
            w = st["win"].setdefault(kind, collections.deque(maxlen=ev.hits_window)); w.append(n)
            if len(w) >= ev.hits_first: brain.registry.measured(f"hits.{kind}.{skill}", casts_a_kill(w, ev.hits_rank, ev.hits_window), "replayed", t, len(w), "casts a kill")
        info.update(reach=z.f.reach, speed=z.f.walk_speed, swing=z.f.swing_s, hop=z.f.hop_px)
        o = []
        for q in c.opts if z.seen and z.x is not None else ():
            if q.data["do"] == "shot":
                i = q.data["i"]
                o.append((q.data["shot"].row, q.data["side"], int(q.data["target"]), bool(q.data["turn"]), round((float(z.mob_x[i]) - z.x) * q.data["side"], 1), round(float(z.mob_y[i]) - z.floor_y, 1), (q.data["ctx"].split("|") + ["", "", ""])[2]))
        rows.append((t, z.x, z.y, z.floor_y, z.place if z.seen else None, z.floor, z.facing, z.walk, z.vx, z.free_at - z.now, o, z.exp, int((z.mob_live & z.mob_seen).sum()) if len(z.mob_id) else 0, any(q.data["do"] in ("step", "cross") for q in c.opts)))

    RC.replay(s, styles.load("user"), RC.hands_lib(), on_tick)
    dec = pickle.loads((C.OUT / f"dec_{s}_live.pkl").read_bytes())["recs"]
    casts = [{k: r.get(k) for k in ("t", "tj", "kind", "f", "ok", "tg", "kill", "x", "floor", "out")} for r in dec]
    keys = {k: [(p[0], p[1]) for p in cp.pr.get(k, [])] for k in ("left", "right", "up", "down")}
    keys["jump"], keys["attack"] = ([(p[0], p[1]) for p in cp.pr.get(cp.profile.roles()[r], [])] for r in ("jump", "attack"))
    pickle.dump(dict(rows=rows, casts=casts, keys=keys, map=cp.stay["map"], out=L.OUTSIDE.get(s, ()), **info), open(K.OUT / f"looks_{s}.pkl", "wb"))
    print(s, len(rows), len(casts), info, flush=True)


if __name__ == "__main__":
    K.idle()
    if len(sys.argv) == 2: run(sys.argv[1])
    else:
        for s in sys.argv[1:]: subprocess.run([sys.executable, __file__, s], check=False)
