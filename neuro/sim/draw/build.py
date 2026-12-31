"""assets/look: what the picture needs of the client's files and nothing else in the repo holds. Not in git, like assets/scene.

    python -m neuro assets look [MAP ...]        after tools/cwdata/export.ps1 and export_look.ps1; the maps: neuro/sim/data/offer.json's (--all: every map with a scene, 200 s and 470 MB;
                                                 --parts: none, only the characters' parts). The app builds a map by itself when it is played for the first time

    parts/              characters, stars, skills, numbers as export_look.ps1 wrote them (its header says how)
    maps/<id>/          layers.json: x0, y0, w, h (as the scene model's); layers: [[layer, items]], an item ["c", [file, x, y]] = still scenery, a premultiplied picture cut to
                        what is on it, its corner in the w x h picture, or ["a", [[file, x, y, ms], ...]] = an animated object's pictures (straight alpha), their corners on
                        the map; portals: where the visible ones stand
    portal/             their picture: portal.json [[file, origin x, y, ms], ...]

How a map is put together is neuro/scene.py's (`build_scene`); here a layer keeps its place in the order, because mobs and we are drawn between them."""
import json
import shutil
from pathlib import Path

import cv2
import numpy as np

from ... import scene as S
from ..sheet import DATA
from ..world import ASSETS

LOOK = ASSETS.parent / "look"
VISIBLE_PORTAL = 2                      # the client's portal type that is drawn


def have(map_id: int, root: Path = LOOK) -> bool:
    return (root / "maps" / str(map_id) / "layers.json").exists() and (root / "parts" / "Base" / "zmap.img.json").exists()


def load(map_id: int, root: Path = LOOK) -> dict:
    return json.loads((root / "maps" / str(map_id) / "layers.json").read_text(encoding="utf-8"))


def _layer(lay: dict, parts, box: tuple) -> list:
    """One layer of a map -> its items in the order they are drawn: objects by z, then tiles; [("c", premultiplied canvas) | ("a", [(picture, x, y, ms)])]."""
    x0, y0, w, h = box
    items, canvas, any_ = [], None, False
    fresh = lambda: np.zeros((h, w, 4), np.float32)  # noqa: E731

    def over(im, x, y):
        nonlocal canvas, any_
        canvas, any_ = fresh() if canvas is None else canvas, True
        S._over(canvas, im, x - x0, y - y0)

    def close():
        nonlocal canvas, any_
        if any_:
            items.append(("c", np.clip(canvas + 0.5, 0, 255).astype(np.uint8)))
        canvas, any_ = None, False
    objs = []
    for o in (lay.get("obj") or {}).values():
        if isinstance(o, dict) and o.get("oS"):
            path = [o.get("l0"), o.get("l1"), o.get("l2")]
            fr = parts.frames("Obj", o["oS"], path)
            if fr:
                objs.append((o.get("z", 0), o.get("zM", 0), o, fr, path))
    for _, _, o, fr, path in sorted(objs, key=lambda q: q[:2]):
        ps = []
        for im, (ox, oy), _ in fr:
            if o.get("f", 0):
                im, ox = im[:, ::-1], im.shape[1] - ox
            ps.append((im, int(o.get("x", 0)) - ox, int(o.get("y", 0)) - oy))
        if len(ps) == 1:
            over(*ps[0])
            continue
        close()
        node = parts.node("Obj", o["oS"], path)
        items.append(("a", [(*p, int((node.get(str(i)) or {}).get("delay") or 100)) for i, p in enumerate(ps)]))
    ts, tiles = (lay.get("info") or {}).get("tS"), []
    for t in (lay.get("tile") or {}).values():
        fr = parts.frames("Tile", ts, [t.get("u"), t.get("no")]) if isinstance(t, dict) and ts else None
        if fr:
            tiles.append((fr[0][2] or t.get("zM", 0), t.get("zM", 0), t, fr[0]))
    for _, _, t, (im, (ox, oy), _) in sorted(tiles, key=lambda q: q[:2]):
        over(im, int(t.get("x", 0)) - ox, int(t.get("y", 0)) - oy)
    close()
    return items


