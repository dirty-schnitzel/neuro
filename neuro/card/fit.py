"""The mob fit in the card's picture (PLAN-card-perception "Design" 1-3): neuro.perception.fit.Fitter with the candidate
search and stage 2's comparison replaced; the pick, the layers, the tints, `look` and every rule are today's. Ported from
the prototype tools/perc/card/cardfit.py, whose settings (CardFitConfig) are measured: finding 3's `fitsweep.py`.

CardVoter   the candidate search. Today's features are exact palette colours; on the card a pixel's value depends on its
            neighbours in the row, so the FEATURE is the picture the card makes of a sprite's inside: one colour pair
            (desktop columns e, e + 1) x 2 rows = 4 brightness + 2 x 2 colour values, each in steps of `step` levels, in
            two quantisations half a step apart (a value near a step's border falls inside the other one). The table
            lists, per key, the sprite places whose own card picture has it (sprite columns e - 1 .. e + 2 opaque).
            Votes, exclusive votes and cells as Voter.cells, but a NEAR-TIE keeps the feature too (`near_tie`): an Axe
            Stump's picture is the Stump's plus an axe, so it has every vote of a Stump, and one chance vote more took
            them all - a visible Stump was gone for one look.
            FADING mobs: K = card(B) + o (card(s) - card(B)) inside a sprite, so an unexplained block un-blended at its
            screen cell's opacity is the sprite's own card picture and joins the same vote (`CardFitter._fades`).
CardFitter  stage 2: the sprite's change q = a (s - B) in BGR -> through the card's linear part L; SEEN = the frame
            shows clip(card(B) + o L(q)), ABSENT = it shows clip(card(B)). So a sprite's edge is no special case. The box
            has EX more columns each side (the card spreads an edge by 1-2 px). Needs a CardScene whose `expected` ran
            for this frame (last_un, last_bgr, last_A: under a weather cloud the change is (1 - its alpha) of it)."""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from ..perception.fit import FitConfig, Fitter
from ..perception.vote import PLAY_H, SW, tinted
from .space import TOL


@dataclass
class CardFitConfig(FitConfig):
    tol: float = TOL
    inf: float = 10.0           # a pixel is informative when the mob changes it by more than this
    cand_votes: int = 10        # exclusive votes for a stage-2 candidate (a block is 2 px wide: fewer than natively)
    step: int = 8               # the feature's quantisation, levels
    near_tie: float = 0.9       # a feature votes for every cell with at least this share of its best cell's votes
    min_range: int = 6          # a feature's 4 brightnesses span at least this (no flat blocks)
    fade_cands: int = 2000      # strong blocks the opacity search looks at, at most
    fade_alphas: tuple = (0.16, 0.985, 0.02)        # opacities searched: from, below, step


def unique_pairs(k: np.ndarray, o: np.ndarray):
    """np.unique(np.stack([k, o], 1), axis=0) as two columns, the same values in the same order, without holding the
    interpreter: unique over rows sorts a structured view, which keeps Python's lock for the whole sort (550-620 ms a
    map's build, the keyboard hook waiting: PLAN-card-hunt measurement 3); two stable argsorts of int64 let it go."""
    order = np.argsort(o, kind="stable")
    order = order[np.argsort(k[order], kind="stable")]
    k, o = k[order], o[order]
    keep = np.ones(len(k), bool)
    keep[1:] = (k[1:] != k[:-1]) | (o[1:] != o[:-1])
    return k[keep], o[keep]

