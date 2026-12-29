"""THE USER'S MOUSE IN THE CARD'S PICTURE (PLAN-utility step 5b, at a Lie Detector): the second PC's own mouse reaches this program nowhere else.

    find = HandFinder(device);  find.look(plane)      -> (the sprite's name, x, y of its hot spot) or None; `plane`: the card picture's brightness (K[..., 0]),
                                                         uint8 (768, 1366) on the GPU
    hand = UserHand();  hand.look(found)              -> what the user's hand has just done ("a click", "the mouse") or None

THE SPRITES are the client's own (UI Basic.img/Cursor of its export; tools/perc/ld/cut_hands.py -> assets/cursor_hands.npz): the hand (0_0, its pixels that
1_0 and 1_1 - the hand with the little mouse - show too), the pressed hand (12_0), the open hand (5_0: over a hotkey's slot) and the closed ones (5_1, 5_2), as the
card's brightness shows them. Each is compared by the mean square difference of its opaque pixels, everywhere at once (FFT), the best place computed again
exactly; the best of the five is taken, so a change of sprite moves nothing. On 11,705 native frames of five recorded Lie Detectors 99.6 % found, none false: a
find differs by under 0.01, everything else by 60 and more; through the simulated card under 0.5 and over 30; on real card pictures 24 of 24 looked at by eye
were right. A hand cut by the picture's edge (under `MIN_PX` of its pixels left) is not found. The green crosshair of the follow game is no hand: its window has
stopped the bot by then.
THE USER'S HAND: the pressed one; a hand that appears - it is not drawn while the mouse rests for long -; one `MOVED_PX` or more from where it was at the first look
(the resting place: at rest the reading does not move by a pixel). Looked at on EVERY look while a Lie Detector is on the picture - a click lasts 0.1-0.27 s -
and never else.
"""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

ASSET = Path(__file__).resolve().parents[2] / "assets" / "cursor_hands.npz"
PRESSED = "12_0"
SEEN = 4.0                              # brightness levels, root mean square
MIN_PX = 90
MOVED_PX = 6.0
HIDDEN_LOOKS = 3                        # not found on so many looks running: it was hidden (one look in 250 misses it)


@lru_cache(None)
def sprites() -> tuple:
    """((name, brightness (h, w) float32, opaque (h, w) bool, its hot spot (x, y)), ...)"""
    z = np.load(ASSET)
    return tuple((str(n), z[f"y_{n}"].astype(np.float32), z[f"m_{n}"].astype(bool), tuple(int(v) for v in z[f"hot_{n}"])) for n in z["names"])


class HandFinder:
    H, W, FH, FW = 768, 1366, 800, 1400         # the picture; the transforms' size, a sprite's height and width more

    def __init__(self, device):
        import torch
        self.torch, self.dev = torch, device
        self.of = [(n, torch.from_numpy(t).to(device), torch.from_numpy(m).to(device), hot) for n, t, m, hot in sprites()]
        k = np.zeros((3, len(self.of), self.FH, self.FW), np.float32)
        for j, (_, t, m, _) in enumerate(sprites()):
            h, w = t.shape
            k[0, j, :h, :w], k[1, j, :h, :w], k[2, j, :h, :w] = m, (t - 128) * m, (t - 128) ** 2 * m
        f = torch.fft.rfft2(torch.from_numpy(k).to(device)).conj()
        inside = torch.zeros((self.FH, self.FW), device=device)
        inside[:self.H, :self.W] = 1
        inside = torch.fft.rfft2(inside)
        self.k, self.n = f[:2], self._back(inside * f[0]).round()               # the sprite's pixels inside the picture at each place ...
        self.c, self.cut = self._back(inside * f[2]), self.n < MIN_PX           # ... and its own part of the sum over them
        self.n = self.n.clamp_min(1)
        self.look(torch.zeros((self.H, self.W), dtype=torch.uint8, device=device))      # (the first transform of a size plans it: ~0.3 s)

    def _back(self, x):
        return self.torch.fft.irfft2(x, s=(self.FH, self.FW))

    def look(self, plane) -> tuple | None:
        torch = self.torch
        p = torch.zeros((self.FH, self.FW), device=self.dev)
        p[:self.H, :self.W] = plane.float() - 128
        f = torch.fft.rfft2(torch.stack([p * p, p]))
        d = (self._back(f[0] * self.k[0] - 2 * f[1] * self.k[1]) + self.c) / self.n
        d[self.cut] = 1e9
        v, i = d.reshape(len(self.of), -1).min(1)
        j = int(v.argmin())
        y, x = divmod(int(i[j]), self.FW)
        x, y = x - self.FW if x > self.W else x, y - self.FH if y > self.H else y       # (cut by the left or the upper edge)
        name, t, m, hot = self.of[j]
        h, w = t.shape
        a, b, c, e = max(0, -y), min(h, self.H - y), max(0, -x), min(w, self.W - x)
        on = m[a:b, c:e]
        diff = float((((plane[y + a:y + b, x + c:x + e].float() - t[a:b, c:e]) ** 2 * on).sum() / on.sum().clamp_min(1)).sqrt())
        return (name, x + hot[0], y + hot[1]) if diff < SEEN else None


class UserHand:
    def __init__(self):
        self.at, self.missed, self.looks = None, 0, 0

    def look(self, found) -> str | None:
        self.looks += 1
        if found is None:
            self.missed += 1
            return None
        name, x, y = found
        hidden, self.missed = self.missed, 0
        if name == PRESSED:
            return "a click"
        if self.at is None and self.looks == 1:
            self.at = (x, y)
            return None
        if self.at is None or hidden >= HIDDEN_LOOKS or math.dist(self.at, (x, y)) >= MOVED_PX:
            return "the mouse"
        return None
