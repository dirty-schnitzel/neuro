"""PLAN-utility 2b-1, Q6: THE BOT'S CLOSE CASTS - every cast of four live runs on Perion Street Corner with a mob within
150 px, its geometry at the release (close_casts.py's definitions), the tracker's reaction, the MP step and - where
frames were kept (every 3rd tick, JPG) - the drawn numbers (close_look.py --run). No GPU.

    python tools/brain/close_look.py --run C:/Users/Yoav/dev/neuro/runs/v2/RUN     (once per run with frames)
    python tools/brain/close_bot.py                    -> OUT/bot_casts.json (one row a bot cast), a table printed

RUNS: utility_step2 (no track logged: world.py's mobs and our me_map), utility_step2b, utility_step2a,
20261213_013450_1 (no frames kept). THE CASTS and their KINDS are the run-analyst's (each run's analyst/casts.json:
the cast's t = its space key-down, a held re-cast at its MP step); kinds folded to: ground / held / jump in place /
jump moving / jump backward / chord (step 2a's chord sent attack key first, `what` jump_shot with the attack first).
Facing f = the analyst's side of the cast. THE RELEASE = t + LAG (0.125 s, as for the recording).
A MOB WITHIN 150 px: the target's |edge gap| <= 150 at the release (target = the nearest by |edge gap| with its feet
-160..+200 px from ours, live / hit / tentative).
MP STEP: the HUD's MP falls 7..9 within 0.45 s after t (obs.mp_now).
THE TRACKER'S REACTION: any mob's state turning into hit or dying 0.2-1.2 s after t (TRACK: the logged tracker's mobs;
step 2: world.py's) - on the target / on any mob.
THE FRAMES (runs with frames): a red number line born over the target's head (its bottom 30-110 px above the mob's top:
the 10-a-second frames see a line up to 0.1 s after its birth, risen up to ~5 px) 0.25-1.1 s after t.
THE CLASSES of a close cast with no reaction on any mob (Q6), in this order:
  punch         no MP step and a number in the frames
  no_cast       no MP step and no number (a press swallowed, or no frames)
  behind        the target's centre behind us (cx < 0): the star went the other way
  zone_jump     a jump-shot whose target is in the recording's no-hit zone for jump-shots (ZONE_JUMP: close_tables.py)
  zone_ground   a ground / held cast at a target in the ground no-hit zone (ZONE_GROUND)
  tracker_miss  frames show a number on the target (the tracker saw no reaction)
  unknown       none of these
"""
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402

RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
NAMES = ("utility_step2", "utility_step2b", "utility_step2a", "20261213_013450_1")
LAG, OUR_HALF, STAR_H = 0.125, 15.0, 30.0
LIVE = ("live", "hit", "tentative")
KIND_NAMES = {6: "Stump", 11: "Dark Stump", 5: "Red Snail", 2: "Snail", 3: "Blue Snail"}
# the recording's no-hit zones (close_tables.py, Q3): filled in from its numbers - a jump-shot at a mob whose body
# overlaps ours or whose near edge is within ZONE_JUMP px in front; a ground / held cast at an overlapping mob
ZONE_JUMP = 30.0     # Q3: jump-shots at 0-30 px edge gap or overlapping: 39 hit / 54 over in the recording
ZONE_GROUND = 0.0    # Q2: a ground cast at an overlapping mob punches (centre >= -11) or throws away (behind)


