"""Blind clips for the user to label "bot" or "human" (PLAN-movement, the amendment's section 4 and MV-5): short pieces of two
card recordings of one map and one character, cut by one rule, the interface covered, shuffled under neutral names.

    python tools/play/clips.py cut --bot STAY [--hunt N] --user STAY --out DIR [--leave-out A B] [--n 7] [--secs 15] [--seed S]
    python tools/play/clips.py score DIR ANSWERS.txt        ANSWERS: a line a clip, `01 bot sure`, `02 human`, `03 bot remembered`

STAY: a stay's folder in the bank (frames.jsonl, keys.jsonl, video.json, the .mkv chunks). The bot's: only what lies inside a hunt
(`--hunt N`: that hunt of the recording's session alone, by its number there), outside Control and a Lie Detector (session.json).
OUTSIDE RESTS, by the same rule on both sides: a clip holds no `REST_S` (3 s) without a key of the game going down or being held.
`--leave-out A B`: that stretch of the bot's recording too, s (a hang with a key held is no rest: hunt 2 of 2026-12-24, our name tag lost).
COVERED (black): the minimap window, the quest helper, the chat, the quickslots and the whole status bar - level, HP, MP, EXP and the
character's name. -> DIR/clip_01.mp4 ... (60 fps, no sound, no metadata, one file time) and DIR/KEY_do_not_open.json.
`score` counts the right answers; a clip whose scene the user says they remember is left out.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

REST_S, MARGIN_S = 3.0, 3.0             # MARGIN_S: kept off a hunt's first and last moments
COVER = [(1140, 45, 1366, 160), (285, 630, 850, 768), (930, 620, 1085, 705), (0, 700, 1366, 768)]     # hud.UI_RECTS, the bar whole
KEY = "KEY_do_not_open.json"
YUV = ("format=gbrp,mergeplanes=map0s=0:map0p=1:map1s=0:map1p=0:map2s=0:map2p=2:format=yuv444p,"       # a card recording's planes
       "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709,")                     # (corpus.py `preview`)


def lines(p: Path) -> list:
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def rests(keys: list, t0: float, t1: float, least: float = REST_S) -> list:
    """[(from, to)] of `least` s and more in t0..t1 with no key down."""
    out, down, last = [], set(), t0
    for k in sorted(keys, key=lambda k: k["t"]):
        if k["down"]:
            if not down and k["t"] - last >= least:
                out.append((last, k["t"]))
            down.add(k["key"])
        else:
            down.discard(k["key"])
            if not down:
                last = k["t"]
    if not down and t1 - last >= least:
        out.append((last, t1))
    return out


def spans(whole: list, holes: list, secs: float) -> list:
    """The spans `whole` without the `holes`, the ones of `secs` and more."""
    out = []
    for a, b in whole:
        for c, d in sorted(holes):
            if d <= a or c >= b:
                continue
            out.append((a, c))
            a = max(a, d)
        out.append((a, b))
    return [(a, b) for a, b in out if b - a >= secs]


def pick(free: list, n: int, secs: float, rng: random.Random) -> list:
    """n starts of clips that do not overlap, anywhere in the free spans; fewer do not fit: an error."""
    for _ in range(2000):
        got = []
        for _ in range(40 * n):
            a, b = rng.choices(free, [b - a - secs + 1e-6 for a, b in free])[0]
            t = rng.uniform(a, b - secs)
            if all(abs(t - g) >= secs for g in got):
                got.append(t)
                if len(got) == n:
                    return sorted(got)
    raise SystemExit(f"{n} clips of {secs:g} s do not fit into {sum(b - a for a, b in free):.0f} s of play")


def source(stay: Path, secs: float, hunt: int | None, bot: bool, out=()) -> dict:
    """What of a stay can be cut: its free spans on the recording's clock, its frames' times, its chunk files."""
    fr = [f["t"] for f in lines(stay / "frames.jsonl") if not f.get("drop")]
    keys, v = lines(stay / "keys.jsonl"), json.load(open(stay / "video.json", encoding="utf-8"))
    whole, holes = [(fr[0], fr[-1])], [tuple(x) for x in out]
    if bot:
        from neuro.config import CORPUS
        meta = json.load(open(stay / "stay.json", encoding="utf-8"))
        ses = json.load(open(Path(CORPUS) / "sessions" / meta["session"] / "session.json", encoding="utf-8"))
        whole = [(max(h["t"][0], fr[0]), min(h["t"][1], fr[-1])) for h in ses.get("hunts", ()) if hunt in (None, h["n"])]
        holes += [tuple(x) for k in ("controls", "lie") for x in ses.get(k) or ()]
        if not whole:
            raise SystemExit(f"no such hunt in {meta['session']}: {[(h['n'], h['t']) for h in ses.get('hunts', ())]}")
    whole = [(a + MARGIN_S, b - MARGIN_S) for a, b in whole]
    counts = v.get("counts") or [len(fr)]
    files, n = [], 0
    for i, c in enumerate(counts):
        files.append((stay / (v["pattern"] % i), n))
        n += c
        if i + 1 < len(counts):                                     # (a clip lies in one chunk file)
            holes.append((fr[n - 1], fr[n]))
    holes += [r for a, b in whole for r in rests(keys, a, b)]
    return {"free": spans(whole, holes, secs), "frames": fr, "files": files}


def cut(src: dict, t: float, secs: float, minimap: tuple, out: Path) -> None:
    import bisect
    i = bisect.bisect_left(src["frames"], t)
    f, n0 = next((f, n0) for f, n0 in reversed(src["files"]) if n0 <= i)
    boxes = YUV + ",".join(f"drawbox=x={a}:y={b}:w={c - a}:h={d - b}:color=black:t=fill" for a, b, c, d in [minimap, *COVER])
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{(i - n0) / 60:.4f}", "-i", str(f), "-frames:v",
                    str(round(secs * 60)), "-vf", boxes + ",format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-threads", "4", "-an", "-map_metadata", "-1", "-movflags", "+faststart", str(out)], check=True)
    os.utime(out, (1.7e9, 1.7e9))


def score(d: Path, answers: Path) -> str:
    key, right, n, out = json.load(open(d / KEY, encoding="utf-8"))["clips"], 0, 0, []
    for x in open(answers, encoding="utf-8"):
        w = x.lower().split()
        if len(w) < 2 or w[1] not in ("bot", "human"):
            continue
        true = "bot" if key[f"clip_{int(w[0]):02d}"]["bot"] else "human"
        if "remembered" in w:
            out.append(f"{w[0]}: left out (remembered)")
            continue
        n, right = n + 1, right + (w[1] == true)
        out.append(f"{w[0]}: said {w[1]}, was {true}{' - right' if w[1] == true else ''}{' (sure)' if 'sure' in w else ''}")
    chance = sum(math.comb(n, k) for k in range(right, n + 1)) / 2 ** n
    return "\n".join(out + [f"{right} of {n} right; by guessing that many or more: {chance:.2f}"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cut")
    c.add_argument("--bot", type=Path, required=True)
    c.add_argument("--hunt", type=int, default=None)
    c.add_argument("--user", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--leave-out", type=float, nargs=2, action="append", default=[], metavar=("A", "B"))
    c.add_argument("--n", type=int, default=7)
    c.add_argument("--secs", type=float, default=15.0)
    c.add_argument("--seed", type=int, default=None)
    c.add_argument("--minimap", type=int, nargs=4, default=(0, 0, 215, 195), help="the minimap window's rectangle")
    s = sub.add_parser("score")
    s.add_argument("dir", type=Path)
    s.add_argument("answers", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "score":
        print(score(a.dir, a.answers))
        return 0
    if a.out.exists() and any(a.out.iterdir()):
        raise SystemExit(f"{a.out} is not empty")
    a.out.mkdir(parents=True, exist_ok=True)
    rng, clips = random.Random(a.seed), []
    for bot, stay in ((True, a.bot), (False, a.user)):
        src = source(stay, a.secs, a.hunt if bot else None, bot, a.leave_out if bot else ())
        print(f"{'bot' if bot else 'user'}: {sum(y - x for x, y in src['free']):.0f} s of play outside rests in {len(src['free'])} spans")
        clips += [(bot, stay, src, t) for t in pick(src["free"], a.n, a.secs, rng)]
    rng.shuffle(clips)
    key = {}
    for i, (bot, stay, src, t) in enumerate(clips, 1):
        name = f"clip_{i:02d}"
        cut(src, t, a.secs, tuple(a.minimap), a.out / f"{name}.mp4")
        key[name] = {"bot": bot, "stay": stay.name, "t": round(t, 2)}
    json.dump({"seed": a.seed, "secs": a.secs, "clips": key}, open(a.out / KEY, "w", encoding="utf-8"), indent=1)
    print(f"{len(clips)} clips -> {a.out}; the key: {KEY} (not for the one who labels)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
