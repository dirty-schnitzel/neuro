"""SINGLE MOMENTS OF THE USER with a mob close and no shot on offer (clear_close_table.py: what a moment is), look by look, with the pictures.

    python tools/brain/clear_close_look.py          twelve of the Swamp's (CF, K3), two of a kind at most -> OUT\\look.txt, look_1.png, look_2.png"""
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
if __name__ == "__main__" and sys.argv[1:] != ["pick"]:         # (the moments are picked by a process of its own: the two libraries want another neuro/ each)
    subprocess.run([sys.executable, __file__, "pick"], check=True)
    import cf_lib as L
import clear_close_table as T  # noqa: E402

W, H, AT = 420, 260, (0.0, 0.15, 0.3, 0.5, 0.75, 1.1)


def chosen() -> list:
    M, n, out = [m for s in ("CFt", "K3t") for m in T.moments(T.user(s)) if not m["shots_before"]], {}, []
    for what in ("step, shot back", "hop off", "hop past", "through", "at once", "floor", "walk on", "walk in", "punch"):
        v = [m for m in M if m["what"] == what]
        for m in (v[len(v) // 3::max(1, len(v) // 2)] or v)[:2]:
            if len(out) < 12:
                out.append(m)
    return out


def main():
    import cv2
    rows = []
    with open(T.OUT / "look.txt", "w", encoding="utf-8") as f:
        for k, m in enumerate(pickle.loads((T.OUT / "look.pkl").read_bytes()), 1):
            h, u, q = m["h"], m["u"], m["q"]
            print(f"\n{k}. {h.name} {u:.2f} s: {m['what']}; the mob (kind {m['m']['kind']}, {m['m']['left']} casts left) {m['m']['dx']:+.0f} px, its body {m['gap']:.0f} off, dy {m['m']['dy']:+.0f}; the bot's step {[(s['side'], round(s['need'] or 0)) for s in m['case']['steps']]}; "
                  f"why no shot there { {a: b for (a, sd), b in m['m']['why'].items() if sd == m['side']} }; the next star +{m['wait']:.2f} s, {q['kind']} to {q['side']:+d}, at {q['target']} hit {q['hit']}; hit within 2.5 s {m['hit']}; came: {m['cause']}", file=f)
            for d in np.arange(-0.5, min(m["wait"], 2.5) + 0.35, 0.1):
                i = min(len(h.t) - 1, int(np.searchsorted(h.t, u + d)))
                r = min(int(np.searchsorted([w[0] for w in h.rows], u + d)), len(h.rows) - 1)
                down = [n for n, v in h.keys.items() if any(a <= u + d < b for a, b in v)]
                print(f"   {d:+.1f}  x {h.x[i]:6.0f} y {h.y[i]:5.0f} {h.place[i]}  offer {h.rows[r][7] or '-'}  keys {' '.join(down):24s} mobs " + "  ".join(f"{w[0]}:{w[2] - h.x[i]:+.0f},{w[3] - h.y[i]:+.0f}{'' if w[5] else ' dying'}{'' if w[6] >= 1 else ' doomed'}" for w in sorted(h.rows[r][8], key=lambda w: abs(w[2] - h.x[i]))[:4]), file=f)
            name = {"CFt": "CF", "K3t": "K3"}[h.name]
            line = []
            for d in AT:
                p = L.frame(name, u + d)
                i = min(len(h.t) - 1, int(np.searchsorted(h.t, u + d)))
                cam = CAM[name][i] if name in CAM else None
                cx, cy = (p.shape[1] // 2, p.shape[0] // 2) if cam is None or not np.isfinite(cam).all() else (int(h.x[i] - cam[0]), int(h.y[i] - cam[1]) - 40)
                cx, cy = min(max(cx, W // 2), p.shape[1] - W // 2), min(max(cy, H // 2), p.shape[0] - H // 2)
                c = p[cy - H // 2:cy + H // 2, cx - W // 2:cx + W // 2].copy()
                cv2.putText(c, f"{k} {m['what']} +{d:.2f}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                line.append(c)
            rows.append(np.hstack(line))
    for n in (0, 1):
        cv2.imwrite(str(T.OUT / f"look_{n + 1}.png"), np.vstack(rows[6 * n:6 * n + 6]))


CAM = {}
if __name__ == "__main__" and sys.argv[1:] == ["pick"]:
    (T.OUT / "look.pkl").write_bytes(pickle.dumps(chosen(), 4))
elif __name__ == "__main__":
    for s in ("CF", "K3"):
        cp = L.capload.Cap(L.I.CARD[s])
        CAM[s] = np.asarray(cp.cam, float) if hasattr(cp, "cam") else None
        print(s, None if CAM[s] is None else (CAM[s].shape, CAM[s][5000]), cp.me[5000])
    main()
