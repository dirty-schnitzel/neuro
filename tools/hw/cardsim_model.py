"""PLAN-card-perception step 2 (first cut): a GENERIC model of a YUY2 capture card, in place of step 1's fitted card().

    python tools/hw/cardsim_model.py            self-check: numpy and torch give the same answer on a few frames

card(frame, variant) -> frame: BGR uint8 (as cv2 / the bank give it) -> RGB -> YCbCr (matrix, range) -> the chroma
halved horizontally (one Cb / Cr per pixel pair: the pair's average, or the left pixel's) -> rounded to uint8 ->
back up to one chroma a pixel (repeated for both pixels, or linearly interpolated between the pair samples) -> RGB
with the same matrix -> rounded, clipped uint8 -> BGR. Nothing else (no filters, no noise, no scaling).

A variant is a name "M-R-C-U": M = 601 | 709, R = full | lim, C = avg | left, U = rep | lin. `exact` = identity.
Rounding is round-half-up with a 1e-7 nudge (floor(x + 0.5 + 1e-7)) in both numpy and torch (float64 both): exact
ties (x.5, common in the averaged chroma) then go the same way despite the last-bit differences of the two.
"""
import sys

import numpy as np

EPS = 1e-7


def _rn(x):
    return np.floor(x + 0.5 + EPS)


def _rt(x):
    import torch
    return torch.floor(x + 0.5 + EPS)


KR_KB = {"601": (0.299, 0.114), "709": (0.2126, 0.0722)}


def variants(lin: bool = True) -> list:
    out = []
    for m in ("601", "709"):
        for r in ("full", "lim"):
            for c in ("avg", "left"):
                for u in (("rep", "lin") if lin else ("rep",)):
                    out.append(f"{m}-{r}-{c}-{u}")
    return out


def parse(v: str):
    m, r, c, u = v.split("-")
    assert m in KR_KB and r in ("full", "lim") and c in ("avg", "left") and u in ("rep", "lin"), v
    return m, r, c, u


def _up_lin_np(s, centred):
    """(H, W/2) pair samples -> (H, W): linear between samples. centred (avg): a sample sits between its two pixels
    (pixel 2k = 0.75 s_k + 0.25 s_k-1, 2k+1 = 0.75 s_k + 0.25 s_k+1); else co-sited on the left pixel (2k = s_k,
    2k+1 = (s_k + s_k+1) / 2). Edges repeat the end sample."""
    prev = np.concatenate([s[:, :1], s[:, :-1]], axis=1)
    nxt = np.concatenate([s[:, 1:], s[:, -1:]], axis=1)
    out = np.empty((s.shape[0], s.shape[1] * 2), s.dtype)
    if centred:
        out[:, 0::2] = 0.75 * s + 0.25 * prev
        out[:, 1::2] = 0.75 * s + 0.25 * nxt
    else:
        out[:, 0::2] = s
        out[:, 1::2] = 0.5 * (s + nxt)
    return out


def card_np(bgr: np.ndarray, v: str) -> np.ndarray:
    if v == "exact":
        return bgr
    m, r, c, u = parse(v)
    kr, kb = KR_KB[m]
    kg = 1.0 - kr - kb
    f = bgr.astype(np.float64)
    B, G, R = f[..., 0], f[..., 1], f[..., 2]
    Y = kr * R + kg * G + kb * B
    Cb = (B - Y) / (2 * (1 - kb))
    Cr = (R - Y) / (2 * (1 - kr))
    if r == "full":
        Yq, Cbq, Crq = Y, Cb + 128, Cr + 128
    else:
        Yq, Cbq, Crq = 16 + Y * 219 / 255, 128 + Cb * 224 / 255, 128 + Cr * 224 / 255
    Yq = np.clip(_rn(Yq), 0, 255)

    def half(C):
        s = 0.5 * (C[:, 0::2] + C[:, 1::2]) if c == "avg" else C[:, 0::2]
        s = np.clip(_rn(s), 0, 255)
        return np.repeat(s, 2, axis=1) if u == "rep" else _up_lin_np(s, c == "avg")
    Cbq, Crq = half(Cbq), half(Crq)
    if r == "full":
        Y2, Cb2, Cr2 = Yq, Cbq - 128, Crq - 128
    else:
        Y2, Cb2, Cr2 = (Yq - 16) * 255 / 219, (Cbq - 128) * 255 / 224, (Crq - 128) * 255 / 224
    R2 = Y2 + 2 * (1 - kr) * Cr2
    B2 = Y2 + 2 * (1 - kb) * Cb2
    G2 = (Y2 - kr * R2 - kb * B2) / kg
    out = np.stack([B2, G2, R2], axis=-1)
    return np.clip(_rn(out), 0, 255).astype(np.uint8)


