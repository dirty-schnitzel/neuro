"""R5 of the retreat measurement: THE BOT'S HITS AS INCIDENTS (retreat_lib.py: the sources; threat_hits.py: the hits
and their touchers, hits.json).

    python tools/brain/retreat_bot.py     -> .../threat/retreat/r5.json (one row an incident, with its timeline),
                                             r5_timelines.txt (the same, readable), r5_strip_<n>.png (one strip each)

INCIDENT: the bot's hits (both step-2 runs, hits.json's `ctx`) chained while the next falls within CHAIN_S of the
previous one or is by the same toucher within 2 x CHAIN_S. TIMELINE from PRE_S before the first hit to POST_S after
the last, all on world.py's mobs (the ids casts.json names):
  cast      casts.json: its kind, side, toward / away from the toucher, its target (the mob that reacted, else the
            analyst's target), the reaction (lag, id, hit / dying), the toucher's gap at it
  walk      every walk key-down: length, toward / away from the toucher;   jump: every jump key-down
  decision  every tick where the brain's tier 2 chose (ticks.jsonl `u.choices`, goal combat): the chosen option and
            the offered ones with their choice probability p
  gap       the toucher's body gap to our feet every 0.25 s (None: it is not listed live), our place
  hit       each HP fall
Strip: 8-10 frames of the run's own JPEGs (every 3rd tick) at fixed moments around the hits, cropped around us. The
strip's "chose" label is the analyst's `cbest` at that tick (the best option then), not necessarily the one played.
FOUND (2026-12-13): 6 incidents (bot1: 1 of 4 hits; bot2: 5 of 1, 2, 1, 1, 1). In the 10 s before each first hit the
toucher was in the box of 3-9 casts and reacted to 1-4 of them; in bot2's five, 2-4 casts with the toucher in the box
got no reaction from any mob. Moving jump-shots toward the toucher: 7, 5, 3, 1, 3, 2.
"""
import bisect
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import retreat_lib as L  # noqa: E402
import retreat_opps as RO  # noqa: E402
import threat_lib as tl  # noqa: E402

CHAIN_S, PRE_S, POST_S = 5.0, 10.0, 5.0


def incidents():
    rows = json.loads((tl.OUT / "hits.json").read_text(encoding="utf-8"))
    out = []
    for r in rows:
        if r["group"] != "bot":
            continue
        hs = sorted(r["ctx"], key=lambda c: c["t"])
        cur = []
        for h in hs:
            tid = (h.get("toucher") or {}).get("id")
            if cur and (h["t"] - cur[-1]["t"] <= CHAIN_S or
                        (tid is not None and tid == (cur[-1].get("toucher") or {}).get("id") and h["t"] - cur[-1]["t"] <= 2 * CHAIN_S)):
                cur.append(h)
            else:
                if cur:
                    out.append((r["spec"], cur))
                cur = [h]
        if cur:
            out.append((r["spec"], cur))
    return out