def build_map(map_id: int, export: Path, parts, out: Path) -> int:
    """-> how many pictures; the map's scene model has to be there (assets/scene)."""
    from ...gamedata import load_xml
    img = load_xml(next((export / "Map").glob(f"Map?/{map_id:09d}.img.xml")))
    meta = json.loads((S.ROOT / str(map_id) / "scene.json").read_text(encoding="utf-8"))
    m = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
    there, box, layers, n = out / "maps" / str(map_id), tuple(meta[k] for k in ("x0", "y0", "w", "h")), [], 0
    d = there.with_name(f"{map_id}.new")                        # (in its place only when it is whole)
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for layer in range(8):
        items = []
        for what, v in _layer(img.get(str(layer)) or {}, parts, box):
            if what == "c":
                ys, xs = np.nonzero(v[..., 3].any(1))[0], np.nonzero(v[..., 3].any(0))[0]
                if not len(ys):
                    continue
                y, x = int(ys[0]), int(xs[0])
                cv2.imwrite(str(d / f"c{n}.png"), v[y:ys[-1] + 1, x:xs[-1] + 1], [cv2.IMWRITE_PNG_COMPRESSION, 3])
                items.append(["c", [f"c{n}.png", x, y]])
            else:
                for i, (im, *_) in enumerate(v):
                    cv2.imwrite(str(d / f"a{n}_{i}.png"), im)
                items.append(["a", [[f"a{n}_{i}.png", x, y, ms] for i, (_, x, y, ms) in enumerate(v)]])
            n += 1
        if items:
            layers.append([layer, items])
    r = dict(zip(("x0", "y0", "w", "h"), box), layers=layers, portals=[[p["x"], p["y"]] for p in m.get("portals") or [] if p["type"] == VISIBLE_PORTAL])
    (d / "layers.json").write_text(json.dumps(r), encoding="utf-8")
    shutil.rmtree(there, ignore_errors=True)
    d.rename(there)
    return n


def build_portal(export: Path, out: Path) -> int:
    from ...gamedata import load_xml
    path = ("portal", "game", "pv", "default")
    src, node, frames = export / "Map" / "MapHelper" / "png" / Path(*path), load_xml(export / "Map" / "MapHelper.img.xml"), []
    for k in path:
        node = node.get(k) or {}
    (out / "portal").mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.png"), key=lambda p: int(p.stem)):
        q = node.get(f.stem) or {}
        shutil.copyfile(f, out / "portal" / f.name)
        frames.append([f.name, *[int(v) for v in q.get("origin") or (0, 0)], int(q.get("delay") or 100)])
    (out / "portal" / "portal.json").write_text(json.dumps(frames), encoding="utf-8")
    return len(frames)


def _parts(export: Path, out: Path, log) -> None:
    """Characters, stars, skills, numbers and the portal, taken over when the export has others than are there. Files are only added or written over: a window may be reading them."""
    src, mark = export / "Look" / "export.json", out / "parts" / "export.json"
    if not src.exists():
        raise FileNotFoundError(f"{export / 'Look'} missing: run tools/cwdata/export_look.ps1 first (its header has the command)")
    if mark.exists() and mark.read_bytes() == src.read_bytes():
        return
    shutil.copytree(export / "Look", out / "parts", dirs_exist_ok=True, ignore=shutil.ignore_patterns("export.json"))
    log(f"parts: {sum(1 for _ in (out / 'parts').rglob('*.png'))} pictures; portal: {build_portal(export, out)}")
    shutil.copyfile(src, mark)                                  # (last: they are all there)


def build_look(export: Path, map_ids=None, out: Path = LOOK, log=print) -> int:
    """-> how many maps. `map_ids`: None: data/offer.json's; []: none, only the parts."""
    from ...gamedata import load_xml
    export, out = Path(export), Path(out)
    map_ids = list(json.loads((DATA / "offer.json").read_text(encoding="utf-8"))["maps"] if map_ids is None else map_ids)
    lacking = [m for m in map_ids if not (S.ROOT / str(m) / "scene.json").exists()]
    if lacking:
        raise FileNotFoundError(f"no scene model of map {', '.join(map(str, lacking))}: python -m neuro assets scene")
    _parts(export, out, log)
    parts = S._Parts(export, load_xml)
    for m in map_ids:
        log(f"map {m}: {build_map(int(m), export, parts, out)} pieces of scenery")
    return len(map_ids)
