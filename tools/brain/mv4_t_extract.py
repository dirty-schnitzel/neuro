"""MV-4 T: a hunt's ticks.jsonl streamed once -> mv4\\t\\<hunt>.pkl, a list of small dicts, one a look: t, keys [t, key, down], us, facing, goal, the
brain's terms (without where.body), choices, options, acts, mobs, rows.  python tools/brain/mv4_t_extract.py L1 HH"""
import json, pickle, sys
import mv4_t_count as K

def slim(r):
    o, tm = r["obs"], r["timings"]
    u = tm.get("u") or {}
    c = (u.get("goals") or {}).get("combat") or {}
    tr = tm.get("track") or {}
    return {"t": o["t"], "arr": tm.get("arrival"), "keys": tm.get("keys") or [], "me": o.get("me_map"), "us": tr.get("us"), "xc": tr.get("x_cast"), "mobs": tr.get("mobs") or [],
            "exp": o.get("exp_points"), "hp": o.get("hp_now"), "fg": u.get("fg"), "terms": c.get("terms") or {}, "choices": u.get("choices") or [], "opts": u.get("options") or [],
            "acts": u.get("acts") or [], "fired": u.get("fired") or [], "rho": u.get("rho"), "mode": r.get("mode")}

if __name__ == "__main__":
    K.idle()
    for n in sys.argv[1:]:
        out = [slim(json.loads(x)) for x in open(K.HUNTS[n] / "ticks.jsonl", encoding="utf-8")]
        pickle.dump(out, open(K.OUT / f"{n}.pkl", "wb"))
        print(n, len(out))
