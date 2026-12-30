"""Bot speed benchmark: a look of the live bot (capture resize -> perceive, with our keys -> the utility brain) replayed on
recorded frames, timed per part. The regression test (tests/test_perf.py) runs it on tests/fixtures/perf_ant4 and compares
with tests/perf_baseline.json; every pytest run ends with a one-line report (tests/conftest.py).

    python tools/perf/bench.py                       # the fixture, print the numbers
    python tools/perf/bench.py --baseline            # ... and write them as this machine's baseline
    python tools/perf/bench.py --frames runs/v2/press1/frames --map 10005063 [--n 200]   # any recorded run

THE RIG every replay tool and test stands on: `build` = the live Perceiver of a map; `Play` = the brain on it, wired as
runtime/hunt_utility.py wires it (the style, the Motor with the hands' style, the Door), its keys going nowhere and its key
clock running on the frames' time. The keys it presses are handed to the Perceiver as the Motor hands them (so what the
tracker makes of our keys is in the ms); the recorded player does not follow them, so what it decides means nothing here.

What's NOT in it: the capture itself (dxcam hands over a ready frame; its copy is in `resize`), the key clock's thread,
ticks.jsonl / frame writing. The game competes for the GPU live: live ticks run a little slower than this.
Live reference (runs/v2/20261117_094333_1, 2026-11-17, the fit path): tick p50 16 ms = 62 fps.
"""
import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
FIXTURE = ROOT / "tests" / "fixtures" / "perf_ant4"
BASELINE = ROOT / "tests" / "perf_baseline.json"
ANT4 = 10005063                       # Dungeon / Ant Tunnel IV (the fixture's map)
SCREEN = (1366, 768)                  # the capture size: `resize` times capture.normalize from it. Native window
                                      # since 2026-11-16 (PLAN-perception.md): no resize (was 2560x1440, ~1.8 ms)
WARMUP = 5                            # frames not counted (first CUDA calls, tracker start)
PLAYER = "recorded/Beeperz-2026-12-10"      # who plays in `bench` (a frozen profile: the numbers move with the code alone);
                                      # the name tag in the fixture's frames is the spearman's, whom the brain cannot play


def machine() -> str:
    try:
        import torch
        gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no cuda"
    except ImportError:
        gpu = "no torch"
    return f"{platform.node()} | {gpu}"


def build(map_id: int, scene_tol: int = 4, self_tag=None) -> tuple:
    """The live rig for `map_id` (runner._load_map) and a Perceiver on it -> (perceiver, rig), of the active profile. `scene_tol`:
    the scene camera's tolerance (native PNG frames: 4; a JPEG run: 30). `self_tag`: another character's own-tag
    picture (tools/perc/track/meter_ranged.py `tag`; None = the warrior's assets/self_tag_gray.npy)."""
    from neuro.config import Config
    from neuro.humanize import Humanizer
    from neuro.perception.liedetector import LieDetector
    from neuro.perception.perceiver import Perceiver
    from neuro.runtime.runner import ASSETS, Rig, _load_map
    cfg = Config()
    cfg.perception.scene_tol = scene_tol
    cfg.hidden.keep = False                        # every replay learns what we look like from nothing
    hz = Humanizer(cfg.humanize.jitter, 1)
    rig = Rig(cfg, hz, None, None, None, LieDetector.load(ASSETS),
              np.load(ASSETS / "self_tag_gray.npy") if self_tag is None else self_tag)
    if not _load_map(rig, map_id, lambda msg: None):
        raise RuntimeError(f"map {map_id} not in assets")
    return Perceiver(cfg, rig.self_tag, rig.kit, lie_detector=rig.lie, locator=rig.locator), rig


class Play:
    """The utility brain on a rig's perceiver (the module's text), a look at a time:

        keys = play.keys(t);  obs = per.observe(frame, t, keys=keys);  play.step(t, obs, keys)"""

    def __init__(self, per, rig, seed: int = 1):
        from neuro.motor import gestures as G
        from neuro.motor.motor import Motor
        from neuro.runtime import hunt_utility as H
        cfg, kit, self.per, self.t = rig.cfg, rig.kit, per, 0.0
        cfg.humanize.seed = seed                    # (the hands' draws)
        style = H.load_style(cfg)
        self.brain, lib, prof = H.make_brain(cfg, per, style, rig.hz, kit.map_id, kit.graph, None, lambda line: None)
        self.motor = Motor(lambda key, up: None, lambda: True, rig.hz, cfg.humanize, clock=lambda: self.t, mcfg=cfg.motor, style=lib, roles=G.roles_of(prof),
                           facts=per.registry, period=1.0 / cfg.perception.bot_fps, attack_holds=H.attack_holds(prof))
        self.motor.keys.repeat = None               # (Windows' own repeat of a held key: nobody listens)
        self.door, self.expected, self.picture = H.Door(self.motor, style, rig.hz, cfg.utility, kit.graph), H.Expected(self.motor), H.picture_of

    def keys(self, t: float) -> list:
        """The key clock on to the frame at `t`, each key at its due time -> our key events up to it."""
        while (due := self.motor.keys.pump(self.t)) is not None and due <= t:
            self.t = max(self.t, due)
        self.t = t
        return self.motor.tick(t)

    def step(self, t: float, obs, keys: list) -> None:
        """What a hunt's look does once the frame is perceived (hunt_utility.HuntBody.look): the brain, then the Door."""
        per, brain = self.per, self.brain
        if obs.scene_cam is None:
            self.motor.release_all()
            return
        acts, _ = brain.step(t, per.us.state(), per.mob_tracker.records, keys, per.our_events, None if per.buffs is None else per.buffs.until, self.expected,
                             self.picture(obs, per))
        self.door.see(brain.situation)
        self.door.do(acts, brain.situation)


