"""THE PURPLE TEXT OVER US: every damage number and every MISS the game draws over our character, read off the
recording's lossless video (CPU decode through tools/perc/frames.py; no GPU). A touch by a mob that the game counts
shows one of the two: a number (a hit) or the word MISS (a miss) - the brief's "purple MISS over us".

PIXELS: R > 150, B > 130, G < 90 (the text's fill: sampled on JJ2-close 182.46 (a number, 307 px) and 372.69 (MISS,
1,109 px); our own sprite gives 0-3 such pixels) inside x = our feet's screen x +- 90 px, y = 40-260 px above our
feet (our feet from the kept replay / the run's ticks: map px less the camera).
AN EVENT: the count goes from < LOW to >= HIGH within 2 read frames (a text appears; one lasts ~0.75-1.0 s, so two
touches 1.5 s apart give two events); unread frames between are passed over if the two read ones are within SKIP_S
(bot-2b1b_2 468.65: a MISS missed behind one unread frame). Its SIZE = the largest count in the next 0.3 s, in the
crop around our feet AT THE EVENT'S FIRST FRAME (the text stays where it was drawn; a crop that follows our feet
leaves it when we jump), a MISS ~1,000-1,100 px, a two-digit number ~300 px, three digits ~450. Its VIOLET = the
same for pixels B > R + 30, B - G > 100, B > 150: the violet top half of a MISS or of a number on us, which keeps it
behind the map's front mist (a MISS there: purple 527-677, violet 677-1,029; D-4 27.30, JJ2-ref 133.05, 691.60,
747.36 by eye) and is never in our own pink critical numbers (violet 0 on all 8 of D-4's). Numbers on us: violet
210-313; a MISS >= 677 (2026-12-19, bot-d4, bot-2b1b_2, JJ2-ref). Each event is matched to the hits of
damage_hits.py (an HP fall of the HUD 0-1.0 s after it = a HIT; else a MISS when its size >= MISS_PX or its violet
>= VIOLET_PX, else `other`). `size_moving` = the old size (the crop following our feet), kept for comparison.

    python tools/brain/damage_hits_purple.py [--out DIR] [SOURCE ...]  -> OUT/purple_<SOURCE>.json (+ printed counts)
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "perc"))
import damage_hits_lib as L  # noqa: E402

LOW, HIGH, MISS_PX = 40, 60, 800
VIOLET_PX = 500              # a MISS's violet top half (see the docstring)
WIN_S = 0.3                  # an event's size: the largest count in this long after its first frame
SKIP_S = 0.12                # an onset looks back over unread frames this far
HALF_W, TOP, BOTTOM = 90, 260, 40


def box(cx, cy, shape):
    """The crop around feet at screen (cx, cy): (y0, y1, x0, x1), or None when it is empty."""
    y0, y1 = max(0, cy - TOP), max(0, cy - BOTTOM)
    x0, x1 = max(0, cx - HALF_W), min(shape[1], cx + HALF_W)
    if y1 <= y0 or x1 <= x0:
        return None
    return y0, y1, x0, x1


def text_counts(img, cx, cy):
    """(purple, violet) pixel counts of the crop around feet at screen (cx, cy); None when the crop is empty."""
    bx = box(int(cx), int(cy), img.shape)
    if bx is None:
        return None
    y0, y1, x0, x1 = bx
    crop = img[y0:y1, x0:x1].astype(np.int16)
    b, g, r = crop[..., 0], crop[..., 1], crop[..., 2]
    purple = int(((r > 150) & (b > 130) & (g < 90)).sum())
    violet = int(((b > r + 30) & (b - g > 100) & (b > 150)).sum())
    return purple, violet


def onset_at(counts, k):
    """Whether a text appears at frame k of counts [(t, count)] (count -1 = unread): the count >= HIGH, the last
    read frame before < HIGH and the one before that < LOW, both within SKIP_S (unread frames between are passed
    over; a longer blind stretch gives no onset)."""
    t, v = counts[k]
    if v < HIGH:
        return False
    prev = []
    j = k - 1
    while j >= 0 and len(prev) < 2 and t - counts[j][0] <= SKIP_S:
        if counts[j][1] >= 0:
            prev.append(counts[j][1])
        j -= 1
    return len(prev) == 2 and prev[0] < HIGH and prev[1] < LOW


def size_window(frames, anchor):
    """An event's (size, violet): the largest counts over frames [(img, cam, feet)] (map px; the event's first frame
    first, WIN_S long) in the crop around `anchor` = our feet (map px) at the event's first frame. The text stays
    where it was drawn: a crop that followed our feet would leave it when we jump or step away."""
    size = violet = 0
    for img, cam, feet in frames:
        c = text_counts(img, anchor[0] - cam[0], anchor[1] - cam[1])
        if c is not None:
            size, violet = max(size, c[0]), max(violet, c[1])
    return size, violet


def kind_of(size, violet, hud_dt):
    """hit (an HP fall of the HUD 0-1 s after), else miss (a MISS's size, or its violet top half), else other."""
    if hud_dt is not None:
        return "hit"
    return "miss" if size >= MISS_PX or violet >= VIOLET_PX else "other"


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
    import frames as fr
    s = L.source(name)
    c = fr.clip(s.cap if L.who(name) == "user" else L.RUNS_DIR / L.BOT[name], tool="damage_hits_purple.py")
    rows = c.frames()
    cam = cams(s)
    counts, ev, open_ev = [], [], []

    def close(e):
        size, violet = size_window(e["frames"], e["anchor"])
        ev.append({"t": round(e["t"], 3), "size": size, "size_moving": e["moving"], "violet": violet})

    for k, (n, nm, t) in enumerate(rows):
        for e in [e for e in open_ev if t - e["t"] > WIN_S]:
            open_ev.remove(e)
            close(e)
        i = s.at(t)
        x, y = s.me[i]
        cm = cam[i]
        img = None if np.isnan(x) or np.isnan(cm[0]) else c.read(nm)
        cc = None if img is None else text_counts(img, x - cm[0], y - cm[1])
        counts.append((t, -1 if cc is None else cc[0]))
        if cc is not None:
            if onset_at(counts, k):
                open_ev.append({"t": t, "anchor": (float(x), float(y)), "frames": [], "moving": 0})
            for e in open_ev:
                e["frames"].append((img, (float(cm[0]), float(cm[1])), (float(x), float(y))))
                e["moving"] = max(e["moving"], cc[0])
        if k % 20000 == 0:
            print(f"  {name} frame {k}/{len(rows)}", flush=True)
    for e in open_ev:
        close(e)
    return s, ev, counts


def main():
    args = sys.argv[1:]
    if "--out" in args:
        j = args.index("--out")
        L.OUT = Path(args[j + 1])
        del args[j:j + 2]
    names = args or list(L.USER) + list(L.BOT)
    import damage_hits  # noqa: F401
    for nm in names:
        s, ev, counts = scan(nm)
        hits, _, _ = L.hits_of(s)
        ht = [h["t"] for h in hits]
        for e in ev:
            f = next((h for h in ht if 0 <= h - e["t"] <= 1.0), None)
            e["hud_dt"] = None if f is None else round(f - e["t"], 3)
            e["kind"] = kind_of(e["size"], e["violet"], e["hud_dt"])
        unmatched = [h for h in ht if not any(0 <= h - e["t"] <= 1.0 for e in ev)]
        p = L.out_path(f"purple_{nm}.json")
        p.write_text(json.dumps({"src": nm, "events": ev, "hits_without_event": unmatched,
                                 "frames_unread": sum(1 for c in counts if c[1] < 0), "frames": len(counts)},
                                indent=1), encoding="utf-8")
        k = {x: sum(1 for e in ev if e["kind"] == x) for x in ("hit", "miss", "other")}
        print(f"{nm}: events {len(ev)} {k}; HUD hits {len(ht)}, without an event {len(unmatched)} -> {p}", flush=True)


if __name__ == "__main__":
    main()
