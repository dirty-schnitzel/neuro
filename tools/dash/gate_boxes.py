"""PLAN-dashboard step 5's gates, the card half (the bot's boxes on the picture), no game: the real dashboard on the FHD
monitor, its picture and its boxes from a recorded card hunt.

    python tools/dash/gate_boxes.py g52 RUN --card STAY [--from 17] [--seconds 42] [--n 200]
        G5.2: the hunt replayed with its recorded picture (tools/dash/replay.py --card), every layer on. On N sampled looks:
        what the dashboard drew (its test hook's `boxes`) against ticks.jsonl's `timings.draw`, every shape, both ways; each
        of those looks then drawn by the same GPU pass into a back buffer read here, every box's four corners and lines,
        our pole, the throw area's edges and the heading's mark looked for at the record's px in their colour. Reported:
        how long after a look's frame its boxes reached the screen (Present returned)
    python tools/dash/gate_boxes.py delay RUN [--seconds 60] [--rounds 3]
        G5.5: gate_6a's synthetic picture (a number in each frame) and its desktop meter, with RUN's own snapshots 30 a second;
        every layer off and every layer on in turn, `--rounds` times each -> arrival to the desktop, passed over
    python tools/dash/gate_boxes.py read RUN [--measure FILE]
        G5.3 on a finished hunt: `parts.draw`, the record's growth; G5.2's list against the same look's other fields (the
        throw area, where drawn, from our feet: its air looks counted at our feet / at the floor); with the dashboard's
        --measure file G5.4's lag
-> F:\\dev\\maple-corpus\\work\\dashboard-plan\\step5c\\ (`--out`)"""
import argparse
import json
import random
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "tools" / "dash", ROOT / "tools" / "dash" / "card", ROOT / "tools" / "perc", ROOT / "tests"):
    sys.path.insert(0, str(p))
OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\step5c")
PY = sys.executable
ALL = "mobs,us,target,throw,goto,floor"
PREFIX = "neuro.dash.gate5"


