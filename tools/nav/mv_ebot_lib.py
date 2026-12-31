"""Measurement E (bot), the library: a bot run's ticks.jsonl + log.txt as arrays, cut into trips and moves.

`load(run)` -> dict (cached as a pickle under <OUT>/cache). Per tick: t, x, y, vx, vy, st (g/r/a), node (platform id,
rope id < 0, None in the air), src (tag / minimap), hold (walk key -1/0/+1), up, down, trip (dst, kind, phase) or None,
mode, weapon, swing (a press was booked this tick), hp, near (|dx| of the nearest live mob on our level).
`trips(run)`  -> one dict per "travel" / "trip:" log line: when, why, the ticks it covers, how it ended.
`moves(run)`  -> one dict per link move, rebuilt from the ticks: travel.py writes no per-move line in a hunt. A new move
starts when the kind changes, when the phase goes back from "air" to anything else, or when the node under us changes
in a kind that has no air phase (exit, walk, grab). The link it was meant to take = NavMap.route's first link from where
the move started (today's navmap; the kinds must agree, else any link of that kind from that node). `ok` = we were on
that link's dst when the move ended. Graded against the goto runs' own per-move log lines by mv_ebot_check.py.
"""
import json
import math
import pickle
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))

from neuro.nav.navmap import NavMap  # noqa: E402

RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs")
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\Ebot")
ASSETS = ROOT / "assets" / "mcw"
_nav = {}


def nav(map_id, run=""):
    """The map as the client had it on the run's day: the patches of 2026-11-18 (daec2b0) and 12-09 (b0f4004) changed
    footholds, and with them the platform ids (Ant Tunnel IV: all of them)."""
    m = re.search(r"2026(\d{4})_", run)
    day = m[1] if m else "1105"
    rev = "daec2b0^" if day < "1118" else "b0f4004^" if day < "1209" else "HEAD"
    if (map_id, rev) not in _nav:
        js = subprocess.run(["git", "show", f"{rev}:assets/mcw/maps/{map_id}/map.json"], cwd=ROOT, check=True,
                            capture_output=True).stdout.decode("utf-8")
        _nav[(map_id, rev)] = NavMap.from_json(json.loads(js))
    return _nav[(map_id, rev)]


def inventory():
    return json.loads((OUT / "inventory.json").read_text(encoding="utf-8"))


def runs(group):
    """Run names of a group: 'L1' = Line 1 <Area 1>, the spearman, on the moves.py of today (from 2026-11-05 09:30) up to
    11-07 (the attack key was HELD then); 'AT' = Ant Tunnel IV (11-09..11-17, one press per swing: today's combat);
    'GOTO' = g2-g4; 'OTHER' = the other characters and maps (11-23..12-10)."""
    out = []
    for r in inventory():
        n, base = r["run"], r["run"].split("/")[-1]
        if group == "GOTO":
            if n in ("g2", "g3", "g4"):
                out.append(n)
            continue
        if r["secs"] < 60 or r["tps"] < 10 or n.startswith("_from"):
            continue
        if group == "L1" and r["map"] == "10003061" and n.startswith("v2/202611") and "20261105_0930" < base:
            out.append(n)
        if group == "AT" and r["map"] == "10005063" and (n.startswith("v2/2026") or n.startswith("v2/air1/2026")) \
                and base > "20261109":
            out.append(n)
        if group == "OTHER" and re.match(r"(v2|motor/m1-live)/2026", n) and base > "20261123":
            out.append(n)
    return out


def _map_id(text):
    m = re.search(r"^map (\d+) ", text, re.M) or re.search(r"map recognised: (\d+)", text) or \
        re.search(r"\bmap (\d+) ", text)
    return int(m.group(1)) if m else None


