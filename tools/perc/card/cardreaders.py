"""The readers of drawn pictures on the card's picture (prototype of PLAN-card-perception; nothing in neuro/ changes).

CardSlots    the hotkey bar: the client's own composite of a cell (slots.Pack: keycap, content, digits, label) passed
             through the card at the cell's fixed place and compared within `tol` levels. content = rows 15..19 (no digit
             or label there) against every picture of the pack; digits left to right; the label last; then the whole cell
             must match. A read is verified or it is nothing, as today.
CardMeters   the HP meter: today's frame rule on the BGR made back from the card; its 1 px white side columns (clipped by
             the sharpening) by their own bar; green / lost by the brightness alone (172 against <= 55).
find_tags    today's rule with the glyph mask read on the card's own picture.
"""
import cv2
import numpy as np

from neuro.perception import meters as M
from neuro.perception import slots as S
from neuro.perception import tags as T
from neuro.perception.hud import ui_mask

class CardSlots:
    def __init__(self, card, tol: float = 3.0):
        self.card, self.tol = card, tol
        self.p = p = S.pack(2)
        pan = p.panel.astype(np.float32)
        self.pan = pan
        self.reads, self.last = [None] * len(p.cells), [None] * len(p.cells)
        self.hint = [None] * len(p.cells)                              # (cls, label) of the last verified read
        self.fp, self.exp = {}, {}
        for par in (0, 1):
            k = next(i for i, (x, _) in enumerate(p.cells) if (x + card.p) & 1 == par)
            comp = S.over(p.bg[k][S.FP_ROWS][None], p.content[:, S.FP_ROWS])           # (N, 5, 32, 3)
            comp = np.concatenate([np.broadcast_to(p.bg[k][S.FP_ROWS][None], (1, *comp.shape[1:])), comp])
            px, py = p.pcells[k]
            side = pan[py:py + S.CELL, px - 2:px + S.CELL + 2, :3][S.FP_ROWS]
            row = np.repeat(side[None], len(comp), 0)
            row[:, :, 2:-2] = comp
            self.fp[par] = self._card(row, p.cells[k][0] - 2)[:, :, 2:-2]

    def _card(self, bgr, x):
        """BGR (..., w, 3) whose first column is window column x -> its card values (numpy float)."""
        c = self.card
        k = bgr.astype(np.float32) @ c.M_np.T.astype(np.float32) + c.off_np.astype(np.float32)
        l = np.concatenate([k[..., :1, :], k[..., :-1, :]], -2)
        r = np.concatenate([k[..., 1:, :], k[..., -1:, :]], -2)
        out = 0.5 * k + 0.25 * (l + r)
        odd = (np.arange(k.shape[-2]) + x + c.p) & 1
        prev = np.concatenate([out[..., :1, :], out[..., :-1, :]], -2)
        out = np.where(odd[:, None] == 1, prev, out)
        out[..., 0] = np.clip(k[..., 0] * (1 + 2 * c.g) - c.g * (l[..., 0] + r[..., 0]) + BIAS[0], 0, 255)
        out[..., 1:] += BIAS[1:]
        return out

    def _cell(self, i, bgr):
        """The card's picture of cell i showing `bgr` (32, 32, 3)."""
        px, py = self.p.pcells[i]
        s = self.pan[py:py + S.CELL, px - 2:px + S.CELL + 2, :3].copy()
        s[:, 2:-2] = bgr
        return self._card(s, self.p.cells[i][0] - 2)[:, 2:-2]

    def _ok(self, i, e, crop):
        d = np.abs(e - crop).max(2) <= self.tol
        u = self.p.unsure[i]
        if u.any():
            d |= cv2.dilate(u.astype(np.uint8), np.ones((1, 5), np.uint8)) > 0
        return d

    DR = slice(S.DIGITS_AT[1], S.DIGITS_AT[1] + S.DIGIT_H)           # the digits' rows: the card mixes along rows only,
                                                                        # so they are read apart from the rest

    def _digits(self, i, cls, crop):
        """The amount on content `cls`, digit by digit on the digits' rows alone -> ([(digit, x)], the rows fit)."""
        p = self.p
        px, py = p.pcells[i]
        row = self.pan[py:py + S.CELL, px - 2:px + S.CELL + 2, :3][self.DR].copy()
        row[:, 2:-2] = p.composite(i, cls)[self.DR]
        want, x0 = crop[self.DR], p.cells[i][0] - 2
        digs, x = [], 0
        while cls >= 0 and x < S.CELL:
            tries = []
            for d in range(10):
                w = p.dg_w[d]
                if x + w > S.CELL:
                    continue
                e = row.copy()
                m = p.dg_opq[d][:, :w]
                e[:, x + 2:x + 2 + w][m] = p.dg_col[d][:, :w][m]
                tries.append((d, w, e))
            if not tries:
                break
            k = self._card(np.stack([e for _, _, e in tries]), x0)[:, :, 2:-2]
            ok = np.abs(k - want[None]).max(3) <= self.tol
            sc = [float(ok[j][:, max(0, x):x + w - 1].mean()) for j, (_, w, _) in enumerate(tries)]
            j = int(np.argmax(sc))
            if sc[j] < 0.97:
                break
            digs.append((tries[j][0], x))
            row, x = tries[j][2], x + tries[j][1]
        fit = np.abs(self._card(row, x0)[:, 2:-2] - want).max(2) <= self.tol
        return digs, bool((fit | self._unsure(i)[self.DR]).all())

    def _unsure(self, i):
        return cv2.dilate(self.p.unsure[i].astype(np.uint8), np.ones((1, 5), np.uint8)) > 0

    def _rest(self, i, cls, li, crop):
        """Every row but the digits' shows content `cls` under label `li`."""
        key = (i, cls, li)
        if key not in self.exp:
            if len(self.exp) > 256:
                self.exp.clear()
            self.exp[key] = self._cell(i, self.p.expect(i, cls, [], li))
        ok = self._ok(i, self.exp[key], crop)
        ok[self.DR] = True
        return bool(ok.all())

    def _read(self, i, cls, li, digs):
        p = self.p
        self.hint[i] = (cls, li)
        if cls < 0:
            return p.lab_key[li], ["empty", None, None]
        m = p.member(cls)
        return p.lab_key[li], [m["kind"], m["id"], int("".join(str(d) for d, _ in digs)) if digs else None]

    def read_cell(self, i, crop):
        p, crop = self.p, crop.astype(np.float32)
        if self.hint[i] is not None and self._rest(i, *self.hint[i], crop):    # the same key and content: the digits only
            digs, fit = self._digits(i, self.hint[i][0], crop)
            if fit:
                return self._read(i, *self.hint[i], digs)
        h = self.hint[i]
        fp = self.fp[(p.cells[i][0] + self.card.p) & 1]
        n = (np.abs(fp - crop[S.FP_ROWS][None]).max(3) <= self.tol).mean((1, 2))
        cands = [int(c) - 1 for c in np.flatnonzero(n >= 0.97)]
        if h is not None and h[0] in cands:
            cands = [h[0]] + [c for c in cands if c != h[0]]
        if len(cands) > 4:                              # pictures alike there (the actions): the rows no label covers
            sc = [self._ok(i, self._cell(i, p.composite(i, c)), crop)[S.FP_ROWS.start:].mean() for c in cands]
            cands = [cands[j] for j in np.argsort(sc, kind="stable")[::-1][:4]]
        lab0 = h[1] if h is not None else None
        for cls in cands:
            digs, fit = self._digits(i, cls, crop)
            if not fit:
                continue
            for li in ([lab0] if lab0 is not None else []) + [j for j in range(len(p.lab_key)) if j != lab0]:
                if self._rest(i, cls, li, crop):
                    return self._read(i, cls, li, digs)
        return None, None

    def update(self, K, ox=0, oy=0):
        """K: the card picture, or the part of it whose corner is window pixel (ox, oy)."""
        for i, (x, y) in enumerate(self.p.cells):
            crop = K[y - oy:y - oy + S.CELL, x - ox:x - ox + S.CELL]
            if self.last[i] is not None and np.array_equal(self.last[i], crop):
                continue
            self.last[i] = crop.copy()
            self.reads[i] = self.read_cell(i, crop)

    def facts(self):
        out = {}
        for i, r in enumerate(self.reads):
            k = (r[0] if r and r[0] else None) or (self.p.lab_key[self.hint[i][1]] if self.hint[i] else self.p.default_keys[i])
            out[k] = r[1] if r else None
        return out


