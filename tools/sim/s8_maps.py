"""PLAN-simulator, step 8: EVERY MAP WITH A SCENE once, off screen, with no window of Windows' and no graphics card. A SIMULATION: nothing here reads the game or sends it a key.

    python tools/sim/s8_maps.py play [--workers 4]     each map: loaded, 5 s played by hand, a picture of it, 5 s of the bot -> s8/maps.jsonl, s8/maps/<id>.png
    python tools/sim/s8_maps.py tell                   the faults, the times, the maps by what the simulator does not do on them -> s8/maps.txt
    python tools/sim/s8_maps.py sheet                  the pictures small on a few sheets -> s8/maps_<n>.png

BY HAND  Neuralz walks right, throws held, jumps, walks left, climbs (up), lies down; 60 pictures a second, each drawn. THE BOT plays the same map from the start for 5 s, his buffs his own, as in
         the app. A fault = an exception of any of it, our body out of the map, the word SIMULATION not on the picture, a picture of one colour, a mob of the map without a picture."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "sim")]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s8")
KEYS = ((0.3, "right", 1), (0.8, "attack", 1), (1.4, "jump", 1), (1.5, "jump", 0), (2.0, "right", 0), (2.1, "left", 1), (2.6, "attack", 0), (2.9, "jump", 1), (3.0, "jump", 0), (3.4, "left", 0),
        (3.5, "up", 1), (4.2, "up", 0), (4.3, "down", 1), (4.8, "down", 0))


def one(map_id: int) -> dict:
    import numpy as np
    from neuro.sim import maps as M
    from neuro.sim.app.session import Session, settings_of
    from neuro.sim.draw.paint import MARK, bgr
    now, r, a = time.perf_counter, {"map": map_id, "name": M.name(map_id), "faults": [], "gaps": [g.word for g in M.about(map_id).gaps]}, None
    try:
        t0 = now()
        s = Session(settings_of(map_id, "Neuralz", 1), OUT / "play")
        r["load_s"], keys, cost = round(now() - t0, 2), list(KEYS), []
        by = {v: k for k, v in s.roles.items()}
        for i in range(1, 301):
            while keys and keys[0][0] <= i / 60:
                t, role, down = keys.pop(0)
                s.press(t, by[role], bool(down))
            b = now()
            q = s.picture(i / 60)
            cost.append(1000 * (now() - b))
        a = bgr(q)
        q.save(str(OUT / "maps" / f"{map_id}.png"))
        x, y, w, h = MARK
        v = [json.loads(line) for line in s.file.read_text(encoding="utf-8").splitlines()]
        st, u = s.w.state(), s.w.us()
        r |= {"p50": round(float(np.median(cost)), 2), "p99": round(float(np.percentile(cost, 99)), 2), "max": round(max(cost), 2), "mobs": len(st.mobs), "fill": s.w.fill, "events": len(s.w.events),
              "casts": sum(e.what == "cast" for e in s.w.events), "place": u.place}
        if not (a[y:y + h, x:x + w] == bgr(s.painter.mark)).all():
            r["faults"].append("no SIMULATION on it")
        if float(a[100:690].std()) < 5:
            r["faults"].append("a picture of one colour")
        r["faults"] += [f"no picture of mob {k}" for k in s.w.map.files if not s.art.mob.get(k)]
        r["faults"] += [f"fell: {q['error']}" for q in v if "error" in q]
        s.close()
    except Exception as e:                                                      # noqa: BLE001 (whatever it is, it is a row)
        r["faults"].append(f"by hand: {type(e).__name__}: {e}")
    try:
        s = Session(settings_of(map_id, "Neuralz", 1, "the bot"), OUT / "play")
        t0 = now()
        while s.w.t < 5.0 and s.bot.stop is None:
            s.bot.to(min(5.0, s.w.t + 0.25))
        r |= {"bot_s": round(now() - t0, 2), "bot_casts": sum(e.what == "cast" for e in s.w.events), "bot_stop": s.bot.stop}
        s.picture(None)
        s.close()
        if any("error" in json.loads(line) for line in s.file.read_text(encoding="utf-8").splitlines()):
            r["faults"].append("the bot fell out of the map")
    except Exception as e:                                                      # noqa: BLE001
        r["faults"].append(f"the bot: {type(e).__name__}: {e}")
    return r


def work(ids: list) -> None:
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication
    app = QApplication([])                                                      # noqa: F841
    for i in ids:
        print("ROW", json.dumps(one(i), default=float), flush=True)


def play(a) -> None:
    from neuro.sim.experiment import live_hunt
    from neuro.sim.maps import maps
    hunt = live_hunt()
    n = min(a.workers, 2 if hunt else 4)
    print(f"a live hunt: {hunt}; {n} workers")
    ids = a.ids or maps()
    (OUT / "maps").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    p = [subprocess.Popen([sys.executable, __file__, "work", *map(str, ids[i::n])], stdout=subprocess.PIPE, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}) for i in range(n)]
    rows = [json.loads(x[4:]) for q in p for x in q.communicate()[0].splitlines() if x.startswith("ROW ")]
    f = OUT / "maps.jsonl"
    old = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if a.ids and f.exists() else []           # (some maps again: the others' rows stay)
    f.write_text("".join(json.dumps(r) + "\n" for r in [r for r in old if r["map"] not in a.ids] + rows), encoding="utf-8")
    for r in rows:
        if r["faults"]:
            print(r["map"], r["name"], r["faults"])
    print(f"{len(rows)} of {len(ids)} maps, {sum(bool(r['faults']) for r in rows)} with a fault, {time.time() - t0:.0f} s")


def tell(_) -> None:
    import numpy as np
    from neuro.sim import maps as M
    rows = [json.loads(x) for x in (OUT / "maps.jsonl").read_text(encoding="utf-8").splitlines()]
    out = [f"{len(rows)} maps; with a fault: {sum(bool(r['faults']) for r in rows)}"]
    for r in rows:
        out += [f"  {r['map']} {r['name']}: {'; '.join(r['faults'])}"] if r["faults"] else []
    for k in ("load_s", "p50", "p99", "max", "mobs", "casts", "bot_s", "bot_casts"):
        v = np.array([r[k] for r in rows if k in r], float)
        out.append(f"{k:10} median {np.median(v):.2f}   5-95 % {np.percentile(v, 5):.2f} - {np.percentile(v, 95):.2f}   most {v.max():.2f}")
    out.append(f"the bot stopped by himself: {[(r['map'], r['bot_stop']) for r in rows if r.get('bot_stop')]}")
    by: dict = {}
    for m in M.maps():
        for g in M.about(m).gaps:
            by.setdefault(g.word, []).append(m)
    out.append(f"nothing of its own missing: {sum(not M.about(m).gaps for m in M.maps())}")
    for w, v in sorted(by.items(), key=lambda q: -len(q[1])):
        out += [f"{w}: {len(v)}", "    " + "; ".join(f"{M.name(m)} ({m})" for m in v)]
    (OUT / "maps.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(x[:400] for x in out))


def sheet(_) -> None:
    from PIL import Image, ImageDraw
    from neuro.sim import maps as M
    ids, w, h, across = M.maps(), 320, 180, 9
    for n in range(0, len(ids), 81):
        im = Image.new("RGB", (across * (w + 6), 9 * (h + 22)), (28, 30, 38))
        d = ImageDraw.Draw(im)
        for k, m in enumerate(ids[n:n + 81]):
            x, y = k % across * (w + 6), k // across * (h + 22)
            f = OUT / "maps" / f"{m}.png"
            if f.exists():
                im.paste(Image.open(f).convert("RGB").resize((w, h)), (x, y))
            d.text((x + 4, y + h + 4), f"{M.name(m)} ({m})", (255, 255, 255))
        im.save(OUT / f"maps_{n // 81 + 1}.png")


if __name__ == "__main__":
    if sys.argv[1:2] == ["work"]:
        work([int(x) for x in sys.argv[2:]])
        sys.exit()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("play", "tell", "sheet"))
    ap.add_argument("ids", type=int, nargs="*")
    ap.add_argument("--workers", type=int, default=4)
    q = ap.parse_args()
    {"play": play, "tell": tell, "sheet": sheet}[q.what](q)