class Ticks:
    def __init__(self, d):
        T, me, place, cam, mp, mobs, frame = [], [], [], [], [], [], []
        with open(d / "ticks.jsonl", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                o, tm = r["obs"], r["timings"]
                T.append(o["t"])
                tr = tm.get("track")
                us = tr.get("us") if tr else None
                if us and us[0] is not None:
                    me.append((us[0], us[1])), place.append(us[2])
                else:
                    mm = o.get("me_map")
                    me.append(tuple(mm) if mm else (np.nan, np.nan)), place.append(None)
                c = o.get("cam") or o.get("scene_cam")
                cam.append(tuple(c) if c else (np.nan, np.nan))
                mp.append(o.get("mp_now"))
                if tr and tr.get("mobs") is not None:
                    mobs.append([(m[0], m[1], m[2], m[3], m[5]) for m in tr["mobs"] if m[6]])
                else:
                    mobs.append([(m["id"], m["mob"], m["x"], m["y"], m["state"]) for m in o.get("mobs") or []])
                frame.append(r.get("frame"))
        self.T, self.me, self.cam = np.array(T), np.array(me, float), np.array(cam, float)
        self.place, self.mp, self.mobs, self.frame = place, mp, mobs, frame
        self.n = len(T)

    def at(self, t):
        return max(0, min(self.n - 1, int(np.searchsorted(self.T, t, side="right")) - 1))

    def mp_step(self, t, win=0.45):
        i0 = self.at(t - 0.02)
        v0 = self.mp[i0]
        if v0 is None:
            return None
        j = i0
        while j + 1 < self.n and self.T[j + 1] <= t + win:
            j += 1
            if self.mp[j] is not None and self.mp[j] < v0:
                return v0 - self.mp[j], round(float(self.T[j] - t), 3)
        return None


def fold(c, jd):
    """The kind from the keys: held (the analyst's) / a jump key-down 0.35 s before .. at the attack's: the analyst's
    jump kind / a jump key-down up to 0.30 s AFTER it: chord (attack first) / none: ground."""
    k = (c.get("kind") or "").lower()
    t = float(c["t"])
    if "hold" in k or "held" in k or c.get("what") == "held_shot":
        return "held"
    j = [x - t for x in jd if -0.35 <= x - t <= 0.30]
    if not j:
        return "ground"
    if min(j, key=abs) > 0:
        return "chord"
    if "back" in k:
        return "jump backward"
    if "place" in k:
        return "jump in place"
    if "moving" in k:
        return "jump moving"
    return k or "?"


def geometry(tk, reg, t, f):
    i = tk.at(t)
    x, y = tk.me[i]
    if np.isnan(x):
        return None, []
    ms = []
    for m in tk.mobs[i]:
        if m[4] not in LIVE:
            continue
        b = L.body(reg, m[1])
        lo, hi = sorted(((m[2] + b[0] - x) * f, (m[2] + b[2] - x) * f))
        g = lo if lo > 0 else hi if hi < 0 else 0.0
        ov = max(0.0, min(m[2] + b[2], x + OUR_HALF) - max(m[2] + b[0], x - OUR_HALF))
        ms.append({"id": m[0], "kind": KIND_NAMES.get(m[1], str(m[1])), "kid": m[1], "x": m[2], "y": m[3],
                   "cx": round((m[2] - x) * f, 1), "gap": round(g, 1), "overlap": round(ov, 1),
                   "feet_dy": round(m[3] - y, 1), "top_up": round(y - (m[3] + b[1]), 1),
                   "star_over": round((m[3] + b[1]) - (y - STAR_H), 1)})
    ms.sort(key=lambda z: abs(z["gap"]))
    return (float(x), float(y)), ms


def reactions(tk, t, ids=None):
    """Mobs turning into hit / dying 0.2-1.2 s after t: {id: first t}."""
    out = {}
    i0, i1 = tk.at(t + 0.2), tk.at(t + 1.2)
    prev = {m[0]: m[4] for m in tk.mobs[max(0, i0 - 1)]}
    for i in range(i0, i1 + 1):
        for m in tk.mobs[i]:
            if m[4] in ("hit", "dying") and prev.get(m[0]) not in ("hit", "dying") and m[0] not in out:
                out[m[0]] = round(float(tk.T[i] - t), 3)
        prev = {m[0]: m[4] for m in tk.mobs[i]}
    return out


def numbers(lines, tk, reg, t, tgt):
    """Red number lines born over the target's head 0.25-1.1 s after t (the module's text) -> [dt]."""
    if lines is None or tgt is None:
        return None
    out = []
    seen_before = []
    for n, tt, ls in lines:
        if not t - 0.3 <= tt <= t + 1.1:
            continue
        i = tk.at(tt)
        m = next((m for m in tk.mobs[i] if m[0] == tgt["id"]), None)
        if m is None or np.isnan(tk.cam[i, 0]):
            continue
        b = L.body(reg, m[1])
        sx, top = m[2] - tk.cam[i, 0], m[3] + b[1] - tk.cam[i, 1]
        for l in ls or []:
            if l[0] != "red" or l[3] - l[1] > 60:
                continue
            cx, rel = (l[1] + l[3]) / 2, l[4] - top
            if abs(cx - sx) <= 50 and -110 <= rel <= -30:
                if tt < t + 0.25:
                    seen_before.append((cx, l[2]))
                elif not any(abs(cx - a) < 12 and abs(l[2] - b_) < 25 for a, b_ in seen_before):
                    out.append(round(tt - t, 3))
    return sorted(set(out))


def main():
    L.patch()
    reg = L.registry()
    rows, table = [], defaultdict(Counter)
    for name in NAMES:
        d = RUNS / name
        tk = Ticks(d)
        cj = json.loads((d / "analyst" / "casts.json").read_text(encoding="utf-8"))
        casts = cj["casts"] if isinstance(cj, dict) else cj
        lp = L.OUT / f"{name}_lines.pkl"
        lines = pickle.loads(lp.read_bytes()) if lp.exists() else None
        jd = [e["t"] for e in map(json.loads, open(d / "keys.jsonl", encoding="utf-8"))
              if e["key"] == "shift" and e["down"]]
        for c in casts:
            t = float(c["t"])
            f = int(c.get("side") or c.get("key_side") or 0) or 1
            kind = fold(c, jd)
            us, ms = geometry(tk, reg, t + LAG, f)
            cand = [m for m in ms if -160 <= m["feet_dy"] <= 200]
            tgt = cand[0] if cand else None
            if tgt is None or abs(tgt["gap"]) > 150:
                continue
            st = tk.mp_step(t)
            mp_cast = bool(st and 7 <= st[0] <= 9)
            rx = reactions(tk, t)
            nums = numbers(lines, tk, reg, t, tgt)
            r = {"run": name, "t": round(t, 3), "kind": kind, "f": f, "us": us, "target": tgt, "mobs": ms[:3],
                 "mp_step": list(st) if st else None, "mp_cast": mp_cast, "react_any": rx,
                 "react_target": rx.get(tgt["id"]), "frames": lines is not None, "numbers": nums,
                 "analyst": {k: c.get(k) for k in ("kind", "react", "reacted", "target_reacted", "late", "what")
                             if k in c}}
            r["reacted"] = bool(rx)
            if not rx:
                jump = kind.startswith("jump")
                if not mp_cast:
                    cls = "punch" if nums else "no_cast"
                elif tgt["cx"] < 0:
                    cls = "behind"
                elif jump and (tgt["overlap"] > 0 or tgt["gap"] <= ZONE_JUMP):
                    cls = "zone_jump"
                elif not jump and tgt["overlap"] > 0 and tgt["gap"] <= ZONE_GROUND:
                    cls = "zone_ground"
                elif nums:
                    cls = "tracker_miss"
                else:
                    cls = "unknown"
                r["class"] = cls
                table[name][cls] += 1
            table[name]["close casts"] += 1
            table[name]["reacted"] += bool(rx)
            rows.append(r)
    (L.OUT / "bot_casts.json").write_text(json.dumps({"lag": LAG, "zone_jump": ZONE_JUMP, "zone_ground": ZONE_GROUND,
                                                      "casts": rows}, indent=1, default=float), encoding="utf-8")
    for name in NAMES:
        print(name, dict(table[name]))


if __name__ == "__main__" and len(sys.argv) == 1:
    main()


def sheet(n_per=4, seed=3):
    """python tools/brain/close_bot.py sheet -> OUT/sheet_bot_noreact.png: no-reaction close casts of the runs with
    frames, up to n_per a class, each: the kept frame nearest the release and the one nearest +0.55 s, the target's
    body (red) and ours (cyan), the class and geometry written on it."""
    import random
    import cv2
    L.patch()
    reg = L.registry()
    rows = json.loads((L.OUT / "bot_casts.json").read_text(encoding="utf-8"))["casts"]
    rnd = random.Random(seed)
    panels = []
    for cls in ("behind", "zone_jump", "unknown", "tracker_miss", "punch", "no_cast"):
        rs = [r for r in rows if r.get("class") == cls and r["frames"]]
        for r in sorted(rnd.sample(rs, min(n_per, len(rs))), key=lambda z: (z["run"], z["t"])):
            d = RUNS / r["run"]
            tk = Ticks(d)
            pair = []
            for off in (LAG, 0.55):
                i = tk.at(r["t"] + off)
                k = min((j for j in range(max(0, i - 4), min(tk.n, i + 5)) if tk.frame[j]),
                        key=lambda j: abs(tk.T[j] - r["t"] - off), default=None)
                if k is None:
                    continue
                img = cv2.imread(str(d / "frames" / tk.frame[k]))
                cx, cy = tk.cam[k]
                ux, uy = tk.me[k]
                g = r["target"]
                m = next((m for m in tk.mobs[k] if m[0] == g["id"]), None)
                if m is not None:
                    b = L.body(reg, m[1])
                    cv2.rectangle(img, (int(m[2] + b[0] - cx), int(m[3] + b[1] - cy)),
                                  (int(m[2] + b[2] - cx), int(m[3] - cy)), (0, 0, 255), 1)
                if not np.isnan(ux):
                    cv2.rectangle(img, (int(ux - cx - 15), int(uy - cy - 60)), (int(ux - cx + 15), int(uy - cy)),
                                  (255, 255, 0), 1)
                x0 = int(np.clip(ux - cx - 180, 0, 1366 - 360)) if not np.isnan(ux) else 500
                y0 = int(np.clip(uy - cy - 180, 0, 700 - 250)) if not np.isnan(uy) else 300
                c = img[y0:y0 + 250, x0:x0 + 360].copy()
                cv2.rectangle(c, (0, 0), (360, 30), (0, 0, 0), -1)
                cv2.putText(c, f"{r['run'][-9:]} {r['t']:.2f} {r['kind']} f{r['f']:+d} {cls}", (3, 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1)
                cv2.putText(c, f"{g['kind']} gap {g['gap']} cx {g['cx']} ov {g['overlap']} top_up {g['top_up']}"
                            f" +{tk.T[k] - r['t']:.2f}", (3, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1)
                pair.append(c)
            if len(pair) == 2:
                panels.append(np.hstack(pair))
    rows_ = [np.hstack(panels[i:i + 2] + [np.zeros_like(panels[0])] * (2 - len(panels[i:i + 2])))
             for i in range(0, len(panels), 2)]
    p = L.OUT / "sheet_bot_noreact.png"
    cv2.imwrite(str(p), np.vstack(rows_))
    print(f"{len(panels)} casts -> {p}")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "sheet":
    sheet()
