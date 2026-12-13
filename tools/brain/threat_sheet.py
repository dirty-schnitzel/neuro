"""The picture sheet of the hits on us (threat measurement, question 2): up to 12 of the user's hits and every hit of
the bot's two step-2 runs, each panel the real frame at the touch (the frame where the toucher's gap was smallest,
threat_hits.py), cropped around us, labelled with its numbers. The user's frames come from the bank's video (through
the kept replay's frame names), the bot's from the run's own frames\\ (JPEG, every 3rd tick: the nearest one).
Green cross = our feet; red box = the toucher's body box (its kind's first stand box).

    python tools/brain/threat_sheet.py     -> F:/dev/maple-corpus/work/utility-plan/threat/hits_sheet_user.png, _bot.png
"""
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "perc"))
import threat_lib as tl  # noqa: E402
import replay_brain as rb  # noqa: E402
import frames as fr  # noqa: E402
from neuro.config import CORPUS  # noqa: E402

W, H = 520, 300
PICK = {"JJ2:1": 2, "JJ2:3": 3, "BK": 1, "REF:6": 2, "REF:5": 1, "M1": 1, "M3": 1, "M2": 1}


def user_frame(spec, t):
    name = spec.partition(":")[0]
    cp = rb.cap_of(name)
    i = cp.at(t)
    tdir = Path(CORPUS) / "work" / cp.cap / cp.kept
    for f in sorted(tdir.glob("rows_*.pkl")):
        rows = pickle.load(open(f, "rb"))
        if rows[0]["t"] <= cp.T[i] <= rows[-1]["t"]:
            r = min(rows, key=lambda r_: abs(r_["t"] - cp.T[i]))
            img = fr.read(cp.dir, r["frame"])
            return img, r.get("cam") or tuple(cp.cam[i]), r["frame"]
    return None, None, None


def bot_frame(run, t):
    tk = pickle.load(open(tl.RUNS[run] / "analyst" / "ticks.pkl", "rb"))
    cand = [x for x in tk if x.get("frame") and (tl.RUNS[run] / "frames" / x["frame"]).exists()]
    x = min(cand, key=lambda x_: abs(x_["t"] - t))
    return cv2.imread(str(tl.RUNS[run] / "frames" / x["frame"])), x.get("cam"), x["frame"], x


def panel(img, cam, me_map, tc, geo_box, lines):
    out = np.full((H + 18 * len(lines) + 6, W, 3), 30, np.uint8)
    if img is not None and cam is not None and me_map is not None and not np.isnan(me_map[0]):
        sx, sy = int(me_map[0] - cam[0]), int(me_map[1] - cam[1])
        x0, y0 = max(0, min(img.shape[1] - W, sx - W // 2)), max(0, min(img.shape[0] - H, sy - H + 60))
        crop = img[y0:y0 + H, x0:x0 + W].copy()
        cv2.drawMarker(crop, (sx - x0, sy - y0), (0, 255, 0), cv2.MARKER_CROSS, 22, 2)
        if tc is not None:
            mx, my = int(tc["x"] - cam[0]) - x0, int(tc["y"] - cam[1]) - y0
            lt, rbx = geo_box
            cv2.rectangle(crop, (mx + int(lt), my - 50), (mx + int(rbx), my), (0, 0, 255), 2)
        out[:crop.shape[0], :crop.shape[1]] = crop
    for k, s in enumerate(lines):
        cv2.putText(out, s, (4, H + 16 + 18 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    return out


def label(spec, c):
    tc = c.get("toucher") or {}
    lc, lk = c.get("last_cast") or {}, c.get("last_key") or {}
    nc = c.get("next_cast") or {}
    return [f"{spec} t {c['t']:.2f}  -{c['size']} HP ({100 * c['share']:.1f} %)  {tc.get('name')} gap {tc.get('gap')} dy {tc.get('dy')}",
            f"{c.get('side')}, {c.get('place')}; target of last cast {c.get('was_target_last_3s')}, shot before {c.get('shot_at_before')}",
            f"last key {lk.get('role')} {lk.get('dt')} s; last cast {lc.get('kind')} {lc.get('dt')} s before",
            f"gap 1 s before {c.get('gap_1s_before')}; mob toward us {c.get('mob_speed_toward_1s')} px/s, we {c.get('our_speed_toward_1s')}",
            f"knock {c.get('knock_px_away')} px; next cast {nc.get('kind')} {nc.get('side')} +{nc.get('dt')} s"]


def grid(panels, path):
    if not panels:
        return
    ph = max(p.shape[0] for p in panels)
    panels = [np.vstack([p, np.full((ph - p.shape[0], W, 3), 30, np.uint8)]) for p in panels]
    cols = 3
    rows_ = [np.hstack(panels[k:k + cols] + [np.full((ph, W, 3), 0, np.uint8)] * (cols - len(panels[k:k + cols])))
             for k in range(0, len(panels), cols)]
    cv2.imwrite(str(path), np.vstack(rows_))
    print("->", path)


def main():
    rows = json.loads((tl.OUT / "hits.json").read_text(encoding="utf-8"))
    up, bp = [], []
    for r in rows:
        hits = [c for c in r["ctx"] if c.get("toucher")]
        if r["group"] == "bot":
            reg = rb.registry_of(rb.cap_of("JJ2"))
            geo = tl.Geo(rb.cap_of("JJ2"), reg)
            for c in hits:
                img, cam, name, x = bot_frame(r["spec"], c["toucher"]["t"])
                tc = next((m for m in (x.get("mobs") or []) if m["id"] == c["toucher"]["id"]), None)
                bp.append(panel(img, cam, x.get("me_map"), tc, geo.box.get(c["toucher"]["kind"], (-20, 20)),
                                [f"{r['spec']} frame {name}"] + label(r["spec"], c)))
            continue
        n = PICK.get(r["spec"], 0)
        if not n:
            continue
        cp = rb.cap_of(r["spec"].partition(":")[0])
        geo = tl.Geo(cp)
        for c in hits[:n]:
            img, cam, name = user_frame(r["spec"], c["toucher"]["t"])
            i = cp.at(c["toucher"]["t"])
            m = next((m for m in cp.mobs[i] if m[0] == c["toucher"]["id"]), None)
            tc = None if m is None else {"x": m[2], "y": m[3]}
            up.append(panel(img, cam, cp.me[i], tc, geo.box.get(c["toucher"]["kind"], (-20, 20)),
                            [f"{r['spec']} frame {name}"] + label(r["spec"], c)))
    grid(up[:12], tl.OUT / "hits_sheet_user.png")
    grid(bp[:12], tl.OUT / "hits_sheet_bot.png")


if __name__ == "__main__":
    main()
