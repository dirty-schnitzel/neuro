"""The readers of drawn pictures on the card's picture (PLAN-card-perception finding 4; step 3). Ported from the prototype
tools/perc/card/cardreaders.py (in git until 9c28ab1, as the other ported files).

Text (HP, MP, EXP), our tag, the Lie Detector, the minimap and the map's name: today's code on the BGR picture made back
from K (perceiver.CardPerceiver). What needs its own:

CardSlots    the hotkey bar (perception/slots.py's rule: a read is verified on every pixel or it is nothing): the client's
             own composite of a cell (slots.Pack: keycap, content, digits, label) goes through the card at the cell's fixed
             place and must match within `tol` levels everywhere. The content by the rows 15..19 (no digit, no label there)
             against every picture of the pack; the digits left to right on their own rows; the label last.
             WHAT A LOOK COSTS: an unchanged cell nothing; a cell showing the content and label it last showed only its
             digits; anything else is the FULL SEARCH. A cell the search could not read is searched again at most once
             every `search_s`; until then it reads None - unless it shows its last content again, which needs no search. A
             search that succeeds holds nothing back. (A cooldown darkens a key in steps: Recovery's 2 minutes change the
             cell once in 8 s, so it was the search's own 17-20 ms that made the slow ticks, not how often it ran:
             `_contents`.)
CardMeters   the mobs' HP meters (perception/meters.py): today's frame rule with two bars changed - the 1 px white side
             columns, clipped by the sharpening, by their own bar; the green share by the brightness alone.
glyphs       the light letters of the characters' name tags, on K itself -> tags.find_tags(text=...)."""
from __future__ import annotations

import cv2
import numpy as np

from ..perception import meters as M
from ..perception import slots as S
from .space import BIAS, TOL


