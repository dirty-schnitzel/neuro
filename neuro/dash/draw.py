"""What the bot believes, as shapes on the game's picture (PLAN-dashboard.md D5, step 5): `timings.draw` of a look's
record, and the same list in its snapshot (link.py), so that a finished run replays the same boxes. The bot says WHAT and
WHERE; what a shape looks like, which layers are on and what lies past the picture's edge is the dashboard's (boxes.py).

    timings["draw"] = drawing_of(perceiver, say).look(obs, brain, keys)   a brain's look (runtime/hunt_utility.HuntBody)
    timings["draw"] = drawing_of(perceiver, say).look(obs, keys=keys)     no brain decides: an observing look, the
                                                                          user's turn in a hunt (Control) - one Drawing
                                                                          a perceiver
    `keys`: the look's key events [{t, key, down}, ...] (the Motor's, or the user's; None: none known).

FRAME COORDINATES: px of the 1366x768 game picture, whole numbers = the tracker's map place less this look's scene camera.
None: no scene camera (or the drawing failed: said once, never the hunt's end). A key is left out when there is nothing of it:
    mobs    [[id, left, top, right, bottom, state], ...]   the tracker's confirmed mobs that touch the play area: the
            client's own box of the frame of the POSE each was last seen in (mob.json `lt`, `rb`; mirrored when it faces
            right), at its feet. state: SEEN on this look, KEPT = remembered, at the middle of where it can be, DYING
    us      [x, y, facing]      our feet, the side we believe we face (-1 / +1; 0: not known); left out while we are
            not seen
    throw   [x0, top, bottom, x1, top, bottom]   THE STAR'S BAND (brain/utility/situation.py; the registry's
            `us.throw_band`) to the side we face, FROM OUR FEET ON THIS LOOK - in a jump it rises and falls with us (the
            user, 2026-12-28) - its near edge, then its far one. ONLY AFTER A THROW, for config Events.throw_show_s
            (about a star's flight), in every mode: a throw = a key-down of the profile's attack key (`key.role.attack`)
            among the look's keys, and with a brain each of its Situation's `casts` too (a held key casts again with no
            new key-down). Us: the brain's Situation; with none, the tracker's
  and only with a brain:
    target  id     the mob of Combat's last choice, until its next one, another goal, or the mob's end
    goto    [x, y, node]        the place it is heading for: the end of the way under way; while it walks up to a mob on its
            own floor the place picked there. It may lie off the picture
  and always:
    floor   [x, y, x, y, ...]   the floor under us (in the air: the first one under us), its corners left to right, cut
            at the picture's sides

`parts["draw"]` of the perceiver = what it cost this look, ms (the gate: p99 <= 0.10)."""
import time

PLAY_W, PLAY_H = 1366, 700                      # the picture's width, its rows above the status bar (neuro/scene.py's; not
#                                                 imported: the dashboard reads this file, and has no cv2)
KEPT, SEEN, DYING = 0, 1, 2
LIVE = ("live", "hit")
THROW_SHOW_S = 0.4                              # config Events.throw_show_s's, for a perceiver with no config


def body_box(info: dict, pose: str, facing: int) -> tuple | None:
    """(left, top, right, bottom) around the feet of a kind's frame ("move_2"), by the client's `lt` and `rb` (drawn
    facing left); None: the client gives none."""
    anim, _, i = str(pose).rpartition("_")
    fs = (info.get("frames") or {}).get(anim) or ()
    f = fs[int(i)] if i.isdigit() and int(i) < len(fs) else {}
    return mirrored(f["lt"], f["rb"], facing) if f.get("lt") and f.get("rb") else None


def mirrored(lt, rb, facing: int) -> tuple:
    return (-rb[0], lt[1], -lt[0], rb[1]) if facing > 0 else (lt[0], lt[1], rb[0], rb[1])


def outline_of(graph, node: int):
    """`Graph.outline` of a node; None: a rope, no floor, no graph that knows it."""
    line = getattr(graph, "outline", None)
    return None if line is None else line(node)


def corners(outline) -> tuple:
    """A floor's corners (track/graph.Graph.outline) without those on a straight line: (xs, ys)."""
    xs, ys = outline[3], outline[4]
    keep = [0]
    for i in range(1, len(xs) - 1):
        k = keep[-1]
        if abs((ys[i] - ys[k]) * (xs[i + 1] - xs[i]) - (ys[i + 1] - ys[i]) * (xs[i] - xs[k])) > 1e-6:
            keep.append(i)
    keep.append(len(xs) - 1)
    return [xs[i] for i in keep], [ys[i] for i in keep]


def cut_line(xs, ys, x0: float, x1: float) -> list:
    """The part of a line (xs rising) between x0 and x1: [(x, y), ...]; []: none of it."""
    if xs[-1] <= x0 or xs[0] >= x1:
        return []

    def at(x, i):                               # on the piece that ends at corner i
        return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    out = []
    for i, x in enumerate(xs):
        if x < x0:
            continue
        if not out and x > x0 and i:
            out.append((x0, at(x0, i)))
        if x > x1:
            out.append((x1, at(x1, i)))
            break
        out.append((x, ys[i]))
    return out


def drawing_of(per, say=print) -> "Drawing":
    """The Drawing of this perceiver, made at its first look."""
    d = per.__dict__.get("drawing")
    if d is None:
        d = per.drawing = Drawing(per, say)
    return d


