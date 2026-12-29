"""Movement plan, item 0, question 6: other players in the card captures. Source: I0/players/<cap>.pkl (mv_i0_card.py
players: the tracker's players.py over the kept replay, as mv_h_players_run did for the first wave).

    python tools/brain/mv_i0_players.py          the shares of time with players in view -> I0/players.json
`others(s)`: the "player" tracks that are really other players: our own pet (its tag is 66 px wide; on 24 cases by eye the
pet was 3 of K1's 12 and 8 of K2's 12, the EXP lines at the screen's corner 1 and 2, a damage number 2) and tracks under
1 s are left out: width 65-67; width < 45 with a median distance to us < 200 px (the pet's tag half hidden).

From K3 on also: a track that stays within 40 px of a tracked mob = the mob's own name tag (4 of K3's 12 by eye). Not on K1 / K2,
whose numbers other agents already use.

    python tools/brain/mv_i0_players.py sheet    12 "player" tracks each of K1, K2, by eye -> I0/players_<K>.png
"""
import json
import pickle
import sys

import numpy as np

import mv_i0_card as I
import mv_h_players as PL

PATH = {"REF": I.WORK / "movement-plan" / "H" / "players" / "20261210_103325_2_0.pkl",
        **{k: I.OUT / "players" / (I.CARD[k].replace("#", "_") + ".pkl") for k in I.CARD
           if (I.OUT / "players" / (I.CARD[k].replace("#", "_") + ".pkl")).exists()}}


def spans(s, least=0.0):
    r, by, end, dur = PL.tracks(PATH[s])
    return r, {i: v for i, v in by.items() if v[-1][0] - v[0][0] >= least}, dur


def others(s, capid=None):
    from capload import Cap
    r, by, dur = spans(s, 1.0)
    w = {t["id"]: t["w"] for t in r["tracks"]}
    if s not in I.CARD:
        return r, by, dur
    c = Cap(capid or I.CARD[s])
    out = {}
    for i, v in by.items():
        k = np.searchsorted(c.T, [a[0] for a in v[::10]]).clip(0, c.n - 1)
        d = np.hypot(c.me[k, 0] - [a[1] for a in v[::10]], c.me[k, 1] - [a[2] for a in v[::10]])
        near = np.isfinite(d).any() and np.nanmedian(d) < 200
        if s not in ("K1", "K2") and not (65 <= w[i] <= 67 or w[i] < 45 and near):
            # a mob's own name tag ("Lv. 31 ...", shown once it is hit): it stays on a tracked mob, under its feet
            on = [min((max(abs(m[2] - a[1]), abs(m[3] - a[2])) for m in c.mobs[j]), default=999) for a, j in zip(v[::10], k)]
            if np.median(on) < 40:
                continue
        if not (65 <= w[i] <= 67 or w[i] < 45 and near):
            out[i] = v
    return r, out, dur


def share(r, by):
    T = np.array([f["t"] for f in r["frames"]])
    n = np.zeros(len(T), int)
    for v in by.values():
        n[np.searchsorted(T, v[0][0]):np.searchsorted(T, v[-1][0], "right")] += 1
    return T, n


def main():
    out = {}
    for s in PATH:
        r, by, dur = others(s)
        T, n = share(r, by)
        mov = {i: v for i, v in by.items() if np.ptp([a[1] for a in v]) > 60}
        _, m = share(r, mov)
        out[s + " others"] = d = dict(tracks=len(by), any=round(float((n > 0).mean()), 3), two=round(float((n > 1).mean()), 3),
                                      moving=round(float((m > 0).mean()), 3), blocks_5min=[
            round(float((n[(T >= b * 300) & (T < b * 300 + 300)] > 0).mean()), 2) for b in range(int(T[-1] // 300) + 1)],
            moving_blocks=[round(float((m[(T >= b * 300) & (T < b * 300 + 300)] > 0).mean()), 2) for b in range(int(T[-1] // 300) + 1)])
        print(s, "others", d)
    for s in PATH:
        for least in (0.0, 1.0, 3.0):
            r, by, dur = spans(s, least)
            T = np.array([f["t"] for f in r["frames"]])
            n = np.zeros(len(T), int)
            for v in by.values():
                n[np.searchsorted(T, v[0][0]):np.searchsorted(T, v[-1][0], "right")] += 1
            life = [v[-1][0] - v[0][0] for v in by.values()]
            blocks = [round(float((n[(T >= b * 300) & (T < b * 300 + 300)] > 0).mean()), 2) for b in range(int(T[-1] // 300) + 1)]
            out[f"{s} >= {least} s"] = d = dict(tracks=len(by), a_min=round(len(by) / dur * 60, 1), any=round(float((n > 0).mean()), 3),
                                                two=round(float((n > 1).mean()), 3), life=PL.H.q(life, 1), widths=len({r_["w"] for r_ in r["tracks"] if r_["id"] in by}),
                                                blocks_5min=blocks)
            print(s, least, d)
    (I.OUT / "players.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def sheet(s):
    import cv2
    I.allow_card_clips()
    import frames as F
    from keys_anatomy import stay_dir
    run, _ = stay_dir(I.CARD[s])
    r, by, _ = spans(s)
    rng = np.random.default_rng(1)
    ids = sorted(rng.permutation(sorted(by))[:12].tolist())
    fr = r["frames"]
    T = np.array([f["t"] for f in fr])
    from capload import Cap
    c = Cap(I.CARD[s])
    tiles = []
    for i in ids:
        v = by[i]
        t, x, y = v[len(v) // 2][:3]
        k = int(np.searchsorted(T, t))
        p = F.picture(run, f"{k:06d}.png")
        cx, cy = int(x - c.cam[k][0]), int(y - c.cam[k][1])
        cv2.circle(p, (cx, cy), 6, (0, 0, 255), 2)
        q = cv2.copyMakeBorder(p, 160, 160, 200, 200, cv2.BORDER_CONSTANT)[cy + 160 - 130:cy + 160 + 70, cx + 200 - 170:cx + 200 + 170]
        q = q.copy()
        cv2.putText(q, f"{i} t{t:.1f} life {v[-1][0] - v[0][0]:.1f}s", (4, 14), 0, 0.45, (0, 255, 255), 1)
        tiles.append(cv2.resize(q, (340, 200)))
    cv2.imwrite(str(I.OUT / f"players_{s}.png"), np.vstack([np.hstack(tiles[a:a + 4]) for a in range(0, 12, 4)]))


if __name__ == "__main__":
    if "sheet" in sys.argv:
        for k in [a for a in sys.argv[1:] if a in I.CARD] or ("K1", "K2"):
            sheet(k)
    else:
        main()
