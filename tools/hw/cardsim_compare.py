"""PLAN-card-perception step 2 (first cut): every reader of a simulated kept replay against the exact one, frame by frame.

    python tools/hw/cardsim_compare.py CAP SIM [--ref track | NAME] [--bits-every 10] [--quiet]

REF / SIM: `track` = the plan's kept replay (CORPUS/work/SESSION#K/track), anything else = a card-sim dump
(cardsim_dump.py NAME). Only the frames present in both are compared. Per reader:
  camera   C None in ref / sim; the position error |dC| when both have one
  D        `explained` (the share of world pixels where the scene shows) sim - ref; every Nth frame the two bitmaps:
           world pixels whose `shows` differ, pixels whose `world` differs
  fit      mobs matched greedily by feet distance (<= 30 px, any kind): found (matched) / missed / false; feet error
           (px, Euclid) p50 / p90 / max; kind wrong; pose class (the pose name without digits / _n) agreement
  hp, mp, exp, slots (per key), own tag (x, y, w, h exact), me_map, players' tags (boxes within 3 px), the HP meters
  (top-left within 2 px; fill difference), drops (same item, feet within 4 px), the minimap dot / map_pos, the Lie
  Detector flag: agree / wrong (both read, different) / unreadable (ref read, sim None) / extra (sim read, ref None)
Outputs CORPUS/work/card-sim/cmp_<cap>_<sim>_vs_<ref>.json (with the frames of every outlier) + a printed summary.
"""
import argparse
import os
import json
import pickle
import re
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SIM = Path(os.environ.get("CARDSIM_ROOT", r"F:\dev\maple-corpus\work\card-sim"))   # CARDSIM_ROOT: another output root
CORPUS_WORK = Path(r"F:\dev\maple-corpus\work")
PLAY_H, SW = 700, 1366


def kdir(cap, name) -> Path:
    return CORPUS_WORK / cap / "track" if name == "track" else SIM / name / cap.replace("#", "_")


def load_rows(d: Path) -> dict:
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    out = {}
    for k in range(m["chunks"]):
        for r in pickle.loads((d / f"rows_{k:03d}.pkl").read_bytes()):
            out[r["n"]] = r
    return out


def load_bits(d: Path, want: set) -> dict:
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    out = {}
    for k in range(m["chunks"]):
        for n, s, w in pickle.loads((d / f"bits_{k:03d}.pkl").read_bytes()):
            if n in want:
                out[n] = (s, w)
    return out


def unbits(p):
    return np.unpackbits(np.frombuffer(zlib.decompress(p), np.uint8))[:PLAY_H * SW].reshape(PLAY_H, SW).astype(bool)


def pct(a, qs=(50, 90, 99, 100)):
    a = np.asarray(a, float)
    return [round(float(np.percentile(a, q)), 3) for q in qs] if len(a) else None


def match(ref, sim, dist, lim):
    """Greedy nearest pairs (i, j, d) with d <= lim."""
    cand = sorted((dist(a, b), i, j) for i, a in enumerate(ref) for j, b in enumerate(sim))
    ui, uj, out = set(), set(), []
    for d, i, j in cand:
        if d > lim:
            break
        if i in ui or j in uj:
            continue
        ui.add(i), uj.add(j), out.append((i, j, d))
    return out


def pose_class(p):
    return re.sub(r"[\d_]+$", "", str(p or "")) or "?"


class Tally:
    """agree / wrong / unreadable / extra / both-none per reader, with up to 20 example frames per outcome."""

    def __init__(self):
        self.c = defaultdict(Counter)
        self.ex = defaultdict(lambda: defaultdict(list))

    def add(self, reader, ref, sim, n, same=None):
        if ref is None and sim is None:
            k = "none"
        elif ref is None:
            k = "extra"
        elif sim is None:
            k = "unreadable"
        else:
            k = "agree" if (same(ref, sim) if same else ref == sim) else "wrong"
        self.c[reader][k] += 1
        if k in ("wrong", "unreadable", "extra") and len(self.ex[reader][k]) < 20:
            self.ex[reader][k].append([n, _js(ref), _js(sim)])

    def as_dict(self):
        return {r: {"counts": dict(c), "examples": {k: v for k, v in self.ex[r].items()}} for r, c in self.c.items()}


def _js(x):
    try:
        json.dumps(x)
        return x
    except TypeError:
        return str(x)


