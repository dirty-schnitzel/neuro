"""The look for our pet (neuro/perception/pet.py) on the bank's recordings of card hunts: PLAN-utility step 5c's gate on recordings. One GPU job, idle priority.

    python tools/perc/card/pet_look.py looks SESSION [SESSION ...]          the whole perceiver on one frame in 2 s (the video's key frames): sad or not, the longest
                                                                            time without a sad look, the mobs with and without the pet; a sheet of every sad look
    python tools/perc/card/pet_look.py tracks SESSION --at S --seconds N    two whole perceivers on the same frames, 30 looks a second, one looking for the pet,
                                                                            one not: the mob records of every look compared

`looks`: each frame comes 2 s after the last one, so camera and tag are found anew; live, a frame with no tag has its look a frame or two later. -> OUT/<session>.jsonl, <session>_sad.png"""
import argparse
import ctypes
import dataclasses
import glob
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

import cardperc

ROOT = cardperc.ROOT
BANK, OUT = Path("F:/dev/maple-corpus"), Path("F:/dev/maple-corpus/work/utility-plan/pet/gate")
W, H = 1366, 768


def stay_of(session):
    return next(m for m in map(json.loads, (BANK / "manifest.jsonl").read_text(encoding="utf-8").splitlines()) if m["session"] == session)


def x0_of(session):
    return json.loads(open(BANK / "sessions" / session / "window.jsonl", encoding="utf-8").readline())["x"]


def frames(session, every=1, keys=False, at=0.0, seconds=None):
    """(time on the recording, the card's picture K): its key frames (one in 2 s), or every `every`th of its 60 a second."""
    for ci, f in enumerate(sorted(glob.glob(glob.escape(str(BANK / stay_of(session)["path"])) + "/*.mkv"))):
        begin = max(0.0, at - 300 * ci)
        if begin >= 300 or seconds is not None and at + seconds <= 300 * ci:
            continue
        left = [] if seconds is None else ["-t", f"{min(300.0, at + seconds - 300 * ci) - begin:.3f}"]
        cmd = ["ffmpeg", "-v", "error", "-threads", "2", *(["-skip_frame", "nokey"] if keys else []), "-ss", f"{begin:.3f}", *left, "-i", f,
               *([] if keys else ["-vf", f"select=not(mod(n\\,{every}))"]), "-vsync", "0", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, creationflags=0x4000)
        i = 0
        while len(b := p.stdout.read(W * H * 3)) == W * H * 3:
            yield 300 * ci + begin + i * (2.0 if keys else every / 60), np.frombuffer(b, np.uint8).reshape(H, W, 3)
            i += 1
        p.kill()


def rig(session, character):
    from neuro import profile
    from neuro.perception import pet
    prof = profile.load(character)
    per = cardperc.build(stay_of(session)["map"], x0_of(session), prof.self_tag())
    pet.give(per.kit, prof, say=print)
    return per


def twin(a):
    """A second perceiver on the same kit, without the pet."""
    from neuro.nav.localize import MinimapLocator
    loc = MinimapLocator.for_map(a.kit.map_id, ROOT / "assets" / "mcw", a.cfg.nav, a.kit.nav)
    return cardperc.CardPerceiver(a.cfg, a.tpl, dataclasses.replace(a.kit, pet=None), a.card, lie_detector=a.lie_detector, locator=loc)


def only(ms, others):
    """The mobs of one fit that the other has not: (type, pose, feet, the share of it seen, its seen pixels, how near a mob of its type the other fit has, px)."""
    out = []
    for m in ms or ():
        d = min((max(abs(m["feet"][0] - q["feet"][0]), abs(m["feet"][1] - q["feet"][1])) for q in others or () if q["type"] == m["type"]), default=999)
        if d:
            out.append([m["type"], m["pose"], list(m["feet"]), m["seen"], m["n_seen"], d])
    return out


