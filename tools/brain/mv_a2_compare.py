"""Movement plan, measurement A2: the captures' tables side by side, from A2/budget_<cap>.json (mv_a2_budget.py makes them).
    python tools/brain/mv_a2_compare.py REF K1 K2       # prints, and -> A2/compare.txt
The columns: each capture whole, then its halves. `q` cells: p10 / p50 / p90 (n).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a_budget import GROUPS  # noqa: E402
from mv_a_lib import CLASSES  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\A2")


def z(d, full=False):
    if not d or not d.get("n"):
        return "n 0"
    s = f"{d['p10']}/{d['p50']}/{d['p90']} ({d['n']})"
    return s + f" [{d['min']}..{d['max']}, mean {d['mean']}]" if full else s


def main(names):
    sys.stdout.reconfigure(encoding="utf-8")
    D = {n: json.loads((OUT / f"budget_{n}.json").read_text(encoding="utf-8")) for n in names}
    cols = [(n, n + h) for n in names for h in ("", " 1st half", " 2nd half")]
    L = []

    def row(t, f, more=False):
        v = []
        for n, w in (cols if not more else [(n, None) for n in names]):
            try:
                x = f(D[n]["more"] if more else D[n][w])
            except (KeyError, TypeError):
                x = "-"
            v.append(str(x))
        L.append(f"{t:44s} | " + " | ".join(f"{x:>{24 if more else 9}s}" for x in v))
    L.append(" " * 45 + "| " + " | ".join(w.replace(" half", "") for _, w in cols))
    row("minutes", lambda r: round(r["seconds"] / 60, 1))
    row("minutes of play", lambda r: round(r["outside_rests_s"] / 60, 1))
    for k in ("exp", "exp_h", "exp_h_outside", "exp_steps", "kills_min_outside", "casts", "casts_min_outside", "haste_up", "booster_up"):
        row(k, lambda r: r[k])
    L.append("-- % of play")
    for g in GROUPS:
        row(g, lambda r: r["groups"][g]["pct_outside"] if g != "rests" else r["groups"][g]["s"])
    L.append("-- % of play, each class")
    for c in CLASSES:
        row(c, lambda r: r["budget"][c]["pct_outside"])
    L.append("-- overlays")
    for k in ("cycle_pct", "air_pct", "rope_pct"):
        row(k, lambda r: r["overlays"][k])
    L.append("-- movement and shooting")
    row("floor changes", lambda r: r["trips_total"])
    row("floor changes a play minute", lambda r: round(r["trips_total"] / r["outside_rests_s"] * 60, 1))
    row("kills cast in a trip %", lambda r: round(100 * r["engaged"]["kills_in_trips"] / r["engaged"]["kills"], 1))

    def other(r):
        v = r["victims"].values()
        n = sum(x["n"] for x in v)
        return round(100 * (n - sum(x["own_floor"] for x in v)) / n, 1)
    row("kills on another floor (by node) %", other)
    row("kills a visit, mean", lambda r: r["kills_a_visit"]["mean"])
    row("visits", lambda r: r["kills_a_visit"]["n"])
    row("visits with no kill %", lambda r: round(100 * r["kills_a_visit_hist"].get("0", 0) / r["kills_a_visit"]["n"], 1))
    L.append("-- journeys")
    row("n", lambda r: r["journeys"]["s"]["n"])
    for k in ("p10", "p50", "p90", "mean", "max"):
        row("s " + k, lambda r: r["journeys"]["s"][k])
    row("% of play", lambda r: round(100 * r["journeys"]["s"]["sum"] / r["outside_rests_s"], 1))
    for h in "12345":
        row(f"p50 at {h} floor changes (n)", lambda r: f"{r['journeys']['by_hops'][h].get('p50', '-')} ({r['journeys']['by_hops'][h]['n']})")
    for k in ("arrive_to_first_cast", "arrive_to_first_cast_shootable", "arrive_to_first_cast_none", "last_kill_cast_to_leaving", "last_kill_to_leaving"):
        for p in ("n", "p10", "p50", "p90"):
            row(f"{k} {p}", lambda r: r[k][p])
    row("last kill cast after leaving (stays)", lambda r: r["last_kill_cast_after_leaving"])
    row("left with a mob shootable %", lambda r: round(100 * r["left_with_shootable"][0] / r["left_with_shootable"][1], 1))
    L.append("-- upper bounds, + % EXP outside rests")
    for k in D[names[0]][names[0]]["losses"]:
        row(k, lambda r: r["losses"][k]["gain_pct"])
    row("no rests", lambda r: r["rest_bound_pct"])
    for c in ("runup", "pass", "approach", "search"):
        row("walk speed share, " + c, lambda r: r["floor_speed_share"][c])
    for k in ("nothing_shootable_pct", "shootable_idle_pct", "shootable_idle_floor_pct"):
        row(k, lambda r: r["available"][k])
    L.append("-- trips, kinds: p10/p50/p90 (n), whole captures")
    kinds = sorted({k for n in names for k in D[n][n]["kinds"]})
    for k in ["with casts", "without"] + kinds:
        L.append(f"{k:44s} | " + " | ".join(f"{z(D[n][n]['trips'][k] if k in ('with casts', 'without') else D[n][n]['kinds'].get(k, {}).get('s')):>24s}" for n in names))
    L.append("-- whole captures: " + " | ".join(names))
    row("stay length, all visits", lambda r: z(r["stay"]), True)
    for a, ks in (("no_target", None), ("failures", None), ("cast_place", None), ("no_pay", None), ("trip_mobs", None)):
        for k in D[names[-1]]["more"][a]:
            row(f"{a}: {k}", lambda r: z(r[a][k]) if isinstance(r[a][k], dict) else r[a][k], True)
    for k in ("0-2", "3-4", "5+"):
        row(f"live mobs on screen {k}: % of play, kills/min", lambda r: f"{r['density'][k]['pct']} {r['density'][k]['kills_min']}", True)
    row("bound: always 5+ mobs %", lambda r: r["density"]["bound_pct"], True)
    row("journeys % of play", lambda r: r["journey_share"], True)
    for k in ("dy", "above_60", "below_40", "another_floor_by_node"):
        row("height: " + k, lambda r: z(r["height"][k]) if k == "dy" else r["height"][k], True)
    for k in ("n", "over_10s", "on_rope", "rope_s"):
        row("rests: " + k, lambda r: r["breaks"][k], True)
    row("rests: s", lambda r: z(r["breaks"]["s"]), True)
    for k in ("0", "1", "2+", "any", "idle only", "moving"):
        row(f"players {k}: % of play, kills/min (kills)", lambda r: f"{r['others'][k]['pct']} {r['others'][k]['kills_min']} ({r['others'][k]['kills']})", True)
    row("players, same 5-minute block, any - none", lambda r: f"{r['others']['within_blocks']['weighted']} (n {r['others']['within_blocks']['n']})", True)
    for g in D[names[0]]["more"]["windows"]:
        row("5-min windows: " + g, lambda r: z(r["windows"][g]), True)
    for n in names:
        L.append(f"breaks {n}: " + "; ".join(f"{b['t']:.0f} s: {b['s']:.1f} {b['place']} {b['node']}" for b in D[n]["more"]["breaks"]["list"]))
    print("\n".join(L))
    (OUT / "compare.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
