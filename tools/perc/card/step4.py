"""PLAN-card-perception step 4: the live footage through the card, graded against by-eye labels.

    python tools/perc/card/step4.py sheets RUN [--n 60]       looks of RUN (a `record --card` folder) -> LAB/<n>.png (the
                                                              card's frame back as BGR, nothing drawn) + frames.json
    python tools/perc/card/step4.py grade RUN [--kept NAME]   LAB/labels.json against the kept replay of carddump.py (`rec`)
    python tools/perc/card/step4.py casts RUN [--kept NAME] [--delay S]
                                                              the events over the kept replay, RUN's keys moved by the
                                                              day's delay (tools/hw/delay.py keys COM8 card, p50)

LAB = CORPUS/work/card-perception/step4/<RUN's name>/labels. A sheet is a look of the kept replay (carddump.py rec --step 2:
the even video frames), spread evenly over the recording. labels.json is cardlabels.py's format, keyed by the frame
number, plus "feet": [x, y] = our character's feet on screen (the middle of its base), or null.

The rows (the plan, step 4; mobs of the map's kinds):
  mobs      found by the fit (and by the tracker beside it) >= 95 % of the labelled mobs whose feet are outside the masked
            rectangles (hud.UI_RECTS with the look's minimap in the place of the default one); matched as cardlabels.py
            does (25 px, the kind's 30 px penalty)
  false     no false mob on 2 looks in a row: a fit mob on a labelled look that matches no label (nor an "unsure"), and
            that the fit has again on the next look (the same kind within 12 px)
  feet      our place (me_map less the camera, on screen: the tag's middle, its top less 1 - track/us.py) within 3 px of
            the labelled tag's top middle ("us") on >= 95 % of the looks that have one (the user, 2026-12-19: "grade the
            feet against tag middle"); beside it the label "feet" (the sprite's base, which moves with the pose) and our
            tag against "us" (cardlabels.py's 6 px)
  casts     a cast (events.py) for >= 95 % of the HUD's MP steps that equal a skill's price
"""
import argparse
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT))
import frames as rec  # noqa: E402
from neuro.card.space import Card  # noqa: E402
from neuro.perception import hud  # noqa: E402

W = Path(r"F:\dev\maple-corpus\work\card-perception")


def lab_dir(run: Path) -> Path:
    return W / "step4" / run.name / "labels"


def window_x(run: Path) -> int:
    return json.loads((run / "window.jsonl").read_text(encoding="utf-8").splitlines()[0])["x"]


def sheets(run: Path, n: int) -> None:
    v = rec.video(run)
    looks = list(range(0, len(v), 2))
    pick = [looks[int(i)] for i in np.linspace(60, len(looks) - 60, n).round()]
    out, card = lab_dir(run), Card(window_x(run), "cpu")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in pick:
        K = v.frame(i)
        cv2.imwrite(str(out / f"{v.n[i]}.png"), card.to_bgr(K))
        rows.append({"n": v.n[i], "t": v.t[i], "picture": f"{v.n[i]}.png"})
    (out / "frames.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(len(rows), "looks ->", out)


def kept_rows(name: str, run: Path) -> dict:
    d, out = W / "replay" / name / run.name, {}
    for p in sorted(d.glob("rows_*.pkl")):
        for r in pickle.loads(p.read_bytes()):
            out[r["n"]] = r
    return out


def masked(x, y, minimap) -> bool:
    rects = list(hud.UI_RECTS)
    if minimap is not None:
        rects[0] = tuple(minimap)
    return any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in rects)


