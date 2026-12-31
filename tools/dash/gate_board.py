"""PLAN-dashboard step 2's gates on the replayer (no game): the real dashboard (`python -m neuro dash`) beside
tools/dash/replay.py playing step 1's hunt into the blocks.

    python tools/dash/gate_board.py shot  [--run RUN] [--from 427] [--at 6] [--mode card] [--offscreen | --screen N]
        the dashboard's window grabbed `--at` seconds into the replay, beside the approved mock-up -> OUT/shot_*.png;
        --screen N: shown on that monitor and the REAL screen grabbed (mss), for G2.5
    python tools/dash/gate_board.py g22   [--run RUN] [--n 200 | 0 = every tick]
        G2.2: the whole hunt at real time; the widgets' test hook dumps what they show on 200 sampled ticks, then
        every value is compared with ticks.jsonl (read here, formatted here), the Log's lines with log.txt, the Keys'
        rows with keys.jsonl -> OUT/g22.json
    python tools/dash/gate_board.py cost  [--run RUN] [--seconds 600] [--picture-hz 58 | 0]
        G2.3: on the real screen, the dashboard's CPU (% of one core) and its whole-window paint times -> OUT/cost_*.json

OUT = F:\\dev\\maple-corpus\\work\\dashboard-plan\\step2\\. The replayer and the dashboard run as two processes on
their own block names (a serve beside them is not disturbed).
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "v2" / "dash_g1" / "20261218_182251_1"
OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\step2")
MOCK = Path(r"F:\dev\maple-corpus\work\dashboard-plan\mock\mockup14_1920x1080.png")
PY = sys.executable
CASTS = ("jump_shot", "ground_shot", "back_shot", "held_shot", "keep")


def start_replay(run, prefix, t_from=0.0, seconds=None, picture_hz=0.0):
    cmd = [PY, str(ROOT / "tools" / "dash" / "replay.py"), str(run), "--prefix", prefix, "--from", str(t_from)]
    cmd += ["--seconds", str(seconds)] if seconds else []
    cmd += ["--picture-hz", str(picture_hz)] if picture_hz else []
    return subprocess.Popen(cmd, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def dash(prefix, mode, extra, offscreen=False):
    env = dict(os.environ, **({"QT_QPA_PLATFORM": "offscreen"} if offscreen else {}))
    return subprocess.Popen([PY, "-m", "neuro", "dash", "--mode", mode, "--prefix", prefix] + extra, cwd=str(ROOT),
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


# ---------------------------------------------------------------------------------------------- shot
def shot(a):
    """The dashboard in this process, grabbed at a moment of the replay."""
    if a.offscreen:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    sys.path.insert(0, str(ROOT))
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QImage, QPainter
    from neuro.dash.app import Dashboard
    prefix = f"neuro.gate.{uuid.uuid4().hex[:8]}"
    ns = argparse.Namespace(mode=a.mode, character="JenkinsJob2", screen=a.screen, prefix=prefix, seconds=0, dump=None,
                            dump_ticks=None, measure=None)
    d = Dashboard(ns, say=print)
    rp = start_replay(a.run, prefix, a.t_from, a.at + 3)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"shot_{a.mode}_{a.t_from:g}s{'_screen' if a.screen is not None and not a.offscreen else ''}.png"

    def grab():
        if a.screen is not None and not a.offscreen:           # the REAL screen (G2.5), not the widget's own paint
            import mss
            import numpy as np
            from PySide6.QtWidgets import QApplication
            g = QApplication.screens()[a.screen].geometry()
            with mss.mss() as m:
                raw = np.asarray(m.grab({"left": g.x(), "top": g.y(), "width": g.width(), "height": g.height()}))
            rgb = np.ascontiguousarray(raw[:, :, :3])
            img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format_BGR888).copy()
        else:
            img = d.board.grab().toImage()
        img.save(str(out))
        mock = QImage(str(MOCK))
        side = QImage(img.width() * 2 + 20, img.height(), QImage.Format_RGB32)
        side.fill(0x202020)
        p = QPainter(side)
        p.drawImage(0, 0, img)
        p.drawImage(img.width() + 20, 0, mock)
        p.end()
        side.save(str(out.with_name(out.stem + "_beside_mockup.png")))
        print(out, "tick", (d.view.snap or {}).get("tick"))
        d.close()
    QTimer.singleShot(int(a.at * 1000), grab)
    d.run()
    rp.wait(30)
    print(rp.stdout.read())


# ---------------------------------------------------------------------------------------------- G2.2
def fmt(v, nd=2):
    return "-" if v is None else f"{v:.{nd}f}"


def expected(rec):
    """What the widgets must show for one tick, from its record alone (this file's own reading of ticks.jsonl)."""
    tm, o = rec["timings"], rec["obs"]
    u = tm.get("u") or {}
    opts = u.get("options") or []
    ch = [c for c in u.get("choices") or () if c.get("goal") == "combat"]
    bv = max(opts, key=lambda x: x["V"])["name"] if opts else None
    tu = max(opts, key=lambda x: x["u"])["name"] if opts else None
    rows = [{"name": x["name"], "target": "-" if x.get("target") is None else str(x["target"]),
             "gain": fmt(x.get("gain")), "secs": fmt(x.get("secs")), "V": fmt(x.get("V")),
             "habit": fmt(x.get("habit"), 3), "u": fmt(x.get("u")), "p": fmt(x.get("p"), 3),
             "best V": x["name"] == bv, "top u": x["name"] == tu} for x in opts]
    acts = [x for x in u.get("acts") or () if x.get("goal", "combat") == "combat"]
    cg = (u.get("goals") or {}).get("combat") or {}
    exp = tm.get("exp") or {}
    drawn = ch[0] if ch else None
    row = next((x for x in opts if drawn and x["name"] == drawn["chosen"]), None)
    return {"rows": rows, "decided": bool(ch), "drawn": drawn and (drawn["chosen"], drawn["target"]),
            "state": (cg.get("terms") or {}).get("state") or "-", "n_acts": len(acts),
            "not_played": bool(drawn and row and "turn" in row and not any(x.get("act") in CASTS for x in acts)),
            "exp": [exp.get(k) for k in ("hour", "last5", "total")], "mobs": len((tm.get("track") or {}).get("mobs") or ()),
            "t": o["t"], "total": tm.get("total_ms"), "brain_u": u.get("ms"), "gap": tm.get("gap_ms"),
            "work": None if tm.get("perceive_ms") is None else tm["perceive_ms"] + (tm.get("brain_ms") or 0),
            "fit": (tm.get("parts") or {}).get("fit"), "down": tm.get("down") or [], "keys": tm.get("keys") or []}


def compare(d, e) -> list:
    """-> the mismatches of one dumped tick."""
    bad = []
    c, st, x, tk = d["combat"], d["status"], d["exp"], d["tick_w"]
    got = [{k: r[k] for k in ("name", "target", "gain", "secs", "V", "habit", "u", "p")} | {
        "best V": "best V" in r["marks"], "top u": "top u" in r["marks"]} for r in c["rows"]]
    if got != e["rows"]:
        bad.append(("combat rows", got, e["rows"]))
    if c["decided"] != e["decided"]:
        bad.append(("decided", c["decided"], e["decided"]))
    if e["drawn"] and ([c["drawn"]["name"], c["drawn"]["target"]] != list(e["drawn"]) or not c["drawn"]["now"]):
        bad.append(("drawn", c["drawn"], e["drawn"]))
    if e["drawn"] and [r["name"] for r in c["rows"] if "drawn" in r["marks"]] != [e["drawn"][0]]:
        bad.append(("drawn mark", [r["name"] for r in c["rows"] if "drawn" in r["marks"]], e["drawn"]))
    if c["head"][0] != f"Combat: {e['state']}":
        bad.append(("state", c["head"][0], e["state"]))
    if ("the drawn shot was not played" in c["head"]) != e["not_played"]:
        bad.append(("not played", c["head"], e["not_played"]))
    if (c["head"][1] == "played: nothing") != (e["n_acts"] == 0):
        bad.append(("played", c["head"][1], e["n_acts"]))
    want_x = ["-" if v is None else f"{v:,.0f}" for v in e["exp"]]
    if [x["hour"], x["last5"], x["total"]] != want_x:
        bad.append(("exp", x, want_x))
    want_s = [f"run {e['t']:.1f} s", "tick -" if e["total"] is None else f"tick {e['total']:.0f} ms",
              "brain -" if e["brain_u"] is None else f"brain {e['brain_u']:.2f} ms", f"mobs tracked {e['mobs']}"]
    if [st["run"], st["tick"], st["brain"], st["mobs"]] != want_s:
        bad.append(("status", [st["run"], st["tick"], st["brain"], st["mobs"]], want_s))
    want_w = "-" if e["work"] is None else f"{e['work']:.1f} of 33.3 ms"
    if tk["work"] != want_w or (e["fit"] is not None and tk["groups"][0][1] != round(e["fit"], 1)):
        bad.append(("tick", tk["work"], tk["groups"][0], want_w, e["fit"]))
    lit = set(d["keys"]["lit"])
    want_lit = set(e["down"]) | {k for _, k, dn in e["keys"] if dn}
    if lit != want_lit:
        bad.append(("lit", sorted(lit), sorted(want_lit)))
    painted = d.get("painted") or {}
    if painted.get("combat") is not None and painted["combat"] != c:
        bad.append(("combat painted != shown", d["tick"]))
    return bad


def g22(a):
    recs = {}
    with open(a.run / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            recs[r["n"]] = r
    sample = sorted(random.Random(2).sample(sorted(recs), a.n)) if a.n else sorted(recs)
    OUT.mkdir(parents=True, exist_ok=True)
    tag = f"g22_{a.n or 'all'}"
    (OUT / f"{tag}_ticks.json").write_text(json.dumps(sample), encoding="utf-8")
    prefix = f"neuro.gate.{uuid.uuid4().hex[:8]}"
    dump = OUT / f"{tag}_dump.jsonl"
    secs = (recs[max(recs)]["obs"]["t"] - recs[min(recs)]["obs"]["t"]) + 20
    ds = dash(prefix, "window", ["--dump", str(dump), "--dump-ticks", str(OUT / f"{tag}_ticks.json"),
                                 "--seconds", str(secs)], offscreen=True)
    time.sleep(3)
    rp = start_replay(a.run, prefix)
    print("replaying", a.run, f"({secs:.0f} s) ...", flush=True)
    rp_out = rp.communicate()[0]
    ds_out = ds.communicate(timeout=60)[0]
    rows = [json.loads(x) for x in dump.read_text(encoding="utf-8").splitlines() if x.strip()]
    end = next(r for r in rows if r.get("end"))
    dumps = {r["tick"]: r for r in rows if not r.get("end")}
    bad = {t: compare(dumps[t], expected(recs[t])) for t in sample if t in dumps}
    missing = [t for t in sample if t not in dumps]
    # the Log: log.txt's lines, in order, each once
    log = [x for x in (a.run / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()]
    shown = [(t + " " + s).strip() if t else s for _, t, s in end["lines"]]
    want = [x.strip() for x in log]
    nums = [k for k, _, _ in end["lines"]]
    # the Keys: keys.jsonl's events, each once
    kj = [json.loads(x) for x in (a.run / "keys.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    want_k = [[k["t"], k["key"], k["down"]] for k in kj]
    kinds = {"decided": [t for t in sample if expected(recs[t])["decided"]],
             "with acts": [t for t in sample if expected(recs[t])["n_acts"]],
             "drawn shot not played": [t for t in sample if expected(recs[t])["not_played"]],
             "with key events": [t for t in sample if expected(recs[t])["keys"]]}
    res = {"run": str(a.run), "sampled": len(sample), "of_which": {k: len(v) for k, v in kinds.items()},
           "mismatched_by_kind": {k: sum(bool(bad.get(t)) for t in v) for k, v in kinds.items()}, "dumped": len(sample) - len(missing), "missing": missing,
           "mismatched_ticks": {t: b for t, b in bad.items() if b}, "mismatches": sum(len(b) for b in bad.values()),
           "log": {"lines_txt": len(want), "shown": len(shown), "equal": shown == want,
                   "repeated": len(nums) - len(set(nums)), "lost_by_reader": end["lost_lines"],
                   "first_diff": next(([i, shown[i] if i < len(shown) else None, want[i] if i < len(want) else None]
                                       for i in range(max(len(shown), len(want)))
                                       if i >= len(shown) or i >= len(want) or shown[i] != want[i]), None)},
           "keys": {"keys_jsonl": len(want_k), "seen": len(end["keys_seen"]), "equal": end["keys_seen"] == want_k,
                    "repeated": len(end["keys_seen"]) - len({tuple(k) for k in end["keys_seen"]})},
           "replay": rp_out.strip().splitlines()[-1:], "dash": ds_out.strip().splitlines()[-3:]}
    (OUT / f"{tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "mismatched_ticks"}, indent=1, default=str))
    print("mismatched ticks:", list(res["mismatched_ticks"])[:10])


# ---------------------------------------------------------------------------------------------- G2.3
def cost(a):
    OUT.mkdir(parents=True, exist_ok=True)
    prefix = f"neuro.gate.{uuid.uuid4().hex[:8]}"
    tag = f"cost_{a.mode}_pic{a.picture_hz:g}_{a.seconds:g}s"
    out = OUT / f"{tag}.json"
    mode = a.mode if a.picture_hz else "local"
    ds = dash(prefix, mode, ["--measure", str(out), "--seconds", str(a.seconds)]
              + (["--screen", str(a.screen)] if a.screen is not None else []))
    time.sleep(3)
    rp = start_replay(a.run, prefix, a.t_from, a.seconds + 5, a.picture_hz)
    print(ds.communicate()[0])
    rp.wait(60)
    print(rp.stdout.read())
    print(out.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("shot", "g22", "cost"))
    ap.add_argument("--run", type=Path, default=RUN)
    ap.add_argument("--from", dest="t_from", type=float, default=0.0)
    ap.add_argument("--at", type=float, default=6.0)
    ap.add_argument("--mode", default="card")
    ap.add_argument("--screen", type=int, default=None)
    ap.add_argument("--offscreen", action="store_true")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--picture-hz", type=float, default=58.0)
    a = ap.parse_args()
    {"shot": shot, "g22": g22, "cost": cost}[a.what](a)


if __name__ == "__main__":
    main()
