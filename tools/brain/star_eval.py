"""PLAN-utility 2b-0: THE TWO SHAPES GRADED on the casts of star_build.py (OUT/cases.pkl). No GPU.

    python tools/brain/star_eval.py tables      (1) the per-shape tables + (3b) references + (4) the body test
                                                 -> OUT/tables.txt, OUT/verdicts.json (a cast a row, both shapes)
    python tools/brain/star_eval.py fit          (2) the band fitted free on the FIT part, graded on the GRADE part
                                                 -> OUT/fit.txt, OUT/fit.json

A CAST and its OUTCOME
  rec    hit = a red number over a mob given to the cast (close_casts.py), the mob = `outcome_mob`; over = an MP step
         (a star thrown) and no number on any mob. punch / nothing-np (no MP step): not throws, left out.
  pairs  hit (the mob whose hit / die pose began on the flight line); hits only.
  bot    frames runs (utility_step2, 2b, 2a: every 3rd tick JPEG; utility_step2b1: every frame lossless):
         hit = a red number born over the TARGET's head 0.25-1.1 s after the key-down (close_bot.numbers);
         hit-trk = no such number but the tracker saw a mob turn hit / dying 0.2-1.2 s after (that mob);
         over = an MP step of 7-9 and neither. No MP step: left out. 20261213_013450_1 (no frames): hit-trk / over.
  depth  reacted (the tracker's witnesses given by time) / not; the target only.
THE MOMENT: the star's release = the key-down + 0.125 s (2b-1's LAG) for rec and bot; for pairs the moments are the
  same grid (0, .05, .10, .125, .15, .20, .25, .30 s). Our x and every mob at that moment; the VERTICAL REFERENCE
  (`ref`): "rel" our feet at that moment, "kd" our feet at the key-down, "floor" the floor we left (close_casts).
A SHAPE'S VERDICT on a cast: hit -> right when the hit mob is inside; over -> right ("explained") only when NO seen
  live mob is inside (any mob inside = "says it should hit").
BINS (at the release, our feet then): the distance by the mob's EDGE GAP (our x to its body's nearer edge; "behind" =
  its centre behind us), the height by its feet - ours (y down: - = above us). The mob binned: the hit mob; for an
  over, the target (close_casts / close_bot: the nearest by |edge gap| with its feet -160..+200 from ours).
"""
import itertools
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_lib as S  # noqa: E402

REL = 0.125
STRICT = __import__('os').environ.get('STAR_LOOSE') is None   # the bot's numbers on the flight line
DIST = [("behind", None), ("overlap", 0.0), ("1-30", 30), ("31-60", 60), ("61-120", 120), ("121-200", 200),
        ("201-R", 1e9)]
HEIGHT = [("< -75", -75), ("-75..-30", -30), ("-30..0", 0), ("0..30", 30), ("30..60", 60), ("60..90", 90),
          ("90..110", 110), ("> 110", 1e9)]


def load():
    return pickle.load(open(S.OUT / "cases.pkl", "rb"))


def outcome(c):
    if c["src"] in ("rec", "pairs"):
        return c["outcome"] if c["outcome"] in ("hit", "over") else None
    if c["src"] == "bot":
        if not c["mp_cast"]:
            return None
        if c["frames"] and c["numbers"]:
            if not STRICT:
                return "hit"
            # STRICT: a number born on the throw's flight line (close_casts: 0.455 s + 1.36 ms a px; the second line
            # 0.12 s later; +- 0.16 s) at the target's distance at the release - else it may be an earlier cast's
            rs = recs(c, REL, "rel") or []
            t = next((r for r in rs if r["id"] == c["target"]), None)
            dx = abs(t["d_c"]) if t is not None else 0.0
            pred = 0.455 + 0.00136 * dx
            if any(pred - 0.16 <= n <= pred + 0.12 + 0.16 for n in c["numbers"]):
                return "hit"
            return "unclear"
        if c["react"]:
            return "hit-trk"
        return "over"
    return None


def hit_mob(c):
    if c["src"] == "bot":
        if c["frames"] and c["numbers"]:
            return c["target"]
        if c["react"]:
            return int(min(c["react"], key=lambda k: c["react"][k]))
        return c["target"]
    return c["mob"] if c.get("mob") is not None else c.get("target")