def grade(run: Path, kept: str) -> None:
    L = json.loads((lab_dir(run) / "labels.json").read_text(encoding="utf-8"))
    R = kept_rows(kept, run)
    order = sorted(R)
    nxt = {a: b for a, b in zip(order, order[1:])}
    for who in ("fit", "tracker"):
        tot, ok, kind, dx, dy, missed, false, twice, inside = Counter(), Counter(), 0, [], [], [], [], [], 0
        for key, lab in L.items():
            n = int(key)
            r = R[n]
            mm = r["facts"].get("minimap")
            got = [(m["feet"][0], m["feet"][1], m["type"]) for m in r["facts"]["fit"] or []] if who == "fit" else \
                [(m["sx"], m["sy"], m["mob"]) for m in r.get("shadow") or [] if m["state"] != "dead"
                 and -20 <= m["sx"] < 1386 and 0 <= m["sy"] < 720]
            used = set()
            for mx, my, typ, *cl in lab["mobs"]:
                if masked(mx, my, mm):
                    inside += 1
                    best = min(((abs(g[0] - mx) + abs(g[1] - my), j) for j, g in enumerate(got) if j not in used
                                and abs(g[0] - mx) <= 25 and abs(g[1] - my) <= 25), default=None)
                    if best is not None:
                        used.add(best[1])
                    continue
                cls = (cl[0] if cl else "") or "clear"
                best = min(((abs(g[0] - mx) + abs(g[1] - my) + (30 if g[2] != typ else 0), j) for j, g in enumerate(got)
                            if j not in used and abs(g[0] - mx) <= 25 and abs(g[1] - my) <= 25), default=None)
                for c in (["clear"] if cls == "clear" else list(cls)) + ["all", f"type {typ}"]:
                    tot[c] += 1
                    ok[c] += best is not None
                if best is None:
                    missed.append((n, mx, my, typ, cls))
                else:
                    used.add(best[1])
                    g = got[best[1]]
                    kind += g[2] != typ
                    dx.append(g[0] - mx), dy.append(g[1] - my)
            for j, g in enumerate(got):
                if j in used or any(abs(g[0] - u[0]) <= 30 and abs(g[1] - u[1]) <= 40 for u in lab.get("unsure") or []):
                    continue
                false.append((n, *g))
                if who == "fit" and n in nxt:
                    again = [m for m in R[nxt[n]]["facts"]["fit"] or [] if m["type"] == g[2]
                             and abs(m["feet"][0] - g[0]) <= 12 and abs(m["feet"][1] - g[1]) <= 12]
                    if again:
                        twice.append((n, *g))
        share = ok["all"] / max(1, tot["all"])
        print(f"== {who}: found {ok['all']} of {tot['all']} = {100 * share:.2f} % (the plan: >= 95 %) | wrong kind {kind}"
              f" | false {len(false)}" + (f", on 2 looks in a row {len(twice)} (the plan: 0)" if who == "fit" else "")
              + f" | labels under a masked rectangle, left out: {inside}")
        print("   by class / kind:", ", ".join(f"{c} {ok[c]}/{tot[c]}" for c in sorted(tot) if c != "all"))
        if dx:
            print("   feet - label px: x p10/50/90", np.percentile(dx, [10, 50, 90]), "y", np.percentile(dy, [10, 50, 90]))
        print("   missed", missed)
        print("   false", false)
        if who == "fit":
            print("   false on 2 looks in a row", twice)
    c, bad, d = Counter(), [], []
    pos, pos_bad = Counter(), []
    for key, lab in L.items():
        r = R[int(key)]
        us, C, mm = lab.get("us"), r["C"], r["me_map"]
        if us is not None:                        # THE ROW: our place (the tag's middle, its top less 1) against the label
            if mm is None or C is None:
                pos["unread"] += 1
                pos_bad.append((key, us, None))
            else:
                sx, sy = mm[0] - C[0], mm[1] - C[1] + 1
                ok = max(abs(sx - us[0]), abs(sy - us[1])) <= 3
                pos["ok" if ok else "off"] += 1
                if not ok:
                    pos_bad.append((key, us, (sx, sy)))
        feet = lab.get("feet")
        if feet is not None:
            if mm is None or C is None:
                c["feet unread"] += 1
                bad.append((key, feet, None))
            else:
                sx, sy = mm[0] - C[0], mm[1] - C[1]
                e = max(abs(sx - feet[0]), abs(sy - feet[1]))
                d.append((sx - feet[0], sy - feet[1]))
                c["feet ok" if e <= 3 else "feet off"] += 1
                if e > 3:
                    bad.append((key, feet, (sx, sy)))
        us, t = lab.get("us"), r["facts"]["tag"]
        k = "tag " + ("none" if us is None and t is None else "missed" if t is None else "extra" if us is None else
                      "ok" if abs(t[0] + t[2] / 2 - us[0]) <= 6 and abs(t[1] - us[1]) <= 6 else "WRONG")
        c[k] += 1
    npos = sum(pos.values())
    print(f"== our place within 3 px of the labelled tag's top middle: {pos['ok']} of {npos} = "
          f"{100 * pos['ok'] / max(1, npos):.1f} % (the plan: >= 95 %) {dict(pos)} off / unread: {pos_bad}")
    nf = c["feet ok"] + c["feet off"] + c["feet unread"]
    print(f"== beside it, against the sprite's base (not the row: it moves with the pose): {c['feet ok']} of {nf} = "
          f"{100 * c['feet ok'] / max(1, nf):.1f} %")
    if d:
        a = np.array(d)
        print("   ours - label px: x p10/50/90", np.percentile(a[:, 0], [10, 50, 90]), "y", np.percentile(a[:, 1], [10, 50, 90]))
    print("   ", dict(c), "off / unread:", bad)


