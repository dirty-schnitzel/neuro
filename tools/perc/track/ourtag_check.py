"""The tracker's own-place reader (neuro/track/us.py OurTag, what the brain gets live) graded on KEPT REPLAYS beside the
perceiver's (me_map): the body model's false flags with each, and the tag-list sightings one by one. From the review's
shadow_check_ourtag.py (F:/dev/maple-corpus/work/movement-plan/review/shadow-check/, which stays as it is); the judge is
the movement plan's own (tools/nav/mv_g_eval.judge, mv_g2_better's corrections abce), at 30 looks a second.

    python tools/perc/track/ourtag_check.py [N5 K1 K2 K3 K4 H2 B1] [--base REV] [--out DIR] [--real]
        the captures side by side, 4 processes at most, at idle priority: ~40 s for the five
        --real: + the finder fed the tag and `tag_part` hidden_replay.py's run of the real perceiver gave (30 looks a second)
        (H2 = 20261224_094232_card#0, B1 = 20261226_104310_card#0: the bot's play)

A FALSE FLAG: the body model and the place more than 10 px apart on two looks running, with nothing real behind it.
A LIST SIGHTING is graded where the model can be trusted: the next exact sighting of our tag within 0.3 s agrees with it
(the review's rule); RIGHT = within 10 px of the model on both axes. "New, fed 30 a second": the finder given
every second frame, as the live bot is (the kept replay has 60). "Lost" compares two finders on the same frames: the
right list sightings of REV's us.py (--base, 93f5f06 = before the fix of 2026-12-24) for which the checkout's finder
gives nothing within 10 px of the model. DIR gets <capture>.pkl: every graded sighting of REV's finder with its box, for
the case tables and the sheets (ourtag_sheet.py).
"""
import argparse
import ctypes
import os
import pickle
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SURE_S, RIGHT = 0.3, 10.0


def base_module(rev):
    """neuro/track/us.py as it was at `rev`, beside the checkout's (everything else is the checkout's)"""
    import neuro.track  # noqa: F401
    src = subprocess.run(["git", "show", f"{rev}:neuro/track/us.py"], cwd=ROOT, capture_output=True, check=True).stdout
    m = types.ModuleType("neuro.track.us_base")
    m.__package__ = "neuro.track"
    sys.modules[m.__name__] = m
    exec(compile(src.decode("utf-8"), "us_base.py", "exec"), m.__dict__)
    return m