class CardMeters(M.MeterReader):
    SIDE = 150                                     # a side column's undone brightness, clipped by the sharpening
    GREEN = 110                                    # BGR-back green channel: 255 green / <= ~0 lost

    @staticmethod
    def _pattern(px, ok):
        mn, mx = px.min(axis=-1), px.max(axis=-1)
        wht, blk = (mn >= 228) & ok, (mx <= 30) & ok
        return wht[..., :-7, :] & blk[..., 1:-6, :] & blk[..., 6:-1, :] & wht[..., 7:, :], (mn >= CardMeters.SIDE) & ok

    @staticmethod
    def _meter(band, wht, cols, r, bx, by):
        xa, xb = int(cols[0]), int(cols[-1])
        side = lambda x: 0 <= x < wht.shape[1] and bool(wht[r:r + 8, x].all())         # noqa: E731
        # the frame's end columns (their rows 2 and 7 beside the white side) may fail the black bar: look 3 px further
        left = next((x for x in range(xa - 1, xa - 4, -1) if side(x)), None)
        right = next((x for x in range(xb + 1, xb + 4) if side(x)), None)
        x0 = left - 1 if left is not None else right + 1 - (M.BOX_W - 1) if right is not None else xa - 2
        fill = None
        if left is not None or right is not None:
            c = np.arange(max(0, x0 + M.IN_X), min(band.shape[1], x0 + M.IN_X + M.INSIDE))
            seen = np.isin(c, cols)
            px = band[r + 2:r + 5, c].astype(np.float32)
            y = px @ np.array([0.0722, 0.7152, 0.2126], np.float32)   # brightness of the BGR made back
            g = (y >= GREEN_Y).all(axis=0) & seen
            lost = (y < GREEN_Y).all(axis=0) & seen
            idx = c - x0 - M.IN_X
            gmax = int(idx[g].max()) if g.any() else -1
            lmin = int(idx[lost].min()) if lost.any() else M.INSIDE
            if gmax + 1 == lmin:
                fill = round(lmin / M.INSIDE, 4)
        return bx + x0, by + r - 1, fill, len(cols)


GREEN_Y = 110.0
BIAS = (-0.1, 0.35, -0.2)


GLYPH = None                                   # bright and grey on K (Y > 195, U and V within 16 of grey), made on the GPU


def find_tags(frame, rows=None, minimap=None):
    """tags.find_tags with the glyph mask of the card's own picture (the module-wide swap is the prototype's)."""
    m, keep = GLYPH, T.text_mask
    T.text_mask = lambda f, hsv=None: m
    try:
        return T._find_tags(frame, ui_mask(frame.shape, minimap))
    finally:
        T.text_mask = keep
