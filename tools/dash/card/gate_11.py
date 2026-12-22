"""PLAN-dashboard step 11's gate rows on a card recording (`record --card`: Esc, game windows, the Cash Shop, a portal):

    python tools/dash/card/gate_11.py hold REC [--old REF]                     G11.1: the hole's place, frame by frame
    python tools/dash/card/gate_11.py camera REC --character NAME [--map ID]   G11.2: the scene camera's losses
    (each writes OUT/<REC's name>_<part>.json; run the two at the same time)

hold    source.Window of the working tree and of REF (the one before step 11) look at the same frame every 0.25 s, as
        their thread does; each frame of the recording is then the hole's cut:
          held_wrong      frames after the first find whose held place does not show the bar though the bar is on the frame,
                          or, the bar not on it, is neither the last nor the next place the bar was seen at
          follow_s        for each move of the window: from the first frame with the bar at the new place until it is held
          same_where      REF's `where` and this one's are equal on every frame (all that the looks and the guard read)
          stops           motor_card.CardGuard on each: how often it goes off, and on what words
camera  card.perceiver.CardPerceiver of the recording's map on every 2nd frame the finder sees the window on. One
        Perceiver for the whole recording: on another map (a portal) it must stay lost. A loss = looks with no camera, or no
        looks (the window not seen); its `picture_back` = the first frame, going back from the camera's return, on
        which that camera (followed back) already shows its landmarks (share >= 0.5); `back_s` = the return less that.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
import time
from collections import Counter, deque
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\step11")
LOOK, STEP, FPS = 15, 2, 60.0                 # the finder's look every 0.25 s; the bot's looks 30 a second


def tape(rec, t0=0.0, t1=1e9):
    """[(frame number, its time, its raw (H, W, 2) bytes)] of a card recording, in order, from t0 to t1 s."""
    from neuro.card.record import Tape
    t, chunk = Tape(rec), json.loads((rec / "video.json").read_text())["chunk"]
    for line in (rec / "frames.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["t"] > t1:
            break
        if not r.get("drop") and r["t"] >= t0:
            f = t.raw(*divmod(r["n"], chunk))
            if f is not None:
                yield r["n"], r["t"], f


def source_at(ref):
    code = subprocess.run(["git", "show", f"{ref}:neuro/card/source.py"], cwd=ROOT, capture_output=True, check=True).stdout
    spec = importlib.util.spec_from_loader("neuro.card.source_old", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "neuro.card"
    sys.modules[spec.name] = mod
    exec(compile(code, "source_old.py", "exec"), mod.__dict__)
    return mod


class FakeReader:
    error = ""

    def latest(self):
        return 1, 0.0, None


def hold(rec, old_ref):
    from neuro.card import source
    from neuro.runtime.motor_card import CardGuard
    new, old = source.Window(None), source_at(old_ref).Window(None)
    loc, link = source.Locator(), type("L", (), {"ok": True})()
    guards = [CardGuard(FakeReader(), w, link, [], clock=lambda: 0.0) for w in (new, old)]
    for g in guards:
        g.rate, g.up, g.offs = 60.0, True, Counter()
    differ, rows, n_corner = 0, [], 0
    for i, (n, t, f) in enumerate(tape(rec)):
        if i % LOOK == 0:
            new.look(n, t, f)
            old.look(n, t, f)
        differ += new.where != old.where
        for g in guards:
            up = g()
            if g.up and not up:
                g.offs[g.why] += 1
            g.up = up
        at = new.held
        n_corner += at is None
        bar = at if at is not None and loc.check(f, *at)[0] >= loc.need else None
        if bar is None and (i % 3 == 0 or (rows and rows[-1][2] not in (None, at))):       # is it somewhere else?
            bar = loc.find(f)
        rows.append((t, at, bar))
    ahead, nxt = [None] * len(rows), None
    for i in range(len(rows) - 1, -1, -1):
        nxt = rows[i][2] or nxt
        ahead[i] = nxt
    last, wrong, moves = None, [], []
    for i, (t, at, bar) in enumerate(rows):
        if bar is not None and last is not None and bar != last:
            j = next((j for j in range(i, len(rows)) if rows[j][1] == bar), None)
            moves.append({"t": round(t, 2), "from": last, "to": bar, "follow_s": None if j is None else round(rows[j][0] - t, 3)})
        last = bar or last
        if at is not None and at not in ({bar} if bar else {last, ahead[i]}):
            wrong.append(round(t, 3))
    res = {"rec": rec.name, "frames": len(rows), "seconds": round(rows[-1][0], 1), "before_first_find": n_corner,
           "bar_not_on_frame": sum(b is None for _, _, b in rows), "held_wrong": len(wrong),
           "held_wrong_span": [wrong[0], wrong[-1]] if wrong else None, "held_wrong_t": wrong,
           "moves": moves, "same_where": differ == 0, "stops": dict(guards[0].offs), "stops_old": dict(guards[1].offs),
           "places": [[round(t, 2), at] for (t, at, _), p in zip(rows, [(0, 0, 0)] + rows) if at != p[1]]}
    return res


def camera(rec, character, map_id, t0=0.0, t1=1e9):
    from neuro import profile
    from neuro.card import source
    from neuro.card.live import Maps
    from neuro.card.perceiver import cut
    from neuro.config import Config
    from neuro.perception import hud
    from neuro.scene import PLAY_H
    profile.set_active(character)
    cfg = Config()
    maps, win, per, shots = Maps(cfg, print), source.Window(None), None, []
    looks, losses, kept, lost, prev = [], [], deque(maxlen=150), None, None
    for i, (n, t, f) in enumerate(tape(rec, t0, t1)):
        if i % LOOK == 0:
            win.look(n, t, f)
        held = getattr(win, "held", None) or win.where                   # (--old-code: no held place)
        if i % STEP or held is None:
            continue
        if per is None:
            if win.where is None:
                continue
            if map_id is None:
                shots.append(maps.picture(f, win.where))
                if len(shots) == 3:
                    m = maps.which(shots)
                    shots, map_id = [], m.map_id
                if map_id is None:
                    continue
            per, why = maps.perceiver(map_id, win.where[0] & 1)
            if per is None:
                raise SystemExit(f"map {map_id}: {why}")
            print(f"map {map_id}, from {t:.2f} s", flush=True)
            sc = per.scene_cam
        raw = cut(f, *held)
        a = time.perf_counter()
        C = share = seed = None
        if win.where is not None:
            obs = per.observe(raw, t, None)
            C, share = obs.scene_cam, per.facts.scene_share
            if obs.map_pos is not None and obs.me is not None:
                seed = (obs.map_pos[0] - obs.me[0], obs.map_pos[1] - obs.me[1])
        ms = 1000 * (time.perf_counter() - a)
        looks.append((t, win.where is not None, C, share, seed, ms))
        if C is None:
            if lost is None:
                lost = {"t": round(t, 2), "C": prev, "first": i}
            kept.append((t, raw))
            continue
        if lost is not None:
            at, back = C, t
            mask = sc._mask_t(hud.ui_mask((768, 1366, 3), per.minimap))
            for tb, rb in reversed(kept):                         # was this picture there already?
                r = sc.scene.register(per._to_k(rb), at, 48, sc.tol, PLAY_H, mask)
                if r is None or r[1] < 0.5:
                    break
                at, back = r[0], tb
            losses.append({"t": lost["t"], "until": round(t, 2), "picture_back": round(back, 2), "back_s": round(t - back, 3),
                           "from": lost["C"], "to": C, "share": share})
            lost = None
        kept.clear()
        prev = C
    if lost is not None:
        losses.append({"t": lost["t"], "until": None, "picture_back": None, "back_s": None, "from": lost["C"]})
    seen = [x for x in looks if x[1]]
    far = [round(max(abs(x[2][0] - x[4][0]), abs(x[2][1] - x[4][1]))) for x in seen if x[2] and x[4]]
    blind = [x[5] for x in seen if x[2] is None]
    b = [x["back_s"] for x in losses if x["back_s"] is not None]
    return {"rec": rec.name, "map": map_id, "looks": len(looks), "window_seen": len(seen), "with_camera": sum(x[2] is not None for x in seen),
            "losses": losses, "back_s_min_p50_max": [min(b), float(np.median(b)), max(b)] if b else None,
            "off_minimap_max": max(far, default=None), "weak_looks": sum((x[3] or 1) < 0.5 for x in seen),
            "blind_tick_ms_p50_p99_max": [round(float(v), 1) for v in np.percentile(blind, (50, 99, 100))] if blind else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("hold", "camera"))
    ap.add_argument("rec", type=Path)
    ap.add_argument("--old", default="fe2bc7f")
    ap.add_argument("--character", default="Neuralz")
    ap.add_argument("--map", type=int)
    ap.add_argument("--t0", type=float, default=0.0, help="camera: from this second of the recording (a fresh Perceiver)")
    ap.add_argument("--t1", type=float, default=1e9)
    ap.add_argument("--old-code", action="store_true", help="camera: neuro's code from --old (the cost of a look before)")
    a = ap.parse_args()
    if a.old_code:
        sys.path.insert(0, str(ROOT / "tools" / "perc" / "replay"))
        import run
        sys.meta_path.insert(0, run.GitSource(a.old))
    t = time.perf_counter()
    res = hold(a.rec, a.old) if a.part == "hold" else camera(a.rec, a.character, a.map, a.t0, a.t1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.rec.name}_{a.part}{'' if a.part == 'hold' else f'_{a.t0:g}'}{'_old' * a.old_code}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for k, v in res.items():
        print(f"{k}: " + ("\n  " + "\n  ".join(json.dumps(x) for x in v) if isinstance(v, list) and v and isinstance(v[0], dict) else json.dumps(v)))
    print(f"{time.perf_counter() - t:.0f} s")


if __name__ == "__main__":
    main()
