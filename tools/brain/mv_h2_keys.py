"""PLAN-movement, measurement H, wave 2: is what tells K1 from REF the day's or the card's? The jump features measured
again from the KEYS alone (no picture in them), and the key presses as such.

    python tools/brain/mv_h2_keys.py K1 K2 [K3 K4]      -> <H2>/keys.json      (after mv_h2_features.py)

Keys as recorded (align=False: a constant delay changes no interval). A jump of the keys = the first press of the jump
key after 0.45 s without one that counted (a level jump lasts 0.56 s: a press in the air does nothing).
  presses/min   of play, for attack, jump, left + right
  double        share of a key's presses under 0.25 s after the one before
  hold          how long the key is down, s
  chained       share of the keys' jumps that come 0.45-0.90 s after the one before (a jump again within 0.25 s of the
                landing, the way there about 0.56 s + the key's lead)
  free          the keys' jumps a minute in the time with no cast within 1 s (keys + MP, no position, no mob)
  double taps   their share per window as two more features of the keys-only classifier (none of mv_h_features' holds an
                attack or a jump press): does it then tell the days apart?
  windows       chained, free per 60 s of play: the AUC of REF against each capture beside the picture's hop_chain
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_i0_card as I  # noqa: E402
import mv_h2_features as M  # noqa: E402
import mv_h_lib as H  # noqa: E402


def main():
    card = sys.argv[1:]
    I.register(*card, align=False)
    from capload import Cap
    out, per = {}, {}
    H.WIN_S = 60.0
    for n in ["REF"] + card + ["M1", "M2", "M3"]:
        c = Cap(H.USER[n][0])
        s = M.stream(n, card, False) if n in card else M.stream(n, [], True)
        gi = lambda t: np.searchsorted(s.t, t).clip(0, len(s.t) - 1)  # noqa: E731,B023
        mins = s.play.sum() * H.DT / 60
        r = {"play_min": round(float(mins), 1)}
        for nm, ks in (("attack", ("space",)), ("jump", ("shift",)), ("walk", ("left", "right"))):
            p = sorted(x for k in ks for x in c.pr.get(k, []))
            d = np.array([a for a, _ in p])
            g = np.concatenate([np.diff(sorted(a for a, _ in c.pr.get(k, []))) for k in ks])
            hold = [b - a for a, b in p if b is not None]
            r[nm] = dict(per_min=round(len(d) / mins, 1), double=round(float((g < 0.25).mean()), 3), hold=H.q(hold, 3))
        j, last = [], -9
        for a, _ in sorted(c.pr.get("shift", [])):
            if a - last >= 0.45:
                j.append(a)
                last = a
        j = np.array(j)
        ch = np.r_[False, (np.diff(j) >= 0.45) & (np.diff(j) < 0.90)]
        w, free = s.win[gi(j)], ~s.nearatk[gi(j)]
        ft = np.array([((s.win == k) & ~s.nearatk).sum() * H.DT / 60 for k in range(s.nwin)])
        cw = np.array([ch[w == k].mean() if (w == k).sum() >= 3 else np.nan for k in range(s.nwin)])
        fw = np.array([(free & (w == k)).sum() / ft[k] if ft[k] > 0.05 else np.nan for k in range(s.nwin)])
        # the same from the picture's take-offs
        jt = s.jt
        pc = np.r_[False, np.diff(jt) < 0.85]
        pw = s.win[gi(jt)]
        # the presses that caused the take-offs (the last one 0.02-0.35 s before): their gaps
        d = np.array(sorted(a for a, _ in c.pr.get("shift", [])))
        cause = np.array([d[(d > t - 0.35) & (d <= t + 0.03)][0] if ((d > t - 0.35) & (d <= t + 0.03)).any() else np.nan for t in jt])
        g = np.diff(cause)
        r["causing_press"] = dict(found=round(float(np.isfinite(cause).mean()), 3), gap_under_085=round(float((g[np.isfinite(g)] < 0.85).mean()), 3))
        pcw = np.array([pc[pw == k].mean() if (pw == k).sum() >= 3 else np.nan for k in range(s.nwin)])
        nojump = np.array([(~s.nearatk & (s.win == k)).sum() * H.DT / 60 for k in range(s.nwin)])
        r.update(key_jumps_min=round(len(j) / mins, 1), chained=round(float(ch.mean()), 3),
                 free_per_min=round(float((free & s.play[gi(j)]).sum() / ((s.play & ~s.nearatk).sum() * H.DT / 60)), 1),
                 free_time_share=round(float((~s.nearatk & s.play).sum() / s.play.sum()), 3),
                 picture_takeoffs_min=round(len(jt) / mins, 1), picture_gap_under_085=round(float(pc.mean()), 3))
        dbl = {}
        for nm, k in (("attack", "space"), ("jump", "shift")):
            d = np.array(sorted(a for a, _ in c.pr.get(k, [])))
            two = np.r_[False, np.diff(d) < 0.25]
            wd = s.win[gi(d)]
            dbl[nm + "_double"] = np.array([two[wd == q].mean() if (wd == q).sum() >= 4 else np.nan for q in range(s.nwin)])
            r[nm]["double_by_5min"] = [round(float(two[(d >= a) & (d < a + 300)].mean()), 2) for a in np.arange(c.T[0], c.T[-1] - 60, 300)
                                       if ((d >= a) & (d < a + 300)).sum() > 10]
        per[n] = dict(**dbl, chained=cw, free=fw, picture_chained=pcw, free_time=nojump)
        out[n] = r
        print(n, json.dumps(r))
    ref = per["REF"]
    print("AUC against REF, windows:")
    for n in per:
        if n != "REF":
            out[n]["auc_vs_REF"] = {k: round(H.auc(per[n][k], ref[k]), 3) for k in ref}
            print("  ", n, out[n]["auc_vs_REF"])
    t = len(ref["chained"]) // 3
    out["REF thirds"] = {k: round(H.auc(v[-t:], v[:t]), 3) for k, v in ref.items()}
    print("   REF 1st | 3rd third", out["REF thirds"])
    import mv_h_test as T
    import mv_h2_test as Q
    Q.use(60, "raw")
    ex = ["attack_double", "jump_double"]
    T.X = np.c_[T.X, np.array([[per[s][f][k] if s in per else np.nan for f in ex] for s, k in zip(T.SRC, T.K)])]
    T.NAMES = T.NAMES + ex
    prs = [("REF", c) for c in card] + [(a, b) for i, a in enumerate(card) for b in card[i + 1:]] + [
        (Q.THIRDS[0], Q.THIRDS[1]), (Q.THIRDS[1], Q.THIRDS[2]), (Q.THIRDS[0], Q.THIRDS[2])]
    out["with double taps"] = {}
    for a, b in prs:
        out["with double taps"][str(a) + "|" + str(b)] = v = {
            "walk keys only": Q.two(a, b, Q.KEYS), "+ double taps": Q.two(a, b, Q.KEYS + ex), "double taps alone": Q.two(a, b, ex),
            "all features": Q.two(a, b, T.ALL), "all + double taps": Q.two(a, b, T.ALL + ex)}
        print(a, b, v)
    (M.OUT / "keys.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