def ticks(run: Path) -> list:
    return [json.loads(x) for x in (run / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]


def dash(seconds, extra):
    return subprocess.Popen([PY, "-m", "neuro", "dash", "--mode", "card", "--screen", "1", "--prefix", PREFIX, "--seconds",
                             str(seconds), *map(str, extra)], cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True)


def pct(v, ps=(50, 99, 100)):
    import numpy as np
    return [round(float(x), 3) for x in np.percentile(v, ps)] if len(v) else []


# ---------------------------------------------------------------------------------------------- G5.2
def back(shapes: list) -> dict:
    """What the drawn shapes say, in the record's own form (the heading as its mark)."""
    out = {}
    for s in shapes:
        if s[0] == "mob":
            out.setdefault("mobs", {})[s[1]] = [*s[3:7]], s[2]
        elif s[0] == "target":
            out.setdefault("mobs", {})[s[1]] = [*s[2:6]], None
            out["target"] = s[1]
        else:
            out[s[0]] = list(s[1:])
    return out


def differ(draw: dict, shapes: list) -> list:
    """Every shape of the record that is not drawn as it says, and every one drawn that it does not hold."""
    got, bad = back(shapes), []
    want = {m[0]: (m[1:5], m[5]) for m in draw.get("mobs") or ()}
    have = got.get("mobs", {})
    bad += [f"mob {i}: {want.get(i)} drawn {have.get(i)}" for i in want.keys() | have.keys()
            if i not in want or i not in have or want[i][0] != have[i][0] or have[i][1] not in (None, want[i][1])]
    shown = draw.get("target") if draw.get("target") in want else None         # (a target off the picture has no box)
    if shown != got.get("target"):
        bad.append(f"target {draw.get('target')} drawn {got.get('target')}")
    for k in ("us", "throw", "floor"):
        if draw.get(k) != got.get(k):
            bad.append(f"{k} {draw.get(k)} drawn {got.get(k)}")
    a, b = draw.get("goto"), got.get("goto")
    if a is None or b is None:
        bad += [f"goto {a} drawn {b}"] if (a is None) != (b is None) else []
    else:
        side = [(-1 if v < 0 else 1 if v >= n else 0) for v, n in zip(a, (1366, 700))]
        if b[2:] != side or any(not s and not any(side) and v != w for s, v, w in zip(side, a, b)) or \
                not (0 <= b[0] < 1366 and 0 <= b[1] < 700):
            bad.append(f"goto {a} drawn {b}")
    return bad


def pixels(rows: list) -> dict:
    """Each look's layers through the GPU pass, one at a time on grey, its back buffer read: the record's px in the layer's
    colour. A point under a number or under a later box of the same layer is not judged."""
    import numpy as np
    import test_dash_boxes as T
    from neuro.dash import boxes as X
    b, cols, looked, bad = T.Bench(), X.rgb(T.theme()), {}, []
    try:
        for n, d in rows:
            def shot(name, d=d):
                return b.shot(X.triangles(X.shapes(d, {**dict.fromkeys(X.OPEN, False), name: True}), cols), T.grey())

            def judge(img, layer, pts, colour, tol):
                for x, y in pts:
                    if 0 <= x < 1366 and 0 <= y < 768:
                        looked[layer] = looked.get(layer, 0) + 1
                        if not T.is_colour(img[y, x], colour, tol):
                            bad.append((n, layer, x, y, img[y, x].tolist()))
            boxes = d.get("mobs") or []
            img = shot("mobs") if boxes else None
            for k, m in enumerate(boxes):
                if m[5] != 1:                                  # (dashed and grey ones are see-through: their list is checked)
                    continue
                pts = [(m[1], m[2]), (m[3] - 1, m[2]), (m[1], m[4] - 1), (m[3] - 1, m[4] - 1), ((m[1] + m[3]) // 2, m[4] - 1)]
                low = max(m[2] - 2, X.DIGIT_H)                # (a box at the picture's top has its number on its own line)
                own = (m[1], low - X.DIGIT_H, m[1] + 7 * len(str(m[0])) + 2, low)
                over = [own] + [(o[1] - 2, o[2] - 18, o[3] + 24, o[4] + 2) for o in boxes[k + 1:]]
                judge(img, "mobs", [p for p in pts if not any(o[0] <= p[0] <= o[2] and o[1] <= p[1] <= o[3] for o in over)],
                      "white", 3)
            t = next((m for m in boxes if m[0] == d.get("target")), None)
            if t:
                judge(shot("target"), "target", [(t[1], t[2]), (t[3] - 1, t[4] - 1)], "yellow", 3)
            if d.get("us"):
                judge(shot("us"), "us", [(d["us"][0], d["us"][1] - 25)], "cyan", 3)
            if d.get("goto"):
                x, y, dx, dy = X.at_edge(*d["goto"][:2])
                judge(shot("goto"), "goto", [(x, y) if dx or dy else (x, y - 14)], "accent", 3)
            for name in ("throw", "floor"):                    # the px where its own lines run differ from the bare grey
                if not d.get(name):
                    continue
                v, img = d[name], shot(name)
                line = [(v[0], v[1]), (v[3], v[4]), (v[3], v[5]), (v[0], v[2])] if name == "throw" else \
                    list(zip(v[::2], v[1::2]))
                for (x0, y0), (x1, y1) in zip(line, line[1:]):
                    x, y = round((x0 + x1) / 2), round((y0 + y1) / 2)
                    if 2 <= x < 1364 and 2 <= y < 766:
                        looked[name] = looked.get(name, 0) + 1
                        near = img[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3)
                        if not T.is_colour(near, "blue_top" if name == "throw" else "green", 24).any():
                            bad.append((n, name, x, y, img[y, x].tolist()))
    finally:
        b.close()
    return {"points": looked, "wrong": len(bad), "first_wrong": bad[:8]}


def lag(measure: dict) -> dict:
    """From a look's frame arriving to its boxes on the screen (their first Present), and every picture's boxes' age."""
    import numpy as np
    sh = np.array([r for r in measure["hole"]["shown"] if len(r) > 6 and r[5] and r[6]], float)
    if not len(sh):
        return {}
    _, k = np.unique(sh[:, 5], return_index=True)
    f = sh[np.sort(k)]
    return {"looks_shown": len(f), "first_shown_ms_p50_p99_max": pct(1000 * (f[:, 2] - f[:, 6])),
            "boxes_age_on_every_picture_ms": pct(1000 * (sh[:, 2] - sh[:, 6])), "pictures": len(measure["hole"]["shown"]),
            "pictures_with_boxes": len(sh)}


def g52(a):
    rows = {r["n"]: r["timings"]["draw"] for r in ticks(a.run)
            if r["timings"].get("draw") and a.t_from + 1.5 < r["obs"]["t"] < a.t_from + a.seconds - 1}
    pick = sorted(random.Random(5).sample(sorted(rows), min(a.n, len(rows))))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "g52_ticks.json").write_text(json.dumps(pick), encoding="utf-8")
    d = dash(a.seconds + 9, ["--dump", a.out / "g52_dump.jsonl", "--dump-ticks", a.out / "g52_ticks.json", "--measure",
                             a.out / "g52_measure.json", "--layers", ALL])
    time.sleep(4)
    r = subprocess.run([PY, str(ROOT / "tools" / "dash" / "replay.py"), str(a.run), "--card", str(a.card), "--from", str(a.t_from),
                        "--seconds", str(a.seconds), "--prefix", PREFIX], cwd=str(ROOT), capture_output=True, text=True)
    d.communicate()
    dumped = {x["tick"]: x["boxes"] for x in map(json.loads, (a.out / "g52_dump.jsonl").read_text("utf-8").splitlines())
              if "boxes" in x}
    m = json.loads((a.out / "g52_measure.json").read_text(encoding="utf-8"))
    shown = {int(x[5]) for x in m["hole"]["shown"]}
    bad = {n: x for n in pick if n in dumped and (x := differ(rows[n], dumped[n]))}
    kinds = {}
    for n in pick:
        for s in dumped.get(n, ()):
            kinds[s[0]] = kinds.get(s[0], 0) + 1
    floors = {tuple(rows[n]["floor"]) and rows[n]["goto"][2] for n in pick if rows[n].get("goto") and rows[n].get("floor")}
    res = {"run": str(a.run), "replay": r.stdout.strip().splitlines(), "sampled": len(pick), "not_dumped": [n for n in pick if n not in dumped],
           "on_the_screen": sum(n in shown for n in pick), "shapes": kinds, "looks_that_differ": len(bad),
           "first": dict(list(bad.items())[:3]), "headed_for_nodes": sorted(floors), "pixels": pixels([(n, rows[n]) for n in pick]),
           "lag": lag(m), "hole_error": m["hole"]["error"], "cpu_pct_of_one_core": m["cpu_pct_of_one_core"], "paint_ms": m["paint_ms"]}
    res["gate"] = {"every shape the record's": not bad and not res["not_dumped"], "its pixels": not res["pixels"]["wrong"]}
    (a.out / "g52.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


# ---------------------------------------------------------------------------------------------- G5.5
def owner(a):
    """The synthetic card (paths_common) at 60 a second and the run's snapshots at 30, as a card hunt puts them."""
    import paths_common as C
    from neuro.card import share, source
    from neuro.dash.link import snapshot
    C.high_priority()
    clear = lambda x0, y0, x1, y1: not (x0 < 310 and y0 < 64 and x1 > 20) and y1 < 700          # noqa: E731
    snaps = []                                             # (the frames' numbers, drawn at (40..264, 24) and (.., 720), stay clear)
    for r in ticks(a.run):
        d = r["timings"].get("draw")
        if not d or r["mode"] == "AFTER":
            continue
        d["mobs"] = [m for m in d.get("mobs") or () if clear(m[1] - 4, m[2] - 20, m[3] + 30, m[4])]
        if "throw" in d and not clear(min(d["throw"][0], d["throw"][3]), d["throw"][4], max(d["throw"][0], d["throw"][3]), 500):
            del d["throw"]
        if "goto" in d and d["goto"][0] < 330 and d["goto"][1] < 100:
            del d["goto"]
        if "floor" in d and max(d["floor"][1::2]) > 695:
            del d["floor"]
        o = r["obs"]
        snaps.append(snapshot(r["n"], o["t"], r["mode"], {"hp": o["hp_now"], "hp_max": o["hp_max"], "mp": o["mp_now"],
                                                          "mp_max": o["mp_max"]}, r["timings"], {"hunt": 1, "map_name": "gate"}))
    stop, arrivals = threading.Event(), []
    sh = share.Share("serve", say=lambda m: None, prefix=PREFIX)
    sh.link.about(hunts=True, keys="bot")
    sh.link.phase("hunting", False)

    class Fixed:
        where = held = (C.CUT_X, C.CUT_Y)
    sh.finder = Fixed()
    reader = source.Reader(C.synth_frames(C.synth_buffers(), log=arrivals, stop=stop), [sh.tap]).start()
    end, k, nxt = time.perf_counter() + a.seconds, 0, time.perf_counter()
    while time.perf_counter() < end and not Path(a.stop).exists():
        s = snaps[k % len(snaps)]
        sh.link.poll()
        sh.link._put(k + 1, {**s, "tick": k + 1, "t": k / 30, "t0": time.perf_counter() - k / 30 - 0.03, "arrival": None})
        k, nxt = k + 1, nxt + 1 / 30
        time.sleep(max(0.0, nxt - time.perf_counter()))
    stop.set()
    reader.close()
    sh.close()
    Path(a.owner_out).write_text(json.dumps({"arrivals": arrivals}), encoding="utf-8")


def arm(a, layers: str, tag: str) -> dict:
    import gate_6a as G
    import paths_common as C
    from paths_run import analyse
    stopf, own_out, mf = a.out / "delay.stop", a.out / f"delay_{tag}_owner.json", a.out / f"delay_{tag}_measure.json"
    stopf.unlink(missing_ok=True)
    own = subprocess.Popen([PY, __file__, "owner", str(a.run), "--seconds", str(a.seconds + 25), "--stop", str(stopf),
                            "--owner-out", str(own_out)], cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(3.0)
    d = dash(a.seconds + 9, ["--measure", mf, "--layers", layers])
    time.sleep(6.0)
    pid = G.block_pid(PREFIX + ".cmd")
    meter = C.Meter(*G.HOLE).start()
    if meter.error:
        raise RuntimeError(meter.error)
    t_lo, c_lo = time.perf_counter() + 0.5, G.proc_cycles(pid)
    time.sleep(a.seconds)
    t_hi, c_hi = time.perf_counter(), G.proc_cycles(pid)
    if tag.endswith("0"):
        meter.screenshot(a.out / f"delay_{tag}.png")
    meter.close()
    d.communicate()
    stopf.write_text("stop", encoding="utf-8")
    own.communicate()
    arrivals = json.loads(own_out.read_text(encoding="utf-8"))["arrivals"]
    res, per = analyse(arrivals, meter.rows, t_lo, t_hi)
    m = json.loads(mf.read_text(encoding="utf-8"))
    sel = [r for r in m["hole"]["shown"] if t_lo <= r[1] <= t_hi]
    return {"delays": [1000 * x for x in per.values()], "n": res["n_frames"], "passed_over": res["passed_over"],
            "per_s": res["shown_per_s"], "present_ms": [1000 * (r[2] - r[1]) for r in sel], "updates": res["desktop_updates"],
            "with_boxes": sum(bool(r[5]) for r in sel) / max(1, len(sel)), "error": m["hole"]["error"],
            "cpu": round(100 * (c_hi - c_lo) / a.hz / (a.seconds + 0.5), 2), "lag": lag(m), "paint_ms": m["paint_ms"]}


def delay(a):
    import paths_common as C
    C.high_priority()
    a.out.mkdir(parents=True, exist_ok=True)
    a.hz = C.cycle_hz()
    got = {"off": [], "on": []}
    for k in range(a.rounds):
        for tag in (("off", "on") if k % 2 == 0 else ("on", "off")):
            r = arm(a, ALL if tag == "on" else "none", f"{tag}{k}")
            got[tag].append(r)
            print(tag, k, "arrival -> desktop p50 / p99 / max", pct(r["delays"]), "passed over", r["passed_over"], "of", r["n"],
                  "| Present returned", pct(r["present_ms"]), f"| boxes on {r['with_boxes']:.0%} of the pictures, cpu {r['cpu']} %",
                  r["error"], flush=True)
    res = {}
    for tag, rs in got.items():
        res[tag] = {"n": sum(r["n"] for r in rs), "delay_ms_p50_p99_max": pct(sum((r["delays"] for r in rs), [])),
                    "present_ms": pct(sum((r["present_ms"] for r in rs), [])), "passed_over": sum(r["passed_over"] for r in rs),
                    "each_round": [{"delay": pct(r["delays"]), "passed_over": r["passed_over"], "updates": r["updates"], "cpu": r["cpu"],
                                    "with_boxes": round(r["with_boxes"], 4), "lag": r["lag"], "paint_ms": r["paint_ms"],
                                    "error": r["error"]} for r in rs]}
    a0, a1 = res["off"]["delay_ms_p50_p99_max"], res["on"]["delay_ms_p50_p99_max"]
    res["gate"] = {"p50 +": round(a1[0] - a0[0], 3), "p50 <= +0.5 ms": a1[0] - a0[0] <= 0.5, "p99 +": round(a1[1] - a0[1], 3),
                   "p99 <= +1 ms": a1[1] - a0[1] <= 1.0,
                   "no more passed over": res["on"]["passed_over"] <= res["off"]["passed_over"]}
    (a.out / "delay.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({"off": {k: v for k, v in res["off"].items() if k != "each_round"},
                      "on": {k: v for k, v in res["on"].items() if k != "each_round"}, "gate": res["gate"]}, indent=1))


# ---------------------------------------------------------------------------------------------- a finished hunt
def floor_at(floor, x) -> float:
    """The drawn floor's height at x (its corners [x, y, ...]); nan: none there."""
    if not floor:
        return float("nan")
    xs, ys = floor[0::2], floor[1::2]
    for i in range(1, len(xs)):
        if xs[i - 1] <= x <= xs[i]:
            return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / max(xs[i] - xs[i - 1], 1e-9)
    return float("nan")


def read(a):
    rows = [r for r in ticks(a.run) if "draw" in r["timings"]]
    lists = [r for r in rows if r["timings"]["draw"]]
    ms = [r["timings"]["parts"]["draw"] for r in rows]
    size = [len(json.dumps(r["timings"]["draw"])) + 10 for r in rows]
    whole = [len(json.dumps(r)) for r in rows]
    bad, target, throws = [], None, []
    for r in rows:
        tm, d, cam = r["timings"], r["timings"]["draw"], r["obs"]["scene_cam"]
        tr, u = tm.get("track"), tm.get("u")
        if not d or not tr or not u:
            target = None
            continue
        near = lambda p, q: abs(p - q) <= 1                                                      # noqa: E731
        if tr["us"] and not (near(d["us"][0], tr["us"][0] - cam[0]) and near(d["us"][1], tr["us"][1] - cam[1])
                             and d["us"][2] == tr["us"][3]):
            bad.append((r["n"], "us"))
        if "throw" in d and tr["us"]:            # (absent between throws: drawn only for a while after one)
            x, y, place, side = tr["us"]
            th, (fx, fy) = d["throw"], (x - cam[0], y - cam[1])
            if not near(th[0] - fx, side * 65):
                bad.append((r["n"], "throw x"))
            throws.append((r["n"], place, fy - (th[1] + th[2]) / 2, floor_at(d.get("floor"), fx) - fy))
        by = {m[0]: m for m in tr["mobs"]}
        for m in d.get("mobs") or ():
            x, y = by[m[0]][2] - cam[0], by[m[0]][3] - cam[1]
            # (the client's box of a pose may end above the feet: Line 1's mobs 10-17 px, their rb y < 0)
            if not (m[1] - 1 <= x <= m[3] + 1 and m[2] < m[4] <= y + 1) and by[m[0]][5] != "hit":
                bad.append((r["n"], "mob", m[0]))
        for c in u.get("choices") or ():
            if c["goal"] == "combat":
                target = c["target"]
        if d.get("target") is not None and d["target"] != target:
            bad.append((r["n"], "target"))
        pick = ((u["goals"].get("combat") or {}).get("terms", {}).get("where") or {}).get("pick")
        go = [x for x in u["acts"] if x["act"] == "go"]
        if go and ("goto" not in d or not near(d["goto"][0], go[-1]["x"] - cam[0])):
            bad.append((r["n"], "goto", pick))
    # the throw area's height: its centre a fixed `up` over OUR FEET (the band's own, read off the standing looks), so in
    # the air too; drawn from the floor under us instead (before 2026-12-28) it sits that far lower in a jump
    up = sorted(off for _, place, off, _ in throws if place == "stand") or [float("nan")]
    up = up[len(up) // 2]
    air = [(n, off, gap) for n, place, off, gap in throws if place == "air"]
    bad += [(n, "throw y") for n, _, off, _ in throws if not abs(off - up) <= 1]
    res_throw = {"looks_with_a_throw": len(throws), "its_centre_over_our_feet_px": up, "air_looks_with_a_throw": len(air),
                 "air: at our feet": sum(abs(off - up) <= 1 for _, off, _ in air),
                 "air: at the floor under us, not our feet": sum(abs(off - up) > 1 and abs(off + gap - up) <= 1
                                                                 for _, off, gap in air)}
    res = {"looks": len(rows), "with_a_list": len(lists), "parts.draw ms p50 p99 max": pct(ms),
           "publish ms p50 p99 max": pct([r["timings"]["parts"].get("publish", 0) for r in rows]),
           "growth_pct": round(100 * sum(size) / (sum(whole) - sum(size)), 2), "list_bytes": pct(size),
           "against_the_looks_other_fields": {"wrong": len(bad), "first": bad[:6]}, "throw": res_throw,
           "gate": {"p99 <= 0.10 ms": pct(ms)[1] <= 0.10}}
    if a.measure:
        res["lag"] = lag(json.loads(Path(a.measure).read_text(encoding="utf-8")))
    print(json.dumps(res, indent=1))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"read_{a.run.name}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("g52", "delay", "read", "owner"))
    ap.add_argument("run", type=Path)
    ap.add_argument("--card", type=Path)
    ap.add_argument("--from", dest="t_from", type=float, default=17.0)
    ap.add_argument("--seconds", type=float, default=None)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--measure")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--stop", default="")
    ap.add_argument("--owner-out", default="")
    a = ap.parse_args()
    if a.seconds is None:
        a.seconds = {"g52": 42.0, "delay": 60.0}.get(a.what, 60.0)
    {"g52": g52, "delay": delay, "read": read, "owner": owner}[a.what](a)


if __name__ == "__main__":
    main()
