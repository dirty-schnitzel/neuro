"""By-eye sheets for the damage measurement: for each asked time of a source, a row of crops around us (from the
recording's lossless video, read by tools/perc/frames.py; nothing is unpacked into the bank) with the time against
the asked one, our tracked feet (green cross), the tracked mobs' feet (red: live, orange: hit) and the HUD's HP.

    python tools/brain/damage_hits_look.py SOURCE T [T ...] [--from -0.7] [--to 0.3] [--step 0.05] [--name NAME]
                                                             [--w 300] [--h 200]
    -> OUT/look_<NAME or SOURCE>.png (a new name if it exists)

SOURCE = a damage_hits_lib source (JJ2-close, BZ-REF, bot-2b1 ...). T = a time on the source's clock (a hit's
t_hud or onset). The crop is centred on our tracked feet at T (map px - the camera = screen px).
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "perc"))
import damage_hits_lib as L  # noqa: E402
import frames as fr  # noqa: E402


def cam_of(s, i):
    if L.who(s.name) == "user":
        return s.cp.cam[i]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("t", nargs="+", type=float)
    ap.add_argument("--from", dest="a", type=float, default=-0.7)
    ap.add_argument("--to", dest="b", type=float, default=0.3)
    ap.add_argument("--step", type=float, default=0.05)
    ap.add_argument("--name")
    ap.add_argument("--w", type=int, default=300)
    ap.add_argument("--h", type=int, default=200)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--cols", type=int, default=0, help="wrap a row after this many tiles (0: no wrap)")
    a = ap.parse_args()
    s = L.source(a.src)
    if L.who(a.src) == "user":
        c = fr.clip(s.cap, tool="damage_hits_look.py")
    else:
        c = fr.clip(L.RUNS_DIR / L.BOT[a.src], tool="damage_hits_look.py")
    rows_f = c.frames()
    ft = np.array([r[2] for r in rows_f])
    # the bot's ticks carry the camera; the user's kept replay too (Cap.cam)
    bot_cam = None
    if L.who(a.src) == "bot":
        import json
        bot_cam = []
        with open(c.run / "ticks.jsonl", encoding="utf-8") as fh:
            for line in fh:
                o = json.loads(line)["obs"]
                bot_cam.append(o.get("cam") or o.get("scene_cam") or (np.nan, np.nan))
    rows = []
    offs = np.arange(a.a, a.b + 1e-6, a.step)
    for T in a.t:
        i = s.at(T)
        cam = s.cp.cam[i] if bot_cam is None else np.array(bot_cam[i], float)
        mx, my = s.me[i]
        if np.isnan(mx) or np.isnan(cam[0]):
            k = next((k for k in range(i, max(0, i - 120), -1) if not np.isnan(s.me[k, 0])), i)
            mx, my = s.me[k]
        cx, cy = mx - cam[0], my - cam[1]
        tiles = []
        for o in offs:
            t = T + o
            j = int(np.argmin(np.abs(ft - t)))
            img = c.read(rows_f[j][1])
            if img is None:
                img = np.zeros((768, 1366, 3), np.uint8)
            img = img.copy()
            ii = s.at(rows_f[j][2])
            cm = s.cp.cam[ii] if bot_cam is None else np.array(bot_cam[ii], float)
            if not np.isnan(cm[0]):
                ex, ey = s.me[ii]
                if not np.isnan(ex):
                    p = (int(ex - cm[0]), int(ey - cm[1]))
                    cv2.drawMarker(img, p, (0, 255, 0), cv2.MARKER_CROSS, 10, 1)
                for m in s.mobs[ii]:
                    col = (0, 0, 255) if m[5] == "live" else (0, 165, 255) if m[5] == "hit" else (128, 128, 128)
                    cv2.circle(img, (int(m[2] - cm[0]), int(m[3] - cm[1])), 3, col, -1)
            x0 = int(np.clip(cx - a.w // 2, 0, 1366 - a.w))
            y0 = int(np.clip(cy - a.h * 0.65, 0, 768 - a.h))
            crop = img[y0:y0 + a.h, x0:x0 + a.w].copy()
            cv2.putText(crop, f"{rows_f[j][2] - T:+.3f} hp {s.hp[ii]}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42,
                        (255, 255, 255), 1, cv2.LINE_AA)
            if a.scale != 1.0:
                crop = cv2.resize(crop, None, fx=a.scale, fy=a.scale, interpolation=cv2.INTER_NEAREST)
            tiles.append(crop)
        hh = tiles[0].shape[0]
        label = np.zeros((hh, 110, 3), np.uint8)
        cv2.putText(label, f"{a.src}", (3, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cv2.putText(label, f"t={T:.2f}", (3, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        if a.cols:
            blank = np.zeros_like(tiles[0])
            while len(tiles) % a.cols:
                tiles.append(blank)
            for r0 in range(0, len(tiles), a.cols):
                rows.append(np.hstack([label if r0 == 0 else np.zeros_like(label)] + tiles[r0:r0 + a.cols]))
        else:
            rows.append(np.hstack([label] + tiles))
    sheet = np.vstack(rows)
    p = L.out_path(f"look_{a.name or a.src}.png")
    cv2.imwrite(str(p), sheet)
    print("->", p, sheet.shape)


if __name__ == "__main__":
    main()
