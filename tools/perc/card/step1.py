"""PLAN-card-perception step 1's gate, read off a `record --card` recording (neuro/card/record.py).

    python tools/perc/card/step1.py gate RUN [--typed TEXT]    every row beside the plan's number
    python tools/perc/card/step1.py sheet RUN [--out PNG]      the window's places: the frame where each was found, the
                                                               window's rectangle drawn (by eye: is it right?)

The rows (PLAN-card-perception, step 1):
  rate      59.9-60.0 frames a second; no frame off the card's beat by more than 2 ms (record.beat: a line through each
            2 s - the card's clock wanders against this PC's by milliseconds over minutes); none missing
  looks     none older than 34 ms at 30 looks a second (looks.npy: `record --card --looks 30`)
  read-back every frame of the video decoded = the bytes that came in (crc.npy, taken as each frame arrived)
  window    the places of window.jsonl, with the share of the hotkey bar's pixels equal to the model's
  keys      each key's down and up once, nothing added (keys.jsonl, written by `neuro forward`); --typed TEXT: the
            characters typed in Notepad, in order (e.g. ten times 1234567890), against the downs
"""
import argparse
import json
import sys
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
import frames as fr  # noqa: E402
from neuro.card.record import ages, beat  # noqa: E402


def rows(run: Path, typed: str = "", readback: bool = True) -> list:
    out = []
    lines = [json.loads(x) for x in (run / "frames.jsonl").read_text(encoding="utf-8").splitlines()]
    v = fr.Video(run)
    t0 = json.loads((run / "session.json").read_text(encoding="utf-8")).get("epoch")
    b = beat([r["t"] for r in lines])
    out.append(("rate", f"{b['fps']:.3f} a second over {b['n']} frames ({b['n'] / 60:.0f} s), missing {b['missing']}",
                "59.9-60.0", 59.9 <= round(b["fps"], 1) <= 60.0 and b["missing"] == 0))
    out.append(("beat", f"farthest frame {b['off_max_ms']:.2f} ms, {b['off_over_2ms']} over 2 ms; gaps p50 / p99 / "
                        f"max {' / '.join(f'{x:.2f}' for x in b['gap_ms'])} ms", "none over 2 ms", b["off_over_2ms"] == 0))
    if (run / "looks.npy").exists():
        a = ages(np.load(run / "looks.npy"))
        out.append(("looks", f"{a['n']} looks, age p50 / p99 / max {' / '.join(f'{x:.1f}' for x in a['ms'])} ms, "
                             f"{a['over_34ms']} older than 34", "none older than 34 ms", a["over_34ms"] == 0))
    drops = sum(1 for r in lines if r.get("drop"))
    out.append(("video", f"{len(v)} frames in the video, {drops} dropped by the recorder", "none dropped", drops == 0))
    if readback and (run / "crc.npy").exists():
        crc = np.load(run / "crc.npy")
        want = [int(c) for c, r in zip(crc, lines) if not r.get("drop")]
        bad = [i for i in range(len(v)) if (f := v.raw(i)) is None or zlib.crc32(f) != want[i]]
        out.append(("read-back", f"{len(v) - len(bad)} of {len(v)} frames byte for byte" +
                    (f"; first differing: {bad[:5]}" if bad else ""), "all", not bad))
    places = [json.loads(x) for x in (run / "window.jsonl").read_text(encoding="utf-8").splitlines()]
    out.append(("window", "; ".join(f"frame {p['n']}: " + (f"({p['x']}, {p['y']}) {'odd' if p['x'] & 1 else 'even'}, "
                                                        f"bar {p['bar'][0]:.3f} / {p['bar'][1]:.3f}"
                                                        if not p.get("lost") else "lost") for p in places),
                "right on each place (by eye: sheet)", None))
    kf = run / "keys.jsonl"
    if kf.exists():
        ks = [json.loads(x) for x in kf.read_text(encoding="utf-8").splitlines()]
        down, twice, orphan, downs = set(), 0, 0, []
        for k in ks:
            if k["down"]:
                twice += k["key"] in down
                down.add(k["key"])
                downs.append(k["key"])
            else:
                orphan += k["key"] not in down
                down.discard(k["key"])
        marked = sum(1 for k in ks if any(m in k for m in ("end", "deadman", "refused")))
        ok = not twice and not orphan and not down
        text = f"{len(downs)} presses, {len(ks)} lines; a down twice {twice}, an up without its down {orphan}, " \
               f"left down {len(down)}, the board's own ups {marked}"
        if typed:
            got = "".join(d for d in downs if len(d) == 1)
            text += f"; typed {'=' if got == typed else '!='} the text ({len(got)} characters)"
            ok = ok and got == typed
        out.append(("keys", text, "each down and up once, none added", ok))
    else:
        out.append(("keys", "no keys.jsonl (no `neuro forward` ran)", "each down and up once", False))
    v.close()
    return out


def sheet(run: Path, png: Path) -> None:
    import cv2
    from neuro.card.space import Card
    v = fr.Video(run)
    places = [json.loads(x) for x in (run / "window.jsonl").read_text(encoding="utf-8").splitlines()]
    tiles = []
    for p in places:
        i = v.at.get(p["n"])
        f = v.raw(i) if i is not None else None
        if f is None:
            continue
        rgb = cv2.cvtColor(np.ascontiguousarray(f), cv2.COLOR_YUV2BGR_YUYV)
        if not p.get("lost"):
            x, y = p["x"], p["y"]
            cv2.rectangle(rgb, (x - 1, y - 1), (x + 1366, y + 768), (0, 0, 255), 2)
            k = fr.read(run, fr.name_of(p["n"]))
            if k is not None:                                     # the window's own corner, as K made back, 1:1
                rgb[:150, :250] = Card(x, "cpu").to_bgr(k)[:150, :250]
        small = cv2.resize(rgb, (960, 540), interpolation=cv2.INTER_AREA)
        cv2.putText(small, f"frame {p['n']}: " + ("lost" if p.get("lost") else f"({p['x']}, {p['y']})"), (10, 530),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        tiles.append(small)
    v.close()
    if not tiles:
        raise SystemExit("no place to show")
    cv2.imwrite(str(png), np.vstack(tiles))
    print(png)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate")
    g.add_argument("run", type=Path)
    g.add_argument("--typed", default="")
    g.add_argument("--no-readback", action="store_true", help="skip decoding every frame (minutes on a long recording)")
    s = sub.add_parser("sheet")
    s.add_argument("run", type=Path)
    s.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    if a.cmd == "sheet":
        sheet(a.run, a.out or a.run / "window_sheet.png")
        return 0
    res = rows(a.run, a.typed, not a.no_readback)
    for name, got, want, ok in res:
        print(f"{name:10s} {'MET' if ok else 'MISSED' if ok is False else 'look'}   {got}   (the plan: {want})")
    (a.run / "gate.json").write_text(json.dumps([dict(zip(("row", "got", "plan", "met"), r)) for r in res], indent=1),
                                     encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