def timeline(S, hits, dec):
    t0, t1 = hits[0]["t"] - PRE_S, hits[-1]["t"] + POST_S
    touchers = {(h.get("toucher") or {}).get("id"): (h.get("toucher") or {}).get("kind") for h in hits}
    tid0 = (hits[0].get("toucher") or {}).get("id")
    tk0 = touchers.get(tid0)
    ev = []

    def side_to(t, d, mid=tid0):
        i = S.at(t)
        p = S.mob_at(mid, t, 1.0)
        if p is None or np.isnan(S.me[i, 0]):
            return "?"
        return "toward" if (p[0] - S.me[i, 0]) * d > 0 else "away"

    for c in L.casts_of(S):
        if t0 <= c["t"] <= t1:
            raw = c["raw"]
            tg = raw.get("target") or {}
            ev.append({"t": round(c["t"], 3), "ev": "cast", "kind": c["kind"], "side": c["f"],
                       "to_toucher": side_to(c["t"], c["f"]), "tid": c["tid"], "target_how": raw.get("target_how"),
                       "react": raw.get("react"), "box_ids": raw.get("box_ids"),
                       "gap_toucher": S.gap_to(tid0, tk0, c["t"]) if tk0 is not None else None,
                       "decision": None if not raw.get("decision") else raw["decision"].get("chosen")})
    for a, b, k in S.walk_presses():
        if t0 <= a <= t1:
            d = 1 if k == "right" else -1
            ev.append({"t": round(a, 3), "ev": "walk", "key": k, "len": None if b is None else round(b - a, 3),
                       "to_toucher": side_to(a, d)})
    for j in S.downs["jump"]:
        if t0 <= j <= t1:
            ev.append({"t": round(j, 3), "ev": "jump"})
    for x in S.downs["hp"]:
        if t0 <= x <= t1:
            ev.append({"t": round(x, 3), "ev": "hp potion"})
    for d in dec:
        if t0 <= d[0] <= t1:
            ev.append({"t": round(d[0], 3), "ev": "decision", "chosen": d[1], "ctx": d[3],
                       "offered": [f"{o['name']}:{o['p']}" for o in d[2]]})
    for h in hits:
        tc = h.get("toucher") or {}
        ev.append({"t": h["t"], "ev": "HIT", "size": h["size"], "toucher": tc.get("id"), "name": tc.get("name"),
                   "side": h.get("side"), "place": h.get("place"), "knock_px": h.get("knock_px_away")})
    gaps = []
    t = t0
    while t <= t1:
        i = S.at(t)
        gaps.append((round(t, 2), None if tk0 is None else S.gap_to(tid0, tk0, t), S.place[i],
                     None if np.isnan(S.me[i, 0]) else int(S.me[i, 0])))
        t += 0.25
    ev.sort(key=lambda e: e["t"])
    return ev, gaps


def summary(ev, hits):
    """The evidence counts of one incident: the casts in the 10 s before the first hit, and between its hits, with the
    toucher in the box (casts.json box_ids) - how many the toucher (or any mob) reacted to; the moving jump-shots
    toward the toucher; the casts at a toucher gap under 30 px."""
    first, last = hits[0]["t"], hits[-1]["t"]
    tids = {(h.get("toucher") or {}).get("id") for h in hits}
    out = {}
    for lab, a, b in (("before", first - PRE_S, first), ("between", first, last + 0.01)):
        cs = [e for e in ev if e["ev"] == "cast" and a <= e["t"] < b]
        inbox = [e for e in cs if tids & set(e.get("box_ids") or [])]
        out[lab] = {"casts": len(cs), "toucher_in_box": len(inbox),
                    "toucher_reacted": sum(bool(e["react"] and e["react"][1] in tids) for e in cs),
                    "in_box_no_reaction_at_all": sum(not e["react"] for e in inbox),
                    "moving_jump_toward_toucher": sum(e["kind"] == "moving jump" and e["to_toucher"] == "toward" for e in cs),
                    "gap_lt30": sum(e["gap_toucher"] is not None and e["gap_toucher"] < 30 for e in cs),
                    "gaps": [e["gap_toucher"] for e in cs]}
    return out