def recs(c, o=REL, ref="rel"):
    """The case's mobs against us at moment o, vertical reference `ref` -> [rec] (+ 'id', 'R')."""
    s = c["snap"].get(o)
    if s is None:
        return None
    x, y, ms = s
    if ref == "kd":
        s0 = c["snap"].get(0.0)
        if s0 is None:
            return None
        y = s0[1]
    elif ref == "floor":
        if c.get("floor") is None:
            return None
        y = c["floor"]
    out = []
    for mid, kind, mx, my in ms:
        r = S.rel(mx, my, kind, x, y, c["f"])
        r["id"], r["R"], r["kind"] = mid, c["R"], kind
        out.append(r)
    return out


class Set:
    """Cases flattened: per (case, mob) arrays + the case index, for fast shape tests."""

    def __init__(self, cases, o=REL, ref="rel"):
        self.cases, rows, ci, tg, ids = [], [], [], [], []
        for c in cases:
            oc = outcome(c)
            if oc is None or oc == "unclear":
                continue
            rs = recs(c, o, ref)
            if rs is None:
                continue
            hm = hit_mob(c)
            if oc != "over" and not any(r["id"] == hm for r in rs):
                continue                       # the hit mob not seen live at that moment
            k = len(self.cases)
            self.cases.append((c, oc, hm))
            for r in rs:
                rows.append(r)
                ci.append(k)
                tg.append(r["id"] == hm)
                ids.append(r["id"])
        self.a = S.arrays(rows) if rows else None
        self.ci = np.array(ci, int)
        self.tg = np.array(tg, bool)
        self.mid = np.array(ids, int)
        self.n = len(self.cases)
        self.hit = np.array([oc != "over" for _, oc, _ in self.cases], bool)

    def judge(self, inside):
        """inside: bool per row -> (tgt_in per case, any_in per case)."""
        t = np.zeros(self.n, bool)
        a = np.zeros(self.n, bool)
        np.logical_or.at(t, self.ci, inside & self.tg)
        np.logical_or.at(a, self.ci, inside)
        return t, a

    def right(self, inside):
        t, a = self.judge(inside)
        return np.where(self.hit, t, ~a)


def dist_bin(r):
    if r["d_c"] < 0:
        return "behind"
    g = r["d_lo"] if r["d_lo"] > 0 else 0.0
    for nme, hi in DIST[1:]:
        if g <= hi:
            return nme
    return "201-R"


def height_bin(v):
    for nme, hi in HEIGHT:
        if v < hi:
            return nme
    return "> 110"


def case_mob_rec(c, hm, o=REL):
    rs = recs(c, o, "rel")
    if not rs:
        return None
    return next((r for r in rs if r["id"] == hm), None)


SHAPES = {
    "A": lambda a: S.shape_a(a),
    "B": lambda a: S.shape_b(a, S.MEOW),
    "B-step": lambda a: S.shape_b(a, S.MEOW_STEP),
}


def table(st, inside, title, lines, by="dist"):
    """Rows: bins; columns: hits called hit / hits called no, overs called no / overs called hit, n."""
    t, a = st.judge(inside)
    cells = defaultdict(Counter)
    for k, (c, oc, hm) in enumerate(st.cases):
        r = case_mob_rec(c, hm)
        if r is None:
            b = "?"
        else:
            b = dist_bin(r) if by == "dist" else height_bin(r["v"])
        h = oc != "over"
        key = ("hit ok" if t[k] else "hit MISSED") if h else ("over ok" if not a[k] else "over CALLED HIT")
        cells[b][key] += 1
        cells["all"][key] += 1
    names = [n for n, _ in (DIST if by == "dist" else HEIGHT)] + ["?", "all"]
    lines.append(f"  {title} - by {'the edge gap' if by == 'dist' else 'the mob feet - ours (y down)'}")
    lines.append(f"    {'bin':>10} | hits: right / wrong (n) | overs: right / wrong (n)")
    for nme in names:
        if nme not in cells:
            continue
        cc = cells[nme]
        nh, no = cc["hit ok"] + cc["hit MISSED"], cc["over ok"] + cc["over CALLED HIT"]
        lines.append(f"    {nme:>10} | {cc['hit ok']:4d} / {cc['hit MISSED']:4d} ({nh:4d})      | "
                     f"{cc['over ok']:4d} / {cc['over CALLED HIT']:4d} ({no:4d})")
    return cells


def groups(cases):
    rec = cases["rec"]
    bot = cases["bot"]
    g = {"rec (the user's recording)": rec,
         "pairs (5 captures, hits only)": cases["pairs"]}
    for name in ("utility_step2", "utility_step2b", "utility_step2a", "utility_step2b1", "20261213_013450_1"):
        g[f"bot {name}"] = [c for c in bot if c["cap"] == name]
    return g


