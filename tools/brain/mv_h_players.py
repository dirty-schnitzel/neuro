"""PLAN-movement, measurement H, task 3: CAN OTHER PLAYERS SERVE AS MORE HUMANS? The player tracks of the bank (made by
mv_h_players_run.py and, for the older captures, by the tracker plan's step 4b): how many seconds, how long a track,
how noisy a position, which movement features they give - and those features beside the user's and the bot's, all read
the same way: positions alone, contiguous windows of 20 s, no keys. No name is read or kept (a track has a number).

    python tools/brain/mv_h_players.py      -> <H>/players.json
"""
import json
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402

warnings.simplefilter("ignore")
DT = H.DT
WIN = 20.0
OLD = Path(r"F:\dev\maple-corpus\work\track-plan\step4b")
NEW = H.OUT / "players"
FE = ("move_share", "turns_p", "lrl_p", "stops", "still_p90", "jumps", "air_share", "jump_run", "hop_chain", "speed_cv",
      "visits", "rope_share")


class Pos:
    """positions alone on the 20 Hz grid + the same jump rule as mv_h_lib.derive"""

    def __init__(self, t, x, y, place, node):
        g = np.arange(t[0], t[-1], DT)
        i = np.searchsorted(t, g, "right") - 1
        ok = g - t[i] <= 0.12
        self.t = g
        self.x, self.y = np.where(ok, x[i], np.nan), np.where(ok, y[i], np.nan)
        self.place, self.node = np.where(ok, place[i], "?"), np.where(ok, node[i], 0)
        self.fill()

    def fill(self):
        n = len(self.t)
        for a, b in H.runs_of(np.isnan(self.x) | (self.place == "?")):
            if a == 0 or b >= n or b - a > 8:
                continue
            w = np.arange(1, b - a + 1) / (b - a + 1)
            self.x[a:b] = self.x[a - 1] + w * (self.x[b] - self.x[a - 1])
            self.y[a:b] = self.y[a - 1] + w * (self.y[b] - self.y[a - 1])
            s = a - 1 if self.place[a - 1] == "a" else b
            self.place[a:b], self.node[a:b] = self.place[s], self.node[s]
        self.v = np.full(n, np.nan)
        if n > 5:
            self.v[2:-2] = (self.x[4:] - self.x[:-4]) / (4 * DT)
        self.v[np.abs(self.v) > 500] = np.nan


def windows(p):
    """features of every full 20 s window without a hole"""
    out, k = [], int(WIN / DT)
    good = ~np.isnan(p.x) & (p.place != "?")
    for a, b in H.runs_of(good):
        for s in range(a, b - k + 1, k):
            x, y, pl, nd, v = p.x[s:s + k], p.y[s:s + k], p.place[s:s + k], p.node[s:s + k], np.nan_to_num(p.v[s:s + k])
            f = {"move_share": float((np.abs(v) > 30).mean())}
            tr = H._turns(np.where(np.abs(v) > 50, np.sign(v), 0).astype(int))
            f["turns_p"] = len(tr) * 60 / WIN
            f["lrl_p"] = int((np.diff(tr) * DT <= 1).sum()) * 60 / WIN
            st = [(d - c) * DT for c, d in H.runs_of((pl == "s") & (np.abs(v) < 20))]
            f["stops"] = sum(0.3 <= z <= 3 for z in st) * 60 / WIN
            f["still_p90"] = float(np.percentile(st, 90)) if st else 0.0
            js, last, gaps, run = [], None, [], []
            for c, d in H.runs_of(pl == "a"):
                if c == 0 or d >= k or pl[c - 1] != "s" or d - c > 60:
                    continue
                rise = y[c - 1] - y[c:d + 1].min()
                if rise >= 35 or (pl[d] == "r" and rise >= 12):
                    js.append(c)
                    run.append(abs(v[c - 1]) > 60)
                    if last is not None:
                        gaps.append((c - last) * DT <= 0.25)
                last = d
            f["jumps"], f["air_share"] = len(js) * 60 / WIN, float((pl == "a").mean())
            f["jump_run"] = float(np.mean(run)) if len(run) >= 2 else np.nan
            f["hop_chain"] = float(np.mean(gaps)) if len(gaps) >= 2 else np.nan
            mv = np.abs(v)[np.abs(v) > 30]
            f["speed_cv"] = float(mv.std() / mv.mean()) if len(mv) > 20 else np.nan
            q = [n for i, n in enumerate(nd) if pl[i] == "s" and n]
            f["visits"] = sum(a != b for a, b in zip(q[:-1], q[1:])) * 60 / WIN
            f["rope_share"] = float((pl == "r").mean())
            out.append(f)
    return out


def tracks(path):
    r = pickle.loads(path.read_bytes())
    cls = {t["id"]: t["cls"] for t in r["tracks"]}
    end = {t["id"]: (t["end"], t["w"]) for t in r["tracks"]}
    by = {}
    for f in r["frames"]:
        for i, x, y, place, node, seen in f["players"]:
            if seen and cls.get(i) == "player":
                pl = place if isinstance(place, str) else ("stand", "air", "fly", "rope")[place]
                by.setdefault(i, []).append((f["t"], x, y, pl[0].replace("f", "a"), node))
    dur = r["frames"][-1]["t"] - r["frames"][0]["t"]
    return r, by, end, dur


