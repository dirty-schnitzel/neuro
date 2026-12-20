"""Plays a finished hunt into the dashboard's blocks at real time (PLAN-dashboard.md D1, gate G1.5), as the bot wrote
them live: its ticks (ticks.jsonl -> the same `snapshot` the hunt loop makes), its lines (log.txt, each at its own
time), its keys, and - while a dashboard asks for frames - its video. No game, nothing pressed, the run only read.

    .venv\\Scripts\\python tools\\dash\\replay.py RUN [--speed 1] [--from S] [--seconds S] [--prefix NAME] [--picture-hz HZ]

A run made before the log grew (PLAN-dashboard step 1) lacks fields: they are empty in the snapshot - but the keys,
which are then taken from keys.jsonl by the hunt loop's rule (each on the first tick at or after it). The keys sent
after the last tick (the release) come from keys.jsonl in the closing snapshot, as live. The dashboard's Stop and Exit
(and the `abort` command) end the replay. It takes the real block names, so it does not start beside a running serve or record. At the end it
says how far behind its time a tick was put. `--picture-hz 58`: between ticks the tick's picture is put again at that
rate (a new frame each time, as the card's 58-60 a second would be: the dashboard's cost with the picture, gate G2.3;
a hunt's video holds one frame a tick).
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
from neuro.dash.channel import PREFIX  # noqa: E402
from neuro.dash.link import Link, look_snapshot, open_link, snapshot  # noqa: E402

SLIP_S = 0.02
LINE = re.compile(r"\s*(\d+\.\d+)s ")


def lines_of(run: Path) -> list:
    """[(when, line)] of log.txt; a line with no time of its own goes with the one before it."""
    out, t = [], 0.0
    for line in (run / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        m = LINE.match(line)
        t = float(m.group(1)) if m else t
        out.append((t, line))
    return out


def where_of(run: Path, log: list) -> dict:
    """The hunt's part of every snapshot, from the log: live it is serve's."""
    text = "\n".join(x for _, x in log)
    m = re.search(r"map recognised: (\d+) (.*?), score", text) or re.search(r"^map (\d+) (.*)$", text, re.M)
    c = re.search(r"character (\S+): the keys", text) or re.search(r"character: (\S+) \(", text)
    return {"hunt": 1, "map": int(m.group(1)) if m else None, "map_name": m.group(2) if m else None,
            "character": c.group(1) if c else None}


def keys_of(run: Path) -> list:
    p = run / "keys.jsonl"
    if not p.exists():
        return []
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [[k["t"], k["key"], k["down"]] for k in rows]


def snaps(run: Path, where: dict):
    """-> (the tick's time, its number, its frame's name, its snapshot) of every tick, then the closing one."""
    keys, at, n, t, exp = keys_of(run), 0, 0, 0.0, None
    with open(run / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            o, tm, n = r["obs"], r["timings"], r["n"]
            t, k0 = o["t"], at
            while at < len(keys) and keys[at][0] <= t:
                at += 1
            if tm.get("keys") is None:
                tm["keys"] = keys[k0:at]
            exp = tm.get("exp")
            hud = {"hp": o["hp_now"], "hp_max": o["hp_max"], "mp": o["mp_now"], "mp_max": o["mp_max"]}
            card = "tick_ms" in tm and "perceive_ms" not in tm                        # a card observe's look (live.py)
            make = (lambda: look_snapshot(n, t, hud, tm, where, r.get("flags") or ())) if card else \
                (lambda: snapshot(n, t, r["mode"], hud, tm, where, r.get("flags") or ()))
            yield t, n, r.get("frame"), make()
    t += 1 / 30                                              # (as live: the last tick's snapshot is left its time)
    yield t, n + 1, None, {"tick": n + 1, "t": round(t, 4), **where, "mode": "END", "end": True, "keys": keys[at:], "down": [],
                           "exp": exp}


def replay(run: Path, link: Link, speed: float = 1.0, t_from: float = 0.0, seconds: float | None = None,
           picture_hz: float = 0.0) -> dict:
    """-> what it did: ticks, frames, the delay of each tick behind its time (s), and how much later it all became."""
    import frames
    log = lines_of(run)
    link.where = where_of(run, log)
    video = frames.video(run)
    late, n_frames, sent, start, ended, slipped = [], 0, 0, None, None, 0.0
    shown, shown_n, next_pic = None, 0, 0.0                  # --picture-hz: the last picture, put again between ticks
    link.phase("hunting", False)
    for t, n, name, snap in snaps(run, link.where):
        if t < t_from and not snap.get("end"):
            continue
        if start is None:
            start, first = time.perf_counter(), t
            while sent < len(log) and log[sent][0] < t_from:
                sent += 1                                    # (the lines before the part played are left out)
        if seconds is not None and t - first > seconds:
            break
        due = start + (t - first) / speed
        picture = None
        if link.pub.want_frame and name and video is not None:     # decoded before it is due
            picture = video.read(name)
        behind = time.perf_counter() - due
        if behind > SLIP_S:                                  # a jump into the video (~0.3 s): the rest is played later,
            start, due = start + behind, due + behind        # never in a burst no reader could follow
            slipped += behind
        while (wait := due - time.perf_counter()) > 0:
            now = time.perf_counter()
            if picture_hz and shown is not None and now >= next_pic:
                n_frames += bool(link.pub.frame(shown, shown_n))
                next_pic = max(next_pic + 1 / picture_hz, now)
                link.poll()                                  # (the heartbeat, and frames still wanted)
                continue
            time.sleep(max(0.0, min(wait, 0.01, next_pic - now if picture_hz and shown is not None else 0.01)))
        while sent < len(log) and (log[sent][0] <= t or snap.get("end")):
            link.log(log[sent][1])
            sent += 1
        if picture is not None:
            n_frames += bool(link.pub.frame(picture, n))
            shown, shown_n, next_pic = picture, n, time.perf_counter() + 1 / picture_hz if picture_hz else 0.0
        link._put(n, snap)
        late.append(time.perf_counter() - due)
        link.poll()
        if link.take("stop") or link.take("abort") or link.take("quit"):
            ended = "by the dashboard"
            break
    link.phase("hunt ending", True)
    return {"ticks": len(late), "frames": n_frames, "late": late, "ended": ended, "slipped": slipped}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--from", dest="t_from", type=float, default=0.0, metavar="S", help="start at this second of the hunt")
    ap.add_argument("--seconds", type=float, default=None, help="play this much")
    ap.add_argument("--prefix", default=PREFIX, help="other block names (a test beside a running serve)")
    ap.add_argument("--picture-hz", type=float, default=0.0, help="put the picture again between ticks at this rate")
    a = ap.parse_args()
    link = open_link("replay", prefix=a.prefix)
    if not link.on:
        return 1
    try:
        r = replay(a.run, link, a.speed, a.t_from, a.seconds, a.picture_hz)
    except KeyboardInterrupt:
        return 0
    finally:
        link.close()
    late = sorted(1000 * x for x in r["late"])
    q = lambda p: late[int(p * (len(late) - 1))]             # noqa: E731
    print(f"replayed {r['ticks']} snapshots, {r['frames']} frames" + (f", ended {r['ended']}" if r["ended"] else "")
          + (f"; behind their time p50 {q(.5):.1f} / p99 {q(.99):.1f} / max {late[-1]:.1f} ms; {r['slipped']:.2f} s longer than the hunt" if late else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
