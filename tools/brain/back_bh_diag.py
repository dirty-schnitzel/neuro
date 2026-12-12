"""PLAN-utility step 2a, beside back_grade.py: WHERE THE BOT'S B HOLD COMES FROM, gesture by gesture.

    python tools/brain/back_bh_diag.py [--seeds 1 2 3]

For every BackShot the Motor plays on the graded stretch (style_fit.BACK_GRADE re-played as back_grade.py does:
resynth.acts_of + resynth.run_motor, the style file, seeds 1-3) it lines up four readings of B's hold (B = the walk
key away from the shot's side; its hold = B's up - B's down):
  draw     the library's draw as returned (Library.draw is wrapped here, nothing edited): `bd` the instance's own
           (src "own"), or none - then motor._back_keys either fills it from Library.field (src "field": logged by
           wrapping Library.field) or leaves B held (src "held"). Its hold = ad + bo - bd of the FINAL draw (h.draw).
           Also logged: the pool the draw came from (its size, how many hold `bd`, the prefer keys left after the
           back-off) and the instance's own hold when it had one.
  planned  the Motor's planned B press in h.presses (key = B's key): up due - down due (relative to the jump's down).
  sent     the B press in the bot's own key stream (presses of the stream) that is down at the jump key-down.
  cut      style_fit.cut on the bot's stream: the back_shot whose anchor is within 1 ms of the jump: ad + bo - bd.
Classes (1 ms tolerance): (a) sent = planned = the draw; (b) planned differs from the draw (down or up moved);
(c) sent differs from planned; (d) the cut reads another press than the one sent (its bd off the sent B down by
> 1 ms) or no bd while one was sent; "held": the draw has no bd and none is planned; "lost": the cut reads no
back_shot at that jump. Times relative to the jump key-down.
Outputs: F:\\dev\\maple-corpus\\work\\utility-plan\\step2a\\grade\\bh_diag.json (+ printed tables).
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import resynth as R  # noqa: E402
from back_grade import OUT  # noqa: E402
from keys_anatomy import presses  # noqa: E402
from style_fit import BACK_GRADE, cut, load  # noqa: E402
from neuro.motor import gestures as GS  # noqa: E402
from neuro.motor.library import Library  # noqa: E402

TOL = 0.001
LOG = {"cur": None, "draws": {}}
_draw, _field = Library.draw, Library.field


def draw(self, kind, swing=None, prefer=None, has=(), n=None):
    d = _draw(self, kind, swing, prefer, has, n)
    if kind == "back_shot" and d is not None:
        p = self.pool(kind, swing, prefer, has)
        left = dict(prefer or {})
        keys = list(left.items())                          # the back-off as Library.pool does it
        while keys:
            if sum(1 for i in self.kinds.get(kind, ()) if all(i.get(k) == v for k, v in keys)) >= 30:
                break
            keys.pop()
        LOG["draws"][id(d)] = {"d0": dict(d), "field_bd": None, "prefer": prefer, "swing": swing,
                               "pool_n": len(p.items), "pool_bd": sum(1 for i in p.items if "bd" in i),
                               "pool_walk0": sum(1 for i in p.items if i.get("walk") == 0)}
        LOG["cur"] = id(d)
    return d


def field(self, kind, swing, names, prefer=None, has=None, lacks=()):
    f = _field(self, kind, swing, names, prefer, has, lacks)
    if kind == "back_shot" and tuple(names) == ("bd",) and LOG["cur"] in LOG["draws"]:
        LOG["draws"][LOG["cur"]]["field_bd"] = None if f is None else f.get("bd")
    return f


Library.draw, Library.field = draw, field
from neuro.motor.motor import Motor  # noqa: E402
_hold, _play = Motor.hold, Motor.play


def mhold(self, keys):
    LOG.setdefault("holds", []).append((self.clock(), sorted(keys)))
    return _hold(self, keys)


def mplay(self, intent, anchor=None):
    h = _play(self, intent, anchor)
    LOG.setdefault("plays", {})[id(h)] = self.clock()
    return h


Motor.hold, Motor.play = mhold, mplay


def q(v):
    if not v:
        return None
    v = np.asarray(v, float)
    return {"n": len(v), "min": round(float(v.min()), 3), "p10": round(float(np.percentile(v, 10)), 3),
            "p50": round(float(np.median(v)), 3), "p90": round(float(np.percentile(v, 90)), 3),
            "max": round(float(v.max()), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    a = ap.parse_args()
    style = json.loads(Path(R.STYLE).read_text(encoding="utf-8"))
    rows, user = [], []
    for cap in BACK_GRADE:
        c, key_role, state = load(cap)
        t0, t1 = c.stay["t"][0], c.stay["t"][1] + 1e-6
        res = cut(c.keys, key_role, state, t0, t1)
        user += [{"cap": cap, "bh": g["ad"] + g["bo"] - g["bd"] if "bd" in g else None, "walk": g["walk"]}
                 for g in res["gestures"] if g["kind"] == "back_shot"]
        acts = [x for x in R.acts_of(res) if t0 <= x["t"] < t1]
        roles = GS.roles_of(c.profile)
        for s in a.seeds:
            LOG["draws"].clear()
            LOG["holds"], LOG["plays"] = [], {}
            run = R.run_motor(acts, state, style, roles, t0, t1, s)
            holds = LOG["holds"]
            pr = presses(run["keys"])
            gs = [g for g in cut(run["keys"], key_role, state, t0, t1)["gestures"]]
            for g, h in run["handles"]:
                if g["kind"] != "back_shot":
                    continue
                side = g["side"]
                bk, ak = roles[GS.OTHER[side]], roles[side]
                jd = min(e[0] for e in h.presses if e[4] == roles["jump"])
                info = LOG["draws"].get(id(h.draw), {})
                d0, d = info.get("d0", {}), h.draw
                src = "own" if "bd" in d0 else ("field" if "bd" in d else "held")
                r = {"cap": cap, "seed": s, "jd": round(jd, 4), "user_walk": g["walk"], "user_bh": None if "bd" not in g
                     else round(g["ad"] + g["bo"] - g["bd"], 4), "src": src, "prefer": info.get("prefer"),
                     "pool_n": info.get("pool_n"), "pool_bd": info.get("pool_bd"), "pool_walk0": info.get("pool_walk0"),
                     "inst_bh": None if "bd" not in d0 else round(d0["ad"] + d0["bo"] - d0["bd"], 4),
                     "draw": {k: round(d[k], 4) for k in ("bd", "ad", "bo", "wh", "off") if k in d},
                     "draw_bh": None if "bd" not in d else round(d["ad"] + d["bo"] - d["bd"], 4)}
                pb = [e for e in h.presses if e[4] == bk]
                r["planned"] = [[round(e[0] - jd, 4), round(e[1] - jd, 4) if e[1] < 1e9 else None] for e in pb]
                r["planned_bh"] = None if not pb or pb[0][1] > 1e9 else round(pb[0][1] - pb[0][0], 4)
                sb = [(x, y) for x, y in pr.get(bk, []) if x <= jd + 1e-9 and (y is None or y > jd)]
                r["sent"] = None if not sb else [round(sb[0][0] - jd, 4), None if sb[0][1] is None else round(sb[0][1] - jd, 4)]
                r["sent_bh"] = None if not sb or sb[0][1] is None else round(sb[0][1] - sb[0][0], 4)
                m = [x for x in gs if abs(x["t"] - jd) < TOL]
                cg = m[0] if m else None
                r["cut_kind"] = None if cg is None else cg["kind"]
                if cg is not None and cg["kind"] == "back_shot":
                    r["cut"] = {k: round(cg[k], 4) for k in ("bd", "ad", "bo") if k in cg}
                    r["cut_bh"] = None if "bd" not in cg else round(cg["ad"] + cg["bo"] - cg["bd"], 4)
                else:
                    r["cut"], r["cut_bh"] = None, None
                # classes
                if r["cut_kind"] != "back_shot":
                    cls = "lost"
                elif src == "held" and not pb:
                    cls = "held"
                else:
                    dd = (d.get("bd"), d["ad"] + d["bo"])
                    pl = (pb[0][0] - jd, pb[0][1] - jd) if pb else (None, None)
                    near = lambda x, y: x is not None and y is not None and abs(x - y) <= TOL  # noqa: E731
                    if not (pb and near(dd[0], pl[0]) and near(dd[1], pl[1])):
                        cls = "b"
                    elif not (r["sent"] and near(r["sent"][0], pl[0]) and near(r["sent"][1], pl[1])):
                        cls = "c"
                    else:
                        cls = "a"
                    if r["sent"] and ("bd" not in r["cut"] or abs(r["cut"]["bd"] - r["sent"][0]) > TOL):
                        cls += "+d"
                r["cls"] = cls
                # the harness's hold() calls around it: when B came into / left the held set (relative to the jump)
                pt = LOG["plays"].get(id(h))
                r["played_at"] = None if pt is None else round(pt - jd, 4)
                was = None
                ch = []
                for t, ks in holds:
                    now_in = bk in ks
                    if was is not None and now_in != was and -3.0 <= t - jd <= 5.0:
                        ch.append([round(t - jd, 4), "B+" if now_in else "B-"])
                    was = now_in
                r["b_holds"] = ch
                ua = [x for x in acts if x["kind"] in ("hold+", "swap") and (x.get("k") == GS.OTHER[side]
                      or x.get("new") == GS.OTHER[side]) and g["t"] - 3.0 <= x["t"] <= g["t"]]
                r["user_b_hold_act"] = None if not ua else round(ua[-1]["t"] - g["t"], 4)
                rows.append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bh_diag.json").write_text(json.dumps(rows, indent=1, default=str), encoding="utf-8")
    by = collections.defaultdict(list)
    for r in rows:
        by[(r["cls"], r["src"])].append(r)
    print("class, src: n | cut_bh | draw_bh | inst_bh | cut-draw")
    for k in sorted(by):
        v = by[k]
        print(k, len(v), "| cut", q([r["cut_bh"] for r in v if r["cut_bh"] is not None]),
              "| draw", q([r["draw_bh"] for r in v if r["draw_bh"] is not None]),
              "| inst", q([r["inst_bh"] for r in v if r["inst_bh"] is not None]),
              "| cut-draw", q([r["cut_bh"] - r["draw_bh"] for r in v if r["cut_bh"] is not None and r["draw_bh"] is not None]))
    print("user G bh", q([u["bh"] for u in user if u["bh"] is not None]), "G shots", len(user),
          "walk", collections.Counter(u["walk"] for u in user))
    print("all bot cut_bh", q([r["cut_bh"] for r in rows if r["cut_bh"] is not None]))
    print("prefer x src", collections.Counter((json.dumps(r["prefer"]), r["src"], r["pool_n"], r["pool_bd"]) for r in rows))
    print("user_walk x src", collections.Counter((r["user_walk"], r["src"]) for r in rows))
    # ---- the KS of bh with and without class b, per seed (back_grade's distance, undithered here)
    import amend_hands as AH
    G_bh = [u["bh"] for u in user if u["bh"] is not None]
    for s in a.seeds:
        allv = [r["cut_bh"] for r in rows if r["seed"] == s and r["cut_bh"] is not None]
        nob = [r["cut_bh"] for r in rows if r["seed"] == s and r["cut_bh"] is not None and r["cls"] != "b"]
        print(f"seed {s}: KS bh all {AH.ks(allv, G_bh)[0]:.3f} (n {len(allv)}); without class b "
              f"{AH.ks(nob, G_bh)[0]:.3f} (n {len(nob)})")
    # ---- G before the margin (style_fit.BACK_AFTER_S = 0): the shots the margin took out
    import style_fit as SF
    keep = SF.BACK_AFTER_S
    old = []
    for cap in BACK_GRADE:
        c, key_role, state = load(cap)
        t0, t1 = c.stay["t"][0], c.stay["t"][1] + 1e-6
        SF.BACK_AFTER_S = 0.0
        o = [g for g in SF.cut(c.keys, key_role, state, t0, t1)["gestures"] if g["kind"] == "back_shot"]
        SF.BACK_AFTER_S = keep
        new_t = {round(g["t"], 4) for g in SF.cut(c.keys, key_role, state, t0, t1)["gestures"] if g["kind"] == "back_shot"}
        old += [dict(g, gone=round(g["t"], 4) not in new_t) for g in o]
    gone = [g for g in old if g["gone"]]
    for f in ("jh", "off", "ad"):
        print(f"G {f}: kept {q([g[f] for g in old if not g['gone']])}; gone {q([g[f] for g in gone])}")
    print(f"G before the margin {len(old)}, gone {len(gone)}; gone with bd {sum(1 for g in gone if 'bd' in g)}; "
          f"bh of gone {q([g['ad'] + g['bo'] - g['bd'] for g in gone if 'bd' in g])}")
    bb = [r for r in rows if r["cls"] == "b"]
    print("class b: played_at", q([r["played_at"] for r in bb if r["played_at"] is not None]),
          "first B+ after the play", q([next((t for t, k in r["b_holds"] if k == "B+" and t >= (r["played_at"] or -9)), None)
                                        for r in bb if any(k == "B+" for _, k in r["b_holds"])]),
          "user's B hold+ act (s before the user's jump)", q([r["user_b_hold_act"] for r in bb if r["user_b_hold_act"] is not None]))
    for r in bb[:4]:
        print(r["seed"], r["jd"], "played", r["played_at"], "planned", r["planned"], "holds", r["b_holds"], "user act", r["user_b_hold_act"])
    (OUT / "bh_diag.json").write_text(json.dumps(rows, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
