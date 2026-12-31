"""Simulator plan, measurement C: the bot's hunt 2 (capture H2) as mv_s2_lib's casts, written to OUR folder (c/casts_H2.pkl), nothing into movement-plan.

    python tools/sim/c_h2.py"""
import ctypes
import pickle
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / p) for p in ("tools/nav", "tools/brain", "")]
import mv_s2_lib as L  # noqa: E402

L.REACH["H2"], L.WALK["H2"] = 250.0, 150.0
d = L.build("H2")
Path("F:/dev/maple-corpus/work/simulator-plan/c/casts_H2.pkl").write_bytes(pickle.dumps(d, protocol=4))
print({k: v for k, v in d["info"].items() if k != "KD"}, len(d["casts"]), len(d["kills"]), len(d["hits"]))
