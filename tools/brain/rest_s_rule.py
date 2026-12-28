"""Rest brief, part S, question 3: A PROTOTYPE RULE FOR A SAFE PLACE, from a map's own data (floors, ropes, spawn points, mob kinds).

    from rest_s_rule import Rule;  r = Rule(10003061);  r.ropes [(rope id, x, top, foot, [(y0, y1) safe feet heights])];  r.spots
    python tools/brain/rest_s_rule.py grade    the rule against the captures' hits and hangs -> rest/s/rule_grade.json
    python tools/brain/rest_s_rule.py maps [N K]     every map with mobs (part K of N) -> rest/s/rule_maps_K.json (minutes: the ways we can go)
    python tools/brain/rest_s_rule.py fixture        those maps' places, the ones with no way to them named -> tests/fixtures/safe_places.json

THE RULE. Our body = a line from our feet to BODY px over them, no width (rest_s_body.py). Feet y is unsafe at x when some mob's body box
(client files) can overlap it, MARGIN px added:
  where walkers are   a kind stands on every floor that holds a spawn point of it, and on floors joined level to it (an end within 3 px of the
              other's surface). A kind with a jump animation spreads further: up to a floor at most HOP px over it, and down past an open
              end onto the first floor under it (all seen: rest_s_floors.py). A kind that cannot move stays at its spawn points.
  on foot     over the ground within the box's half width of x: from the box's top down to its bottom.
  hopping     HOP px more upwards (78 px measured, all four jumping kinds, on level ground), from take-offs up to DRIFT / 2 px further aside;
              past an open end DRIFT px, and down to the next floor.
  flying      everywhere on the map: K2's Stirges came up to 440 px from any spawn point and to both side edges of the map in 30 minutes
              (rest_s_fly.py): no limit seen.
  shooting    kinds with an attack range in the client: the range box around the kind's ground, kept apart (`shot`): whether a mob we never
              hit shoots at us is not known from our footage.
Three grades: `safe` = none of it; `hop` = only a hopping body can come there (rare: rest_s_virtual.py); the rest = walked / flown through.
A rope is safe where an unbroken piece of LEAST px or more of its height is left (pieces of 3 px or more are listed). A spot = LEAST_X px or more of a floor's x where our standing body
is out of all of it. Only what we can get to counts: a way in the graph (navmap's edges, Beeperz at rest: base speed) from a portal.
"""
import collections
import re
import sys
from functools import lru_cache
from pathlib import Path

from rest_s_lib import MCW, NAMES, OUT, json, load, names, np
from rest_s_mobs import info
from neuro.track.graph import Graph

BODY, MARGIN, HOP, DRIFT, FLY, LEAST, LEAST_X = 55, 5, 78, 65, (1e9, 1e9), 20, 40
EXPORT = Path(r"C:\Users\Yoav\dev\cw-data\export\Mob")


@lru_cache(None)
def shots(k):
    """[(half width, px over the feet, px under them)] of the kind's attacks with a range in the client's files"""
    f = EXPORT / f"{k:07d}.img.xml"
    if not f.exists() or not any(a.startswith("attack") for a in info(k)["attacks"]):
        return []
    out, t = [], f.read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r'<imgdir name="range">(.*?)</imgdir>', t, re.S):
        v = {a: (int(x), int(y)) for a, x, y in re.findall(r'<vector name="(\w+)" x="(-?\d+)" y="(-?\d+)"', m[1])}
        r = re.search(r'<int name="r" value="(\d+)"', m[1])
        if "lt" in v and "rb" in v:
            out.append((max(-v["lt"][0], v["rb"][0]), -v["lt"][1], v["rb"][1]))
        elif r:
            y = v.get("sp", (0, 0))[1]
            out.append((int(r[1]), int(r[1]) - y, int(r[1]) + y))
    return out


def cut(lo, hi, bad):
    """the pieces of [lo, hi] outside the intervals `bad`"""
    out, at = [], lo
    for a, b in sorted(bad):
        if b < at:
            continue
        if a > hi:
            break
        if a > at:
            out.append((at, min(a, hi)))
        at = max(at, b)
    if at < hi:
        out.append((at, hi))
    return out