def casts(run: Path, kept: str, delay: float) -> None:
    """The events (tools/perc/track/replay_events.py cache + run) over the kept replay, the recording's keys moved
    `delay` s later (the day's key -> card frame delay: a key's effect is on the frames that much after it was logged).
    Outputs into LAB's sibling events/; nothing is written into the recording or the kept replay."""
    sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
    import dump
    import load
    import replay_events
    import replay_mobs
    cap, kd = run.name, W / "replay" / kept
    meta = json.loads((kd / cap / "meta.json").read_text(encoding="utf-8"))
    G = W / "step4" / cap / "events"
    G.mkdir(parents=True, exist_ok=True)
    real = rec.clip

    def clip(arg, holdout=False, tool=""):
        return rec.Clip(run, kd, meta["map"]) if str(arg) == cap else real(arg, holdout, tool)
    rec.clip = clip
    dump.KEPT = cap
    replay_mobs.OUT = replay_events.OUT = G
    replay_events.corpus_root = lambda: G                # no meter/read_<cap>.pkl there: the replay's own meters
    keys = load.keys
    load.keys = lambda c: [{**k, "t": round(k["t"] + delay, 4)} for k in keys(c)]
    replay_events.cache(cap)
    res = replay_events.run(cap)
    E = res["events"]
    print(f"\n== MP steps (the keys moved {1000 * delay:.1f} ms later)")
    prices = {k: s.mp for k, s in res["rules"].items() if s.mp}
    print("   the skills' prices:", {k: (s.name, s.mp) for k, s in res["rules"].items()})
    by = Counter((e["d"], e["cause"]) for e in E if e["ev"] == "mp" and e["d"] < 0)
    print("   every MP fall by (step, cause):", sorted(by.items()))
    for key, p in prices.items():
        st = [e for e in E if e["ev"] == "mp" and e["d"] == -p]
        c = Counter(e["cause"] for e in st)
        print(f"   {key} ({res['rules'][key].name}, {p} MP): {len(st)} steps of its price, by cause {dict(c)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("sheets", "grade", "casts"))
    ap.add_argument("run", type=Path)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--kept", default="step4")
    ap.add_argument("--delay", type=float, default=0.0887, help="casts: the day's key -> card frame delay, s (p50)")
    a = ap.parse_args()
    if a.what == "sheets":
        sheets(a.run, a.n)
    elif a.what == "grade":
        grade(a.run, a.kept)
    else:
        casts(a.run, a.kept, a.delay)
