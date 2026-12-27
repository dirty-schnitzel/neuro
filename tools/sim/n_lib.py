"""Letter n, shared: a capture's casts (movement plan S2), its kept replay per frame (camera, tracked mobs) and its pictures.

    c = Cap("REF"); c.casts; c.kills; c.at(t) -> the kept row's index; c.name[i]; c.cam[i]; c.mobs[i] {id: (kind, x, y, state)}
    c.pic(i) -> the BGR picture of kept row i (a card capture's K turned back by Card.to_bgr), decoded on the CPU
Rows are cached (small) in the output folder n/cache.
"""
import ctypes, json, os, pickle, sys
from pathlib import Path
import numpy as np
os.environ["CUDA_VISIBLE_DEVICES"] = ""
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/brain"), str(ROOT / "tools/perc"), str(ROOT)]
import cv2
cv2.setNumThreads(1)
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()), 0x40)
CORPUS = Path(r"F:\dev\maple-corpus")
OUT = CORPUS / "work/simulator-plan/n"
(OUT / "cache").mkdir(parents=True, exist_ok=True)
S2, KEPT = CORPUS / "work/movement-plan/S2", "track"        # (7c: tools/sim/s7c_stars.py names other folders)
CAPS = dict(REF="20261210_103325_2#0", JJ2="20261210_001917_1#0", M1="20261126_200826_2#0", M2="20261126_202434_4#0",
            K1="20261222_163004_card#0", K4="20261222_230306_card#0", N5="20261222_235309_card#0",
            K3="20261222_205124_card#0", CF="20261226_233516_card#0")


class Cap:
    def __init__(self, s):
        self.s, self.id = s, CAPS[s]
        d = pickle.loads((S2 / f"casts_{s}.pkl").read_bytes())
        self.casts, self.kills, self.info, self.root = d["casts"], d["kills"], d["info"], d["root"]
        f = OUT / "cache" / f"rows_{s}.pkl"
        if not f.exists():
            base = CORPUS / "work" / self.id
            td = base / KEPT
            if not list(td.glob("rows_*.pkl")):
                td = next(x for x in base.glob("*") if list(x.glob("rows_*.pkl")))
            T, N, C, M, ME = [], [], [], [], []
            for p in sorted(td.glob("rows_*.pkl")):
                for r in pickle.loads(p.read_bytes()):
                    T.append(r["t"]); N.append(r["frame"]); C.append(r.get("cam") or (np.nan, np.nan))
                    ME.append(r.get("me_map") or (np.nan, np.nan))
                    M.append({m["id"]: (m["mob"], m["x"], m["y"], m["state"]) for m in r.get("shadow") or []})
            f.write_bytes(pickle.dumps((np.array(T), N, np.array(C, float), M, np.array(ME, float)), protocol=5))
        self.T, self.name, self.cam, self.mobs, self.me = pickle.loads(f.read_bytes())
        import frames as fr
        self.fr = fr
        self.clip = fr.clip(self.id, False, "tools/sim/n_lib.py", card=True)
        self.card = None
        if "card" in self.id:
            from neuro.card.space import Card
            self.card = Card

    def rid(self, k):
        return self.root.get(k, k)

    def at(self, t):
        return int(min(np.searchsorted(self.T, t), len(self.T) - 1))

    def pic(self, i):
        return self.fr.picture(self.clip.run, self.name[i]) if self.card else self.fr.read(self.clip.run, self.name[i])

    def mob(self, i, r, back=40):
        """mob r at row i, or where it was last seen in the `back` rows before -> (kind, x, y, state) or None"""
        for j in range(i, max(i - back, -1), -1):
            for k, m in self.mobs[j].items():
                if self.rid(k) == r:
                    return m
        return None
