"""Diagnosis (M2 gate, JJ2-2's loot / buff rows): the BOT's side - what the library draws for JJ2-2's loot and buff
intents, what the Motor then changes, and the rows with one cause removed at a time. Changes nothing on disk but
its own output.

    python tools/brain/m2_loot_bot.py [--seeds 1 2 3 ...] [--variants asis jj2loot ...]

Variants (each a modified copy of the style dict, or a patch of the library inside this process only):
  asis        the style as it is (must reproduce run_a's JJ2-2 values on seeds 1-3)
  jj2loot     the style's loot instances only JenkinsJob2's (sources 7, 8)
  bzloot      the loot instances only Beeperz's (the opposite, for the direction)
  nosmooth    loot / buff holds and gaps not moved by the library's smoothing (_move = identity for them)
  jj2nosmooth jj2loot + nosmooth
  jj2buff     the style's buff instances only JenkinsJob2's (3 casts)
Per run: the rows hold.loot / loot.burst_gap / loot.burst_size / hold.buff against JJ2-2 (m2_gate.candidate: the
gate's own distance), the same rows on the DRAWN values (the library's output, before gestures.events and the Motor:
the drawn bursts laid back to back, 5 s apart, through likeness.stats), and the Motor's changes (drawn presses vs the
stream's presses: count, holds, gaps).

Output: F:\\dev\\maple-corpus\\work\\motor\\m2\\loot\\bot.json
"""
from __future__ import annotations

import argparse
import collections
import copy
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import likeness as L  # noqa: E402
import m2_gate as MG  # noqa: E402
import resynth as R  # noqa: E402
from keys_anatomy import presses  # noqa: E402
from neuro.motor import library as LIB  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\motor\m2\loot")
G = "JJ2-2"
ROWS = ("hold.loot", "loot.burst_gap", "loot.burst_size", "hold.buff")
LOG: list = []
STATE = {"nosmooth": False, "style": None}

_draw0, _move0 = LIB.Library.draw, LIB.Library._move


def _draw(self, kind, swing=None, prefer=None, has=(), n=None):
    d = _draw0(self, kind, swing, prefer, has, n)
    if kind in ("loot", "buff") and d is not None:
        p = self.pool(kind, swing, prefer, has)
        st = STATE["style"]
        chars = collections.Counter(st["sources"][i["s"]]["character"] for i in p.items)
        LOG.append({"kind": kind, "swing": swing, "prefer": dict(prefer or {}), "n": n, "pool": len(p.items),
                    "pool_jj2": chars.get("JenkinsJob2", 0), "src": d.get("s"), "src_char": st["sources"][d["s"]]["character"],
                    "src_t": d.get("t"), "role": d.get("role"), "h": list(d["h"]), "g": list(d["g"])})
    return d


def _move(self, p, f, x, unit=None):
    if STATE["nosmooth"] and p.kind in ("loot", "buff"):
        return x
    return _move0(self, p, f, x, unit)


LIB.Library.draw = _draw
LIB.Library._move = _move


def variant(style: dict, name: str) -> dict:
    st = copy.deepcopy(style)
    STATE["nosmooth"] = "nosmooth" in name
    ch = lambda i: st["sources"][i["s"]]["character"]  # noqa: E731
    if "jj2loot" in name or name == "jj2nosmooth":
        st["gestures"]["loot"] = [i for i in st["gestures"]["loot"] if ch(i) == "JenkinsJob2"]
    if name == "bzloot":
        st["gestures"]["loot"] = [i for i in st["gestures"]["loot"] if ch(i) != "JenkinsJob2"]
    if name == "jj2buff":
        st["gestures"]["buff"] = [i for i in st["gestures"]["buff"] if ch(i) == "JenkinsJob2"]
    return st


def laid(draws: list, key: str, kind: str) -> list:
    """The drawn bursts of one kind laid back to back, 5 s apart (gap = max(g, previous hold + MIN_GAP) only in
    gestures.events - here the raw draw)."""
    ev, t0 = [], 0.0
    for d in draws:
        if d["kind"] != kind:
            continue
        t = t0
        for i, h in enumerate(d["h"]):
            if i:
                t += d["g"][i - 1]
            ev += [{"t": t, "key": key, "down": True}, {"t": t + h, "key": key, "down": False}]
        t0 = t + 5.0
    return sorted(ev, key=lambda e: e["t"]), t0