class Rule:
    def __init__(self, map_id, edges=False, body=BODY):
        self.m = json.loads((MCW / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
        self.g = g = Graph(self.m, edges=edges)
        self.body = body
        self.ids = [int(i) for i in g.ids if i > 0]
        self.line = {i: tuple(np.asarray(v, float) for v in g.outline(i)[:2]) for i in self.ids}
        self._kinds()
        self.reach = self._reach() if edges else None
        self._out()

    def y(self, f, x):
        return float(np.interp(x, *self.line[f]))

    def under(self, x, y, but=None):
        """the first floor strictly under (x, y): (id, its y)"""
        best = None
        for f, (lx, ly) in self.line.items():
            if lx[0] <= x <= lx[-1] and f != but:
                v = self.y(f, x)
                if v > y + 1 and (best is None or v < best[1]):
                    best = (f, v)
        return best

    def _kinds(self):
        g, self.on, self.fixed = self.g, collections.defaultdict(set), []
        self.flyers = []
        for k, x, y, n, sy in zip(g.spawn_kind.tolist(), g.spawn_x, g.spawn_y, g.spawn_node.tolist(), g.spawn_sy):
            i = info(k)
            if i["fly"]:
                self.flyers.append((k, float(x), float(sy)))
            elif not i["moves"] and not i["jump"]:
                self.fixed.append((k, float(x), float(y)))
            elif n > 0:
                self.on[n].add(k)
        self.spawned = {f: set(v) for f, v in self.on.items()}
        # the ways between floors
        level, up, down = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
        self.ends = collections.defaultdict(list)                # f -> [(end x, side, the y it falls to)]
        for a in self.ids:
            ax, ay = self.line[a]
            for x, y in ((ax[0], ay[0]), (ax[-1], ay[-1])):
                for b in self.ids:
                    bx = self.line[b][0]
                    if b != a and bx[0] - 2 <= x <= bx[-1] + 2 and abs(self.y(b, x) - y) <= 3:
                        level[a].add(b)
                        level[b].add(a)
            for b in self.ids:
                bx = self.line[b][0]
                lo, hi = max(ax[0], bx[0] - 30), min(ax[-1], bx[-1] + 30)
                if b == a or lo > hi:
                    continue
                xs = np.unique(np.concatenate([np.arange(lo, hi + 1, 10), [hi]]))
                rise = np.interp(xs, ax, ay) - np.interp(xs, *self.line[b])
                if ((rise > 1) & (rise <= HOP)).any():
                    up[a].add(b)
            for x, y, s, op in ((ax[0], ay[0], -1, self.g.open_left[self.g.ix([a])[0]]), (ax[-1], ay[-1], 1, self.g.open_right[self.g.ix([a])[0]])):
                if not op:
                    continue
                z = [self.under(x + s * q, y, a) for q in (3, DRIFT / 2, DRIFT)]
                z = [q for q in z if q]
                down[a] |= {q[0] for q in z}
                if z:
                    self.ends[a].append((float(x), s, max(q[1] for q in z)))
        todo = [(f, k) for f, v in self.on.items() for k in v]
        while todo:
            f, k = todo.pop()
            for b in level[f] | (up[f] | down[f] if info(k)["jump"] else set()):
                if k not in self.on[b]:
                    self.on[b].add(k)
                    todo.append((b, k))

    def _span(self, f, lo, hi):
        lx, ly = self.line[f]
        lo, hi = max(lo, lx[0]), min(hi, lx[-1])
        if lo > hi:
            return None
        v = [self.y(f, lo), self.y(f, hi), *ly[(lx > lo) & (lx < hi)].tolist()]
        return min(v), max(v)

    def bad(self, x, shot=False):
        """[(y0, y1, why)]: the feet heights at x some mob's body (or, with shot, its attack) can reach"""
        out, B, M = [], self.body, MARGIN
        for f, ks in self.on.items():
            lx = self.line[f][0]
            if x < lx[0] - 700 or x > lx[-1] + 700:
                continue
            for k in ks:
                i = info(k)
                w, top, bot = i["walk_box"]
                s = self._span(f, x - w, x + w)
                if s:
                    out.append((s[0] - top - M, s[1] - bot + B + M, f"{i['name']} on {f}"))
                if i["jump"]:
                    w, top, bot = i["jump_box"] or i["walk_box"]
                    s = self._span(f, x - w - DRIFT / 2, x + w + DRIFT / 2)
                    if s:
                        out.append((s[0] - HOP - top - M, s[1] - bot + B + M, f"{i['name']} hopping on {f}"))
                    for ex, side, fall in self.ends[f]:
                        if -w <= (x - ex) * side <= DRIFT + w:
                            out.append((self.y(f, ex) - HOP - top - M, fall + B + M, f"{i['name']} off {f}'s end"))
                if shot:
                    for w, a, b in shots(k):
                        s = self._span(f, x - w, x + w)
                        if s:
                            out.append((s[0] - a - M, s[1] + b + B + M, f"{i['name']} shooting from {f}"))
        for k, sx, sy in self.fixed:
            w, top, bot = info(k)["walk_box"] or (30, 60, 0)
            if abs(x - sx) <= w:
                out.append((sy - top - M, sy - bot + B + M, f"{info(k)['name']} standing"))
            if shot:
                out += [(sy - a - M, sy + b + B + M, f"{info(k)['name']} shooting") for w, a, b in shots(k) if abs(x - sx) <= w]
        for k, sx, sy in self.flyers:
            if abs(x - sx) <= FLY[0]:
                out.append((sy - FLY[1], sy + FLY[1] + B, f"{info(k)['name']} flying"))
        return out

    def _reach(self):
        """the nodes we can get to from a portal"""
        g, e = self.g, self.g.edges
        s = [int(z) for z in g.ix(g.portal_node) if z >= 0]
        return {int(n) for n, ok in zip(g.ids, np.isfinite(e.seconds[s]).any(0)) if ok} if s else None

    def _out(self):
        g = self.g
        self.ropes, self.spots = [], []
        for r in range(len(g.rope_x)):
            if self.reach is not None and -1 - r not in self.reach:
                continue
            x, a, b = float(g.rope_x[r]), float(g.rope_top[r]), float(g.rope_bottom[r])
            row = dict(rope=-1 - r, x=x, top=a, foot=b)
            for n, shot in (("safe", False), ("safe_shot", True)):
                row[n] = [z for z in cut(a, b, [q[:2] for q in self.bad(x, shot)]) if z[1] - z[0] >= 3]
            row["hop"] = [z for z in cut(a, b, [q[:2] for q in self.bad(x) if " hopping on " not in q[2] and " off " not in q[2]]) if z[1] - z[0] >= 3]
            self.ropes.append(row)
        for f in self.ids:
            if self.reach is not None and f not in self.reach:
                continue
            lx = self.line[f][0]
            xs = np.arange(lx[0], lx[-1] + 0.1, 5)
            row = dict(floor=f, empty=not self.on.get(f))
            for n, shot in (("safe", False), ("safe_shot", True)):
                if self.on.get(f):
                    row[n] = []
                    continue
                ok = [not any(p <= self.y(f, x) <= q for p, q, _ in self.bad(x, shot)) for x in xs]
                row[n], j = [], 0
                while j < len(xs):
                    e = j
                    while ok[j] and e + 1 < len(xs) and ok[e + 1]:
                        e += 1
                    if ok[j] and xs[e] - xs[j] >= LEAST_X:
                        row[n].append((float(xs[j]), float(xs[e])))
                    j = e + 1
            self.spots.append(row)

    def verdict(self, key="safe", least=LEAST):
        return "rope" if any(b - a >= least for r in self.ropes for a, b in r[key]) else "platform" if any(r[key] for r in self.spots) else "neither"

    def verdict_hop(self):
        """rope: a safe piece; hop rope: a piece only hops reach; else platform / neither"""
        v = self.verdict()
        return v if v == "rope" or not any(b - a >= LEAST for r in self.ropes for a, b in r["hop"]) else "hop rope" if v == "neither" else "platform + hop rope"


def grade():
    from rest_s_ropes import still
    H = json.loads((OUT / "ropes_hits.json").read_text(encoding="utf-8"))
    out, tot = {}, collections.Counter()
    for s in NAMES:
        d = load(s)
        R = Rule(d["map"])
        rp = {r["rope"]: r for r in R.ropes}
        inside = lambda r, y: any(a <= y <= b for a, b in rp[r]["safe"]) if r in rp else False  # noqa: E731
        z = [h for h in H if h["s"] == s and h["rope_hit"] and h["rope"] >= 0]
        ins = [h for h in z if inside(-1 - h["rope"], rp[-1 - h["rope"]]["top"] + h["below"])]
        st = still(d)
        F = np.flatnonzero((d["pl"] == 3) & st & np.isfinite(d["y"]) & (d["nd"] < 0))
        ok = np.array([inside(int(d["nd"][i]), d["y"][i]) for i in F], bool)
        hop = np.array([any(a <= d["y"][i] <= b for a, b in rp[int(d["nd"][i])]["hop"]) for i in F], bool)
        F2 = np.flatnonzero((d["pl"] == 3) & ~st & np.isfinite(d["y"]) & (d["nd"] < 0))
        climb_in = sum(inside(int(d["nd"][i]), d["y"][i]) for i in F2) / 60
        why = collections.Counter()
        for i in F[~ok][::30]:
            why[tuple(sorted({q[2] for q in R.bad(rp[int(d["nd"][i])]["x"]) if q[0] <= d["y"][i] <= q[1]}))[:2]] += 0.5
        out[s] = dict(map=R.g.name, hits=len(z), hits_inside=[(h["t"], h["rope"], h["below"], h["above"], h["hang"], h.get("kind")) for h in ins],
                      hang_s=len(F) / 60, hang_inside_s=float(ok.sum() / 60), hang_hop_s=float((hop & ~ok).sum() / 60), climb_inside_s=climb_in, ropes=R.ropes, verdict=R.verdict(), why=[[list(k), v] for k, v in why.most_common(5)])
        tot.update(hits=len(z), inside=len(ins), hang=len(F) / 60, hang_in=ok.sum() / 60, hang_hop=(hop & ~ok).sum() / 60, hop_hits=sum(any(a <= rp[-1 - h["rope"]]["top"] + h["below"] <= b for a, b in rp[-1 - h["rope"]]["hop"]) for h in z), climb_in=climb_in)
        print(f"{s} {R.g.name}: {R.verdict()} | rope hits {len(z)}, inside {len(ins)} {[(round(h['t'], 1), h['below'], h['hang']) for h in ins]} | hang {len(F) / 60:.0f} s, inside "
              f"{ok.sum() / 60:.0f}, only hops {(hop & ~ok).sum() / 60:.0f} | climbing inside {climb_in:.0f} s | not inside because", why.most_common(4))
        print("   ", [(r["rope"], round(r["foot"] - r["top"]), [(round(a - r["top"]), round(b - r["top"])) for a, b in r["safe"]]) for r in R.ropes])
        print("    spots", [(p["floor"], p["safe"]) for p in R.spots if p["safe"]])
    print({k: float(round(v, 1)) for k, v in tot.items()})
    (OUT / "rule_grade.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


def maps(n=1, k=0):
    ids = sorted(int(p.parent.name) for p in (MCW / "maps").glob("*/map.json"))
    ids = [i for i in ids if any(not v.get("hidden") for v in json.loads((MCW / "maps" / str(i) / "map.json").read_text(encoding="utf-8"))["mobs"])]
    out = {}
    for i in ids[k::n]:
        r = Rule(i, edges=True)
        kinds = collections.Counter(int(z) for z in r.g.spawn_kind)
        out[i] = dict(name=r.g.name, street=r.m.get("streetName"), verdict=r.verdict(), verdict_shot=r.verdict("safe_shot"), verdict_3px=r.verdict(least=3), verdict_hop=r.verdict_hop(), ropes=len(r.ropes), all_ropes=len(r.g.rope_x),
                      safe_ropes=sum(any(b - a >= LEAST for a, b in z["safe"]) for z in r.ropes), best=max((b - a for z in r.ropes for a, b in z["safe"]), default=0),
                      safe_floors=sum(bool(z["safe"]) for z in r.spots), safe_ropes_shot=sum(any(b - a >= LEAST for a, b in z["safe_shot"]) for z in r.ropes),
                      flyers=bool(r.flyers), jumpers=any(info(z)["jump"] for z in kinds), shooters=any(shots(z) for z in kinds),
                      attackers=any(any(a.startswith("attack") for a in info(z)["attacks"]) for z in kinds),
                      kinds={info(z)["name"]: c for z, c in kinds.most_common()}, level=max(info(z)["level"] or 0 for z in kinds),
                      rope_rows=r.ropes, spot_rows=[z for z in r.spots if z["safe"]], reach=None if r.reach is None else len(r.reach))
        print(i, out[i]["name"], out[i]["verdict"], flush=True)
    (OUT / f"rule_maps_{k}.json").write_text(json.dumps(out, default=float), encoding="utf-8")


def fixture():
    """What tests/test_utility_safe.py holds neuro/brain/utility/safe.py to: {map: {"safe" / "hop": {node: [[lo, hi], ...]} of the pieces long
    enough to rest on - a rope's safe ones, or with none the ones only a hop reaches; a floor's x -, "far": the nodes no portal leads to, "verdict"}}"""
    was, out = json.loads((OUT / "rule_maps_0.json").read_text(encoding="utf-8")), {}
    for i, m in was.items():
        r, row, far = Rule(int(i)), {"safe": {}, "hop": {}}, []
        near = {z["rope"] for z in m["rope_rows"]} | {z["floor"] for z in m["spot_rows"]}
        for z in r.ropes + r.spots:
            node = z.get("rope", z.get("floor"))
            for kind in ("safe", "hop"):
                v = [[round(a, 2), round(b, 2)] for a, b in z.get(kind, []) if "floor" in z or b - a >= LEAST]
                if v:
                    row[kind][str(node)] = v
                    if node not in near:
                        far.append(node)
                    break
        out[i] = dict(row, far=far, verdict=m["verdict"])
    f = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "safe_places.json"
    f.write_text(json.dumps(out, separators=(",", ":")).replace('},"1', '},\n"1'), encoding="utf-8", newline="\n")
    print(len(out), "maps", f.stat().st_size, "bytes")


if __name__ == "__main__":
    if sys.argv[1] == "grade":
        grade()
    elif sys.argv[1] == "fixture":
        fixture()
    else:
        maps(*(int(v) for v in sys.argv[2:4]))