def compare(cap, ref_name, sim_name, bits_every=10):
    rd, sd = kdir(cap, ref_name), kdir(cap, sim_name)
    R, S = load_rows(rd), load_rows(sd)
    ns = sorted(set(R) & set(S))
    T = Tally()
    cam = Counter()
    cam_err, cam_err_n = [], []
    expl = []
    fit = Counter()
    feet_err = []
    fit_ex = defaultdict(list)
    pose_pairs = Counter()
    tags_c, met_c, drop_c = Counter(), Counter(), Counter()
    met_fill = []
    drop_ex, tag_ex, met_ex = defaultdict(list), defaultdict(list), defaultdict(list)
    ms_r, ms_s = [], []
    for n in ns:
        r, s = R[n], S[n]
        fr, fs = r["facts"], s["facts"]
        cr, cs = r["C"], s["C"]
        cam["both" if cr and cs else "ref_only" if cr else "sim_only" if cs else "neither"] += 1
        if cr and cs:
            e = max(abs(cr[0] - cs[0]), abs(cr[1] - cs[1]))
            cam_err.append(e)
            if e:
                cam_err_n.append((n, list(cr), list(cs)))
        if r.get("explained") is not None:
            expl.append((n, r["explained"], s["explained"] if s.get("explained") is not None else np.nan))
        # the fit
        a, b = fr.get("fit") or [], (fs.get("fit") or []) if cs else []
        if cr:                                   # every frame the exact run had a camera: a lost camera = all missed
            pr = match(a, b, lambda p, q: float(np.hypot(p["feet"][0] - q["feet"][0], p["feet"][1] - q["feet"][1])), 30)
            fit["ref"] += len(a)
            fit["sim"] += len(b)
            fit["matched"] += len(pr)
            mi, fa = len(a) - len(pr), len(b) - len(pr)
            fit["missed"] += mi
            fit["false"] += fa
            if mi and len(fit_ex["missed"]) < 200:
                fit_ex["missed"].append(n)
            if fa and len(fit_ex["false"]) < 200:
                fit_ex["false"].append(n)
            for i, j, d in pr:
                feet_err.append((d, n))
                if a[i]["type"] != b[j]["type"]:
                    fit["kind_wrong"] += 1
                    if len(fit_ex["kind_wrong"]) < 50:
                        fit_ex["kind_wrong"].append([n, a[i]["type"], b[j]["type"]])
                pose_pairs[(pose_class(a[i]["pose"]), pose_class(b[j]["pose"]))] += 1
                if a[i].get("facing") != b[j].get("facing"):
                    fit["facing_wrong"] += 1
        # fixed-picture readers
        T.add("hp", fr.get("hp"), fs.get("hp"), n)
        T.add("mp", fr.get("mp"), fs.get("mp"), n)
        T.add("exp", fr.get("exp_points"), fs.get("exp_points"), n)
        sr, ss = fr.get("slots") or {}, fs.get("slots") or {}
        for k in sorted(set(sr) | set(ss)):
            T.add(f"slot:{k}", sr.get(k), ss.get(k), n)
            T.add("slots(all keys)", sr.get(k), ss.get(k), n)
        T.add("own tag (x,y,w,h)", fr.get("tag") and list(fr["tag"][:4]), fs.get("tag") and list(fs["tag"][:4]), n)
        T.add("own tag within 2px", fr.get("tag") and list(fr["tag"][:2]), fs.get("tag") and list(fs["tag"][:2]), n,
              lambda p, q: max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 2)
        T.add("me_map", r.get("me_map"), s.get("me_map"), n,
              lambda p, q: max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 2)
        T.add("minimap dot", fr.get("dot"), fs.get("dot"), n)
        T.add("map_pos (minimap)", fr.get("map_pos"), fs.get("map_pos"), n)
        lr, ls = fr.get("lie"), fs.get("lie")
        T.add("lie detector on", lr and lr[0], ls and ls[0], n)
        # players' tags
        ta, tb = [tuple(x) for x in fr.get("tags") or []], [tuple(x) for x in fs.get("tags") or []]
        pr = match(ta, tb, lambda p, q: max(abs(p[0] - q[0]), abs(p[1] - q[1])), 3)
        tags_c["ref"] += len(ta); tags_c["sim"] += len(tb); tags_c["matched"] += len(pr)
        tags_c["exact_box"] += sum(ta[i] == tb[j] for i, j, _ in pr)
        if len(ta) > len(pr) and len(tag_ex["missed"]) < 50:
            tag_ex["missed"].append([n, ta, tb])
        if len(tb) > len(pr) and len(tag_ex["false"]) < 50:
            tag_ex["false"].append([n, ta, tb])
        # meters
        ma, mb = fr.get("meters"), fs.get("meters")
        if ma is not None or mb is not None:
            ma, mb = ma or [], mb or []
            pr = match(ma, mb, lambda p, q: max(abs(p[0] - q[0]), abs(p[1] - q[1])), 2)
            met_c["ref"] += len(ma); met_c["sim"] += len(mb); met_c["matched"] += len(pr)
            for i, j, _ in pr:
                fa_, fb_ = ma[i][2], mb[j][2]
                if fa_ is None or fb_ is None:
                    met_c["fill_none_" + ("ref" if fa_ is None else "") + ("sim" if fb_ is None else "")] += 1
                    if fa_ is not None and len(met_ex["fill_lost"]) < 50:
                        met_ex["fill_lost"].append([n, list(ma[i][:4]), list(mb[j][:4])])
                else:
                    met_fill.append((abs(fa_ - fb_), n))
                if ma[i][3] != mb[j][3]:
                    met_c["cols_differ"] += 1
            if len(ma) > len(pr) and len(met_ex["missed"]) < 50:
                met_ex["missed"].append([n, [list(x[:4]) for x in ma], [list(x[:4]) for x in mb]])
            if len(mb) > len(pr) and len(met_ex["false"]) < 50:
                met_ex["false"].append([n, [list(x[:4]) for x in ma], [list(x[:4]) for x in mb]])
        # drops
        da, db = fr.get("drops"), fs.get("drops")
        if da is not None or db is not None:
            da, db = da or [], db or []
            pr = match(da, db, lambda p, q: float(np.hypot(p["feet"][0] - q["feet"][0], p["feet"][1] - q["feet"][1]))
                       + (0 if p["item"] == q["item"] else 1000), 4)
            drop_c["ref"] += len(da); drop_c["sim"] += len(db); drop_c["matched"] += len(pr)
            drop_c["kind_differs"] += sum(da[i].get("kind") != db[j].get("kind") for i, j, _ in pr)
            if len(da) > len(pr) and len(drop_ex["missed"]) < 100:
                drop_ex["missed"].append(n)
            if len(db) > len(pr) and len(drop_ex["false"]) < 100:
                drop_ex["false"].append(n)
        ms_r.append(r["ms"].get("observe", np.nan))
        ms_s.append(s["ms"].get("observe", np.nan))
    # the bitmaps on every Nth frame both have
    want = {n for n in ns[::bits_every] if R[n]["C"] and S[n]["C"]}
    br, bs = load_bits(rd, want), load_bits(sd, want)
    sh_dis, wo_dis, ex_bits = [], [], []
    for n in sorted(want):
        (s1, w1), (s2, w2) = br[n], bs[n]
        if s1 is None or s2 is None:
            continue
        S1, W1, S2, W2 = unbits(s1), unbits(w1), unbits(s2), unbits(w2)
        both = W1 & W2
        d = float((S1 ^ S2)[both].mean()) if both.any() else 0.0
        sh_dis.append((d, n))
        wo_dis.append((float((W1 ^ W2).mean()), n))
        # where the shows were lost: ref shows, sim not (the card's damage), and the reverse
        ex_bits.append((float((S1 & ~S2 & both).sum() / max(1, both.sum())), float((~S1 & S2 & both).sum() / max(1, both.sum()))))
    fe = np.array([d for d, _ in feet_err]) if feet_err else np.zeros(0)
    ed = np.array([s - r for _, r, s in expl if s == s]) if expl else np.zeros(0)
    expl_ok = [x for x in expl if x[2] == x[2]]
    agree_pose = sum(v for (p, q), v in pose_pairs.items() if p == q)
    hd = {k: [sum(v for (p, q), v in pose_pairs.items() if p == k), sum(v for (p, q), v in pose_pairs.items() if p == k and q == k)]
          for k in ("hit", "die")}
    res = {
        "cap": cap, "ref": ref_name, "sim": sim_name, "frames": len(ns), "frames_ref": len(R), "frames_sim": len(S),
        "camera": {"counts": dict(cam), "err_px_p50_90_99_max": pct(cam_err), "frames_err_nonzero": len(cam_err_n),
                   "err_examples": cam_err_n[:20]},
        "explained": {"ref_mean": float(np.mean([r for _, r, _ in expl])) if expl else None,
                      "sim_mean": float(np.mean([s for _, _, s in expl_ok])) if expl_ok else None,
                      "sim_none": len(expl) - len(expl_ok),
                      "diff_p1_10_50_90_99": [round(float(np.percentile(ed, q)), 5) for q in (1, 10, 50, 90, 99)] if len(ed) else None,
                      "diff_min": [float(ed.min()), expl_ok[int(ed.argmin())][0]] if len(ed) else None,
                      "diff_max": [float(ed.max()), expl_ok[int(ed.argmax())][0]] if len(ed) else None,
                      "frames": len(expl)},
        "bits": {"frames": len(sh_dis),
                 "shows_disagree_p50_90_99_max": pct([d for d, _ in sh_dis]),
                 "shows_disagree_worst": sorted(sh_dis, reverse=True)[:10],
                 "shows_lost_mean": float(np.mean([a for a, _ in ex_bits])) if ex_bits else None,
                 "shows_gained_mean": float(np.mean([b for _, b in ex_bits])) if ex_bits else None,
                 "world_disagree_p50_max": pct([d for d, _ in wo_dis], (50, 100))},
        "fit": {**dict(fit), "feet_err_p50_90_99_max": pct(fe), "feet_err_gt3": int((fe > 3).sum()),
                "feet_err_worst": sorted(feet_err, reverse=True)[:10],
                "pose_agree": [agree_pose, sum(pose_pairs.values())], "hit_die_ref_agree": hd,
                "pose_confusions": Counter({f"{p}->{q}": v for (p, q), v in pose_pairs.items() if p != q}).most_common(10),
                "examples": dict(fit_ex)},
        "readers": T.as_dict(),
        "players_tags": {**dict(tags_c), "examples": dict(tag_ex)},
        "meters": {**dict(met_c), "fill_absdiff_p50_90_max": pct([d for d, _ in met_fill], (50, 90, 100)),
                   "fill_worst": sorted(met_fill, reverse=True)[:10], "examples": dict(met_ex)},
        "drops": {**dict(drop_c), "examples": dict(drop_ex)},
        "observe_ms_p50": [float(np.nanmedian(ms_r)), float(np.nanmedian(ms_s))],
    }
    p = SIM / f"cmp_{cap.replace('#', '_')}_{sim_name}_vs_{ref_name}.json"
    p.write_text(json.dumps(res, indent=1, default=_js), encoding="utf-8")
    return res, p