def cmd_tables():
    cases = load()
    lines = []
    W = lines.append
    W("2b-0 THE STAR'S SHAPE - tables (star_eval.py tables). Moment: the key-down + 0.125 s; vertical reference: our "
      "feet then.")
    W("Shapes: A = situation.py's box (centre 0..R+half, feet -75..+110); B = meowdb's band (x0 65, centre 28 up, "
      "half 12.25 + x/4, continuous, ends at R, the body box overlaps); B-step = the same in 20 px steps (h at the "
      "step's start, h0 16, ends at R+5).")
    W("")
    verdicts = []
    for gname, cs in groups(cases).items():
        st = Set(cs)
        if st.n == 0:
            continue
        oc = Counter(oc for _, oc, _ in st.cases)
        W(f"=== {gname}: {st.n} casts judged {dict(oc)}")
        for sh, fn in SHAPES.items():
            ins = fn(st.a)
            r = st.right(ins)
            t, a = st.judge(ins)
            hits = st.hit
            W(f"  shape {sh}: right {int(r.sum())} of {st.n} - hits called hit {int(t[hits].sum())} / {int(hits.sum())}"
              f", overs explained {int((~a[~hits]).sum())} / {int((~hits).sum())}")
        for sh in ("A", "B"):
            ins = SHAPES[sh](st.a)
            table(st, ins, f"shape {sh}", lines, "dist")
            table(st, ins, f"shape {sh}", lines, "height")
        W("")
        # verdicts a cast a row (rec + bot), both shapes, the mobs each holds
        if gname.startswith("pairs"):
            continue
        insA, insB = SHAPES["A"](st.a), SHAPES["B"](st.a)
        for k, (c, ocm, hm) in enumerate(st.cases):
            sel = st.ci == k
            rows = np.flatnonzero(sel)
            r = case_mob_rec(c, hm)
            verdicts.append({"src": c["src"], "cap": c["cap"], "t": round(c["t"], 3), "kind": c.get("kind"),
                             "outcome": ocm, "mob": hm,
                             "A_in": [int(st.mid[j]) for j in rows if insA[j]], "B_in": [int(st.mid[j]) for j in rows if insB[j]],
                             "A_tgt": bool(np.any(insA[rows] & st.tg[rows])), "A_any": bool(np.any(insA[rows])),
                             "B_tgt": bool(np.any(insB[rows] & st.tg[rows])), "B_any": bool(np.any(insB[rows])),
                             "geo": None if r is None else {k_: round(float(r[k_]), 1) for k_ in
                                                            ("d_lo", "d_hi", "d_c", "v", "top")}})
    (S.OUT / "tables.txt").write_text("\n".join(lines), encoding="utf-8")
    (S.OUT / "verdicts.json").write_text(json.dumps(verdicts, indent=0), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"tables": cmd_tables}.get(sys.argv[1], lambda: None)()


def _score(st, ins):
    t, a = st.judge(ins)
    h = st.hit
    return int(t[h].sum()), int(h.sum()), int((~a[~h]).sum()), int((~h).sum())


def cmd_refs():
    """(3b) the vertical reference and the moment: shape A, B, B-step from our feet at o / at the key-down / the
    floor we left, with the x and the mobs at moment o."""
    cases = load()
    lines = []
    W = lines.append
    W("2b-0 (3b): THE REFERENCE - hits called hit / hits, overs explained / overs (star_eval.py refs)")
    sets = {"rec": cases["rec"], "pairs": cases["pairs"],
            "bot (frames runs)": [c for c in cases["bot"] if c["frames"]],
            "rec jump-shots": [c for c in cases["rec"] if c["kind"].startswith("jump") and c["kind"] != "jump no take-off"],
            "rec ground": [c for c in cases["rec"] if not c["kind"].startswith("jump") or c["kind"] == "jump no take-off"]}
    for o in (0.0, 0.05, 0.10, 0.125, 0.15, 0.20, 0.25, 0.30):
        for ref in ("rel", "kd", "floor"):
            if ref != "rel" and o not in (0.0, 0.125, 0.20):
                continue
            row = [f"o {o:.3f} ref {ref:5s}"]
            for sn, cs in sets.items():
                st = Set(cs, o, ref)
                for sh in ("A", "B", "B-step"):
                    th, nh, to, no = _score(st, SHAPES[sh](st.a))
                    row.append(f"{sn}/{sh} {th}/{nh} {to}/{no}")
            W(" | ".join(row))
    (S.OUT / "refs.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__" and sys.argv[1] == "refs":
    cmd_refs()
