"""Diagnosis (M2, the chord's two holds): where does r(log jump hold, log attack hold) get lost between the style's
instances and the bot's key stream? Analysis only: nothing of the Motor is changed (Library.draw is wrapped to log
which instance each draw came from).

    python tools/brain/m2_chord_stages.py [--only JJ2-2 REF3 M2] [--seeds 1 2 3]

Stages per stretch and seed (r, n, bootstrap 90 % interval):
  pool    the instances of every pool the Motor drew JumpShots from, each pool's r, and their union
  src     the recorded instances actually drawn for the played JumpShots (before smoothing)
  draw    the drawn dicts after smoothing (handle.draw jh, ah)
  sent    the holds as sent for those same gestures (the key stream, matched by down time)
  stat    amend_hands' chord pairing on the bot's whole stream (undithered; and dithered as the gate does)
  stat=1  the pairs that are one JumpShot's own jump + attack press; stat!=1 the rest
and the same split on the user's stream by the cut (one jump_shot / chorded held_shot gesture or not).
Output: F:\\dev\\maple-corpus\\work\\motor\\m2\\chord\\stages.json
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import likeness as L  # noqa: E402
import resynth as R  # noqa: E402
from keys_anatomy import presses  # noqa: E402
from neuro.motor import library as LIB  # noqa: E402
from neuro.motor import gestures as G  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\motor\m2\chord")
DRAWLOG: dict = {}
_orig_draw = LIB.Library.draw


def _draw(self, kind, swing=None, prefer=None, has=(), n=None):
    d = _orig_draw(self, kind, swing, prefer, has, n)
    if d is not None and kind not in ("loot", "buff"):
        p = self.pool(kind, swing, prefer, has)
        DRAWLOG[id(d)] = {"kind": kind, "pool": id(p), "src": dict(p.items[p.last]) if p.last >= 0 else None,
                          "prefer": dict(prefer or {}), "pool_n": len(p.items), "items": p.items}
    return d


LIB.Library.draw = _draw


def r_ci(pairs, B=2000, seed=0):
    a = np.array(pairs, float)
    n = len(a)
    if n < 5:
        return {"r": None, "n": n}
    r = float(np.corrcoef(a[:, 0], a[:, 1])[0, 1])
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        x = a[i]
        if x[:, 0].std() > 0 and x[:, 1].std() > 0:
            bs.append(np.corrcoef(x[:, 0], x[:, 1])[0, 1])
    lo, hi = np.percentile(bs, [5, 95])
    return {"r": round(r, 3), "n": n, "ci90": [round(float(lo), 3), round(float(hi), 3)]}


def lg(jh, ah):
    return (math.log(jh), math.log(ah))


def chord_pairs(events, iv, key_role, dither=False, seed=0):
    """amend_hands.stats' chord pairing -> [(ja, jb, aa, ab)] with both ups and both holds > 0."""
    if dither:
        events = L.dither(events, L.BANK_GRID, np.random.default_rng(seed))
    sg = L.seg("s", events, iv, key_role)
    J, A = sg.by_role("jump"), sg.by_role("attack")
    jd = [a for a, _, _ in J]
    out = []
    for a, b, _ in A:
        i = bisect.bisect_left(jd, a - 0.25)
        cand = [(abs(a - jd[j]), j) for j in range(i, len(jd)) if jd[j] <= a + 0.25]
        if not cand:
            continue
        _, j = min(cand)
        ja, jb, _ = J[j]
        if jb is None or b is None or not (jb > ja and b > a):
            continue
        out.append((ja, jb, a, b))
    return out


def short_only(pairs):
    """The pairs with an attack hold under 0.5 s (style_fit.HELD_S: no held shot) and a jump hold under 0.5 s."""
    return [lg(jb - ja, ab - aa) for ja, jb, aa, ab in pairs if ab - aa < 0.5 and jb - ja < 0.5]


def influence(pairs_log):
    """r without each pair in turn: the largest change and the pair that makes it."""
    a = np.array(pairs_log, float)
    if len(a) < 10:
        return None
    r0 = np.corrcoef(a[:, 0], a[:, 1])[0, 1]
    best = None
    for i in range(len(a)):
        b = np.delete(a, i, 0)
        r = np.corrcoef(b[:, 0], b[:, 1])[0, 1]
        if best is None or abs(r - r0) > abs(best[0] - r0):
            best = (r, i)
    return {"r_without_most_influential": round(float(best[0]), 3),
            "that_pair_s": [round(math.exp(a[best[1], 0]), 3), round(math.exp(a[best[1], 1]), 3)]}