def bench(frames: list, map_id: int = ANT4) -> dict:
    """Median / p90 ms per part over `frames` (paths, in order), and the tick total -> fps."""
    from neuro import profile
    from neuro.capture import normalize
    sys.path.insert(0, str(ROOT / "tools" / "perc"))
    import frames as rec                                           # a recording's 1 px capture error undone
    jpeg = bool(frames) and Path(frames[0]).suffix.lower() == ".jpg"
    profile.set_active(PLAYER)
    per, rig = build(map_id, scene_tol=30 if jpeg else 4)          # JPEG runs: the scene camera at +-30
    play = Play(per, rig)
    shift = rec.xshift(Path(frames[0]).parent) if frames else 0    # a recording's xshift.txt beside its frames
    imgs = [rec.unshift(cv2.imread(str(p)), shift) for p in frames]
    big = cv2.resize(imgs[0], SCREEN)                              # what dxcam hands over on the user's screen
    rows = []
    t = 0.0
    for i, img in enumerate(imgs):
        t += 0.06
        t0 = time.perf_counter()
        normalize(big)
        t1 = time.perf_counter()
        keys = play.keys(t)
        t2 = time.perf_counter()
        obs = per.observe(img, t, keys=keys)
        t3 = time.perf_counter()
        play.step(t, obs, keys)
        t4 = time.perf_counter()
        if i >= WARMUP:
            rows.append({"resize": 1000 * (t1 - t0), "perceive": 1000 * (t3 - t2), "brain": 1000 * (t2 - t1 + t4 - t3),
                         "tick": 1000 * (t4 - t0), **{f"p.{k}": v for k, v in (per.parts or {}).items()}})
    keys = sorted({k for r in rows for k in r})
    out = {}
    for k in keys:
        v = sorted(r.get(k, 0.0) for r in rows)
        out[k] = {"p50": round(statistics.median(v), 2), "p90": round(v[int(0.9 * (len(v) - 1))], 2)}
    out["fps"] = round(1000 / out["tick"]["p50"], 1)
    out["frames"] = len(rows)
    out["machine"] = machine()
    return out


def fixture_frames() -> list:
    return sorted(FIXTURE.glob("*.webp"))


def report(r: dict, base: dict | None = None) -> str:
    parts = sorted(((k[2:], v["p50"]) for k, v in r.items() if k.startswith("p.")), key=lambda kv: -kv[1])
    line = (f"bot speed (replay, {r['frames']} frames): {r['fps']} fps, tick {r['tick']['p50']} ms "
            f"(p90 {r['tick']['p90']}) = resize {r['resize']['p50']} + perceive {r['perceive']['p50']} "
            f"[{', '.join(f'{k} {v}' for k, v in parts)}] + brain {r['brain']['p50']}")
    if base:
        line += f" | baseline {base['fps']} fps, tick {base['tick']['p50']} ms ({base.get('date', '?')})"
    return line


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=Path, default=None)
    ap.add_argument("--map", type=int, default=ANT4)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--baseline", action="store_true", help="write the result as this machine's baseline")
    ap.add_argument("--json", action="store_true", help="print only the result as JSON (tests/test_perf.py)")
    a = ap.parse_args()
    from neuro.procperf import prefer_performance
    note = prefer_performance()                      # as the bot does (__main__): the bench measures what it gets
    if not a.json:
        print(note)
    frames = (sorted(p for p in a.frames.iterdir() if p.suffix.lower() in (".jpg", ".png", ".webp"))[:a.n]
              if a.frames else fixture_frames())
    r = bench(frames, a.map)
    if a.json:
        print(json.dumps(r))
        return
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else None
    print(report(r, base))
    if a.baseline:
        r["date"] = time.strftime("%Y-%m-%d")
        BASELINE.write_text(json.dumps(r, indent=1))
        print(f"baseline written: {BASELINE}")


if __name__ == "__main__":
    main()
