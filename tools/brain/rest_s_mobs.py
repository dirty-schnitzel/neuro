"""Rest brief, part S, question 2: HOW HIGH MOBS REACH. For every mob kind that spawns on the captures' maps: its body boxes from
the client (assets/mcw/mobs: frames' lt / rb, a union a pose, px, y up positive here), its attacks, and how high the tracker saw
it above the ground under it.

    python tools/brain/rest_s_mobs.py      -> rest/s/mobs.json + a print

seen height = the surface's y under the mob (its record's node at its x) - its feet's y, live / hit frames only. An airborne EPISODE =
4 or more following frames higher than 12 px over one node, back to < 6 px within 1.5 s; its apex = the highest. Body top over the
floor = apex + the box's height.
`info(kind)` / `box(kind, poses)` are used by the rule: dict(jump, fly, walk, attacks, box = (left, right, top, bottom) with top /
bottom px ABOVE the feet, the union of both facings).
"""
import collections
from functools import lru_cache

from rest_s_lib import *  # noqa: F401, F403
from rest_s_lib import MCW, NAMES, OUT, json, load, np

LIVE = ("live", "hit", "tentative")


@lru_cache(None)
def mob(k):
    m = json.loads((MCW / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
    if m.get("link") and not m["frames"]:
        m = {**mob(int(m["link"])), "info": m["info"], "name": m["name"]}
    return m


@lru_cache(None)
def box(k, poses=None):
    """(half width, top, bottom) over these poses, or None. top / bottom: px above the feet."""
    b = [(f["lt"], f["rb"]) for p, fr in mob(k)["frames"].items() if (poses is None and p != "die1") or (poses and p in poses)
         for f in fr if f.get("lt") and f.get("rb")]
    if not b:
        return None
    return (max(max(-a[0], c[0]) for a, c in b), max(-a[1] for a, _ in b), min(-c[1] for _, c in b))


@lru_cache(None)
def info(k):
    m = mob(k)
    fb = m["framebooks"]
    i = m["info"]
    walk = box(k, ("stand", "move")) or box(k, ("fly",))
    return dict(id=k, name=m["name"], level=i.get("level"), body=i.get("bodyAttack", 0), fly="fly" in fb, jump="jump" in fb, moves="move" in fb,
                speed=i.get("speed", 0), attacks=[p for p in fb if p.startswith(("attack", "skill"))], attack_info=i.get("attack"),
                walk_box=walk, move_box=box(k, ("move",)), stand_box=box(k, ("stand",)), jump_box=box(k, ("jump",)), fly_box=box(k, ("fly",)),
                attack_box=box(k, tuple(p for p in fb if p.startswith("attack"))) if any(p.startswith("attack") for p in fb) else None,
                hit_box=box(k, ("hit1",)))


def main():
    from neuro.track.graph import Graph
    H, E, Y, kinds = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(set)
    for s in NAMES:
        d = load(s)
        g = Graph.for_map(d["map"], MCW, edges=False)
        for k in g.spawn_kind:
            kinds[int(k)].add(s)
        tr = collections.defaultdict(list)
        for i, ms in enumerate(d["mobs"]):
            for m in ms:
                if m[5] in LIVE and m[4] and m[4] > 0 and m[2] is not None:
                    tr[m[0], m[1]].append((i, m[2], m[3], m[4]))
        for (_, k), v in tr.items():
            v = np.array(v, float)
            h = g.surface_y(v[:, 3].astype(int), v[:, 1]) - v[:, 2]
            ok = np.isfinite(h)
            v, h = v[ok], h[ok]
            H[k] += h.tolist()
            up = h > 12
            j = 0
            while j < len(h):
                if not up[j]:
                    j += 1
                    continue
                e = j
                while e + 1 < len(h) and up[e + 1] and v[e + 1, 3] == v[j, 3] and v[e + 1, 0] - v[e, 0] <= 2:
                    e += 1
                near = [q for q in (j - 1, e + 1) if 0 <= q < len(h) and abs(v[q, 0] - v[j if q < j else e, 0]) <= 3 and v[q, 3] == v[j, 3]]
                if e - j >= 3 and (v[e, 0] - v[j, 0]) <= 90 and len(near) == 2 and all(h[q] < 13 for q in near):
                    E[k].append((s, float(d["T"][int(v[j, 0])]), float(h[j:e + 1].max()), float((v[e, 0] - v[j, 0]) / 60)))
                j = e + 1
    out = {}
    for k in sorted(kinds):
        r = dict(info(k), caps=sorted(kinds[k]))
        h = np.array(H.get(k, []))
        a = np.array([z[2] for z in E.get(k, [])])
        r["frames"] = len(h)
        if len(h):
            r["height_p50_p99_p999_max"] = [round(float(z), 1) for z in np.percentile(h, [50, 99, 99.9, 100])]
        if len(a):
            r["hops"] = dict(n=len(a), min=a.min(), p50=float(np.median(a)), p90=float(np.percentile(a, 90)), max=float(a.max()),
                             top5=sorted(E[k], key=lambda z: -z[2])[:5], len_p50=float(np.median([z[3] for z in E[k]])))
        out[k] = r
        print(k, r["name"], "lv", r["level"], r["caps"], "| body", r["body"], "fly" if r["fly"] else "", "JUMP" if r["jump"] else "", r["attacks"],
              "| (half w, top, bottom) stand", r["stand_box"], "move", r["move_box"], "jump", r["jump_box"], "fly", r["fly_box"], "attack", r["attack_box"],
              "hit", r["hit_box"], "| seen", r["frames"], r.get("height_p50_p99_p999_max"), {a: b for a, b in r.get("hops", {}).items()})
    (OUT / "mobs.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