def load(run):
    c = OUT / "cache" / (run.replace("/", "__") + ".pkl")
    if c.exists():
        return pickle.loads(c.read_bytes())
    d = RUNS / run
    text = (d / "log.txt").read_text(encoding="utf-8", errors="replace")
    ticks = []
    with (d / "ticks.jsonl").open(encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                j = json.loads(line)
            except ValueError:
                continue
            o, tm = j["obs"], j["timings"]
            s = tm.get("self")
            if s is None or s.get("x") is None:
                continue
            st = s["state"][0]
            node = s["platform"] if st == "g" else (s["rope"] if st == "r" else None)
            h = tm.get("held") or []
            v2 = tm.get("v2") or {}
            tr = v2.get("travel") if v2 else tm.get("travel")
            near = None
            for m in o.get("mobs") or []:
                if m.get("state") in ("live", "hit", "hidden") and abs(m["y"] - s["y"]) <= 60:
                    dx = abs(m["x"] - s["x"])
                    near = dx if near is None or dx < near else near
            ticks.append((o["t"], s["x"], s["y"], s["vx"], s["vy"], st, node, s["src"],
                          ("right" in h) - ("left" in h), "up" in h, "down" in h,
                          (tr["dst"], tr["move"], tr["phase"]) if tr else None, v2.get("mode") or j["mode"],
                          v2.get("weapon"), bool(v2.get("swing")), o.get("hp_now"), near, bool(tm.get("paused")),
                          v2.get("cost")))
    out = {"run": run, "map": _map_id(text), "ticks": ticks, "log": text.splitlines()}
    c.parent.mkdir(parents=True, exist_ok=True)
    c.write_bytes(pickle.dumps(out))
    return out


T, X, Y, VX, VY, ST, NODE, SRC, HOLD, UP, DOWN, TR, MODE, WPN, SWING, HP, NEAR, PAUSE, COST = range(19)


def trips(R):
    """[{t, src, dst, x, why, i0, i1 (ticks, i1 exclusive), end: done / failed / cut, cost (planned route seconds)}]"""
    tk, N = R["ticks"], None
    nv = nav(R["map"], R["run"])
    out = []
    pat = re.compile(r"^\s*([\d.]+)s (?:travel|trip:) (\S+) x (-?\d+) -> (-?\d+) x (-?\d+)(?: \((\w+)\))?")
    fail = []
    for line in R["log"]:
        m = pat.match(line)
        if m:
            out.append({"t": float(m[1]), "src": None if m[2] == "None" else int(m[2]), "x0": float(m[3]),
                        "dst": int(m[4]), "x": float(m[5]), "why": m[6] or "goto"})
        m = re.match(r"^\s*([\d.]+)s trip to (-?\d+) failed \((.*?)\)", line)
        if m:
            fail.append((float(m[1]), int(m[2]), m[3]))
    N = len(tk)
    ts = [k[T] for k in tk]
    import bisect
    for a, tr in enumerate(out):
        # the log line is written after its tick's frame was read: the last tick at or before it
        i = max(bisect.bisect_right(ts, tr["t"] + 0.006) - 1, 0)
        while i < N and ts[i] < tr["t"] + 0.6 and not (tk[i][TR] and tk[i][TR][0] == tr["dst"]):
            i += 1
        if i >= N or ts[i] >= tr["t"] + 0.6:
            tr["i0"] = None
            continue
        nx = max(bisect.bisect_right(ts, out[a + 1]["t"] + 0.006) - 1, 0) if a + 1 < len(out) else N
        j = i
        while j < N and tk[j][TR] and tk[j][TR][0] == tr["dst"] and (j < nx or j == i) and \
                (j == i or ts[j] - ts[j - 1] < 0.6):
            j += 1
        tr["i0"], tr["i1"] = i, j
        k = min(j, N - 1)
        f = [w for t, dst, w in fail if dst == tr["dst"] and abs(t - ts[k]) < 0.3]
        last = tk[k]
        if f:
            tr["end"] = "failed:" + f[0]
        elif last[NODE] == tr["dst"] and abs(last[X] - tr["x"]) <= 25:
            tr["end"] = "done"
        elif last[NODE] == tr["dst"]:
            tr["end"] = "on the floor"                    # there, but short of x: a fight took over / a new x
        else:
            tr["end"] = "cut"
        s = tk[i]
        n, pos = s[NODE], (s[Y] if s[NODE] is not None and s[NODE] < 0 else s[X])
        r = nv.route(n, pos, tr["dst"], tr["x"], with_cost=True) if n is not None else None
        tr["cost"] = r[1] if r else None
        tr["links"] = len(r[0]) if r else None
    return [t for t in out if t["i0"] is not None]


def moves(R, tr):
    """The link moves of one trip."""
    tk, nv = R["ticks"], nav(R["map"], R["run"])
    out, cur, prev = [], None, None
    for i in range(tr["i0"], tr["i1"]):
        k = tk[i]
        kind, ph = k[TR][1], k[TR][2]
        if kind is None:
            if cur:
                cur["i1"] = i
                out.append(cur)
                cur = None
            continue
        new = cur is None or kind != cur["kind"] or (prev == "air" and ph != "air")
        if not new and k[NODE] is not None and k[NODE] != cur["src"] and cur["src"] is not None \
                and (ph == "approach" or kind == "exit"):
            new = True
        if new:
            if cur:
                cur["i1"] = i
                out.append(cur)
            cur = {"kind": kind, "i0": i, "src": k[NODE]}
        elif cur["src"] is None:
            cur["src"] = k[NODE]
        prev = ph
    if cur:
        cur["i1"] = tr["i1"]
        out.append(cur)
    n = len(tk)
    for a, m in enumerate(out):
        k0 = tk[m["i0"]]
        e = min(m["i1"], n - 1)
        m["t0"], m["t1"] = k0[T], tk[e][T]
        m["x0"], m["y0"] = k0[X], k0[Y]
        m["last"] = a == len(out) - 1
        m["end_node"] = tk[e][NODE]
        m["phases"] = [tk[i][TR][2] for i in range(m["i0"], m["i1"])]
        link = None
        src = m["src"]
        if m["kind"] != "walk_to" and src is not None:
            pos = k0[Y] if src < 0 else k0[X]
            r = nv.route(src, pos, tr["dst"], tr["x"], with_cost=False)
            if r and r[0].kind == m["kind"]:
                link = r[0]
                m["matched"] = True
            else:                                       # avoid list / an older pick: the nearest link of that kind
                c = [q for q in nv.links_from(src) if q.kind == m["kind"]]
                hit = [q for q in c if q.dst == m["end_node"]]
                if hit or c:
                    link = min(hit or c, key=lambda q: max(q.lo - pos, pos - q.hi, 0))
                m["matched"] = False
            if link is not None:
                t = min(max(pos, link.lo), link.hi)
                cost = {"walk": 0.0, "fall": 0.5, "drop": 0.8, "jump": 0.7, "grab": 0.7, "descend": 0.4, "exit": 0.4,
                        "let_go": 0.5, "leap": 0.7}[link.kind]
                m["plan"] = abs(t - pos) / 125.0 + cost
                m["dist"] = abs(t - pos)
        m["link"] = link
        m["ok"] = link is not None and m["end_node"] == link.dst if m["kind"] != "walk_to" else \
            m["end_node"] == tr["dst"]
        # cut = the trip was replaced / ended by a fight during this move, before its take-off
        m["cut"] = m["last"] and tr["end"] == "cut" and not m["ok"]
        # the take-off: the first tick in the air after the phase "air"; the landing: the first tick on a node after
        air = next((i for i in range(m["i0"], m["i1"]) if tk[i][TR][2] in ("air", "crouch")), None)
        if air is not None:
            m["t_go"], m["x_go"], m["y_go"] = tk[air][T], tk[air][X], tk[air][Y]
            m["hold_go"], m["vx_go"] = tk[air][HOLD], tk[air][VX]
            off = next((i for i in range(air, min(m["i1"] + 1, n)) if tk[i][ST] == "a"), None)
            if off is not None:
                b = max(off - 1, 0)
                m["i_off"], m["t_off"], m["x_off"], m["y_off"] = off, tk[b][T], tk[b][X], tk[b][Y]
                land = next((i for i in range(off, min(off + 200, n)) if tk[i][NODE] is not None), None)
                if land is not None:
                    m["t_land"], m["x_land"], m["y_land"], m["n_land"] = tk[land][T], tk[land][X], tk[land][Y], \
                        tk[land][NODE]
        m["knock"] = "recover" in m["phases"]
        m["min_hp_drop"] = _hurt(tk, m["i0"], e)
    return out


def _hurt(tk, a, b):
    last, n = None, 0
    for i in range(a, b + 1):
        h = tk[i][HP]
        if h is None:
            continue
        if last is not None and h < last:
            n += 1
        last = h
    return n


def q(v, nd=2):
    """n, min, p10, p50, p90, max"""
    v = sorted(x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x)))
    if not v:
        return {"n": 0}
    p = lambda f: round(v[min(len(v) - 1, int(f * (len(v) - 1) + 0.5))], nd)  # noqa: E731
    return {"n": len(v), "min": p(0), "p10": p(0.1), "p50": p(0.5), "p90": p(0.9), "max": p(1)}