class Drawing:
    def __init__(self, per, say=print):
        self.per, self.say = per, say
        self.target = None                      # Combat's last choice's mob
        self.thrown = None                      # the latest throw's time (the look's clock)
        events = getattr(getattr(per, "cfg", None), "events", None)
        self.show_s = float(getattr(events, "throw_show_s", THROW_SHOW_S))
        self.boxes, self.floors = {}, {}
        self.off = False

    def look(self, obs, brain=None, keys=()) -> dict | None:
        """This look's list (the module's text). `brain`: brain/utility.Utility after its step, None: none decides;
        `keys`: the look's key events ({t, key, down}; None: none known)."""
        if self.off:
            return None
        t = time.perf_counter()
        try:
            return self._look(obs, brain, keys or ())
        except Exception as e:                  # noqa: BLE001 - a picture of the hunt never ends it
            self.off = True
            self.say(f"the bot's boxes FAILED ({type(e).__name__}: {e}): the bot goes on without them")
            return None
        finally:
            parts = getattr(self.per, "parts", None)
            if parts is not None:
                parts["draw"] = round(1000 * (time.perf_counter() - t), 3)

    def _look(self, obs, brain, keys) -> dict | None:
        per = self.per
        s = None if brain is None else brain.situation
        if s is None:
            self.target = None
        reg = getattr(per, "registry", None)
        key = getattr(getattr(s, "f", None), "attack_key", None) or (reg.get("key.role.attack") if reg is not None
                                                                         else None)
        throws = [k["t"] for k in keys if k["down"] and key is not None and k["key"] == key]
        throws += [c[0] for c in getattr(s, "casts", None) or ()]
        if throws:
            self.thrown = max(throws + ([] if self.thrown is None else [self.thrown]))
        cam, tracker = obs.scene_cam, getattr(per, "mob_tracker", None)
        if cam is None or tracker is None:
            return None
        cx, cy = float(cam[0]), float(cam[1])
        out = {}
        mobs, ids = [], set()
        for m in getattr(tracker, "records", None) or ():
            if not m.confirmed:
                continue
            state = DYING if m.state == "dying" else SEEN if m.seen and m.state in LIVE else KEPT
            if state != DYING:
                ids.add(m.id)
            left, top, right, bottom = self._box(m)
            x, y = m.x - cx, m.y - cy
            if x + right <= 0 or x + left >= PLAY_W or y + bottom <= 0 or y + top >= PLAY_H:
                continue
            mobs.append([m.id, round(x + left), round(y + top), round(x + right), round(y + bottom), state])
        if mobs:
            out["mobs"] = mobs
        graph = getattr(getattr(per, "kit", None), "graph", None)
        shown = self.thrown is not None and obs.t - self.thrown <= self.show_s
        if s is None:
            us = getattr(per, "us", None)
            p = getattr(us, "place", None)
            if p is not None and us.seen and p.x is not None:
                side = int(getattr(us, "facing", 0) or 0)
                out["us"] = [round(p.x - cx), round(p.y - cy), side]
                if shown and reg is not None:
                    self._throw(out, reg.get("us.throw_band"), p.x - cx, p.y - cy, side)
                self._floor(out, graph, self._under(graph, p), cx, cy)
            return out
        if s.seen and s.x is not None:
            out["us"] = [round(s.x - cx), round(s.y - cy), int(s.facing)]
            if shown:
                self._throw(out, s.f.band, s.x - cx, s.y - cy, int(s.facing))
            self._floor(out, graph, int(s.floor), cx, cy)
        self._brain(out, brain, s, ids, graph, cx, cy)
        return out

    @staticmethod
    def _throw(out, band, x, y, side) -> None:
        """The star's band from our feet (x, y on the picture) to `side`; nothing for a side not known or no band."""
        if not side or band is None:
            return
        near, far, up, half, widen = band
        y -= up
        wide = half + widen * (far - near)
        out["throw"] = [round(x + side * near), round(y - half), round(y + half),
                        round(x + side * far), round(y - wide), round(y + wide)]

    def _brain(self, out, brain, s, ids, graph, cx, cy) -> None:
        """What only a brain says: the target, the place it is heading for."""
        log, c = brain.log or {}, brain.combat
        for ch in log.get("choices") or ():
            if ch.get("goal") == "combat":
                self.target = ch.get("target")
        if log.get("fg") != "combat" or self.target not in ids:
            self.target = None
        if self.target is not None:
            out["target"] = self.target
        if c is None or graph is None or log.get("fg") != "combat":
            return
        to = c.way if c.way is not None else c.pick if c.approach is not None and c.walk else None
        if to is not None:
            y = float(graph.surface_y([int(to.node)], [float(to.x)])[0])
            if y == y:
                out["goto"] = [round(to.x - cx), round(y - cy), int(to.node)]

    def _box(self, m) -> tuple:
        """The box of the pose a mob was last seen in, around its feet; the client gives that frame none: its kind's."""
        key = (m.kind, m.pose, m.facing)
        b = self.boxes.get(key)
        if b is None:
            b = body_box(self.per.kit.mobs.get(m.kind) or {}, m.pose, m.facing)
            if b is None:
                k = self.per.mob_tracker.kinds[m.kind]
                b = mirrored(k.lt, k.rb, m.facing)
            self.boxes[key] = b
        return b

    @staticmethod
    def _under(graph, p) -> int:
        """The floor under us with no brain to say it: standing our node, in the air the first floor under us, else the
        node we left (Situation.floor's rule)."""
        from ..track.graph import AIR, STAND
        node = int(p.node or 0)
        if p.place == STAND or (p.place == AIR and outline_of(graph, node) is not None):
            return node
        return int(p.from_node or 0)

    def _floor(self, out, graph, node: int, cx, cy) -> None:
        line = self.floors.get(node)
        if line is None:
            ol = outline_of(graph, node)
            line = self.floors[node] = () if ol is None else corners(ol)
        if line:
            pts = cut_line(*line, cx, cx + PLAY_W)
            if len(pts) > 1:
                out["floor"] = [v for x, y in pts for v in (round(x - cx), round(y - cy))]