def main():
    caps = {}
    for p in sorted(OLD.glob("*_t4b4.pkl")):
        caps[p.name.replace("_t4b4.pkl", "")] = p
    for p in sorted(NEW.glob("*.pkl")):
        caps[p.stem] = p
    out, W, tot = {}, [], []
    noise_x, noise_y, seen_share = [], [], []
    for c, p in caps.items():
        r, by, end, dur = tracks(p)
        lens = []
        for i, v in by.items():
            t = np.array([a[0] for a in v])
            life = t[-1] - t[0]
            lens.append(life)
            tot.append((c, i, life))
            if life < 2:
                continue
            x, y = np.array([a[1] for a in v], float), np.array([a[2] for a in v], float)
            pl, nd = np.array([a[3] for a in v]), np.array([a[4] for a in v])
            dtm = np.median(np.diff(t))
            seen_share.append(len(t) * dtm / max(life, 1e-9))
            # noise: the second difference of x over single frames while it goes one way or stands (its spread / sqrt 6)
            ok = (np.diff(t)[1:] < 0.03) & (np.diff(t)[:-1] < 0.03)
            d2 = (x[2:] - 2 * x[1:-1] + x[:-2])[ok]
            if len(d2) > 60:
                noise_x.append(float(np.percentile(np.abs(d2), 90)))
                s = pl[1:-1][ok] == "s"
                noise_y.append(float(np.mean(np.abs(y[2:] - y[1:-1])[ok][s] > 1)) if s.sum() > 30 else np.nan)
            if life >= WIN:
                ws = windows(Pos(t, x, y, pl, nd))
                W += [dict(cap=c, track=i, **f) for f in ws]
        lens = np.array(lens)
        out[c] = dict(map=r["map"], minutes=round(dur / 60, 1), player_tracks=len(lens), seconds=round(float(lens.sum())),
                      life=H.q(lens, 1), over_10s=int((lens >= 10).sum()), over_30s=int((lens >= 30).sum()),
                      over_60s=int((lens >= 60).sum()), windows_20s=sum(w["cap"] == c for w in W),
                      ends={k: sum(end[i][0] == k for i in by) for k in {end[i][0] for i in by}},
                      name_widths=len({end[i][1] for i in by}))
        print(c, {k: v for k, v in out[c].items() if k != "life"}, "life p50/p90/max", out[c]["life"].get("p50"),
              out[c]["life"].get("p90"), out[c]["life"].get("max"), flush=True)
    L = np.array([z for *_, z in tot])
    print(f"\nall: {len(L)} tracks, {L.sum() / 60:.1f} min; life {H.q(L, 1)}; >= 10 s {int((L >= 10).sum())}, >= 30 s "
          f"{int((L >= 30).sum())}, >= 60 s {int((L >= 60).sum())}; in tracks of >= 30 s: {L[L >= 30].sum() / 60:.1f} min")
    print(f"noise: |x's second difference| p90 per track {H.q(noise_x, 2)}; frames standing whose y steps > 1 px "
          f"{H.q(noise_y, 3)}; share of its life a track is seen {H.q(seen_share, 2)}")
    # the same features for us, from positions alone
    U = {}
    for n in list(H.USER) + list(H.PLAY) + list(H.BOT):
        s = H.load(n)
        U[n] = windows(Pos(s.t, s.x, s.y, s.place, s.node))
    groups = {"players, all": W, "players moving": [w for w in W if w["move_share"] >= 0.2],
              "players Line 1": [w for w in W if out[w["cap"]]["map"] == 10003061 and w["move_share"] >= 0.2],
              "user claw": [w for n in ("REF", "M1", "M2", "M3", "JJ2") for w in U[n] if w["move_share"] >= 0.2],
              "user REF": [w for w in U["REF"] if w["move_share"] >= 0.2],
              "user spear L1": [w for n in ("SP", "SP2", "PL1") for w in U[n] if w["move_share"] >= 0.2],
              "bot v2 spear L1": [w for n in H.BOT if H.BOT[n][1] == "v2spear" for w in U[n] if w["move_share"] >= 0.2],
              "bot utility": [w for n in H.BOT if H.BOT[n][1] == "utility" for w in U[n] if w["move_share"] >= 0.2]}
    res = {}
    print("\nwindows of 20 s, positions alone, moving 20 % of the time or more: p10 / p50 / p90")
    print(f"{'':16s}" + " ".join(f"{f:>17s}" for f in FE))
    for g, ws in groups.items():
        res[g] = {f: H.q([w[f] for w in ws], 2) for f in FE}
        print(f"{g:16s}" + " ".join(f"{res[g][f].get('p10', '-')}/{res[g][f].get('p50', '-')}/{res[g][f].get('p90', '-')}".rjust(17)
                                    for f in FE), len(ws))
    print("AUC of each feature:")
    pr = [("bot v2 spear L1", "players Line 1"), ("bot v2 spear L1", "user spear L1"), ("players Line 1", "user REF"),
          ("players Line 1", "user spear L1"), ("user spear L1", "user REF")]
    au = {}
    for a, b in pr:
        au[f"{a} | {b}"] = {f: round(H.auc([w[f] for w in groups[a]], [w[f] for w in groups[b]]), 2) for f in FE}
        print(f"   {a} | {b}:", au[f"{a} | {b}"])
    n_tr = {}
    for w in groups["players moving"]:
        n_tr[(w["cap"], w["track"])] = n_tr.get((w["cap"], w["track"]), 0) + 1
    print("moving windows come from", len(n_tr), "tracks; the most from one:", sorted(n_tr.values())[-5:])
    (H.OUT / "players.json").write_text(json.dumps(dict(captures=out, noise_x=H.q(noise_x), noise_y=H.q(noise_y),
                                                        seen_share=H.q(seen_share), life=H.q(L), windows=res, auc=au,
                                                        moving_tracks=len(n_tr)), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
