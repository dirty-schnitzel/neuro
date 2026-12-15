"""The drop pass in the card's picture space: neuro.perception.drops.DropFinder with the vote's feature (cardfit.CardVoter:
a colour pair x 2 rows of the icon's own card picture) and the check (clip(card(B) + L(a (s - B)))) replaced; the fixed
shapes, the CUDA graph on its own stream, the pick and the REST rule are today's. Prototype of PLAN-card-perception.

A picture's border pixels mix with whatever lies beside them, which need not be the scene (another drop, a mob): they
count as the icon's pixels only where they read SEEN or ABSENT; the inside pixels always count.
"""
import numpy as np

from neuro.perception.drops import M, DropConfig, DropFinder
from neuro.perception.vote import PLAY_H, SW

from cardfit import CardVoter


class CardDropFinder(DropFinder):
    def __init__(self, card, tol=3.0, step=8, **kw):
        cfg = DropConfig(tol=tol, NF=32768, NF2=8192)
        super().__init__(cfg=cfg, **kw)
        torch, dev, c = self.torch, self.dev, self.cfg
        self.card = card
        self.voter = v = CardVoter(self.poses, card, c.max_entries, dev, {}, step, max_cells=256, fades=False)
        cnt, start = v.count.cpu().numpy(), v.start.cpu().numpy()
        off, uk = v.off.cpu().numpy(), v.uk.cpu().numpy()
        full = cnt <= c.MAXP
        SENT = self.SENT
        places = np.full((len(uk), c.MAXP), SENT, np.int64)
        for j in range(c.MAXP):
            m = full & (cnt > j)
            places[m, j] = off[start[m] + j]
        cut = np.flatnonzero(~full)
        self.MAXP2 = int(cnt[cut].max()) if len(cut) else 1
        places2 = np.full((max(1, len(cut)), self.MAXP2), SENT, np.int64)
        for r, k in enumerate(cut):
            places2[r, :cnt[k]] = off[start[k]:start[k] + cnt[k]]
        cut_row = np.full(len(uk), -1, np.int64)
        cut_row[cut] = np.arange(len(cut))
        T = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(dev)  # noqa: E731
        self.g_uk, self.g_places, self.g_places2, self.g_cut = T(uk), T(places), T(places2), T(cut_row)
        self.table = {"entries": int(cnt.sum()), "full": int(cnt[full].sum()), "keys": len(uk), "cut": len(cut), "colours": 0}
        self.p = card.p
        self.PW2 = (SW - self.p) // 2                                  # colour pairs in a row
        self.g_arange = torch.arange((PLAY_H - 1) * self.PW2, device=dev)
        self.NS = 2 * c.NF                                             # feature slots: every block in two quantisations
        self.g_slot = torch.arange(self.NS, device=dev)
        self.NV = self.NS * c.MAXP + c.NF2 * self.MAXP2
        self.col = self.col.float()
        self.alpha = torch.zeros((len(self.poses), self.K, self.K, 1), device=dev)
        for i, p in enumerate(self.poses):
            h, w = p.pic.shape[:2]
            self.alpha[i, M:M + h, M:M + w, 0] = T(p.pic[..., 3].astype(np.float32) / 255.0)
        self.inner = card.spread_boxes(self.op)
        self.s_un = torch.zeros((PLAY_H, SW, 3), device=dev)
        self.s_bgr = torch.zeros((PLAY_H, SW, 3), device=dev)
        self.s_T = torch.ones((PLAY_H, SW, 1), device=dev)
        self.s_kn0 = self.s_known

    def _core(self):
        torch, c, v = self.torch, self.cfg, self.voter
        NF, MAXP, NC, K, NS, p = c.NF, c.MAXP, c.NC, self.K, self.NS, self.p
        f = self.s_f.float()
        close = (f - self.s_exp).abs().amax(dim=2) <= c.tol
        expl = close & self.s_known
        un = (~expl & self.s_ui)[:, p:p + 2 * self.PW2]
        pr = un[:, 0::2] & un[:, 1::2]
        ok = (pr[:-1] & pr[1:]).reshape(-1)
        pos = torch.cumsum(ok.to(torch.int32), 0) - 1
        nfeat = pos[-1] + 1
        tgt = torch.where(ok & (pos < NF), pos, torch.full_like(pos, NF)).long()
        at = torch.zeros(NF + 1, dtype=torch.long, device=self.dev).scatter_(0, tgt, self.g_arange)[:NF]
        yb, xb = at // self.PW2, (at % self.PW2) * 2 + p
        fi = self.s_f
        val = torch.stack([fi[yb, xb, 0], fi[yb, xb + 1, 0], fi[yb + 1, xb, 0], fi[yb + 1, xb + 1, 0], fi[yb, xb, 1],
                           fi[yb, xb, 2], fi[yb + 1, xb, 1], fi[yb + 1, xb, 2]], 1).long()
        key = v.keys(val).reshape(-1)                                  # (2 NF,): block, quantisation
        valid = (self.g_slot // 2) < nfeat
        j = torch.searchsorted(self.g_uk, key).clamp_(max=len(self.g_uk) - 1)
        hit = (self.g_uk[j] == key) & valid
        pix = (yb * v.WW + xb)[:, None].expand(-1, 2).reshape(-1)
        SENT = int(self.SENT)
        pl = self.g_places[j]
        cellm = torch.where(hit[:, None] & (pl < self.SENT), pl + pix[:, None], torch.full_like(pl, SENT))
        ci = self.g_cut[j]
        okc = hit & (ci >= 0)
        pos2 = torch.cumsum(okc.to(torch.int32), 0) - 1
        ncut = pos2[-1] + 1
        tgt2 = torch.where(okc & (pos2 < c.NF2), pos2, torch.full_like(pos2, c.NF2)).long()
        q = torch.zeros(c.NF2 + 1, dtype=torch.long, device=self.dev).scatter_(0, tgt2, self.g_slot)[:c.NF2]
        pl2 = self.g_places2[ci[q].clamp(min=0)]
        cell2 = torch.where((self.g_slot2 < ncut)[:, None] & (pl2 < self.SENT), pl2 + pix[q][:, None],
                            torch.full_like(pl2, SENT))
        cs, perm = torch.sort(torch.cat([cellm.view(-1), cell2.view(-1)]))
        first = torch.ones_like(cs)
        first[1:] = (cs[1:] != cs[:-1]).long()
        rid = torch.cumsum(first, 0) - 1
        isv = (cs < self.SENT).long()
        zero = torch.zeros(self.NV, dtype=torch.long, device=self.dev)
        nv = zero.index_add(0, rid, isv)[rid] * isv
        inv = torch.empty_like(perm).scatter_(0, perm, torch.arange(self.NV, device=self.dev))
        nv_o = nv[inv]
        n1 = NS * MAXP
        wins = []
        for x in (nv_o[:n1].view(NS, MAXP), nv_o[n1:].view(c.NF2, self.MAXP2)):
            wins.append(((x == x.amax(dim=1, keepdim=True)) & (x > 0)).view(-1))
        ex_run = zero.index_add(0, rid[inv], torch.cat(wins).long())
        top, at = torch.topk(ex_run, NC)
        cells = zero.scatter(0, rid, cs)[at]
        g = (cells // v.CW).clamp_(0, len(self.poses) - 1)
        rem = cells % v.CW
        fx, fy = rem % v.WW - v.pad, rem // v.WW - v.pad
        oxy = self.g_oxy[g]
        x0, y0 = fx - oxy[:, 0] - M, fy - oxy[:, 1] - M
        R, Q = y0[:, None] + self.ar[None], x0[:, None] + self.ar[None]
        okb = ((R >= 0) & (R < PLAY_H))[:, :, None] & ((Q >= 0) & (Q < SW))[:, None, :]
        Rc, Qc = R.clamp(0, PLAY_H - 1)[:, :, None], Q.clamp(0, SW - 1)[:, None, :]
        I = f[Rc, Qc]
        cl = close[Rc, Qc] & okb
        kn = self.s_known[Rc, Qc] & okb
        ex = cl & kn
        qk = self.card.lin(self.alpha[g] * (self.col[g] - self.s_bgr[Rc, Qc]) * self.s_T[Rc, Qc], x0 & 1)
        want = self.s_un[Rc, Qc] + qk
        want = torch.cat([want[..., :1].clamp(0, 255), want[..., 1:]], -1)
        op0 = self.op[g] & okb
        seen = op0 & ((I - want).abs().amax(dim=3) <= c.tol)
        op = op0 & (self.inner[g] | seen | cl)                         # a border pixel counts when it says something
        uns = op & ~seen
        absent = uns & cl
        fr = self.s_front[:, Rc, Qc]
        abs_l = (absent[None] & ~fr).flatten(2).sum(2)
        frn_l = (uns[None] & fr).flatten(2).sum(2)
        frb = (fr.to(torch.uint8) * self.l_w).sum(0).to(torch.uint8)
        ring = self.inbox[g] & ~self.dr[g] & okb
        fm = self.fm[g]
        fs = fm & seen[:, :-1, :-1] & seen[:, :-1, 1:] & seen[:, 1:, :-1] & seen[:, 1:, 1:]
        cnt = torch.cat([torch.stack([op.flatten(1).sum(1), seen.flatten(1).sum(1), absent.flatten(1).sum(1),
                                      fs.flatten(1).sum(1), (ring & kn).flatten(1).sum(1),
                                      (ring & ex).flatten(1).sum(1), g, fx, fy, top, nfeat.expand(NC).long(),
                                      ncut.expand(NC).long()], 1),
                         abs_l.t(), frn_l.t()], 1).to(torch.int32)
        bits = seen.to(torch.uint8) | (op.to(torch.uint8) << 1) | ((ring & ~kn).to(torch.uint8) << 2) | \
            ((ring & ~ex).to(torch.uint8) << 3)
        return torch.cat([bits.flatten(), frb.flatten(), cnt.contiguous().view(-1).view(torch.uint8)])

    def launch(self, frame, C, exp, known, ui, front=None):
        cs, st, main = self.cscene, self.side, self.torch.cuda.current_stream()
        if self.graph is None:
            self.warm()
            st = self.side
        if st is not None:
            st.wait_stream(main)
        with self.torch.cuda.stream(st or main):
            self.s_un.copy_(cs.last_un)
            self.s_bgr.copy_(cs.last_bgr)
            self.s_T.copy_(1 - cs.last_A)
        for t in (cs.last_un, cs.last_bgr, cs.last_A):
            if st is not None:
                t.record_stream(st)
        super().launch(frame, C, exp, known, ui, front)