class CardVoter:
    n_colors = 0                # (Voter's palette: none here)

    def __init__(self, poses, card, max_entries: int = 64, tints=None, step: int = 8, max_cells: int = 512,
                 min_range: int = 6, near_tie: float = 0.9, fades: bool = True):
        """`tints`: {name: BGR multiplier} whose pictures join the table (None: none). `fades`: the coarser quantisations
        for un-blended faint fades too."""
        torch = card.torch
        self.torch, self.dev, self.card, self.poses, self.G = torch, card.dev, card, poses, len(poses)
        self.max_cells, self.near_tie = max_cells, near_tie
        # the quantisations (step, shift): 0-1 for what the card shows, 2-3 (twice the step) for faint fades
        self.quants = [(step, 0), (step, step // 2)] + ([(2 * step, 0), (2 * step, step)] if fades else [])
        self.pad = int(max(max(p.pic.shape[:2]) for p in poses)) + 2
        self.WW, self.HH = SW + 2 * self.pad, PLAY_H + 2 * self.pad
        self.CW = self.WW * self.HH
        ks, offs = [], []
        self.n_feat = np.zeros(self.G, int)
        for gi, p in enumerate(poses):
            for m in [None] + list((tints or {}).values()):
                yy, xx, v = self._of_sprite(p.pic if m is None else np.dstack([tinted(p.pic[..., :3], m), p.pic[..., 3]]),
                                            min_range)
                for salt, (st, sh) in enumerate(self.quants):
                    q = (v + sh) // st
                    k = np.full(len(yy), salt, np.int64)
                    for j in range(8):
                        k = (k << 6) | q[:, j]
                    ks.append(k)
                    offs.append(gi * self.CW + (self.pad - (yy - p.oy)) * self.WW + (self.pad - (xx - p.ox)))
                self.n_feat[gi] += len(yy)
        k, o = unique_pairs(np.concatenate(ks), np.concatenate(offs))
        _, count = np.unique(k, return_counts=True)
        sel = np.repeat(count <= max_entries, count)                  # a feature in too many places says little
        k, o = k[sel], o[sel]
        uk, start, count = np.unique(k, return_index=True, return_counts=True)
        T = lambda a: torch.from_numpy(np.ascontiguousarray(a.astype(np.int64))).to(self.dev)  # noqa: E731
        self.uk, self.start, self.count, self.off = T(uk), T(start), T(count), T(o)
        self.entries = len(k)
        self._kq = {}

    def _of_sprite(self, pic, min_range: int):
        """The features of a sprite (BGRA uint8) -> (rows, left columns e, their 8 card values (n, 8) int64): the left
        column on the colour sample's column (which the frame's blocks are too)."""
        c = self.card
        op = pic[..., 3] == 255
        h, w = op.shape
        if w < 5 or h < 2:
            return np.zeros(0, int), np.zeros(0, int), np.zeros((0, 8), np.int64)
        bias = c.bias.cpu().numpy()
        yuv = pic[..., :3].astype(np.float64) @ c.M_np.T + c.off_np
        y, uv = np.zeros((h, w)), np.zeros((h, w, 2))
        y[:, 1:-1] = np.clip(yuv[:, 1:-1, 0] * (1 + 2 * c.g) - c.g * (yuv[:, :-2, 0] + yuv[:, 2:, 0]) + bias[0], 0, 255)
        uv[:, 1:-1] = 0.5 * yuv[:, 1:-1, 1:] + 0.25 * (yuv[:, :-2, 1:] + yuv[:, 2:, 1:]) + bias[1:]
        row = np.zeros((h, w), bool)                                   # e - 1 .. e + 2 opaque
        row[:, 1:-2] = op[:, :-3] & op[:, 1:-2] & op[:, 2:-1] & op[:, 3:]
        v = np.stack([y[:-1, :-1], y[:-1, 1:], y[1:, :-1], y[1:, 1:], uv[:-1, :-1, 0], uv[:-1, :-1, 1],
                      uv[1:, :-1, 0], uv[1:, :-1, 1]], -1)             # (h - 1, w - 1, 8)
        ok = (row[:-1] & row[1:])[:, :-1] & (v[..., :4].max(-1) - v[..., :4].min(-1) >= min_range)
        yy, xx = np.nonzero(ok)
        return yy, xx, np.rint(v[yy, xx]).astype(np.int64)

    def keys(self, v, salts=(0, 1)):
        """v (..., 8) long card values -> (..., len(salts)) keys in the quantisations `salts`."""
        torch = self.torch
        if salts not in self._kq:
            st = [self.quants[i] for i in salts]
            self._kq[salts] = (torch.tensor([x for _, x in st], device=self.dev)[:, None],
                               torch.tensor([x for x, _ in st], device=self.dev)[:, None],
                               torch.tensor([64 ** (7 - j) for j in range(8)], device=self.dev),
                               torch.tensor([i * 64 ** 8 for i in salts], device=self.dev))
        sh, step, rad, top = self._kq[salts]
        return (torch.div(v[..., None, :] + sh, step, rounding_mode="floor") * rad).sum(-1) + top

    def known(self, key):
        j = self.torch.searchsorted(self.uk, key).clamp_(max=len(self.uk) - 1)
        return self.uk[j] == key

    def values(self, K, y, x):
        """The 8 values of the blocks with their top left at (y, x) of a card picture -> (n, 8)."""
        return self.torch.stack([K[y, x, 0], K[y, x + 1, 0], K[y + 1, x, 0], K[y + 1, x + 1, 0], K[y, x, 1], K[y, x, 2],
                                 K[y + 1, x, 1], K[y + 1, x, 2]], 1)

    def pairs(self, un):
        """bool picture -> its blocks' (PLAY_H - 1, colour pairs of a row) bool: all 4 pixels set. Pair i starts at
        window column 2 i + the window's parity (`e + p` even)."""
        p = self.card.p
        u = un[:, p:p + ((SW - p) // 2) * 2]
        pr = u[:, 0::2] & u[:, 1::2]
        return pr[:-1] & pr[1:]

    def blocks(self, K, un):
        """The frame's blocks whose 4 pixels are all in `un` -> (y, x, values (n, 8) long)."""
        yx = self.pairs(un).nonzero()
        y, x = yx[:, 0], yx[:, 1] * 2 + self.card.p
        return y, x, self.values(K, y, x).long()

    def cells(self, K, un, tmin: int, extra=None):
        """The cells with >= tmin exclusive votes of `K`'s blocks in `un`, best first -> Voter.cells' numpy (g, feet x,
        feet y, votes, exclusive votes) + counters. `extra`: (y, x, keys (n, 2)) of the fading mobs' un-blended blocks."""
        torch = self.torch
        y, x, v = self.blocks(K, un)
        key = self.keys(v)
        if extra is not None:
            y, x, key = (torch.cat(z) for z in zip((y, x, key), extra))
        n_feat, z0 = len(y), np.zeros(0, int)
        empty = (z0, z0, z0, z0, z0, {"feat": n_feat, "votes": 0})
        if n_feat == 0:
            return empty
        key, pix = key.reshape(-1), (y * self.WW + x)[:, None].expand(-1, 2).reshape(-1)
        j = torch.searchsorted(self.uk, key).clamp_(max=len(self.uk) - 1)
        cnt = torch.where(self.uk[j] == key, self.count[j], torch.zeros_like(j))
        total = int(cnt.sum())
        if total == 0:
            return empty
        n = len(key)
        src = torch.repeat_interleave(torch.arange(n, device=self.dev), cnt, output_size=total)
        first = torch.cumsum(cnt, 0) - cnt
        e = self.start[j][src] + (torch.arange(total, device=self.dev) - first[src])
        cs, perm = torch.sort(self.off[e] + pix[src])
        src = src[perm]
        first = torch.ones(total, dtype=torch.long, device=self.dev)
        first[1:] = cs[1:] != cs[:-1]
        rid = torch.cumsum(first, 0) - 1                              # each vote's cell, numbered 0.. (sorted)
        z = torch.zeros(total, dtype=torch.long, device=self.dev)
        n_run = z.index_add(0, rid, torch.ones_like(rid))             # votes per cell
        nv = n_run[rid]
        best = torch.zeros(n, dtype=nv.dtype, device=self.dev).scatter_reduce_(0, src, nv, "amax", include_self=False)
        win = nv >= self.near_tie * best[src]                         # the feature's best cells keep it, and near-ties
        ex_run = z.index_add(0, rid, win.long())
        top, at = torch.topk(ex_run, min(self.max_cells, total))
        out = torch.stack([z.scatter(0, rid, cs)[at], n_run[at], top]).cpu().numpy()
        out = out[:, out[2] >= tmin]
        g, rem = out[0] // self.CW, out[0] % self.CW
        return (g, rem % self.WW - self.pad, rem // self.WW - self.pad, out[1], out[2], {"feat": n_feat, "votes": total})


class CardFitter(Fitter):
    EX = 2                      # more columns each side of the box
    N_EXP = 7                   # card(B) unclipped, B (BGR), 1 - the clouds' alpha
    N_META = 4                  # + the box's parity (first)

    def __init__(self, scene, map_id: int, assets, cfg: CardFitConfig | None = None, types=None, pets=()):
        """`scene`: the map's CardScene."""
        self.card = scene.card
        super().__init__(scene, map_id, assets, cfg or CardFitConfig(), types, pets)
        torch = self.torch
        pad = torch.zeros((*self.sa.shape[:2], self.EX, 4), device=self.dev)
        self.sa = torch.cat([pad, self.sa, pad], 2)
        self.L += self.EX
        self.KW += 2 * self.EX
        self._alphas = torch.arange(*self.cfg.fade_alphas, device=self.dev)

    def _voter(self, poses, tints):
        c = self.cfg
        return CardVoter(poses, self.card, c.max_entries, tints, c.step, min_range=c.min_range, near_tie=c.near_tie)

    # ---- stage 2
    def _meta(self, g, fx, fy, li, C, o_min: float = 0.0) -> np.ndarray:
        m = super()._meta(g, fx, fy, li, C, o_min)
        return np.concatenate([((np.asarray(fx) - self.L) & 1)[:, None].astype(np.int64), m], 1)

    def _run(self, frame, exp, valid, meta):
        s = self.scene                                 # `exp` is the clipped card picture: stage 2 needs both sides
        return super()._run(frame, self.torch.cat([s.last_un, s.last_bgr, 1 - s.last_A], 2), valid, meta)

    def _core(self, frame, exp, valid, mt):
        torch, c = self.torch, self.cfg
        par, mt = mt[:, 0], mt[:, 1:]
        KH, KW = self.KH, self.KW
        o0 = KH + KW
        Rt, Qt = mt[:, :KH, None], mt[:, KH:o0, None].transpose(1, 2)
        on = (mt[:, o0:o0 + KH, None] > 0) & (mt[:, o0 + KH:2 * o0, None] > 0).transpose(1, 2)
        MYt, MXt = mt[:, 2 * o0:2 * o0 + KH, None], mt[:, 2 * o0 + KH:3 * o0, None].transpose(1, 2)
        gt, lt = mt[:, -3], mt[:, -2]
        clip = lambda k: torch.cat([k[..., :1].clamp(0, 255), k[..., 1:]], -1)           # noqa: E731
        I = frame[Rt, Qt].float()
        e = exp[Rt, Qt]
        B, Bb, T = e[..., :3], e[..., 3:6], e[..., 6:]
        front = self.card.spread_boxes(self.front_a[lt[:, None, None], MYt, MXt] < 255 * c.front_max)
        V = valid[Rt, Qt] & on & front
        sa = self.sa[gt]
        q = self.card.lin(sa[..., 3:] * (sa[..., :3] - Bb) * T, par)          # the sprite's change, through the card
        r = I - B
        w = torch.ones_like(r)
        w[..., 0] = ((I[..., 0] > 0) & (I[..., 0] < 255)).float()           # a clipped brightness says no ratio
        qn = q.abs().amax(dim=3)
        rq, qq = (r * q * w).sum(dim=3), (q * q * w).sum(dim=3).clamp_(min=1e-6)
        o = self._opacity((rq / qq).flatten(1), rq, qq, (V & (qn > c.inf)).flatten(1), mt[:, -1].float() / 1000)
        inf = on & (o[:, None, None] * qn > c.inf)
        iv = inf & V
        seen = iv & ((I - clip(B + o[:, None, None, None] * q)).abs().amax(dim=3) <= c.tol)
        absent = iv & ~seen & ((I - clip(B)).abs().amax(dim=3) <= c.tol)
        return self._packed(inf, seen, absent, o)

    # ---- the candidate search
    def _search(self, frame, exp, known, valid, ui, me, cloud):
        torch, c = self.torch, self.cfg
        mag = (frame.float() - exp).abs().amax(dim=2)
        un = (mag > c.tol) | ~known
        if ui is not None:
            un &= ui
        t = time.perf_counter()
        extra = self._fades(frame, (mag > c.tol) & valid, me) if c.fade else None
        t = time.perf_counter() - t
        out = self.voter.cells(frame if cloud is None else self._uncloud(frame), un, c.cand_votes, extra)
        out[5]["fade_s"] = t
        return out

    def _uncloud(self, frame):
        """The frame with the cloud layer taken out, for the candidate search only."""
        s = self.scene
        k = (frame.float() - s.last_P) / (1 - s.last_A).clamp(min=0.05)
        return self.torch.where(s.last_A > 0.004, k.round().clamp(0, 255), frame.float())

    def _fades(self, K, un, me):
        """The fading mobs' blocks: per screen cell (`fade_cell` px) the opacity whose un-blended strong blocks most often
        are a key of the table; at least `fade_cell_min` of them make a fade, and then every unexplained block of the
        cell (and of its neighbours without one) votes un-blended -> `CardVoter.cells`' `extra`, or None. `un`: bool
        (PLAY_H, SW), unexplained and valid; `me`: our body's box, left out."""
        torch, c, vt = self.torch, self.cfg, self.voter
        if me is not None:
            x0, y0, x1, y1 = (max(int(v), 0) for v in me)
            un[y0:y1, x0:x1] = False
        y, x, v = vt.blocks(K, un)
        if len(y) < c.fade_n_min:
            return None
        opaque = vt.known(vt.keys(v)).any(1)
        y, x, v = y[~opaque], x[~opaque], v[~opaque]
        B = vt.values(self.scene.last_un, y, x)
        R = v.float() - B
        si = ((R[:, :4].abs().amin(1) >= 8) & ((y & 1) == 0)).nonzero()[:, 0]        # strong: every brightness moved
        if len(si) < c.fade_n_min:
            return None
        if len(si) > c.fade_cands:
            si = si[torch.linspace(0, len(si) - 1, c.fade_cands, device=self.dev).long()]
        al = self._alphas
        fine = al >= 0.6                                               # a fainter one: the coarser quantisations
        s = B[si][:, None] + R[si][:, None] / al[None, :, None]        # (n, opacities, 8)
        sv = s.round().clamp(0, 255).long()
        hit = torch.zeros(sv.shape[:2], dtype=torch.bool, device=self.dev)
        hit[:, fine] = vt.known(vt.keys(sv[:, fine])).any(2)
        hit[:, ~fine] = vt.known(vt.keys(sv[:, ~fine], (2, 3))).any(2)
        hit &= ((s > -4) & (s < 259)).all(2)
        cell = c.fade_cell
        wc, hc = -(-SW // cell), -(-PLAY_H // cell)
        ci = (y[si] // cell) * wc + x[si] // cell
        hist = torch.zeros((hc * wc, len(al)), device=self.dev).index_add_(0, ci, hit.float())
        sm = torch.nn.functional.avg_pool1d(hist[:, None], 3, 1, 1)[:, 0] * 3        # neighbouring opacities agree
        best, at = sm.max(1)
        good = best >= c.fade_cell_min
        cnt = torch.where(good, best, torch.full_like(best, -1.0)).view(1, 1, hc, wc)
        mp, nb = torch.nn.functional.max_pool2d(cnt, 3, 1, 1, return_indices=True)
        a_c = torch.where(good, al[at], torch.where(mp.view(-1) > 0, al[at[nb.view(-1)]], torch.zeros_like(al[at])))
        a = a_c[(y // cell) * wc + x // cell]
        k = (a > 0).nonzero()[:, 0]
        if len(k) == 0:
            return None
        s = B[k] + R[k] / a[k][:, None]
        ok = ((s > -4) & (s < 259)).all(1)
        s = s.round().clamp(0, 255).long()
        key = torch.where((a[k] >= 0.6)[:, None], vt.keys(s), vt.keys(s, (2, 3)))
        return y[k][ok], x[k][ok], key[ok]
