"""PLAN-card-perception step 2 (first cut): a GENERIC model of a YUY2 capture card, in place of step 1's fitted card().

    python tools/hw/cardsim_model.py            self-check: numpy and torch give the same answer on a few frames

card(frame, variant) -> frame: BGR uint8 (as cv2 / the bank give it) -> RGB -> YCbCr (matrix, range) -> the chroma
halved horizontally (one Cb / Cr per pixel pair: the pair's average, or the left pixel's) -> rounded to uint8 ->
back up to one chroma a pixel (repeated for both pixels, or linearly interpolated between the pair samples) -> RGB
with the same matrix -> rounded, clipped uint8 -> BGR. Nothing else (no filters, no noise, no scaling).

A variant is a name "M-R-C-U": M = 601 | 709, R = full | lim, C = avg | left, U = rep | lin. `exact` = identity.
Rounding is round-half-up with a 1e-7 nudge (floor(x + 0.5 + 1e-7)) in both numpy and torch (float64 both): exact
ties (x.5, common in the averaged chroma) then go the same way despite the last-bit differences of the two.

THE REAL CARD (2026-12-15, the MS2130 measured in PLAN-second-pc P1): variants `p1-rep`, `p1-lin` (card-rgb) and
`p1u-rep`, `p1u-lin` (card-undone). The 1366x768 frame is placed on a 1920x1080 desktop of flat grey 90 at x 263,
y 142 (an ODD column, as P1's picture 4), the whole desktop goes through tools/hw/p1_model.card (the fitted RGB ->
Y U V, the luma sharpened along the row and clipped, the chroma at the even pixel with 1/4 1/2 1/4), then back to
BGR with the exact inverse of the fitted 3x3 matrix (its offsets taken off), the chroma repeated (`rep`) or linearly
interpolated between the co-sited even samples (`lin`); `p1u-*` first undoes the sharpening by p1_undo's row solve
(Y = A^-1 (Y' + 0.5), rounded). The game window is cropped back out. Torch, float64; `python cardsim_model.py p1`
checks the Y U V against p1_model.card (numpy) and prints each variant's error against the exact frame.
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


REAL = ("p1-rep", "p1-lin", "p1u-rep", "p1u-lin")
P1_MODEL = r"F:\dev\maple-corpus\work\second-pc\p1\model.json"
DESK_H, DESK_W, WIN_X, WIN_Y, DESK_GREY = 1080, 1920, 263, 142, 90.0
_P1 = {}


def check(v: str) -> None:
    """Refuse an unknown variant name (the generic M-R-C-U ones, the real card's REAL, or `exact`)."""
    if v != "exact" and v not in REAL:
        parse(v)


def _p1(dev):
    """The fitted model on `dev`: the 3x3 matrix + offsets, its inverse, the gain, the row solve's A^-1."""
    if dev in _P1:
        return _P1[dev]
    import json
    import torch
    m = json.loads(open(P1_MODEL, encoding="utf-8").read())
    Mx = np.array([m[k][:3] for k in "YUV"], np.float64)            # rows Y U V, columns R G B
    off = np.array([m[k][3] for k in "YUV"], np.float64)
    g = float(m["gain"])
    A = np.diag(np.full(DESK_W, 1 + 2 * g)) - g * (np.eye(DESK_W, k=1) + np.eye(DESK_W, k=-1))
    T = lambda a: torch.tensor(a, dtype=torch.float64, device=dev)  # noqa: E731
    _P1[dev] = {"M": T(Mx), "off": T(off), "Minv": T(np.linalg.inv(Mx)), "g": g, "AinvT": T(np.linalg.inv(A).T), "m": m}
    return _P1[dev]


def p1_yuv_torch(bgr):
    """(H, W, 3) uint8 BGR tensor -> the card's (Y (1080, 1920), U, V (1080, 960)) as float64 tensors of integers,
    the frame on the grey desktop at (WIN_X, WIN_Y). The same arithmetic as p1_model.card."""
    import torch
    import torch.nn.functional as F
    P = _p1(bgr.device)
    h, w = bgr.shape[:2]
    desk = torch.full((DESK_H, DESK_W, 3), DESK_GREY, dtype=torch.float64, device=bgr.device)
    desk[WIN_Y:WIN_Y + h, WIN_X:WIN_X + w] = bgr.flip(-1).to(torch.float64)
    M, off, g = P["M"], P["off"], P["g"]
    y = torch.round(desk @ M[0] + off[0])                         # np.rint: half to even, as torch.round
    p = F.pad(y, (1, 1), value=0.0)
    y = torch.clamp(torch.floor(y + g * (2 * y - p[:, :-2] - p[:, 2:])), 0, 255)
    out = [y]
    for i in (1, 2):
        c = torch.floor(desk @ M[i] + off[i])
        p = torch.cat([c[:, :1], c, c[:, -1:]], dim=1)
        out.append(torch.clamp(torch.floor(0.25 * p[:, :-2] + 0.5 * p[:, 1:-1] + 0.25 * p[:, 2:] + 0.75)[:, 0::2], 0, 255))
    return tuple(out)


def p1_decode_torch(Y, U, V, up: str, undo: bool, h: int = 768, w: int = 1366):
    """The card's YUY2 -> the game window's BGR uint8 (h, w, 3): [the sharpening undone,] the chroma up (`rep` |
    `lin`), the fitted matrix inverted, rounded, clipped."""
    import torch
    P = _p1(Y.device)
    if undo:
        Y = torch.round((Y + 0.5) @ P["AinvT"])
    ups = []
    for s in (U, V):
        if up == "rep":
            ups.append(torch.repeat_interleave(s, 2, dim=1))
        else:
            nxt = torch.cat([s[:, 1:], s[:, -1:]], dim=1)
            o = torch.empty((s.shape[0], s.shape[1] * 2), dtype=s.dtype, device=s.device)
            o[:, 0::2], o[:, 1::2] = s, 0.5 * (s + nxt)
            ups.append(o)
    yuv = torch.stack([Y, ups[0], ups[1]], dim=-1)[WIN_Y:WIN_Y + h, WIN_X:WIN_X + w] - P["off"]
    rgb = yuv @ P["Minv"].T
    return torch.clamp(torch.round(rgb), 0, 255).to(torch.uint8).flip(-1)


def card_real_torch(bgr, v: str):
    up = v.split("-")[1]
    Y, U, V = p1_yuv_torch(bgr)
    return p1_decode_torch(Y, U, V, up, v.startswith("p1u"), bgr.shape[0], bgr.shape[1])


_DEV = None


def card(bgr: np.ndarray, v: str) -> np.ndarray:
    """Fast path for the replays: torch on the GPU when there is one (identical to card_np / p1_model.card: main())."""
    global _DEV
    if v == "exact" or bgr is None:
        return bgr
    import torch
    if _DEV is None:
        _DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    t = torch.from_numpy(np.ascontiguousarray(bgr)).to(_DEV)
    if v in REAL:
        return card_real_torch(t, v).cpu().numpy()
    return card_torch(t, v).cpu().numpy()


def main_p1(caps=("20261126_202434_4#0", "20261210_001917_1#0", "20261119_210307_1#0"), per=4):
    """The real card: torch Y U V == p1_model.card (numpy) on a few frames; each variant's error against the exact."""
    from pathlib import Path
    import torch
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "tools" / "perc"))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import frames as rec
    import p1_model
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    m = _p1(dev)["m"]
    errs = {v: [] for v in REAL}
    for cap in caps:
        c = rec.clip(cap)
        fr = c.frames()
        for i in np.linspace(0, len(fr) - 1, per).round().astype(int):
            img = rec.read(c.run, fr[i][1])
            desk = np.full((DESK_H, DESK_W, 3), DESK_GREY)
            desk[WIN_Y:WIN_Y + 768, WIN_X:WIN_X + 1366] = img[:, :, ::-1]
            want = p1_model.card(desk, m)
            got = [t.cpu().numpy() for t in p1_yuv_torch(torch.from_numpy(img).to(dev))]
            nd = [int((a != b).sum()) for a, b in zip(want, got)]
            print(f"{cap} frame {fr[i][0]}: values differing torch vs p1_model.card Y U V = {nd}")
            for v in REAL:
                e = np.abs(card(img, v).astype(int) - img.astype(int))
                errs[v].append(e)
    for v in REAL:
        e = np.concatenate([x.ravel() for x in errs[v]])
        print(f"{v:8s} |card - exact| per channel: mean {e.mean():.3f}  p50 {np.percentile(e, 50):.0f}  p90 "
              f"{np.percentile(e, 90):.0f}  p99 {np.percentile(e, 99):.0f}  max {e.max()}  "
              f"exact {100 * (e == 0).mean():.1f} %  over 4 {100 * (e > 4).mean():.2f} %  over 16 {100 * (e > 16).mean():.3f} %")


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
    main_p1() if sys.argv[1:2] == ["p1"] else main()
