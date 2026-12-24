"""Rest brief, part S: one picture a capture map with the rule drawn on it.

    python tools/brain/rest_s_maps.py     -> rest/s/map_<name>.png
Ropes: green = safe, orange = only a hop reaches it, red = walked / flown through (feet heights). Floors: green = a safe spot for standing;
red line = mobs live or can come there; grey = none come there but no safe spot. Blue dots = where the user hung or stood in the rests of 10 s or more.
"""
import cv2

from rest_s_lib import OUT, SCENE, json, load, np
from rest_s_rule import Rule

for name, caps in (("K1", ("K1", "REF")), ("K2", ("K2",)), ("K3", ("K3", "M3")), ("K4", ("K4", "M1", "M2")), ("N5", ("N5",)), ("JJ2", ("JJ2",))):
    m = load(name)["map"]
    R = Rule(m, edges=True)
    sc = json.loads((SCENE / str(m) / "scene.json").read_text(encoding="utf-8"))
    im = (cv2.imread(str(SCENE / str(m) / "scene.png")) * 0.55).astype(np.uint8)
    P = lambda x, y: (int(x - sc["x0"]), int(y - sc["y0"]))  # noqa: E731
    for r in R.spots:
        lx, ly = R.line[r["floor"]]
        on = R.on.get(r["floor"])
        cv2.polylines(im, [np.array([P(a, b) for a, b in zip(lx, ly)], np.int32)], False, (60, 60, 230) if on else (170, 170, 170), 3)
        for a, b in r["safe"]:
            xs = np.arange(a, b + 1, 5)
            cv2.polylines(im, [np.array([P(x, R.y(r["floor"], x)) for x in xs], np.int32)], False, (60, 255, 60), 9)
    for r in R.ropes:
        cv2.line(im, P(r["x"], r["top"]), P(r["x"], r["foot"]), (40, 40, 255), 7)
        for k, c in (("hop", (0, 160, 255)), ("safe", (60, 255, 60))):
            for a, b in r[k]:
                cv2.line(im, P(r["x"], a), P(r["x"], b), c, 11)
        cv2.putText(im, str(r["rope"]), (P(r["x"], 0)[0] + 12, P(0, (r["top"] + r["foot"]) / 2)[1]), 0, 0.9, (255, 255, 255), 2)
    for c in caps:
        d = load(c)
        for a, b, _ in d["rests"]:
            i, j = np.searchsorted(d["T"], a), np.searchsorted(d["T"], b)
            ok = np.isfinite(d["x"][i:j])
            if b - a >= 10 and ok.any():
                cv2.circle(im, P(np.median(d["x"][i:j][ok]) - 16, np.median(d["y"][i:j][ok])), 9, (255, 180, 0), -1)
    for k, x, y in zip(R.g.spawn_kind, R.g.spawn_x, R.g.spawn_sy):
        cv2.circle(im, P(x, y), 4, (255, 0, 255), -1)
    cv2.putText(im, f"{R.g.name}: {R.verdict_hop()}", (30, 60), 0, 1.8, (0, 255, 255), 3)
    s = 2000 / im.shape[1]
    cv2.imwrite(str(OUT / f"map_{name}.png"), cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
    print(name, R.g.name, R.verdict_hop(), [(r["floor"], r["safe"]) for r in R.spots if r["safe"]], flush=True)
