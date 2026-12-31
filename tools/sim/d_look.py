"""Letter d: a look at what the prototype shows: scripted keys, no window. d/look_<case>.png = strips, 0.1 s apart (the time after the case's first key on each), cut round our character; asserts what must happen.
    python tools/sim/d_look.py"""
import os, sys
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2, numpy as np
from PySide6.QtGui import QGuiApplication
import d_draw as P, d_world as D
app = QGuiApplication([]); ART = {}


def case(name, who, mp, keys, secs, setup=None, step=.1, seed=3, half=(230, 150)):
    if (who, mp) not in ART:
        s = D.PlaySetup(who, D.MAPS[mp]); a = P.Art(s); ART[who, mp] = s, a, P.Raster(a)
    s, a, r = ART[who, mp]; w = D.Play(s).reset(seed); w.run(1.0); a.anim.clear()
    if setup: setup(w)
    T, ks, i = [], sorted(keys), 0
    for f in range(int(secs * 60)):
        t = 1.0 + f / 60
        while i < len(ks) and 1.0 + ks[i][0] <= t: w.key(max(w.t, 1.0 + ks[i][0]), ks[i][1], ks[i][2]); i += 1
        w.run(max(w.t, t)); c = a.compose(w); q = r.draw(c)
        if f % round(step * 60) == 0:
            im, v = P.bgr(q), w.view(); x, y = int(w.body.x - v[0]), int(w.body.y - v[1])
            X, Y = min(max(x - half[0], 0), 1366 - 2 * half[0]), min(max(y - half[1], 0), 768 - 200); z = im[Y:Y + 200, X:X + 2 * half[0]].copy()
            cv2.putText(z, f"{t - 1:.2f}", (3, 12), 0, .4, (0, 255, 255), 1); T.append(z)
    n = 4; T += [np.zeros_like(T[0])] * (-len(T) % n); cv2.imwrite(str(P.OUT / f"look_{name}.png"), np.vstack([np.hstack(T[k:k + n]) for k in range(0, len(T), n)]))
    e = [x for x in w.events if x[1] > 1.0]; print(name, [(x[0], round(x[1] - 1, 3), *[round(v, 1) if isinstance(v, float) else v for v in x[2:]]) for x in e if x[0] != "birth"][:16]); return w


def near(dx, lone=True):
    def f(w):
        m = min(w.mobs.values(), key=lambda m: abs(w._at(m, w.t) - w.body.x - dx) + 9e9 * (m.node != w.body.node))
        w.body.put(D.STAND, m.f.left + 200 if m.f.right - m.f.left > 600 else m.f.left + 30, 0, node=m.node); w.body.y = m.f.y(w.body.x); w.node = m.node
        m.x, m.t, m.s, m.nt, m.ph, m.leg, m.way = w.body.x + dx, w.t, 0., w.t + 9, D.WALK, w.t + 9, 0
        if lone: w.mobs = {m.id: m}
        w.safe_until = 0; w.near_at = 0; w.camera.x = None
    return f


tap = lambda t, r, d=.06: [(t, r, True), (t + d, r, False)]
w = case("throw", "Beeperz", "L1", [(0, "right", True), (.05, "right", False), *tap(.1, "attack")], 1.8, near(250)); assert w.kills == 1
w = case("jumpshot", "Beeperz", "L1", [(0, "right", True), *tap(.1, "jump"), *tap(.14, "attack"), (.5, "right", False)], 1.8, near(300))
w = case("held", "Beeperz", "AT4", [(0, "right", True), (.05, "right", False), (.1, "attack", True), (2.6, "attack", False)], 2.8, near(200)); assert sum(e[0] == "cast" for e in w.events) >= 3
w = case("punch", "Neuralz", "HHG2", [*tap(.05, "attack")], 1.4, near(50)); assert any(e[0] == "punch" for e in w.events)
w = case("buffs", "Beeperz", "L1", [*tap(0, "buff:Haste"), *tap(.7, "buff:Claw Booster")], 1.8); print(w.buffs.active, w.s.swing, w.s.motion.walk); assert len(w.buffs.active) == 2
r = min(w.s.map.ropes, key=lambda q: abs(q.x - w.body.x))
def rope(w):
    q = next(q for q in w.s.map.ropes if any(abs(f.y(q.x) - q.bottom) < 80 and f.left < q.x < f.right for f in w.s.map.floors.values())); f = next(f for f in w.s.map.floors.values() if abs(f.y(q.x) - q.bottom) < 80 and f.left < q.x < f.right)
    w.body.put(D.STAND, q.x - 40, f.y(q.x - 40), node=f.id); w.node = f.id; w.mobs = {}; w.camera.x = None
w = case("rope", "Beeperz", "L1", [(0, "right", True), *tap(.05, "jump"), (.1, "up", True), (.5, "right", False), (2.6, "up", False)], 2.8, rope, .2); print("mode after the rope", w.body.mode, w.body.why)
def ledge(w):
    f = next(f for f in w.s.map.floors.values() if f.right - f.left > 300 and not any(f.forbid) and w.s.map.below(f.id, (f.left + f.right) / 2, f.y((f.left + f.right) / 2))); x = (f.left + f.right) / 2
    w.body.put(D.STAND, x, f.y(x), node=f.id); w.node = f.id; w.mobs = {}; w.camera.x = None
w = case("drop", "Beeperz", "L1", [(.2, "down", True), *tap(.5, "jump"), (.9, "down", False)], 1.6, ledge); print("mode after the drop", w.body.mode, w.body.y); assert w.body.why == "landed"
def die(w): near(20)(w); w.hp = 60; D.W.HIT_SHARE = 1.0
w = case("death", "Beeperz", "L1", [], 7.0, die, .5); D.W.HIT_SHARE = .24; assert any(e[0] == "died" for e in w.events) and any(e[0] == "back" for e in w.events)