def spearman(pairs_log):
    a = np.array(pairs_log, float)
    if len(a) < 5:
        return None
    rk = lambda v: np.argsort(np.argsort(v))  # noqa: E731
    return round(float(np.corrcoef(rk(a[:, 0]), rk(a[:, 1]))[0, 1]), 3)


def near(lst, t, tol=2e-4):
    i = bisect.bisect_left(lst, t - tol)
    return i < len(lst) and abs(lst[i] - t) <= tol


def user_split(s):
    """The user's chord pairs split by the cut: one jump_shot (or chorded held_shot) gesture's own two presses."""
    res = s["res"]
    own = {}
    for g in res["gestures"]:
        if g["kind"] in ("jump_shot", "held_shot") and "jh" in g:
            own[(round(g["t"], 5), round(g["ta"], 5))] = g["kind"]
    pairs = chord_pairs(s["keys"], s["iv"], s["key_role"])
    one, rest, kinds = [], [], {}
    gt = sorted(res["gestures"], key=lambda g: g["t"])
    for ja, jb, aa, ab in pairs:
        k = own.get((round(ja, 5), round(aa, 5)))
        if k:
            one.append(lg(jb - ja, ab - aa))
        else:
            rest.append(lg(jb - ja, ab - aa))
            # what the cut made of it
            gj = [g["kind"] + ("(noop)" if g.get("noop") else "") for g in gt if abs(g["t"] - ja) < 1e-5]
            ga = [g["kind"] for g in gt if abs(g.get("ta", g["t"]) - aa) < 1e-5]
            lab = f"jump->{gj[0] if gj else 'none/held'} attack->{ga[0] if ga else 'x(double tap)'}"
            kinds[lab] = kinds.get(lab, 0) + 1
    allp = [lg(jb - ja, ab - aa) for ja, jb, aa, ab in pairs]
    allpd = [lg(jb - ja, ab - aa) for ja, jb, aa, ab in chord_pairs(s["keys"], s["iv"], s["key_role"], True)]
    # the instances of the cut's own jump_shot gestures (as the style holds them)
    inst = [lg(g["jh"], g["ah"]) for g in res["gestures"] if g["kind"] == "jump_shot" and g["jh"] > 0 and g["ah"] > 0]
    return {"stat_dithered": r_ci(allpd), "stat": r_ci(allp), "stat=1": r_ci(one), "stat!=1": r_ci(rest),
            "rest_kinds": kinds, "cut_jump_shots": r_ci(inst), "stat_no_long": r_ci(short_only(pairs)),
            "influence": influence(allp), "spearman": spearman(allp),
            "long_pairs_s": [[round(jb - ja, 3), round(ab - aa, 3)] for ja, jb, aa, ab in pairs
                             if ab - aa >= 0.5 or jb - ja >= 0.5]}


