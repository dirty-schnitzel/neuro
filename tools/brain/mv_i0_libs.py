"""Movement plan, item 0, question 1: do the first wave's libraries run on a card capture? For REF, K1 (K2): plainly (their
own capture lists) and through mv_i0_card.register; where they run, three headline numbers beside REF's.

    python tools/brain/mv_i0_libs.py [K1 K2 ...] [--raw]  -> I0/libs.json (--raw: keys as recorded, libs_raw.json), prints
"""
import json
import sys
import time
import traceback
from collections import Counter

import numpy as np

import mv_i0_card as I

res = {}


def go(name, f):
    t = time.perf_counter()
    try:
        r = f()
    except BaseException as e:  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)[-1]
        r = f"FAILED {type(e).__name__}: {e} at {tb.filename.split(chr(92))[-1]}:{tb.lineno}"
    res[name] = r
    print(f"{name:16s} {time.perf_counter() - t:5.1f} s  {json.dumps(r)}", flush=True)


def a(s):
    from mv_a_lib import A
    x = A(s)
    m = (x.t1 - x.t0) / 60
    sec = x.secs()
    rest = sec["rest"] / 60
    pl = m - rest
    vic = sum(k["vic"] is not None for k in x.kills)
    return dict(minutes=round(m, 1), rest_min=round(rest, 1), casts_min=round(len(x.casts) / m, 1), kills_min=round(len(x.kills) / m, 1),
                casts_play_min=round(len(x.casts) / pl, 1), kills_play_min=round(len(x.kills) / pl, 1),
                floor_changes_play_min=round(len(x.X) / pl, 1), casts=len(x.casts), kills=len(x.kills),
                kills_without_cast=sum(k["cast"] is None for k in x.kills), kills_with_victim=round(vic / len(x.kills), 3),
                hits=len(x.hits), missed_grabs=len(x.miss), grabs=len(x.grabs), apex=x.n_apex,
                shares={k: round(v / (pl * 60), 3) for k, v in sec.items() if k != "rest"})


def e(s):
    from mv_e_lib import load
    u = load(s)
    mv = [m for m in u.moves if m["src"] != m["dst"]]
    k = Counter(m["kind"] for m in mv)
    by = {n: [m["secs"] for m in mv if m["kind"] == n and not m["rest"] > 2] for n in k}
    return dict(moves=len(mv), a_min=round(len(mv) / (u.T[-1] / 60), 1), steps=len(u.steps), dropped=len(u.dropped), gaps=u.syn,
                bounces=u.bounces, seconds={n: (len(v), round(float(np.median(v)), 3)) for n, v in by.items() if len(v) >= 10})


def h(s):
    import mv_h_lib as H
    x = H.load(s)
    return dict(windows=x.nwin, casts=len(x.atk), kills=len(x.kt), jumps=len(x.jumps), visits=len(x.visits), knocks=x.knocks,
                jumps_min=round(len(x.jumps) / (x.play.sum() * .05 / 60), 1), visits_min=round(len(x.visits) / (x.play.sum() * .05 / 60), 1),
                play_min=round(float(x.play.sum() * .05 / 60), 1), travel=round(float(x.travel.sum() / x.play.sum()), 3))


def hf(s):
    import mv_h_features as F
    import mv_h_lib as H
    fn = [n for n in dir(F) if callable(getattr(F, n)) and getattr(getattr(F, n), "__module__", "") == F.__name__]
    return dict(functions=fn)


def g(s):
    import mv_g_eval as V
    import mv_g_model as M
    tr, ev = V.track(s)
    r = V.look(tr, "30late", limit=10.0, runs=2)
    ok = V.normal(tr, ev, r["t"]) & np.isfinite(r["gap"])
    sub = V.substate(tr, r)
    fa, mins, lags, hid = V.judge(tr, ev, r)
    out = dict(lag=round(tr.lag, 4), feet_off=tr.off, false_min=round(fa, 2), throws=V.say(lags), hits=len(ev["knock"]),
               missed=len(ev["missed"]), caught=ev["caught"])
    for n in ("standing", "walking", "jump, going up", "falling", "climbing"):
        p = V.pc(r["gap"][ok & (sub == n)])
        out[n] = [p.get("p50"), p.get("p90"), p.get("p99")]
    return out


def b(s):
    import mv_b_data as B
    I.steps5()
    d = B.load(s)
    m = (d["T"][-1] - d["T"][0]) / 60
    return dict(births_min=round(len(d["births"]) / m, 1), traced=round(np.mean([x["point"] is not None for x in d["births"].values()]), 3),
                deaths_min=round(len(d["deaths"]) / m, 1), by=dict(Counter(x["by"] for x in d["deaths"])),
                births=dict(Counter(x["how"] for x in d["births"].values())), players=dict(Counter(x["ev"] for x in d["players"])),
                exp=dict(Counter(x[2] for x in d["exp"])))


if __name__ == "__main__":
    raw = "--raw" in sys.argv
    caps = [a for a in sys.argv[1:] if a[0] == "K"] or ["K1", "K2"]
    print("-- as they are")
    for n, f in (("A", a), ("E", e), ("H", h), ("G", g), ("B", b)):
        go(f"plain {n} K1", (lambda: __import__("mv_b_data").load("K1")) if n == "B" else (lambda f=f: f("K1")))
    print("-- registered")
    I.register(*caps, align=not raw)
    for s in ["REF"] + caps:
        for n, f in (("A", a), ("E", e), ("H", h), ("HF", hf), ("G", g), ("B", b)):
            if n == "B" and s in I.CARD and not (I.STEP / "B" / f"data_{s}.pkl").exists():
                print("B", s, "not made yet")
                continue
            go(f"{n} {s}", lambda f=f, s=s: f(s))
    (I.OUT / ("libs_raw.json" if raw else "libs.json")).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
