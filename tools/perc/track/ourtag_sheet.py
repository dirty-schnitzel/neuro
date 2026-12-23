"""Picture sheets of the tag-list sightings ourtag_check.py graded (its --out DIR), one picture per hole of our tag.

    python tools/perc/track/ourtag_sheet.py DIR OUT K1:wrong:wider K2:wrong:piece K4:right:wider ... [--most 24]
        a group = capture : right | wrong : wider | same | piece | any (the box against our own tag's width)

Red = the tag-list box that was taken, blue = our tag where the body model has it, green = every other tag box of the
frame. The text: seconds into the capture, the box's w x h, its error in px (x, y), the time since our last exact tag.
"""
import argparse
import ctypes
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CW, CH, COLS = 330, 230, 6


def group(d, g):
    import numpy as np
    _, lab, kind = g.split(":")
    ow, out, last = d["ours"][0], [], None
    for c in d["cases"]:
        dw = c["raw"][2] - ow
        k = "same" if abs(dw) <= 1 else "piece" if dw < 0 else "wider"
        if (c["off"] <= 10) != (lab == "right") or kind not in (k, "any"):
            continue
        hole = round(c["t"] - c["u"], 2)
        if hole != last:                                 # the first of each hole
            out.append(c)
            last = hole
    return out, np.linspace(0, len(out) - 1, min(len(out), 10 ** 6)).astype(int)


def one(dir_, out, g, most):
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()), 0x40)
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(ROOT / "tools" / "perc"), str(ROOT)]
    import cv2
    import numpy as np
    import frames as rec
    s = g.split(":")[0]
    d = pickle.loads((Path(dir_) / f"{s}.pkl").read_bytes())
    cs, _ = group(d, g)
    n = len(cs)
    cs = [cs[int(i)] for i in np.unique(np.linspace(0, n - 1, min(n, most)).astype(int))] if n else []
    run = rec.clip(d["cap"], False, "ourtag_sheet", card=True).run
    tiles = []
    for c in cs:
        im = rec.picture(run, c["frame"]).copy()
        for q in d["rows"][c["i"]][4] or []:
            cv2.rectangle(im, (int(q[0]) - 1, int(q[1]) - 1), (int(q[0] + q[2]), int(q[1] + q[3])), (0, 200, 0), 1)
        ow, oh = d["ours"]
        mx, my = c["model"][0] - c["C"][0] - ow / 2, c["model"][1] - c["C"][1] + 1
        cv2.rectangle(im, (int(mx) - 1, int(my) - 1), (int(mx + ow), int(my + oh)), (255, 120, 0), 1)
        x, y, w, h = c["raw"]
        cv2.rectangle(im, (x - 2, y - 2), (x + w + 1, y + h + 1), (0, 0, 255), 1)
        X = int(min(max((x + w / 2 + mx + ow / 2) / 2 - CW / 2, 0), im.shape[1] - CW))
        Y = int(min(max((y + my) / 2 - CH * 0.6, 0), im.shape[0] - CH))
        tile = im[Y:Y + CH, X:X + CW].copy()
        for th, col in ((3, (0, 0, 0)), (1, (255, 255, 255))):
            cv2.putText(tile, f"{c['t']:.1f}s {w}x{h} off {c['d'][0]:.0f},{c['d'][1]:.0f} {c['u']:.2f}s", (4, 14), 0, .45,
                        col, th, cv2.LINE_AA)
        tiles.append(cv2.copyMakeBorder(tile, 0, 3, 0, 3, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    while tiles and len(tiles) % COLS:
        tiles.append(np.zeros_like(tiles[0]))
    f = Path(out) / (g.replace(":", "_") + ".png")
    if tiles:
        Path(out).mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(f), np.vstack([np.hstack(tiles[i:i + COLS]) for i in range(0, len(tiles), COLS)]))
    print(f"{g}: {n} holes, {len(cs)} drawn -> {f}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dir")
    p.add_argument("out")
    p.add_argument("groups", nargs="+")
    p.add_argument("--most", type=int, default=24)
    p.add_argument("--one", action="store_true")
    a = p.parse_args()
    if a.one:
        return one(a.dir, a.out, a.groups[0], a.most)
    todo, live = list(a.groups), []
    while todo or live:
        while todo and len(live) < 4:
            live.append(subprocess.Popen([sys.executable, __file__, a.dir, a.out, todo.pop(0), "--one", "--most",
                                          str(a.most)], cwd=ROOT))
        live.pop(0).wait()


if __name__ == "__main__":
    main()
