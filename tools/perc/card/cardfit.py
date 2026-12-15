"""The mob fit in the card's picture space (cardspace.py): today's neuro.perception.fit.Fitter with two parts replaced.
Prototype of PLAN-card-perception: nothing in neuro/ changes.

CardVoter   the candidate search. Today's features are exact palette colours; on the card a pixel's value depends on its
            neighbours in the row, so the FEATURE is the picture the card makes of a sprite's inside: one colour pair
            (desktop columns e, e + 1) x 2 rows = 4 brightness + 2 x 2 colour values, each in steps of `step` levels, in
            two quantisations half a step apart (a value near a step's border falls inside the other one). The table
            lists, per key, the sprite places whose own card picture has it (sprite columns e-1 .. e+2 opaque). Votes,
            exclusive votes and cells: Voter.cells' own.
CardFitter  stage 2 (`_core`): q = a (s - B) in BGR -> through the card's linear part -> the labels SEEN / ABSENT against
            clip(card(B) + o q) and clip(card(B)). The box has 2 more columns each side (the card spreads a sprite's edge
            by 1-2 px). The pick, the layers, the tints, `look` and the rules are today's.
"""
import time

import numpy as np

from neuro.perception.fit import FitConfig, Fitter
from neuro.perception.vote import PLAY_H, SW, TINTS, tinted


