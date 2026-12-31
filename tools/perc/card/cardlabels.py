"""By-eye labels of real card frames (PLAN-card-perception question 4).

    python tools/perc/card/cardlabels.py sheets            the frames of PICK -> LAB/<file>_<n>.png (the raw picture: the
                                                           card's frame back as BGR, nothing drawn) + frames.json
    python tools/perc/card/cardlabels.py grade [--kept REPLAY_ROOT]
                                                           LAB/labels.json against the kept replays of carddump.py

labels.json: {"<file>_<n>": {"mobs": [[x, y, type, classes]], "unsure": [[x, y]], "us": [x, y] or null,
"hud": [hp, hp_max, mp, mp_max, exp] (null = not readable), "drops": [[x, y, what]], "players": [[x, y, name]]}}
x, y = screen feet of a mob (the middle of its base, where it stands); us = the top middle of our name tag. Classes as
tools/perc/labels/label.py (none = clear; e effect, p player / us over it, s scenery in front, u UI, f see-through,
d dying, x cut by the screen's edge, h hit).
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import footage  # noqa: E402
from neuro.card.space import Card  # noqa: E402

ROOT = Path(r"F:\dev\maple-corpus\work\card-perception")
LAB = ROOT / "labels"
KEPT = {"card_farm2_a": ("farm2", 4830, 14180, 22), "card_farm2_b": ("farm2", 14520, 21700, 14),
        "card_walk3_1070": ("walk3", 5000, 9400, 8), "card_walk3_1080": ("walk3", 13380, 17000, 6),
        "card_walk3_2010": ("walk3", 27420, 28600, 4), "card_walk3_4070": ("walk3", 43470, 44020, 3),
        "card_walk3_4090": ("walk3", 37320, 42200, 5)}


def picks():
    for kept, (f, a, b, n) in KEPT.items():
        for x in np.linspace(a, b, n).round().astype(int):
            yield kept, f, int(x) // 2 * 2


def sheets():
    LAB.mkdir(parents=True, exist_ok=True)
    c, out = Card(dev="cpu"), []
    for kept, f, n in picks():
        _, K = next(footage.frames(f, n, 1))
        cv2.imwrite(str(LAB / f"{f}_{n}.png"), c.to_bgr(K))
        out.append({"kept": kept, "file": f, "n": n, "picture": f"{f}_{n}.png"})
    (LAB / "frames.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(len(out), "frames ->", LAB)


def grade(root, suffix=""):
    import pickle
    L = json.loads((LAB / "labels.json").read_text(encoding="utf-8"))
    fr = {f"{x['file']}_{x['n']}": x for x in json.loads((LAB / "frames.json").read_text(encoding="utf-8"))}
    rows = {}
    for kept in {x["kept"] for x in fr.values()}:
        d = root / (kept + suffix)
        for p in d.glob("*/rows_*.pkl"):
            for r in pickle.loads(p.read_bytes()):
                rows[(kept, r["n"])] = r
    for who in ("fit", "tracker"):
        tot, ok, kind, dx, dy, false, lines = Counter(), Counter(), 0, [], [], [], []
        for key, lab in L.items():
            x = fr[key]
            r = rows.get((x["kept"], x["n"]))
            if r is None:
                print("no row", key)
                continue
            got = [(m["feet"][0], m["feet"][1], m["type"]) for m in r["facts"]["fit"] or []] if who == "fit" else \
                [(m["sx"], m["sy"], m["mob"]) for m in r.get("shadow") or [] if m["state"] != "dead"
                 and -20 <= m["sx"] < 1386 and 0 <= m["sy"] < 720]
            used = set()
            for mx, my, typ, *cl in lab["mobs"]:
                cls = (cl[0] if cl else "") or "clear"
                best = min(((abs(g[0] - mx) + abs(g[1] - my) + (30 if g[2] != typ else 0), j) for j, g in enumerate(got)
                            if j not in used and abs(g[0] - mx) <= 25 and abs(g[1] - my) <= 25), default=None)
                for c in (["clear"] if cls == "clear" else list(cls)) + ["all", f"type {typ}"]:
                    tot[c] += 1
                    ok[c] += best is not None
                if best is None:
                    lines.append((key, mx, my, typ, cls))
                else:
                    used.add(best[1])
                    g = got[best[1]]
                    kind += g[2] != typ
                    dx.append(g[0] - mx), dy.append(g[1] - my)
            for j, g in enumerate(got):
                if j not in used and not any(abs(g[0] - u[0]) <= 30 and abs(g[1] - u[1]) <= 40 for u in lab.get("unsure") or []):
                    false.append((key, *g))
        print(f"== {who}: " + ", ".join(f"{c} {ok[c]}/{tot[c]}" for c in sorted(tot)), f"| wrong kind {kind} | false {len(false)}")
        if dx:
            print("   feet - label px: x p10/50/90", np.percentile(dx, [10, 50, 90]), "y", np.percentile(dy, [10, 50, 90]))
        print("   missed", lines)
        print("   false", false)
    c, bad = Counter(), defaultdict(list)
    for key, lab in L.items():
        r = rows.get((fr[key]["kept"], fr[key]["n"]))
        if r is None:
            continue
        f = r["facts"]
        us = lab.get("us")
        t = f["tag"]
        k = "us " + ("none" if us is None and t is None else "missed" if t is None else "extra" if us is None else
                     "ok" if abs(t[0] + t[2] / 2 - us[0]) <= 6 and abs(t[1] - us[1]) <= 6 else "WRONG")
        c[k] += 1
        if k in ("us missed", "us WRONG", "us extra"):
            bad[k].append((key, us, t and t[:2]))
        if lab.get("hud"):
            got = [*(f["hp"] or (None, None)), *(f["mp"] or (None, None)), f["exp_points"]]
            for a, b, nm in zip(lab["hud"], got, ("hp", "hp_max", "mp", "mp_max", "exp")):
                k = f"hud {nm} " + ("ok" if a == b else "unread" if b is None else "label none" if a is None else "WRONG")
                c[k] += 1
                if "WRONG" in k or "unread" in k:
                    bad[k].append((key, a, b))
    print("== ", dict(c), dict(bad))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("sheets", "grade"))
    ap.add_argument("--kept", default=str(ROOT / "replay"))
    ap.add_argument("--suffix", default="")
    a = ap.parse_args()
    sheets() if a.what == "sheets" else grade(Path(a.kept), a.suffix)
