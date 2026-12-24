"""THE GAME'S CAMERA: which part of the map the picture shows (docs/game_rules.md J; measured by tools/nav/camera_rule.py, PLAN-movement MV-2). For
the simulator (tests/arena_floors.py); perception finds the real one in the picture itself (neuro/scene.py).

It wants our feet at CENTRE in the 1366 x 768 window and every TICK_S goes a PART-th of the way there in whole px, rounded towards 0: with less than
PART px left it stays - so our feet rest up to 28 px off the centre, on the side we came from. It never goes past the map's vrBounds (the bounds
hold the camera, not the place it wants)."""
import math

VIEW = (1366.0, 768.0)
CENTRE = (684.0, 519.0)                 # px: our feet in the window
PART = 28.0
TICK_S = 0.030


class Camera:
    def __init__(self, bounds: dict, view=VIEW):
        self.lo = float(bounds["left"]), float(bounds["top"])
        self.hi = max(self.lo[0], float(bounds["right"]) - view[0]), max(self.lo[1], float(bounds["bottom"]) - view[1])
        self.x = self.y = None          # the map px of the window's left top corner
        self.t = 0.0

    def _held(self, x: float, y: float) -> tuple:
        return min(max(x, self.lo[0]), self.hi[0]), min(max(y, self.lo[1]), self.hi[1])

    def run(self, t: float, x: float, y: float) -> tuple:
        """On to t with our feet at (x, y); at first it is put there at once. -> (x, y) of the window's corner."""
        w = x - CENTRE[0], y - CENTRE[1]
        if self.x is None:
            (self.x, self.y), self.t = self._held(float(round(w[0])), float(round(w[1]))), t
        while self.t + TICK_S <= t + 1e-9:
            self.t += TICK_S
            self.x, self.y = self._held(self.x + math.trunc((w[0] - self.x) / PART), self.y + math.trunc((w[1] - self.y) / PART))
        return self.x, self.y
