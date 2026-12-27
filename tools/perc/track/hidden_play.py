"""The hidden name tag on any card recording, as the live program sees it: its own camera, tag reader and minimap, 30 looks a second (no kept
replay needed; the mobs' fit, drops, meters, the HUD and the Lie Detector are off).

    python tools/perc/track/hidden_play.py 20261226_233327_card#0 [--looks K3] [--out FILE.pkl]
        --looks: what we look like is known already (hidden_blind.py --learn); else from nothing
        -> every stretch without our place of 0.2 s or more, and how the others were answered; FILE: a row a look (frame, t, how, our tag, C, dot, last)"""
import argparse
import json
import pickle
from collections import Counter

import numpy as np

import hidden_cache as H
import hidden_replay as P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("capture")
    ap.add_argument("--looks")
    ap.add_argument("--out")
    ap.add_argument("--who", default="Beeperz")
    a = ap.parse_args()
    import cardperc
    import frames as rec
    import torch
    torch.set_num_threads(1)
    cl = rec.clip(a.capture, False, "hidden_play", card=True)
    at = json.loads(open(cl.run / "frames.jsonl", encoding="utf-8").readline())["at"]
    per = cardperc.build(cl.map_id, at[0] & 1, np.load(H.ROOT / "profiles" / f"{a.who}_tag.npy"), drops=False)
    per.lie_detector = per.meters = per.drops = per.mob_tracker = None
    per._read_hud = lambda frame, cursor: (None, None, None, None, {})
    per._fit_mobs = lambda *x, **k: []
    per._find_tags = lambda frame, minimap: []
    if a.looks:
        import hidden_blind
        per.ourselves = hidden_blind.known(per.ourselves, H.OUT / "looks" / f"{a.looks}.pkl")
    out = []
    for i, name, t in cl.frames(every=2):
        o = per.observe(rec.read(cl.run, name), t)
        if per.ourselves is not None and per.ourselves.job is not None:
            per.ourselves.job.result()
        f = per.facts
        z = f.tag or f.tag_part
        how = "no camera" if f.scene_cam is None else "read" if f.tag else z[5] if z else "none"
        out.append((name, t, how, z, f.scene_cam, o.map_pos, dict(per.ourselves.last or {}) if not f.tag else None))
    if a.out:
        with open(a.out, "wb") as fh:
            pickle.dump(out, fh)
    n = len(out)
    miss = [q for q in out if q[2] != "read"]
    print(f"{a.capture}: {n} looks, {dict(Counter(q[2] for q in out))}; known {sum(q[3] is not None for q in out) / n:.3f}, of the {len(miss)} not read whole "
          f"{sum(q[3] is not None for q in miss) / max(1, len(miss)):.3f}; {len(per.ourselves.pictures.all)} pictures, {sum(p.good for p in per.ourselves.pictures.all)} good")
    i = 0
    while i < n:
        j = i
        while j < n and out[j][3] is None:
            j += 1
        if j - i >= 6:
            p = next((q for q in reversed(out[:i]) if q[3]), None)
            print(f"  {out[i][1] - out[0][1]:6.2f} s: unknown for {(j - i) / 30:5.2f} s; before at "
                  f"{(round(p[3][0] + p[3][2] / 2 + p[4][0]), round(p[3][1] + p[4][1])) if p else None}, dot {out[i][5]} -> {out[min(j, n - 1)][5]}")
        i = max(j, i + 1)


if __name__ == "__main__":
    H.idle()
    main()