class CardVoter:
    def __init__(self, poses, card, max_entries=64, dev="cuda", tints=None, step=8, max_cells=512, min_range=6, fades=True):
        import torch
        self.torch, self.dev, self.card, self.poses, self.G = torch, dev, card, poses, len(poses)
        self.step, self.max_cells = step, max_cells
        # the quantisations (step, shift): 0-1 for what the card shows, 2-3 (twice the step) for un-blended fades
        self.quants = [(step, 0), (step, step // 2)] + ([(2 * step, 0), (2 * step, step)] if fades else [])
        self.pad = int(max(max(p.pic.shape[:2]) for p in poses)) + 2
        self.WW, self.HH = SW + 2 * self.pad, PLAY_H + 2 * self.pad
        self.CW = self.WW * self.HH
        ks, offs = [], []
        M, off, g = card.M_np, card.off_np, card.g
        bias = np.array(card.bias.cpu())
        self.n_feat = np.zeros(self.G, int)
        for gi, p in enumerate(poses):
            op = p.pic[..., 3] == 255
            for m in [None] + list((tints or {}).values()):
                s = p.pic[..., :3] if m is None else tinted(p.pic[..., :3], m)
                c = s.astype(np.float64) @ M.T + off
                h, w = op.shape
                if w < 5 or h < 2:
                    continue
                y = np.full((h, w), 0.0)
                y[:, 1:-1] = np.clip(c[:, 1:-1, 0] * (1 + 2 * g) - g * (c[:, :-2, 0] + c[:, 2:, 0]) + bias[0], 0, 255)
                uv = np.zeros((h, w, 2))
                uv[:, 1:-1] = 0.5 * c[:, 1:-1, 1:] + 0.25 * (c[:, :-2, 1:] + c[:, 2:, 1:]) + bias[1:]
                ok4 = np.zeros((h, w), bool)                           # e: e-1 .. e+2 opaque
                ok4[:, 1:-2] = op[:, :-3] & op[:, 1:-2] & op[:, 2:-1] & op[:, 3:]
                ok = np.zeros((h, w), bool)
                ok[:-1] = ok4[:-1] & ok4[1:]
                e = np.stack([y[:-1, :-1], y[:-1, 1:], y[1:, :-1], y[1:, 1:], uv[:-1, :-1, 0], uv[:-1, :-1, 1],
                              uv[1:, :-1, 0], uv[1:, :-1, 1]], -1)          # (h-1, w-1, 8)
                okb = ok[:-1, :-1] & (e[..., :4].max(-1) - e[..., :4].min(-1) >= min_range)
                yy, xx = np.nonzero(okb)
                v = np.rint(e[yy, xx]).astype(np.int64)
                for salt, (st, sh) in enumerate(self.quants):
                    q = (v + sh) // st
                    k = np.full(len(yy), salt, np.int64)
                    for j in range(8):
                        k = (k << 6) | q[:, j]
                    ks.append(k)
                    offs.append(gi * self.CW + (self.pad - (yy - p.oy)) * self.WW + (self.pad - (xx - p.ox)))
                self.n_feat[gi] += len(yy)
        k, o = np.concatenate(ks), np.concatenate(offs)
        ko = np.unique(np.stack([k, o], 1), axis=0)
        k, o = ko[:, 0], ko[:, 1]
        uk, start, count = np.unique(k, return_index=True, return_counts=True)
        sel = np.repeat(count <= max_entries, count)
        self.raw = (len(k), len(uk))
        k, o = k[sel], o[sel]
        uk, start, count = np.unique(k, return_index=True, return_counts=True)
        T = lambda a: torch.from_numpy(np.ascontiguousarray(a.astype(np.int64))).to(dev)  # noqa: E731
        self.uk, self.start, self.count, self.off = T(uk), T(start), T(count), T(o)
        self.entries = len(k)
        self._kq = {}

    def keys(self, v, salts=(0, 1)):
        """v (..., 8) long card values -> (..., 2) keys in the quantisations `salts` (one op a stage, not one a value)."""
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

    def blocks(self, K, un):
        """The frame's colour-pair blocks whose 4 pixels are all in `un` -> (y, x, values (n, 8) long)."""
        p = self.card.p                                              # window columns e with (e + p) even: e = p, p + 2 ..
        u = un[:, p:p + ((SW - p) // 2) * 2]
        pr = u[:, 0::2] & u[:, 1::2]
        ok = pr[:-1] & pr[1:]
        yx = ok.nonzero()
        y, x = yx[:, 0], yx[:, 1] * 2 + p
        v = self.torch.stack([K[y, x, 0], K[y, x + 1, 0], K[y + 1, x, 0], K[y + 1, x + 1, 0], K[y, x, 1], K[y, x, 2],
                              K[y + 1, x, 1], K[y + 1, x, 2]], 1).long()
        return y, x, v

    def cells(self, K, un, tmin, extra=None):
        """-> (g, feet x, feet y, votes, exclusive votes, counters) as Voter.cells. `extra`: (y, x, keys (n, 2)) of the
        fading mobs' un-blended blocks."""
        torch = self.torch
        y, x, v = self.blocks(K, un)
        key = self.keys(v)
        if extra is not None:
            y, x, key = (torch.cat(z) for z in zip((y, x, key), extra))
        z0 = np.zeros(0, int)
        n_feat = len(y)
        if n_feat == 0:
            return z0, z0, z0, z0, z0, {"feat": 0, "votes": 0}
        pix = (y * self.WW + x)
        key, pix = key.reshape(-1), pix[:, None].expand(-1, 2).reshape(-1)
        j = torch.searchsorted(self.uk, key).clamp_(max=len(self.uk) - 1)
        hit = self.uk[j] == key
        cnt = torch.where(hit, self.count[j], torch.zeros_like(j))
        total = int(cnt.sum())
        if total == 0:
            return z0, z0, z0, z0, z0, {"feat": n_feat, "votes": 0}
        n = len(key)
        src = torch.repeat_interleave(torch.arange(n, device=self.dev), cnt, output_size=total)
        first = torch.cumsum(cnt, 0) - cnt
        e = self.start[j][src] + (torch.arange(total, device=self.dev) - first[src])
        cs, perm = torch.sort(self.off[e] + pix[src])
        src = src[perm]
        first = torch.ones(total, dtype=torch.long, device=self.dev)
        first[1:] = cs[1:] != cs[:-1]
        rid = torch.cumsum(first, 0) - 1
        z = torch.zeros(total, dtype=torch.long, device=self.dev)
        n_run = z.index_add(0, rid, torch.ones_like(rid))
        nv = n_run[rid]
        best = torch.zeros(n, dtype=nv.dtype, device=self.dev).scatter_reduce_(0, src, nv, "amax", include_self=False)
        # near-ties keep the feature (an Axe Stump = the Stump's picture + an axe: one chance vote more took them all)
        ex_run = z.index_add(0, rid, (nv * 10 >= best[src] * 9).long())
        top, at = torch.topk(ex_run, min(self.max_cells, total))
        cell_run = z.scatter(0, rid, cs)
        out = torch.stack([cell_run[at], n_run[at], top]).cpu().numpy()
        out = out[:, out[2] >= tmin]
        g, rem = out[0] // self.CW, out[0] % self.CW
        return (g, rem % self.WW - self.pad, rem // self.WW - self.pad, out[1], out[2], {"feat": n_feat, "votes": total})


class CardFitter(Fitter):
    EX = 2                                             # more columns each side of the box

    def __init__(self, cscene, map_id, assets, card, cfg=None, types=None, tol=3.0, inf=10.0, step=8):
        cfg = cfg or FitConfig(cand_votes=10)
        cfg.tol, cfg.inf = tol, inf
        super().__init__(cscene, map_id, assets, cfg, types)
        torch = self.torch
        self.card = card
        self.voter = CardVoter(self.poses, card, cfg.max_entries, self.dev, TINTS if cfg.tints else {}, step)
        pad = torch.zeros((*self.sa.shape[:2], self.EX, 4), device=self.dev)
        self.sa = torch.cat([pad, self.sa, pad], 2)
        self.L += self.EX
        self.KW += 2 * self.EX
        self.fade_on = cfg.fade
        self._alphas = torch.arange(0.16, 0.985, 0.02, device=self.dev)
        self.n_fade, self.n_strong = 0, 2000

    def _meta(self, g, fx, fy, li, C, o_min: float = 0.0):
        m = super()._meta(g, fx, fy, li, C, o_min)
        return np.concatenate([((np.asarray(fx) - self.L) & 1)[:, None].astype(np.int64), m], 1)   # the box's parity

    def _graphs(self):
        torch = self.torch
        self._sf = torch.zeros((PLAY_H, SW, 3), dtype=torch.uint8, device=self.dev)
        self._se = torch.zeros((PLAY_H, SW, 7), device=self.dev)
        self._sv = torch.zeros((PLAY_H, SW), dtype=torch.bool, device=self.dev)
        self._g = {}
        ncol = 3 * (self.KH + self.KW) + 4
        for n in self.BUCKETS:
            mt = torch.zeros((n, ncol), dtype=torch.long, device=self.dev)
            s = torch.cuda.Stream()
            s.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(s):
                for _ in range(2):
                    self._core(self._sf, self._se, self._sv, mt)
            torch.cuda.current_stream().wait_stream(s)
            gr = torch.cuda.CUDAGraph()
            with torch.cuda.graph(gr):
                out = self._core(self._sf, self._se, self._sv, mt)
            self._g[n] = (gr, mt, out)

    def _run(self, frame, exp, valid, meta):
        cs = self.scene                                # `exp` is the clipped card picture: stage 2 needs both sides
        e6 = self.torch.cat([cs.last_un, cs.last_bgr, 1 - cs.last_A], 2)
        return super()._run(frame, e6, valid, meta)

    def _core(self, frame, exp6, valid, mt):
        torch, c = self.torch, self.cfg
        par, mt = mt[:, 0], mt[:, 1:]
        n, KH, KW = mt.shape[0], self.KH, self.KW
        o0 = KH + KW
        Rt, Qt = mt[:, :KH, None], mt[:, KH:o0, None].transpose(1, 2)
        on = (mt[:, o0:o0 + KH, None] > 0) & (mt[:, o0 + KH:2 * o0, None] > 0).transpose(1, 2)
        MYt, MXt = mt[:, 2 * o0:2 * o0 + KH, None], mt[:, 2 * o0 + KH:3 * o0, None].transpose(1, 2)
        gt, lt = mt[:, -3], mt[:, -2]
        I = frame[Rt, Qt].float()
        e6 = exp6[Rt, Qt]
        B, Bb, T = e6[..., :3], e6[..., 3:6], e6[..., 6:]
        front = self.card.spread_boxes(self.front_a[lt[:, None, None], MYt, MXt] < 255 * c.front_max)
        V = valid[Rt, Qt] & on & front
        sa = self.sa[gt]
        q = self.card.lin(sa[..., 3:] * (sa[..., :3] - Bb) * T, par)          # the sprite's change, through the card
        r = I - B
        w = torch.ones_like(r)
        w[..., 0] = ((I[..., 0] > 0) & (I[..., 0] < 255)).float()           # a clipped brightness says no ratio
        qn = q.abs().amax(dim=3)
        rq, qq = (r * q * w).sum(dim=3), (q * q * w).sum(dim=3).clamp_(min=1e-6)
        ratio = (rq / qq).flatten(1)
        use = (V & (qn > c.inf)).flatten(1)
        nb = c.o_bins
        b = (ratio * nb).round_().clamp_(-1, nb + 1).long()
        ok = use & (b >= 0)
        ok &= b <= nb
        hist = torch.zeros((n, nb + 3), device=self.dev).scatter_add_(1, (b + 1) * ok, ok.float())
        hist[:, 0] = 0
        sm = hist[:, :-2] + hist[:, 1:-1] + hist[:, 2:]
        mx, at = sm.max(dim=1)
        near = (use & (ratio - at[:, None] / nb).abs().le(1.5 / nb)).float()
        o = (rq.flatten(1) * near).sum(1) / (qq.flatten(1) * near).sum(1).clamp(min=1e-6)
        o = torch.where(mx > 0, o, torch.ones_like(o)).clamp_(0, 1)
        o = torch.maximum(o, mt[:, -1].float() / 1000)
        inf = on & (o[:, None, None] * qn > c.inf)
        iv = inf & V
        want = B + o[:, None, None, None] * q
        want = torch.cat([want[..., :1].clamp(0, 255), want[..., 1:]], -1)
        Bc = torch.cat([B[..., :1].clamp(0, 255), B[..., 1:]], -1)
        seen = iv & ((I - want).abs().amax(dim=3) <= c.tol)
        absent = iv & ~seen & ((I - Bc).abs().amax(dim=3) <= c.tol)
        bits = inf.to(torch.uint8) | (seen.to(torch.uint8) << 1) | (absent.to(torch.uint8) << 2)
        cnt = torch.stack([inf.flatten(1).sum(1), seen.flatten(1).sum(1), absent.flatten(1).sum(1)], 1).to(torch.int32)
        return torch.cat([bits.flatten(), cnt.flatten().view(torch.uint8), o.float().contiguous().view(torch.uint8)])

    def fit(self, frame, C, exp, known, ui=None, me=None, keep_cands=False, cloud=None):
        torch, c = self.torch, self.cfg
        frame = frame[:PLAY_H]
        t0 = time.perf_counter()
        valid = known if ui is None else known & ui
        self._cloud = cloud
        mag = (frame.float() - exp).abs().amax(dim=2)
        un = (mag > c.tol) | ~known
        if ui is not None:
            un &= ui
        tf = time.perf_counter()
        extra = self.fade_blocks(frame, exp, valid, mag, me) if self.fade_on else None
        tf = time.perf_counter() - tf
        vf = frame if cloud is None else cs_undo(self.scene, frame)
        g, fx, fy, nv, ex, vc = self.voter.cells(vf, un, c.cand_votes, extra)
        t1 = time.perf_counter()
        mobs, cands = [], []
        C = (int(C[0]), int(C[1]))
        valid = self._valid2(valid, C)
        self._last, self.taken = (frame, C, exp, valid), None
        t2 = t1
        if len(g):
            meta, rc, rg, rl = self._variants(g, fx, fy, C)
            bits, cnt, o = self._run(frame, exp, valid, meta)
            best = np.full(len(g), -1)
            for j in range(len(rc)):
                if best[rc[j]] < 0 or cnt[j, 1] > cnt[best[rc[j]], 1]:
                    best[rc[j]] = j
            g, li, bits, cnt, o = rg[best], rl[best], bits[best], cnt[best], o[best]
            t2 = time.perf_counter()
            mobs = self._pick(bits, cnt, o, g, fx, fy, ex, li)
            if keep_cands:
                for i in range(len(g)):
                    p = self.poses[int(g[i]) % self.G]
                    cands.append({"type": p.type, "pose": p.pose, "facing": p.facing, "feet": [int(fx[i]), int(fy[i])],
                                  "votes": int(ex[i]), "raw": int(nv[i]), "o": round(float(o[i]), 3),
                                  "n_inf": int(cnt[i, 0]), "n_seen": int(cnt[i, 1]), "n_abs": int(cnt[i, 2]),
                                  "tint": self.tint_names[int(g[i]) // self.G]})
        t3 = time.perf_counter()
        self.ms = {"fit": (t3 - t0) * 1000, "vote": (t1 - t0 - tf) * 1000, "fade": tf * 1000, "s2": (t2 - t1) * 1000,
                   "pick": (t3 - t2) * 1000, "cands": len(g), "feat": vc["feat"], "votes": vc["votes"]}
        return (mobs, cands) if keep_cands else mobs

    def fade_blocks(self, K, exp, valid, mag, me):
        """Fading mobs (PLAN S4's search in the card's space): K = card(B) + o (card(s) - card(B)) inside a sprite, so an
        unexplained block un-blended at its cell's opacity is the sprite's own card picture. Per 48 px cell the opacity
        whose un-blended strong blocks most often are a key of the table; >= fade_cell_min hits make a fade; then every
        unexplained block of the cell (and of its neighbours without one) votes un-blended."""
        torch, c, vt = self.torch, self.cfg, self.voter
        un = (mag > c.tol) & valid
        if me is not None:
            x0, y0, x1, y1 = (max(int(v), 0) for v in me)
            un[y0:y1, x0:x1] = False
        y, x, v = vt.blocks(K, un)
        if len(y) < c.fade_n_min:
            return None
        o1 = vt.known(vt.keys(v)).any(1)                               # opaque already: not a fade
        y, x, v = y[~o1], x[~o1], v[~o1]
        eu = self.scene.last_un
        B = torch.stack([eu[y, x, 0], eu[y, x + 1, 0], eu[y + 1, x, 0], eu[y + 1, x + 1, 0], eu[y, x, 1], eu[y, x, 2],
                         eu[y + 1, x, 1], eu[y + 1, x, 2]], 1)
        R = v.float() - B
        st = (R[:, :4].abs().amin(1) >= 8) & ((y & 1) == 0)           # strong: every pixel's brightness moved
        si = st.nonzero()[:, 0]
        if len(si) < c.fade_n_min:
            return None
        if len(si) > self.n_strong:
            si = si[torch.linspace(0, len(si) - 1, self.n_strong, device=self.dev).long()]
        al = self._alphas
        s = B[si][:, None] + R[si][:, None] / al[None, :, None]        # (n, A, 8)
        ok = ((s > -4) & (s < 259)).all(2)
        sv = s.round().clamp(0, 255).long()
        hi = al >= 0.6
        hit = torch.zeros(sv.shape[:2], dtype=torch.bool, device=self.dev)
        hit[:, hi] = vt.known(vt.keys(sv[:, hi])).any(2)
        hit[:, ~hi] = vt.known(vt.keys(sv[:, ~hi], (2, 3))).any(2)
        hit &= ok
        cell = c.fade_cell
        wc, hc = -(-SW // cell), -(-PLAY_H // cell)
        ci = (y[si] // cell) * wc + x[si] // cell
        hist = torch.zeros((hc * wc, len(al)), device=self.dev).index_add_(0, ci, hit.float())
        sm = torch.nn.functional.avg_pool1d(hist[:, None], 3, 1, 1)[:, 0] * 3   # neighbouring opacities agree
        best, at = sm.max(1)
        good = best >= c.fade_cell_min
        cnt = torch.where(good, best, torch.full_like(best, -1.0)).view(1, 1, hc, wc)
        mp, nb = torch.nn.functional.max_pool2d(cnt, 3, 1, 1, return_indices=True)
        a_c = torch.where(good, al[at], torch.where(mp.view(-1) > 0, al[at[nb.view(-1)]], torch.zeros_like(al[at])))
        a = a_c[(y // cell) * wc + x // cell]
        k = (a > 0).nonzero()[:, 0]
        self.n_fade = int(good.sum())
        if len(k) == 0:
            return None
        s = B[k] + R[k] / a[k][:, None]
        ok = ((s > -4) & (s < 259)).all(1)
        s = s.round().clamp(0, 255).long()
        key = torch.where((a[k] >= 0.6)[:, None], vt.keys(s), vt.keys(s, (2, 3)))
        return y[k][ok], x[k][ok], key[ok]


def cs_undo(cs, frame):
    """The frame with the cloud layer taken out, for the candidate search only (the cloud is smooth along the row: its
    part and the filter change places)."""
    A = cs.last_A
    k = (frame.float() - cs.last_P) / (1 - A).clamp(min=0.05)
    return cs.torch.where(A > 0.004, k.round().clamp(0, 255), frame.float())