def one(s, rev, out, real=False):
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(ROOT / "tools" / "nav"), str(ROOT / "tools" / "brain"), str(ROOT / "tests"), str(ROOT)]
    import numpy as np
    import mv_g2_better as B
    from mv_g2_lib import I, V, track
    from neuro.config import Track
    from neuro.track.us import OurTag, Place
    if s == "B1":                                            # (no recorded profile names it: Beeperz as on the day before, A1's)
        from neuro import profile
        I.CARD["B1"], old = "20261226_104310_card#0", profile.recorded
        profile.recorded = lambda cap: old(I.CARD["A1"] if cap == I.CARD["B1"] else cap)
    I.register(s)
    tr, ev = track(s)
    B.apply("abce")
    finders = {"new": OurTag(Track()), "base": base_module(rev).OurTag(Track()), "new30": OurTag(Track())}
    given = {}
    if real:
        import hidden_replay
        given = {q[0]: q for q in hidden_replay.load(s)}
        finders["real30"] = OurTag(Track())
    me = {n: [] for n in finders}
    src = {n: [] for n in finders}
    boxes, rows = [], []
    for f in sorted((I.WORK / I.CARD[s] / "track").glob("rows_*.pkl")):
        for r in pickle.loads(f.read_bytes()):
            C = r["C"]
            fa = types.SimpleNamespace(t=r["t"], scene_cam=C, tag=r["facts"].get("tag"), tags=r["facts"].get("tags"))
            rows.append((r["t"], r["frame"], C, fa.tag, fa.tags))
            for n, ot in finders.items():
                if n.endswith("30") and len(rows) % 2 == 0:         # it looks at the frames the judge looks at
                    src[n].append("")
                    me[n].append((np.nan, np.nan))
                    continue
                if n == "real30":
                    q = given.get(len(rows) - 1)
                    fa = types.SimpleNamespace(t=r["t"], scene_cam=C, tag=q and q[1], tag_part=q and q[2], tags=r["facts"].get("tags"))
                b = ot.find(fa)
                src[n].append(ot.src or "")
                me[n].append((b[0] + b[2] / 2 + C[0], b[1] - 1 + C[1]) if b is not None and C is not None
                             else (np.nan, np.nan))
                if n == "base":
                    boxes.append(b)
    me = {n: np.array(v) for n, v in me.items()}
    src = {n: np.array(v) for n, v in src.items()}
    assert len(rows) == tr.n
    mins = (tr.T[-1] - tr.T[0]) / 60
    seen0 = np.isfinite(tr.me[:, 0])
    say = [f"== {s}: {mins:.1f} min; the perceiver sees us {seen0.mean():.4f}"]
    keep = (tr.me, tr.place, tr.node)

    def flags(name):
        fa, m, lags, hid = V.judge(tr, ev, V.look(tr, "30", limit=10.0, runs=2))
        say.append(f"   {name:42s} false flags {fa:5.2f} a minute; throws {V.say(lags)}")

    flags("the perceiver's place")
    placed = {}
    for n in ("base", "new", "new30", *(["real30"] if real else [])):
        extra = np.isfinite(me[n][:, 0]) & ~seen0
        shift = np.nanmedian((me[n] - keep[0])[np.isfinite(me[n][:, 0]) & seen0], axis=0)
        pl, node, m2 = keep[1].copy(), keep[2].copy(), keep[0].copy()
        m2[extra] = me[n][extra] - shift
        P, q, held, keys = Place(tr.g, Track()), 0, set(), tr.cap.keys      # placed as the tracker does
        for i in range(tr.n):
            t = tr.T[i]
            while q < len(keys) and keys[q]["t"] <= t:
                (held.add if keys[q]["down"] else held.discard)(keys[q]["key"])
                if keys[q]["down"] and keys[q]["key"] in ("up", "down"):
                    P.grab_t = keys[q]["t"]
                q += 1
            ok = P.update(t, None if np.isnan(m2[i, 0]) else tuple(m2[i]), held, keys_known=True)
            pl[i], node[i] = (P.place, P.node) if ok else (-1, node[i - 1] if i else 0)
        tr.me, tr.place, tr.node = m2, pl, node
        flags(f"the tracker's place, {dict(new='new', new30='new, fed 30 a second', real30='the real perceiver').get(n, rev)}")
        tr.me, tr.place, tr.node = keep
        placed[n] = (m2, extra)
        runs = int((np.diff(np.r_[0, extra.astype(int)]) == 1).sum())
        looks = slice(None, None, 2 if n.endswith("30") else 1)
        say.append(f"      sees us {np.isfinite(me[n][looks, 0]).mean():.4f}; {'beyond the kept tag' if n == 'real30' else 'by the tag list alone'} "
                   f"{extra.sum()} frames" + ("" if n.endswith("30") else f" in {runs} runs"))
    # every list sighting against the model carried through the hole
    any_ = placed["base"][1] | placed["new"][1]
    idx = np.arange(0, tr.n, 2)
    snaps = {j: None for j in range(len(idx)) if any_[idx[j]]}
    r = V.observe(tr, idx=idx, limit=10.0, runs=2, snaps=snaps)
    gap, cases = r["gap"], []
    err = {"base": [], "new": []}
    kept = lost = 0
    for j, b in snaps.items():
        if b is None:
            continue
        q = j
        while q < len(idx) and not np.isfinite(gap[q]):
            q += 1
        if q >= len(idx) or gap[q] > 10 or r["t"][q] - r["t"][j] > SURE_S:
            continue
        i = int(idx[j])
        d = {n: (placed[n][0][i] - (b.x, b.y + tr.off)) if placed[n][1][i] else None for n in ("base", "new")}
        off = {n: None if v is None else float(np.abs(v).max()) for n, v in d.items()}
        for n, v in off.items():
            if v is not None:
                err[n].append(v)
        if off["base"] is not None:
            if off["base"] <= RIGHT:
                if off["new"] is not None and off["new"] <= RIGHT:
                    kept += 1
                else:
                    lost += 1
            li = boxes[i][4]
            cases.append(dict(i=i, frame=rows[i][1], t=rows[i][0], C=rows[i][2], d=d["base"].tolist(), off=off["base"],
                              new=off["new"], box=boxes[i][:4], raw=tuple(int(v) for v in rows[i][4][li][:4]),
                              model=(b.x, b.y + tr.off), u=float(rows[i][0] - max(
                                  (tr.T[z] for z in range(i, max(-1, i - 200), -1) if src["base"][z] == "tag"),
                                  default=np.nan))))
    for n in ("base", "new"):
        v = np.array(err[n])
        if len(v):
            say.append(f"   list sightings graded, {n:4s}: {len(v)}; right {np.mean(v <= RIGHT):.2f}, over 10 px "
                       f"{np.sum(v > RIGHT)} , over 60 px {np.sum(v > 60)}; off p50 {np.median(v):.0f} p90 "
                       f"{np.percentile(v, 90):.0f} max {v.max():.0f} px")
        else:
            say.append(f"   list sightings graded, {n:4s}: 0")
    say.append(f"   the base's right ones: {kept + lost}; now lost {lost}"
               + (f" = {lost / (kept + lost):.0%}" if kept + lost else ""))
    print("\n".join(say), flush=True)
    if out:
        Path(out).mkdir(parents=True, exist_ok=True)
        ours = finders["base"].wh
        (Path(out) / f"{s}.pkl").write_bytes(pickle.dumps(dict(cap=I.CARD[s], ours=ours, cases=cases, rows=rows)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("caps", nargs="*", default=["N5", "K1", "K2", "K3", "K4"])
    p.add_argument("--base", default="93f5f06")
    p.add_argument("--out", default="")
    p.add_argument("--real", action="store_true")
    p.add_argument("--one", action="store_true", help="in this process (what the parallel run starts)")
    a = p.parse_args()
    if a.one:
        sys.argv = sys.argv[:1]
        return one(a.caps[0], a.base, a.out, a.real)
    todo, live, bad = list(a.caps), [], 0
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    while todo or live:
        while todo and len(live) < 4:
            live.append(subprocess.Popen([sys.executable, __file__, todo.pop(0), "--one", "--base", a.base,
                                          "--out", a.out, *(["--real"] if a.real else [])], cwd=ROOT, env=env))
        p = live.pop(0)
        bad += p.wait() != 0
    sys.exit(bad)


if __name__ == "__main__":
    main()