def decisions_full(S):
    out = []
    with open(S.run.dir / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            u = d["timings"].get("u") or {}
            for c in u.get("choices") or []:
                if c.get("goal") == "combat" and c.get("chosen"):
                    out.append((u["t"], c["chosen"], c["options"], c.get("context")))
    return out


_tk = {}


def bot_frame(run, t):
    import cv2
    if run not in _tk:
        tk = pickle.load(open(tl.RUNS[run] / "analyst" / "ticks.pkl", "rb"))
        _tk[run] = [x for x in tk if x.get("frame") and (tl.RUNS[run] / "frames" / x["frame"]).exists()]
    cand = _tk[run]
    ts = [x["t"] for x in cand]
    j = bisect.bisect_left(ts, t)
    x = min(cand[max(j - 1, 0):j + 1], key=lambda x_: abs(x_["t"] - t))
    return cv2.imread(str(tl.RUNS[run] / "frames" / x["frame"])), x


def strip(n, run, hits, S, geo):
    import cv2
    first, last = hits[0]["t"], hits[-1]["t"]
    times = [first - 6, first - 3, first - 1.5, first - 0.6] + [h["toucher"]["t"] if h.get("toucher") else h["t"]
                                                                for h in hits] + [last + 1.0, last + 2.5]
    times = sorted(times)[:10]
    tid0 = (hits[0].get("toucher") or {}).get("id")
    W, H = 360, 230
    panels = []
    for t in times:
        img, x = bot_frame(run, t)
        cam, me = x.get("cam"), x.get("me_map")
        out = np.full((H + 40, W, 3), 30, np.uint8)
        if img is not None and cam is not None and me is not None:
            sx, sy = int(me[0] - cam[0]), int(me[1] - cam[1])
            x0, y0 = max(0, min(img.shape[1] - W, sx - W // 2)), max(0, min(img.shape[0] - H, sy - H + 70))
            crop = img[y0:y0 + H, x0:x0 + W].copy()
            cv2.drawMarker(crop, (sx - x0, sy - y0), (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
            for m in x.get("mobs") or []:
                if m["id"] == tid0:
                    b = geo.box.get(m["mob"], (-20, 20))
                    mx, my = int(m["x"] - cam[0]) - x0, int(m["y"] - cam[1]) - y0
                    cv2.rectangle(crop, (mx + int(b[0]), my - 50), (mx + int(b[1]), my), (0, 0, 255), 2)
            out[40:40 + crop.shape[0], :crop.shape[1]] = crop
        i = S.at(x["t"])
        g = S.gap_to(tid0, (hits[0].get("toucher") or {}).get("kind"), x["t"]) if tid0 is not None else None
        hitmark = " HIT" if any(abs(h["t"] - t) < 0.01 or (h.get("toucher") and abs(h["toucher"]["t"] - t) < 0.01)
                                for h in hits) else ""
        cv2.putText(out, f"t {x['t']:.2f} ({x['t'] - first:+.2f}){hitmark}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                    (0, 255, 255) if hitmark else (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(out, f"gap {g} place {S.place[i]} chose {str(x.get('cbest'))[:22]}", (4, 33),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
        panels.append(out)
    cols = 5
    rows_ = [np.hstack(panels[k:k + cols] + [np.zeros_like(panels[0])] * (cols - len(panels[k:k + cols])))
             for k in range(0, len(panels), cols)]
    p = L.OUT / f"r5_strip_{n}.png"
    cv2.imwrite(str(p), np.vstack(rows_))
    print("->", p)


def main():
    incs = incidents()
    srcs, decs = {}, {}
    out, lines = [], []
    for n, (run, hits) in enumerate(incs, 1):
        if run not in srcs:
            srcs[run] = L.Src(run, "world")
            decs[run] = decisions_full(srcs[run])
        S = srcs[run]
        ev, gaps = timeline(S, hits, decs[run])
        out.append({"n": n, "run": run, "hits": [h["t"] for h in hits],
                    "touchers": [(h.get("toucher") or {}).get("id") for h in hits], "summary": summary(ev, hits),
                    "events": ev, "gaps": gaps})
        print(n, run, out[-1]["summary"])
        lines.append(f"\n===== incident {n}: {run}, hits at {[round(h['t'], 2) for h in hits]}, touchers "
                     f"{[(h.get('toucher') or {}).get('id') for h in hits]} ({(hits[0].get('toucher') or {}).get('name')})")
        first = hits[0]["t"]
        for e in ev:
            d = {k: v for k, v in e.items() if k not in ("t", "ev")}
            if e["ev"] == "decision":
                d = f"chose {e['chosen']} [{e['ctx']}] of " + ", ".join(e["offered"])
            lines.append(f"  {e['t']:8.2f} ({e['t'] - first:+6.2f}) {e['ev']:9} {d}")
        lines.append("  gap to the first toucher every 0.25 s (t, gap, place, our x):")
        lines.append("   " + " ".join(f"{g[0] - first:+.2f}:{g[1]}" for g in gaps))
        strip(n, run, hits, S, S.geo)
    L.save("r5.json", out)
    p = L.OUT / "r5_timelines.txt"
    p.write_text("\n".join(lines), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
