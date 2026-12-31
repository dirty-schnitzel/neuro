"""The hidden name tag (PLAN-tracker "The hidden name tag"): what every hole measurement needs from a kept replay, small.

    python tools/perc/track/hidden_cache.py K3 H2 ...     -> OUT/cache/<short>.pkl, 3 processes at most, idle priority

Per frame: name, t, camera C, the exact tag (x, y, w, h) or None, the tag list, the fit's mob boxes, the minimap's place
(map_pos), scene_share, HP, the moving
backgrounds' places (X). OUT = CORPUS/work/track-plan/hidden-tag. `load(short)` gives it back, `CAPS` the captures.
"""
import ctypes
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORK = Path(r"F:\dev\maple-corpus\work")
OUT = WORK / "track-plan" / "hidden-tag"
CAPS = {"K1": "20261222_163004_card#0", "K2": "20261222_173034_card#0", "K3": "20261222_205124_card#0",
        "K4": "20261222_230306_card#0", "N5": "20261222_235309_card#0", "H2": "20261224_094232_card#0",
        "B1": "20261226_104310_card#0"}


def idle():
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def load(s) -> dict:
    return pickle.loads((OUT / "cache" / f"{s}.pkl").read_bytes())


def make(s):
    rows = []
    for f in sorted((WORK / CAPS[s] / "track").glob("rows_*.pkl")):
        for r in pickle.loads(f.read_bytes()):
            a = r["facts"]
            rows.append(dict(frame=r["frame"], t=r["t"], C=r["C"], tag=a.get("tag"), tags=a.get("tags") or [],
                             map_pos=r["map_pos"], me_map=r["me_map"], share=a.get("scene_share"), hp=a.get("hp"),
                             look=a.get("tag_look"), patches=a.get("patches") or [],
                             X={m[0]: m[1] for m in a.get("movers") or [] if m[1] is not None},
                             fit=[(m.get("mob"), m.get("pose"), m.get("feet"), m.get("box")) for m in a.get("fit") or []]))
    (OUT / "cache").mkdir(parents=True, exist_ok=True)
    (OUT / "cache" / f"{s}.pkl").write_bytes(pickle.dumps(dict(cap=CAPS[s], rows=rows), protocol=5))
    print(s, len(rows), rows[0], flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--one":
        idle()
        make(sys.argv[2])
    else:
        todo, live = sys.argv[1:], []
        while todo or live:
            while todo and len(live) < 3:
                live.append(subprocess.Popen([sys.executable, __file__, "--one", todo.pop(0)], cwd=ROOT))
            live.pop(0).wait()