def summary(res) -> str:
    L = [f"{res['cap']}: {res['sim']} vs {res['ref']}, {res['frames']} frames (ref {res['frames_ref']}, sim {res['frames_sim']})"]
    c = res["camera"]
    L.append(f"  camera {c['counts']}; |dC| p50/90/99/max {c['err_px_p50_90_99_max']}, frames off {c['frames_err_nonzero']}")
    e = res["explained"]
    L.append(f"  explained ref {e['ref_mean']:.4f} sim {e['sim_mean']} (sim no D: {e['sim_none']} frames); sim-ref p1/10/50/90/99 {e['diff_p1_10_50_90_99']} "
             f"min {e['diff_min']}")
    b = res["bits"]
    L.append(f"  shows disagree (world px, {b['frames']} frames) p50/90/99/max {b['shows_disagree_p50_90_99_max']}; "
             f"lost {b['shows_lost_mean']} gained {b['shows_gained_mean']}; world disagree {b['world_disagree_p50_max']}")
    f = res["fit"]
    L.append(f"  fit ref {f.get('ref', 0)} sim {f.get('sim', 0)} matched {f.get('matched', 0)} missed {f.get('missed', 0)} "
             f"false {f.get('false', 0)} kind_wrong {f.get('kind_wrong', 0)} facing_wrong {f.get('facing_wrong', 0)}; "
             f"feet err p50/90/99/max {f['feet_err_p50_90_99_max']} (>3 px: {f['feet_err_gt3']}); pose agree {f['pose_agree']} "
             f"hit/die {f['hit_die_ref_agree']}")
    for k, v in res["readers"].items():
        if k.startswith("slot:"):
            continue
        L.append(f"  {k:22s} {v['counts']}")
    sl = {k: v["counts"] for k, v in res["readers"].items() if k.startswith("slot:") and set(v["counts"]) - {"agree", "none"}}
    if sl:
        L.append(f"  slots not agreeing: {sl}")
    pt = res["players_tags"]
    L.append(f"  players' tags ref {pt.get('ref', 0)} sim {pt.get('sim', 0)} matched {pt.get('matched', 0)} exact box {pt.get('exact_box', 0)}")
    m = res["meters"]
    L.append(f"  meters ref {m.get('ref', 0)} sim {m.get('sim', 0)} matched {m.get('matched', 0)} "
             f"{ {k: v for k, v in m.items() if k.startswith('fill_none') or k == 'cols_differ'} } fill |d| p50/90/max {m['fill_absdiff_p50_90_max']}")
    d = res["drops"]
    L.append(f"  drops ref {d.get('ref', 0)} sim {d.get('sim', 0)} matched {d.get('matched', 0)} kind differs {d.get('kind_differs', 0)}")
    L.append(f"  observe ms p50 ref {res['observe_ms_p50'][0]:.1f} sim {res['observe_ms_p50'][1]:.1f}")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("sim", nargs="+")
    ap.add_argument("--ref", default="track")
    ap.add_argument("--bits-every", type=int, default=10)
    a = ap.parse_args()
    for s in a.sim:
        res, p = compare(a.cap, a.ref, s, a.bits_every)
        print(summary(res))
        print("  ->", p, flush=True)


if __name__ == "__main__":
    main()