def looks(session, character):
    from neuro.perception import pet
    a = rig(session, character)
    b = twin(a)
    a.pet_from = 0.0
    rows, crops, blind, t0 = [], [], [], time.time()
    for t, K in frames(session, keys=True):
        a.observe(K.copy(), t)
        b.observe(K.copy(), t)
        f = a.facts
        if f.pet is None:
            blind.append((round(t), "no camera" if f.scene_cam is None else "no tag"))
            continue
        key = lambda f: sorted((m["type"], *m["feet"]) for m in f.fit or ())                 # noqa: E731
        rows.append({"t": t, "me": [float(v) for v in a.me_near], "pet": f.pet, "sad": pet.is_sad(f.pet), "mobs": len(f.fit), "plain": len(b.facts.fit or ()),
                     "same": key(f) == key(b.facts), "only_with": only(f.fit, b.facts.fit), "only_without": only(b.facts.fit, f.fit)})
        if rows[-1]["sad"]:
            mx, my = rows[-1]["me"]
            x, y = int(np.clip(mx - 110, 0, W - 220)), int(np.clip(my - 90, 0, 700 - 160))
            crop = a.picture[y:y + 160, x:x + 220].copy()
            for _, dx, dy, ours in f.pet:
                if ours:
                    cv2.circle(crop, (int(mx) + dx - x, int(my) + dy - y), 4, (0, 0, 255), 1)
            cv2.putText(crop, f"{t:.0f} s", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
            crops.append(crop)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{session}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    if crops:
        n = 8
        crops += [np.zeros_like(crops[0])] * (-len(crops) % n)
        cv2.imwrite(str(OUT / f"{session}_sad.png"), np.vstack([np.hstack(crops[i:i + n]) for i in range(0, len(crops), n)]))
    sad, had = [r["t"] for r in rows if r["sad"]], sum(bool(r["pet"]) for r in rows)
    ends = [rows[0]["t"], *sad, rows[-1]["t"]] if rows else [0, 0]
    print(f"{session}: {len(rows)} looks from {ends[0]:.0f} to {ends[-1]:.0f} s, the pet on {had}, SAD on {len(sad)}, the longest time without a sad look "
          f"{max(np.diff(ends)):.0f} s; sad at {[round(x) for x in sad[:12]]}; the mobs with / without it {sum(r['mobs'] for r in rows)} / {sum(r['plain'] for r in rows)}, not the same on "
          f"{sum(not r['same'] for r in rows)} looks; frames with no look {len(blind)}: {blind[:12]}; {time.time() - t0:.0f} s", flush=True)


def tracks(session, character, at, seconds):
    a = rig(session, character)
    b = twin(a)
    a.pet_from = 0.0
    n = pets = 0
    diff, ids, fits, t0 = [], (set(), set()), 0, time.time()
    for t, K in frames(session, every=2, at=at, seconds=seconds):
        got = []
        for per in (a, b):
            per.observe(K.copy(), t)
            got.append({m.id: (m.kind, round(float(m.x), 1), round(float(m.y), 1), m.state, bool(m.seen), m.hp) for m in per.mob_tracker.records if m.confirmed})
        for s, g in zip(ids, got):
            s |= set(g)
        n, pets = n + 1, pets + (a.facts.pet is not None)
        fits += [(m["type"], *m["feet"]) for m in a.facts.fit or ()] != [(m["type"], *m["feet"]) for m in b.facts.fit or ()]
        if sorted(got[0].values(), key=str) != sorted(got[1].values(), key=str):
            diff.append((round(t, 2), got))
    print(f"{session} from {at:.0f} s: {n} looks, {pets} of them with the pet; the fit's mobs not the same on {fits}; confirmed tracks with / without it {len(ids[0])} / {len(ids[1])}; the mob records not "
          f"the same on {len(diff)} looks ({100 * len(diff) / max(1, n):.2f} %); the shadow {a.shadow_error} / {b.shadow_error}; {time.time() - t0:.0f} s", flush=True)
    for t, (x, y) in diff[:6]:
        print("  ", t, "only with:", sorted(set(x.values()) - set(y.values()), key=str)[:3], "only without:", sorted(set(y.values()) - set(x.values()), key=str)[:3])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("looks", "tracks"))
    ap.add_argument("sessions", nargs="+")
    ap.add_argument("--character", default="Beeperz")
    ap.add_argument("--at", type=float, default=60.0)
    ap.add_argument("--seconds", type=float, default=60.0)
    o = ap.parse_args()
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype, k.SetPriorityClass.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint]
    k.SetPriorityClass(k.GetCurrentProcess(), 0x40)
    sys.path[:] = [p for p in sys.path if p]
    for s in o.sessions:
        looks(s, o.character) if o.what == "looks" else tracks(s, o.character, o.at, o.seconds)