def bot_stages(s, style, seed):
    DRAWLOG.clear()
    run = R.synth(s["name"], style, seed)
    jk, ak = s["roles"]["jump"], s["roles"]["attack"]
    keys = run["keys"]
    pr = presses(keys)
    jdn = {round(a, 6): b for a, b in pr.get(jk, [])}
    adn = {round(a, 6): b for a, b in pr.get(ak, [])}
    pools, src, drw, sent, sent_rows = {}, [], [], [], []
    own_j, own_a = [], []
    n_js, skipped, noup = 0, 0, 0
    ctx = {}
    for g, h in run["handles"]:
        if not isinstance(h.intent, G.JumpShot):
            continue
        n_js += 1
        rec = DRAWLOG.get(id(h.draw))
        if rec is None:
            continue
        pools[rec["pool"]] = rec
        c = json.dumps(rec["prefer"], sort_keys=True) + f" n={rec['pool_n']}"
        ctx[c] = ctx.get(c, 0) + 1
        sv = rec["src"]
        src.append(lg(sv["jh"], sv["ah"]))
        drw.append(lg(h.draw["jh"], h.draw["ah"]))
        pj = [e for e in h.presses if e[4] == jk]
        pa = [e for e in h.presses if e[4] == ak]
        if not pj or not pa:
            skipped += 1
            continue
        dj, da = pj[0][0], pa[0][0]
        uj, ua = jdn.get(round(dj, 6)), adn.get(round(da, 6))
        if uj is None or ua is None:
            # match with a tolerance
            cj = [a for a in jdn if abs(a - dj) < 2e-4]
            ca = [a for a in adn if abs(a - da) < 2e-4]
            uj = jdn[cj[0]] if cj else None
            ua = adn[ca[0]] if ca else None
        if uj is None or ua is None:
            noup += 1
            continue
        own_j.append(dj)
        own_a.append(da)
        sent.append(lg(uj - dj, ua - da))
        sent_rows.append({"draw_jh": h.draw["jh"], "draw_ah": h.draw["ah"], "sent_jh": uj - dj, "sent_ah": ua - da,
                          "src_jh": sv["jh"], "src_ah": sv["ah"]})
    held = []
    for g, h in run["handles"]:
        if isinstance(h.intent, G.HeldShot) and h.intent.jump:
            rec = DRAWLOG.get(id(h.draw)) or {}
            sv = rec.get("src") or {}
            pj = [e for e in h.presses if e[4] == jk]
            pa = [e for e in h.presses if e[4] == ak]
            held.append({"user_t": g["t"], "user_jh": g.get("jh"), "user_ah": g.get("ah"), "casts": h.intent.casts,
                         "pool_prefer": rec.get("prefer"), "pool_n": rec.get("pool_n"),
                         "pool_with_jh": sum(1 for i in rec.get("items", ()) if "jh" in i),
                         "pool_tiers": sorted({i["sw"] for i in rec.get("items", ())}),
                         "src_has_jh": "jh" in sv, "src": sv,
                         "sent_jh": (pj[0][1] - pj[0][0]) if pj else None, "sent_ah": (pa[0][1] - pa[0][0]) if pa else None})
    own_j.sort()
    own_a.sort()
    pairs = chord_pairs(keys, s["iv"], s["key_role"])
    one, rest = [], []
    for ja, jb, aa, ab in pairs:
        (one if near(own_j, ja) and near(own_a, aa) else rest).append(lg(jb - ja, ab - aa))
    pd = chord_pairs(keys, s["iv"], s["key_role"], True)
    union = []
    for p in pools.values():
        union += [lg(i["jh"], i["ah"]) for i in p["items"]]
    per_pool = {f"{json.dumps(p['prefer'], sort_keys=True)} n={p['pool_n']}":
                r_ci([lg(i['jh'], i['ah']) for i in p["items"]]) for p in pools.values()}
    changed = sum(1 for x in sent_rows if abs(x["sent_jh"] - x["draw_jh"]) > 1e-4 or abs(x["sent_ah"] - x["draw_ah"]) > 1e-4)
    return {"jumpshots_played": n_js, "no_jump_or_attack_press": skipped, "not_matched": noup,
            "draw_contexts": ctx, "pools": per_pool, "pool_union": r_ci(union), "src": r_ci(src), "draw": r_ci(drw),
            "sent": r_ci(sent), "sent_hold_changed_vs_draw": changed,
            "stat": r_ci([lg(jb - ja, ab - aa) for ja, jb, aa, ab in pairs]),
            "stat_dithered": r_ci([lg(jb - ja, ab - aa) for ja, jb, aa, ab in pd]),
            "stat=1": r_ci(one), "stat!=1": r_ci(rest), "rest_pairs_s": [[round(math.exp(x), 3), round(math.exp(y), 3)] for x, y in rest],
            "held_chords": held, "stat_no_long": r_ci(short_only(pairs)),
            "influence": influence([lg(jb - ja, ab - aa) for ja, jb, aa, ab in pairs]),
            "spearman": spearman([lg(jb - ja, ab - aa) for ja, jb, aa, ab in pairs]), "_sent_rows": sent_rows,
            "_rest_pairs": rest, "_one_pairs": one}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=["JJ2-2", "REF3", "M2"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--users", nargs="*", default=["JJ2-1", "JJ2-3", "REF1", "REF2", "REF4", "REF5", "REF6", "REF7",
                                                    "REF8", "M1", "M3"], help="the user's side only")
    a = ap.parse_args()
    style = json.loads(R.STYLE.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    for name in a.only:
        s = R.stretch(name)
        rec = {"user": user_split(s), "seeds": {}}
        print(name, "user", json.dumps(rec["user"]), flush=True)
        for seed in a.seeds:
            b = bot_stages(s, style, seed)
            rec["seeds"][seed] = b
            print(name, seed, json.dumps({k: v for k, v in b.items() if not k.startswith("_")}), flush=True)
        out[name] = rec
    for name in a.users:
        u = user_split(R.stretch(name))
        out["user:" + name] = u
        print("user", name, json.dumps(u), flush=True)
    (OUT / "stages.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("->", OUT / "stages.json")


if __name__ == "__main__":
    main()