def q(v) -> dict:
    v = np.asarray(v, float)
    if not len(v):
        return {"n": 0}
    p = np.percentile(v, [5, 25, 50, 75, 95])
    return {"n": int(len(v)), "min": round(float(v.min()), 4), "p25": round(float(p[1]), 4), "p50": round(float(p[2]), 4),
            "p75": round(float(p[3]), 4), "p95": round(float(p[4]), 4), "max": round(float(v.max()), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--variants", nargs="+", default=["asis", "jj2loot", "bzloot", "nosmooth", "jj2nosmooth", "jj2buff"])
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    style = json.loads(R.STYLE.read_text(encoding="utf-8"))
    s = R.stretch(G)
    kr = s["key_role"]
    lk = s["roles"]["loot"]
    bkeys = {k for k, r in kr.items() if r.startswith("buff")}
    SG = MG.gref(G)["S"]
    idx = {r: L.HAND.index(r) for r in ROWS}
    out = {}
    for vn in a.variants:
        st = variant(style, vn)
        STATE["style"] = st
        out[vn] = {}
        for seed in a.seeds:
            LOG.clear()
            run = R.synth(G, st, seed)
            c = MG.candidate(run["keys"], s, G)
            rows = {r: None if np.isnan(c["d"][idx[r]]) else round(float(c["d"][idx[r]]), 4) for r in ROWS}
            judged = {r: bool(c["j"][idx[r]]) for r in ROWS}
            draws = list(LOG)
            # the drawn values, before gestures.events and the Motor
            ev, t1 = laid(draws, lk, "loot")
            Sd = L.stats(ev, [(-1.0, t1 + 1.0)], {lk: "loot"}, L.BANK_GRID)
            drawn_rows = {r: AH.compare(Sd[r], SG[r])[0] for r in ("hold.loot", "loot.burst_gap", "loot.burst_size")}
            bev, bt1 = laid([{**d, "kind": "loot"} for d in draws if d["kind"] == "buff"], sorted(bkeys)[0], "loot")
            Sb = L.stats(bev, [(-1.0, bt1 + 1.0)], {sorted(bkeys)[0]: "buff:x"}, L.BANK_GRID)
            drawn_rows["hold.buff"] = AH.compare(Sb["hold.buff"], SG["hold.buff"])[0]
            # the stream's own loot presses vs the drawn ones
            keys = L.clip(run["keys"], s["iv"])
            pr = presses(keys)
            sh = [b - a_ for a_, b in pr.get(lk, []) if b is not None]
            Z = sorted(a_ for a_, b in pr.get(lk, []))
            sg = [y - x for x, y in zip(Z, Z[1:]) if y - x < 0.4]
            dh = [h for d in draws if d["kind"] == "loot" for h in d["h"]]
            dg = [g for d in draws if d["kind"] == "loot" for g in d["g"]]
            bh_s = [b - a_ for k in bkeys for a_, b in pr.get(k, []) if b is not None]
            bh_d = [h for d in draws if d["kind"] == "buff" for h in d["h"]]
            lootd = [d for d in draws if d["kind"] == "loot"]
            buffd = [d for d in draws if d["kind"] == "buff"]
            rec = {"rows": rows, "judged": judged, "drawn_rows": {k: None if v is None else round(v, 4) for k, v in drawn_rows.items()},
                   "loot_draws": len(lootd), "loot_src_char": dict(collections.Counter(d["src_char"] for d in lootd)),
                   "loot_pool": [f"{k[0]} items ({k[1]} JJ2) prefer {k[2]}: {v}" for k, v in collections.Counter(
                       (d["pool"], d["pool_jj2"], json.dumps(d["prefer"])) for d in lootd).most_common()],
                   "loot_n_asked": [d["n"] for d in lootd],
                   "drawn_hold": q(dh), "stream_hold": q(sh), "drawn_gap": q(dg), "stream_gap": q(sg),
                   "holds_same_multiset": sorted(round(x, 4) for x in dh) == sorted(round(x, 4) for x in sh),
                   "gaps_changed": int(sum(1 for x, y in zip(sorted(dg), sorted(sg)) if abs(x - y) > 1e-4)) if len(dg) == len(sg) else f"n {len(dg)} vs {len(sg)}",
                   "buff_draws": [{"role": d["role"], "n": d["n"], "pool": d["pool"], "pool_jj2": d["pool_jj2"],
                                   "src_char": d["src_char"], "h": [round(x, 4) for x in d["h"]]} for d in buffd],
                   "buff_drawn_hold": q(bh_d), "buff_stream_hold": q(bh_s), "refused": run["refused"]}
            out[vn][seed] = rec
            print(vn, seed, "rows", rows, "| drawn", rec["drawn_rows"], "| src", rec["loot_src_char"],
                  "| holds same", rec["holds_same_multiset"], "gaps changed", rec["gaps_changed"],
                  "| loot n", len(dh), len(sh), "| buff n", len(bh_d), len(bh_s), flush=True)
    (OUT / f"bot{a.tag}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
