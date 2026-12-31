"""A LIVE HUNT OF THE BOT, look by look, small enough to ask many times (PLAN-simulator, the repair 7b, B and C). No game, no GPU; the hunt's folder is only read.

    import s7b_live as V;  h = V.live("a")          a hunt of neuro/sim/data/hunts.json by its name -> SimpleNamespace, kept in simulator-plan/s7b/live_<name>.pkl
        h.T         every look's time as the bot dates it;  h.arrival;  h.L
        h.us        what the tracker said: (x, y, place, facing believed) or None;  h.tag  the name tag's place on the map or None
        h.mobs      [(id, kind, x, y, half, state, seen)] of the tracker;  h.fit  [(kind, pose, facing, x, y, opacity, seen share)], what the fit saw on that picture;  h.meters  [(x, y, share or None)]
        h.hp, h.mp, h.exp;  h.keys  [(t, role, down)];  h.lines  the brain's log;  h.acts  [what it asked for]
        h.moves     [(when it was told, the mover's own record of the move)]
        h.casts     [{"t", "what", "mob", "says"}]: each cast of the log and its verdict
    python tools/sim/s7b_live.py NAME ...           read them (a minute each the first time)"""
import json
import pickle
import re
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7b")
CAST = re.compile(r"cast at ([\d.]+) s: (.*?)(?: at mob (\S+))? -> (.*)")
FEET = 28.5                                 # the tag's middle over our feet on the screen: obs.me is the tag, me_map the feet


def folder(name: str) -> Path:
    q = json.loads((ROOT / "neuro" / "sim" / "data" / "hunts.json").read_text(encoding="utf-8"))
    return Path(q["where"]) / next((h["folder"] for h in q["hunts"] if h["name"] == name), name)


def live(name: str) -> SimpleNamespace:
    p = OUT / f"live_{name}.pkl"
    if p.exists():
        return pickle.loads(p.read_bytes())
    from neuro import profile
    from neuro.motor import gestures as G
    d = folder(name)
    q = json.loads((ROOT / "neuro" / "sim" / "data" / "hunts.json").read_text(encoding="utf-8"))
    who = next((h["settings"]["character"]["profile"] for h in q["hunts"] if h["name"] == name), "Beeperz")
    roles = {k: r for r, k in G.roles_of(profile.load(who)).items()}
    h = SimpleNamespace(name=name, T=[], arrival=[], L=[], us=[], tag=[], mobs=[], fit=[], meters=[], hp=[], mp=[], exp=[], acts=[], cam=[], mode=[], off=[], found=[], moves=[])
    with open(d / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            if not line.strip().endswith("}"):
                continue
            r = json.loads(line)
            o, tm, fa = r["obs"], r.get("timings") or {}, r.get("facts") or {}
            cam, tr, u = o.get("scene_cam") or o.get("cam"), tm.get("track") or {}, tm.get("u") or {}
            h.T.append(o["t"]), h.arrival.append(tm.get("arrival")), h.L.append(tm.get("L")), h.mode.append(r.get("mode")), h.cam.append(cam)
            h.us.append(tr.get("us")), h.tag.append(o.get("me_map")), h.mobs.append([tuple(m) for m in tr.get("mobs") or ()])
            h.fit.append([(m["type"], m["pose"], m["facing"], m["feet"][0] + cam[0], m["feet"][1] + cam[1], round(m["opacity"], 2), round(m["seen"], 2)) for m in fa.get("fit") or ()] if cam else [])
            h.meters.append([(m[0] + cam[0] + 26, m[1] + cam[1], m[2]) for m in fa.get("meters") or ()] if cam else [])
            h.hp.append(o.get("hp_now")), h.mp.append(o.get("mp_now")), h.exp.append(o.get("exp_points")), h.acts.append(u.get("acts") or []), h.off.append(tr.get("x_off"))
            h.found.append(fa.get("tag") is not None)
            h.moves += [(o["t"], m) for m in (((((u.get("goals") or {}).get("combat") or {}).get("terms") or {}).get("where") or {}).get("moves") or ())]
    ks = [json.loads(x) for x in (d / "keys.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    h.keys = [(k["t"], roles.get(k["key"], k["key"]), k["down"]) for k in ks]
    h.lines = (d / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    h.casts = [{"t": float(m[1]), "what": m[2], "mob": m[3], "says": m[4].strip()} for s in h.lines if (m := CAST.search(s))]
    OUT.mkdir(exist_ok=True)
    p.write_bytes(pickle.dumps(h, protocol=4))
    return h


if __name__ == "__main__":
    for n in sys.argv[1:]:
        v = live(n)
        print(n, len(v.T), "looks,", len(v.casts), "casts,", len(v.keys), "keys", flush=True)