class CardSlots:
    DR = slice(S.DIGITS_AT[1], S.DIGITS_AT[1] + S.DIGIT_H)            # the digits' rows: the card mixes along the rows only,
                                                                     # so they are read apart from the others

    def __init__(self, card, tol: float = TOL, search_s: float = 1.0):
        self.card, self.tol, self.search_s = card, tol, search_s
        self.p = p = S.pack(2)
        self.pan = p.panel.astype(np.float32)
        n = len(p.cells)
        self.reads, self.last = [None] * n, [None] * n               # (key, [kind, id, amount]) or (None, None); the pixels
        self.hint = [None] * n                                       # (content, label) of the last verified read
        self.owed = [False] * n                                      # its pixels were not searched yet
        self.next_t = [-1e18] * n                                    # a cell that could not be read: its next search
        self.t = -1e18
        self.exp = {}                                                # (cell, content, label) -> the card's picture of it
        self.fp = {}                                                 # parity -> every content's rows 15..19
        for par in (0, 1):
            k = next(i for i, (x, _) in enumerate(p.cells) if (x + card.p) & 1 == par)
            bare = p.bg[k][S.FP_ROWS][None]
            comp = np.concatenate([bare, S.over(bare, p.content[:, S.FP_ROWS])])                  # (1 + N, 5, 32, 3)
            px, py = p.pcells[k]
            row = np.repeat(self.pan[py:py + S.CELL, px - 2:px + S.CELL + 2, :3][S.FP_ROWS][None], len(comp), 0)
            row[:, :, 2:-2] = comp
            self.fp[par] = self._card(row, p.cells[k][0] - 2)[:, :, 2:-2]
        ys, xs = np.divmod(np.linspace(0, 5 * S.CELL - 1, 32).round().astype(int), S.CELL)
        self.few = (ys, xs, {par: fp[:, ys, xs, 0].copy() for par, fp in self.fp.items()})     # `_contents`' first look

    # ---- the card's picture of a composed cell
    def _card(self, bgr, x):
        """BGR (..., w, 3) whose first column is window column x -> its card values (float)."""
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

    # ---- one cell
    def _unsure(self, i):
        return cv2.dilate(self.p.unsure[i].astype(np.uint8), np.ones((1, 5), np.uint8)) > 0

    def _ok(self, i, e, crop):
        d = np.abs(e - crop).max(2) <= self.tol
        return d | self._unsure(i) if self.p.unsure[i].any() else d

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

    def _again(self, i, crop):
        """The key and the content of the last verified read once more (only the digits are read), or None."""
        if self.hint[i] is None or not self._rest(i, *self.hint[i], crop):
            return None
        digs, fit = self._digits(i, self.hint[i][0], crop)
        return self._read(i, *self.hint[i], digs) if fit else None

    def _contents(self, i, crop) -> list:
        """The contents whose rows 15..19 are the cell's (97 % of the pixels; -1 = the bare keycap). First the brightness
        of 32 of the 160 pixels: a content with more of THEM off than the 97 % allows is out whatever the others say (the
        whole comparison over the pack's 5,160 pictures takes 17-20 ms)."""
        par, rows = (self.p.cells[i][0] + self.card.p) & 1, crop[S.FP_ROWS]
        ys, xs, few = self.few
        off = (np.abs(few[par] - rows[ys, xs, 0]) > self.tol).sum(1)
        left = np.flatnonzero(off <= 0.03 * 5 * S.CELL)
        n = (np.abs(self.fp[par][left] - rows[None]).max(3) <= self.tol).mean((1, 2))
        return [int(c) - 1 for c in left[n >= 0.97]]

    def _search(self, i, crop):
        """The cell against every picture of the pack and every label -> the read, or (None, None)."""
        p, h = self.p, self.hint[i]
        cands = self._contents(i, crop)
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

    # ---- the frame
    def update(self, K, ox: int = 0, oy: int = 0, t: float | None = None) -> None:
        """K: the card picture, or the part of it whose corner is window pixel (ox, oy). `t`: the frame's time (None:
        every cell that cannot be read is searched on every look)."""
        if t is None or t < self.t:                                  # (a clock that began again)
            self.next_t = [-1e18] * len(self.next_t)
        self.t = -1e18 if t is None else t
        for i, (x, y) in enumerate(self.p.cells):
            crop = K[y - oy:y - oy + S.CELL, x - ox:x - ox + S.CELL]
            same = self.last[i] is not None and np.array_equal(self.last[i], crop)
            due = t is None or t >= self.next_t[i]
            if same and not (self.owed[i] and due):
                continue
            self.last[i] = crop.copy()
            c = crop.astype(np.float32)
            r = None if same else self._again(i, c)
            self.owed[i] = r is None and not due
            if r is None:
                r = (None, None)
                if due:
                    r = self._search(i, c)
                    if r[1] is None and t is not None:
                        self.next_t[i] = t + self.search_s
            self.reads[i] = r

    def facts(self) -> dict:
        """{key: [kind, id, amount] or None (not readable on this frame)} for every cell (FrameFacts `slots`)."""
        out = {}
        for i, r in enumerate(self.reads):
            k = (r[0] if r and r[0] else None) or (self.p.lab_key[self.hint[i][1]] if self.hint[i] else self.p.default_keys[i])
            out[k] = r[1] if r else None
        return out


class CardMeters(M.MeterReader):
    """`read(bgr, fit)`: the BGR picture made back from the card's."""
    SIDE = 150                                          # a side column's undone brightness, clipped by the sharpening
    GREEN_Y = 110.0                                     # the brightness of the green (172) against the lost part's (<= 55)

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
            y = px @ np.array([0.0722, 0.7152, 0.2126], np.float32)   # the brightness of the BGR made back
            g = (y >= CardMeters.GREEN_Y).all(axis=0) & seen
            lost = (y < CardMeters.GREEN_Y).all(axis=0) & seen
            idx = c - x0 - M.IN_X
            gmax = int(idx[g].max()) if g.any() else -1
            lmin = int(idx[lost].min()) if lost.any() else M.INSIDE
            if gmax + 1 == lmin:
                fill = round(lmin / M.INSIDE, 4)
        return bx + x0, by + r - 1, fill, len(cols)


def glyphs(K):
    """The pixels of a K tensor (h, w, 3) that can be a name tag's letters: bright and grey -> uint8 (h, w)."""
    import torch
    return ((K[..., 0] > 195) & ((K[..., 1:].short() - 127).abs().amax(2) < 16)).to(torch.uint8)