def card_torch(bgr, v: str):
    """The same on a torch uint8 tensor (H, W, 3), BGR, any device; float64 inside."""
    import torch
    if v == "exact":
        return bgr
    m, r, c, u = parse(v)
    kr, kb = KR_KB[m]
    kg = 1.0 - kr - kb
    f = bgr.to(torch.float64)
    B, G, R = f[..., 0], f[..., 1], f[..., 2]
    Y = kr * R + kg * G + kb * B
    Cb = (B - Y) / (2 * (1 - kb))
    Cr = (R - Y) / (2 * (1 - kr))
    if r == "full":
        Yq, Cbq, Crq = Y, Cb + 128, Cr + 128
    else:
        Yq, Cbq, Crq = 16 + Y * 219 / 255, 128 + Cb * 224 / 255, 128 + Cr * 224 / 255
    Yq = torch.clamp(_rt(Yq), 0, 255)

    def half(C):
        s = 0.5 * (C[:, 0::2] + C[:, 1::2]) if c == "avg" else C[:, 0::2]
        s = torch.clamp(_rt(s), 0, 255)
        if u == "rep":
            return torch.repeat_interleave(s, 2, dim=1)
        prev = torch.cat([s[:, :1], s[:, :-1]], dim=1)
        nxt = torch.cat([s[:, 1:], s[:, -1:]], dim=1)
        out = torch.empty((s.shape[0], s.shape[1] * 2), dtype=s.dtype, device=s.device)
        if c == "avg":
            out[:, 0::2] = 0.75 * s + 0.25 * prev
            out[:, 1::2] = 0.75 * s + 0.25 * nxt
        else:
            out[:, 0::2] = s
            out[:, 1::2] = 0.5 * (s + nxt)
        return out
    Cbq, Crq = half(Cbq), half(Crq)
    if r == "full":
        Y2, Cb2, Cr2 = Yq, Cbq - 128, Crq - 128
    else:
        Y2, Cb2, Cr2 = (Yq - 16) * 255 / 219, (Cbq - 128) * 255 / 224, (Crq - 128) * 255 / 224
    R2 = Y2 + 2 * (1 - kr) * Cr2
    B2 = Y2 + 2 * (1 - kb) * Cb2
    G2 = (Y2 - kr * R2 - kb * B2) / kg
    out = torch.stack([B2, G2, R2], dim=-1)
    return torch.clamp(_rt(out), 0, 255).to(torch.uint8)


_DEV = None


def card(bgr: np.ndarray, v: str) -> np.ndarray:
    """Fast path for the replays: torch on the GPU when there is one (identical to card_np, see main())."""
    global _DEV
    if v == "exact" or bgr is None:
        return bgr
    import torch
    if _DEV is None:
        _DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    t = torch.from_numpy(np.ascontiguousarray(bgr)).to(_DEV)
    return card_torch(t, v).cpu().numpy()


def main():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "tools" / "perc"))
    import frames as rec
    c = rec.clip("20261126_202434_4#0")
    fr = c.frames()
    bad = 0
    for i in (0, 5000, 12000, 20000):
        img = rec.read(c.run, fr[i][1])
        for v in variants():
            a, b = card_np(img, v), card(img, v)
            nd = int((a != b).sum())
            bad += nd
            if nd:
                print(f"frame {fr[i][0]} {v}: {nd} values differ (numpy vs torch)")
    # identity sanity: a grey frame survives every variant up to 1 level
    g = np.full((4, 8, 3), 77, np.uint8)
    for v in variants():
        e = int(np.abs(card_np(g, v).astype(int) - 77).max())
        if e > 1:
            print(f"grey 77 through {v}: max error {e}")
    print(f"numpy vs torch: {bad} values differ over 4 frames x {len(variants())} variants")


if __name__ == "__main__":
    main()
