"""THE PURPLE TEXT OVER US: every damage number and every MISS the game draws over our character, read off the
recording's lossless video (CPU decode through tools/perc/frames.py; no GPU). A touch by a mob that the game counts
shows one of the two: a number (a hit) or the word MISS (a miss) - the brief's "purple MISS over us".

PIXELS: R > 150, B > 130, G < 90 (the text's fill: sampled on JJ2-close 182.46 (a number, 307 px) and 372.69 (MISS,
1,109 px); our own sprite gives 0-3 such pixels) inside x = our feet's screen x +- 90 px, y = 40-260 px above our
feet (our feet from the kept replay / the run's ticks: map px less the camera).
AN EVENT: the count goes from < LOW to >= HIGH within 2 frames (a text appears; one lasts ~0.75-1.0 s, so two
touches 1.5 s apart give two events). Its SIZE = the largest count in the next 0.3 s (a MISS ~1,000-1,100 px, a
two-digit number ~300 px, three digits ~450). Each event is matched to the hits of damage_hits.py (an HP fall of
the HUD 0-1.0 s after it = a HIT; else a MISS when its size >= MISS_PX, else `other`).

    python tools/brain/damage_hits_purple.py [SOURCE ...]     -> OUT/purple_<SOURCE>.json (+ printed counts)
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "perc"))
import damage_hits_lib as L  # noqa: E402
import frames as fr  # noqa: E402

LOW, HIGH, MISS_PX = 40, 60, 800


def cams(s):
    if L.who(s.name) == "user":
        return s.cp.cam
    out = []
    with open(L.RUNS_DIR / L.BOT[s.name] / "ticks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)["obs"]
            out.append(o.get("cam") or o.get("scene_cam") or (np.nan, np.nan))
    return np.array(out, float)


def scan(name):
    s = L.source(name)
    c = fr.clip(s.cap if L.who(name) == "user" else L.RUNS_DIR / L.BOT[name], tool="damage_hits_purple.py")
    rows = c.frames()
    cam = cams(s)
    counts = []
    for k, (n, nm, t) in enumerate(rows):
        i = s.at(t)
        x, y = s.me[i]
        cm = cam[i]
        if np.isnan(x) or np.isnan(cm[0]):
            counts.append((t, -1))
            continue
        img = c.read(nm)
        if img is None:
            counts.append((t, -1))
            continue
        cx, cy = int(x - cm[0]), int(y - cm[1])
        y0, y1 = max(0, cy - 260), max(0, cy - 40)
        x0, x1 = max(0, cx - 90), min(img.shape[1], cx + 90)
        if y1 <= y0 or x1 <= x0:
            counts.append((t, -1))
            continue
        crop = img[y0:y1, x0:x1]
        b, g, r = crop[..., 0], crop[..., 1], crop[..., 2]
        counts.append((t, int(((r > 150) & (b > 130) & (g < 90)).sum())))
        if k % 20000 == 0:
            print(f"  {name} frame {k}/{len(rows)}", flush=True)
    ev = []
    for k in range(2, len(counts)):
        t, v = counts[k]
        if v >= HIGH and 0 <= counts[k - 2][1] < LOW and 0 <= counts[k - 1][1] < HIGH:
            size = max(cc[1] for cc in counts[k:k + 20] if cc[0] - t <= 0.3)
            ev.append({"t": round(t, 3), "size": size})
    return s, ev, counts


def main():
    names = sys.argv[1:] or list(L.USER) + list(L.BOT)
    import damage_hits
    for nm in names:
        s, ev, counts = scan(nm)
        hits, _, _ = L.hits_of(s)
        ht = [h["t"] for h in hits]
        for e in ev:
            f = next((h for h in ht if 0 <= h - e["t"] <= 1.0), None)
            e["hud_dt"] = None if f is None else round(f - e["t"], 3)
            e["kind"] = "hit" if f is not None else ("miss" if e["size"] >= MISS_PX else "other")
        unmatched = [h for h in ht if not any(0 <= h - e["t"] <= 1.0 for e in ev)]
        p = L.out_path(f"purple_{nm}.json")
        p.write_text(json.dumps({"src": nm, "events": ev, "hits_without_event": unmatched,
                                 "frames_unread": sum(1 for c in counts if c[1] < 0), "frames": len(counts)},
                                indent=1), encoding="utf-8")
        k = {x: sum(1 for e in ev if e["kind"] == x) for x in ("hit", "miss", "other")}
        print(f"{nm}: events {len(ev)} {k}; HUD hits {len(ht)}, without an event {len(unmatched)} -> {p}", flush=True)


if __name__ == "__main__":
    main()
