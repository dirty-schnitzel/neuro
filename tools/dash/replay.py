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

`--card STAY` (PLAN-dashboard step 5; a card hunt recorded while it ran: STAY = the recording's folder, a corpus stay or one
in card\\): the recording's frames go into the frame block in their card form, 60 a second, from a thread of their own, as the
card's reader puts them live - so the dashboard draws the hole with its GPU, the bot's boxes over it. The two clocks are
matched by the keys both recorded. A look's snapshot then comes when it came live: its frame's arrival + the look's work; the
looks after the hunt's end (mode AFTER) have none, as live.
"""
import argparse
import json
import re
import sys
import threading
import time
from collections import Counter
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


class CardPicture:
    """A card recording's frames on the replay's clock (the module's text). `clock(t)`: the hunt's time -> perf_counter."""

    def __init__(self, stay: Path, run: Path, link: Link, clock):
        import frames
        self.video, self.link, self.clock = frames.Video(stay), link, clock
        self.places = [r for r in map(json.loads, (stay / "frames.jsonl").read_text("utf-8").splitlines()) if not r.get("drop")]
        downs = [[(r["key"], r["t"]) for r in map(json.loads, (d / "keys.jsonl").read_text("utf-8").splitlines()) if r["down"]]
                 for d in (stay, run)]
        apart = [a - b for k, a in downs[0] for j, b in downs[1] if j == k]
        if not apart:
            raise SystemExit("the recording and the hunt share no key press: their clocks cannot be matched")
        most = Counter(round(d, 2) for d in apart).most_common(1)[0][0]
        near = sorted(d for d in apart if abs(d - most) <= 0.01)
        self.shift, self.matched, self.of = near[len(near) // 2], len(near), len(downs[1])     # recording - hunt, s
        self.n, self.stop = 0, threading.Event()
        self.thread = threading.Thread(target=self._run, name="card-picture", daemon=True)

    def _run(self):
        import numpy as np
        from neuro.dash.channel import CARD_SHAPE
        cut = np.zeros(CARD_SHAPE, np.uint8)
        pair = np.minimum(np.arange(0, CARD_SHAPE[1], 2), 1365)      # a pixel of each pair of columns, either parity
        for i, r in enumerate(self.places):
            due = self.clock(r["t"] - self.shift)
            if due < time.perf_counter() - 0.05:                      # (a start further on, a wait: not shown late)
                continue
            K = self.video.frame(i)                                   # Y, U, V of each pixel -> the card's YUYV
            x, y = r["at"]
            p = x & 1
            if K is None or self.stop.wait(max(0.0, due - time.perf_counter())):
                return
            cut[:, p:p + K.shape[1], 0] = K[..., 0]
            cut[:, 0::2, 1], cut[:, 1::2, 1] = K[:, pair, 1], K[:, pair, 2]
            if self.link.watch():
                self.n += bool(self.link.card(cut, i + 1, time.perf_counter(), x, y, not r.get("lost")))


def work_s(tm: dict) -> float:
    """From a card look's frame arriving to its snapshot, s."""
    ms = tm["perceive_ms"] + (tm.get("brain_ms") or 0) if "perceive_ms" in tm else min(tm.get("tick_ms") or 0, 35)
    return ((tm.get("age_ms") or 0) + ms) / 1000


def snaps(run: Path, where: dict, card: bool = False):
    """-> (the tick's time, its number, its frame's name, its snapshot) of every tick, then the closing one. `card`: the time
    = when its snapshot came live (--card)."""
    keys, at, n, t, exp = keys_of(run), 0, 0, 0.0, None
    with open(run / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            o, tm, n = r["obs"], r["timings"], r["n"]
            if card and r["mode"] == "AFTER":
                break
            t, k0 = o["t"], at
            while at < len(keys) and keys[at][0] <= t:
                at += 1
            if tm.get("keys") is None:
                tm["keys"] = keys[k0:at]
            exp = tm.get("exp")
            hud = {"hp": o["hp_now"], "hp_max": o["hp_max"], "mp": o["mp_now"], "mp_max": o["mp_max"]}
            observed = "tick_ms" in tm and "perceive_ms" not in tm                    # a card observe's look (live.py)
            make = (lambda: look_snapshot(n, t, hud, tm, where, r.get("flags") or ())) if observed else \
                (lambda: snapshot(n, t, r["mode"], hud, tm, where, r.get("flags") or ()))
            snap = make()
            if "L" in tm:                                         # (publish_hunt's, card/hunt.py)
                snap.update(L=tm["L"], age_ms=tm.get("age_ms"))
            if card:
                t = tm.get("arrival", t) + work_s(tm)
            yield t, n, r.get("frame"), snap
    t += 1 / 30                                              # (as live: the last tick's snapshot is left its time)
    yield t, n + 1, None, {"tick": n + 1, "t": round(t, 4), **where, "mode": "END", "end": True, "keys": keys[at:], "down": [],
                           "exp": exp}


def replay(run: Path, link: Link, speed: float = 1.0, t_from: float = 0.0, seconds: float | None = None,
           picture_hz: float = 0.0, card: Path | None = None) -> dict:
    """-> what it did: ticks, frames, the delay of each tick behind its time (s), and how much later it all became."""
    import frames
    log = lines_of(run)
    link.where = where_of(run, log)
    video = frames.video(run)
    late, n_frames, sent, start, ended, slipped = [], 0, 0, None, None, 0.0
    shown, shown_n, next_pic = None, 0, 0.0                  # --picture-hz: the last picture, put again between ticks
    link.phase("hunting", False)
    film = None
    if card is not None:
        link.about(card=True)
        film = CardPicture(card, run, link, lambda t: start + (t - first) / speed)
        print(f"the recording's clock = the hunt's + {film.shift:.4f} s ({film.matched} of the hunt's {film.of} presses matched)")
    for t, n, name, snap in snaps(run, link.where, card is not None):
        if t < t_from and not snap.get("end"):
            continue
        if start is None:
            start, first = time.perf_counter() + (0.5 if film else 0.0), t
            if film:
                film.thread.start()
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
        if film:                                             # (the hunt's t = 0 on this replay's clock)
            snap["t0"] = start - first
        link._put(n, snap)
        late.append(time.perf_counter() - due)
        link.poll()
        if link.take("stop") or link.take("abort") or link.take("quit"):
            ended = "by the dashboard"
            break
    if film:
        film.stop.set()
        film.thread.join(2)
        n_frames += film.n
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
    ap.add_argument("--card", type=Path, default=None, metavar="STAY", help="the card recording of this hunt: its picture")
    a = ap.parse_args()
    link = open_link("replay", prefix=a.prefix)
    if not link.on:
        return 1
    try:
        r = replay(a.run, link, a.speed, a.t_from, a.seconds, a.picture_hz, a.card)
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
