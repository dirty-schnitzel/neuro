"""The MS2130's RGB -> YUY2 in integers: bit-exact on Y, within 1 level on U / V (P1's grabs).

    python tools/hw/card_exact.py [P1_DIR] [--out DIR]     (CPU only; prints the table, writes results.json)

card_int(rgb, x0=0) -> (Y, U, V) uint8, the integer model. Every constant was read off P1's pictures 1-2
(F:\\dev\\maple-corpus\\work\\second-pc\\p1); pictures 3 and 4 (the native game frame on an even / odd column) were
never used for fitting and are the test.

The model (L = the RGB value after the limited-range table; all shifts are arithmetic, i.e. floor):
  0. L = LUT[v] per channel: full range 0..255 -> 16..235. The table is measured on picture 1's 256 greys (grey v
     comes out as Y = L[v]); it is NOT floor / round of 16 + 219 v / 255 (63 entries are one higher than the floor,
     and no single floor((k v + o) / 2^s) reproduces it): kept as a table. Whether it is the second PC's GPU
     (limited-range RGB over HDMI) or the card is not decidable from the grabs.
  1. Y0 = ((3483 R >> 8) + (11718 G >> 8) + (1182 B >> 8) + 8) >> 6
     BT.709 at 2^-14 (sum 16383), each product truncated to 6 fractional bits on its own, then +1/8 and floor.
     The only (s, f, coefficients) combination of ~30,000 searched that is exact on all 7,611 colours.
  2. Y = clip(Y0 + ((29 (2 Y0 - Y0[x-1] - Y0[x+1]) + 16) >> 7), 0, 255): the sharpening, gain 29/128 = 0.2266,
     +1/8 and floor again; the neighbour outside the frame counts as 0.
     Exact on every grey-noise pixel (a pure function of 2Y-l-r: 639 distinct values, none ambiguous).
  3. z = ((-1877 R >> 8) + (-6315 G >> 8) + (8192 B >> 8) + 9) >> 6     (Cb; Cr: 8192, -7441, -751)
     BT.709 chroma on L with NO 224/219 range scaling (hence the "3 % weaker" of the float fit), same 14-bit
     per-term form; the 9 is the best of 0..63 on the flat patches. Not exact: see below.
  4. S = z[x-1] + 2 z[x] + z[x+1] at the even desktop column x (the frame's edge pixel replicated), then
     U = 128 + g(S),  g(S) = (S + 2) >> 2 for S < 0,  max(0, (S >> 2) - 1) for S >= 0.
     The filter acts on the 8-bit integer z (with z at any finer precision the output is a worse function of S),
     and g has a dead zone: S in -2..7 -> 0, so a flat colour gives U - 128 = z for z <= 0 and z - 1 for z >= 1.
     On picture 2's colour noise U is the majority value of its S in 98.7 % of samples; the rest are z errors.

Numbers (results.json beside the outputs; the game window only on 3 and 4, rows < 1000 on 1 and 2 - the pointer):
  Y: 100 % exact on all four pictures (1.92 M + 1.92 M + 1.05 M + 1.05 M pixels), so also at edges and clipping.
  U: 99.62 / 99.80 / 99.54 / 99.95 % exact, V: 98.72 / 99.78 / 99.48 / 99.49 %; every error is +-1.
  92-100 % of the chroma errors have a tap whose per-pixel value lies within 2/64 of a z step (3-18 % of all
  samples do): they are the chroma matrix's last bits, and colour-specific - on picture 3, 455 of 25,233 colours
  carry all V errors, e.g. (234, 241, 245) is wrong in 357 of its 358 samples.
What is not exact, and was ruled out: one float 3x3 on L with a single floor (the LP is infeasible for Y, U and V
alike); one 3x3 from full-range RGB at any precision; per-channel tables of any shape + a float 3x3 jointly; for the
chroma, any per-term 14..16-bit form (+-20 on each coefficient, offsets free, floor / trunc / dead zone), Cb = k (B - Y)
with Y at 0..6 fractional bits, a 2x2 hue / saturation stage after it, and additive per-channel tables of any values
(feasible only at margin 0 - no strict solution). The chroma's exact form stays unknown.

Windows: pass x0 = the desktop column of rgb[:, 0] (it fixes which columns carry U / V). The outermost columns are
filtered as if they were the frame's edge, so for a window inside the frame pass 1 px of margin on each side and drop
the outer outputs (the even / odd margin keeps the chroma phase; U / V come for the columns j with (x0 + j) even).
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

LUT = np.array([int(s) for s in (
    "16,16,17,18,19,20,21,22,22,23,24,25,26,27,28,28,29,30,31,32,33,34,34,35,36,37,38,39,40,40,41,42,43,44,45,46,"
    "47,47,48,49,50,51,52,53,53,54,55,56,57,58,59,59,60,61,62,63,64,65,65,66,67,68,69,70,71,71,72,73,74,75,76,77,"
    "77,78,79,80,81,82,83,83,84,85,86,87,88,89,90,90,91,92,93,94,95,96,96,97,98,99,100,101,102,102,103,104,105,106,"
    "107,108,108,109,110,111,112,113,114,115,115,116,117,118,119,120,121,121,122,123,124,125,126,127,127,128,129,"
    "130,131,132,133,133,134,135,136,137,138,139,139,140,141,142,143,144,145,145,146,147,148,149,150,151,151,152,"
    "153,154,155,156,157,158,158,159,160,161,162,163,164,164,165,166,167,168,169,170,170,171,172,173,174,175,176,"
    "176,177,178,179,180,181,182,183,183,184,185,186,187,188,189,189,190,191,192,193,194,195,195,196,197,198,199,"
    "200,201,201,202,203,204,205,206,207,207,208,209,210,211,212,213,213,214,215,216,217,218,219,219,220,221,222,"
    "223,224,225,226,226,227,228,229,230,231,232,232,233,234,235").split(",")], np.int64)
KY, Y_ROUND = (3483, 11718, 1182), 8
KU, KV, C_ROUND = (-1877, -6315, 8192), (8192, -7441, -751), 9
SHARP, SHARP_ROUND = 29, 16

P1 = Path(r"F:\dev\maple-corpus\work\second-pc\p1")
OUT = Path(r"F:\dev\maple-corpus\work\card-perception\card_exact")
NAMES = {1: "1_colours", 2: "2_edges", 3: "3_game_even", 4: "4_game_odd"}
WINDOW = {3: (276, 148), 4: (263, 142)}   # = p1_model.WINDOW: the 1366x768 game frame's top-left in 3 and 4


def _dot(L, k):
    return (k[0] * L[..., 0] >> 8) + (k[1] * L[..., 1] >> 8) + (k[2] * L[..., 2] >> 8)


def _g(S):
    return np.where(S < 0, (S + 2) >> 2, np.maximum(0, (S >> 2) - 1))


def chroma_z(L, k):
    """The 8-bit signed chroma of every pixel, before the filter (step 3)."""
    return (_dot(L, k) + C_ROUND) >> 6


def card_int(rgb: np.ndarray, x0: int = 0) -> tuple:
    """rgb uint8 (H, W, 3) in RGB order -> (Y (H, W), U, V (H, n)) uint8, as the card's YUY2 carries them."""
    L = LUT[rgb.astype(np.intp)]
    y0 = (_dot(L, KY) + Y_ROUND) >> 6
    p = np.pad(y0, ((0, 0), (1, 1)))
    y = np.clip(y0 + ((SHARP * (2 * y0 - p[:, :-2] - p[:, 2:]) + SHARP_ROUND) >> 7), 0, 255)
    out = [y.astype(np.uint8)]
    for k in (KU, KV):
        p = np.pad(chroma_z(L, k), ((0, 0), (1, 1)), mode="edge")
        S = (p[:, :-2] + 2 * p[:, 1:-1] + p[:, 2:])[:, x0 % 2::2]
        out.append(np.clip(128 + _g(S), 0, 255).astype(np.uint8))
    return tuple(out)


def _load(p1: Path, n: int):
    rgb = cv2.imread(str(p1 / "charts" / f"{NAMES[n]}.png"))[:, :, ::-1]
    z = np.load(p1 / "grab" / f"{n}_yuy2.npz")
    return np.ascontiguousarray(rgb), [z[c].astype(np.int64) for c in "YUV"]


def _keep(n: int) -> tuple:
    y = np.zeros((1080, 1920), bool)
    if n in WINDOW:
        x, t = WINDOW[n]
        y[t:t + 768, x:x + 1366] = True
    else:
        y[:1000] = True                                   # the mouse pointer stood below row 1000
    c = y[:, 0::2].copy()
    if n in WINDOW:                                       # chroma samples whose 3 taps all lie in the window
        x, t = WINDOW[n]
        cols = np.arange(960) * 2
        c[t:t + 768] = ((cols - 1 >= x) & (cols + 1 < x + 1366))[None]
    return y, c


def _where(rgb, n, ch, e, kc):
    """Where the chroma errors sit: their per-pixel z near a rounding boundary, their 3 taps flat or not."""
    L = LUT[rgb.astype(np.intp)]
    k = KU if ch == "U" else KV
    T = _dot(L, k) + C_ROUND
    frac = np.minimum(T % 64, 64 - T % 64)                # distance of the per-pixel value to a z step, in 1/64
    near = frac[:, 0::2] <= 2
    for d in (-1, 1):
        near |= np.roll(frac, -d, axis=1)[:, 0::2] <= 2
    z = chroma_z(L, k)
    flat = (z[:, 0::2] == np.roll(z, 1, axis=1)[:, 0::2]) & (z[:, 0::2] == np.roll(z, -1, axis=1)[:, 0::2])
    bad = (e != 0) & kc
    nb = int(bad.sum())
    return {"errors": nb,
            "share_with_a_tap_within_2_of_64_of_a_z_step": round(float(near[bad].mean()), 4) if nb else None,
            "share_of_all_samples_with_such_a_tap": round(float(near[kc].mean()), 4),
            "share_flat_3_taps": round(float(flat[bad].mean()), 4) if nb else None,
            "share_of_all_samples_flat": round(float(flat[kc].mean()), 4)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("p1", type=Path, nargs="?", default=P1)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    res = {"model": {"lut": LUT.tolist(), "ky": KY, "y_round": Y_ROUND, "ku": KU, "kv": KV,
                     "c_round": C_ROUND, "sharp": [SHARP, 128, SHARP_ROUND]}, "pictures": {}}
    print(f"{'pic':>3} {'ch':>2} {'n':>9} {'exact':>8} {'<=1':>8} {'<=2':>8} {'max':>4}  error histogram")
    for n in NAMES:
        rgb, got = _load(a.p1, n)
        want = card_int(rgb)
        ky, kc = _keep(n)
        res["pictures"][n] = {"fit_or_test": "test" if n in WINDOW else "fit", "channels": {}}
        for i, ch in enumerate("YUV"):
            k = ky if i == 0 else kc
            e = want[i].astype(np.int64) - got[i]
            ee = e[k]
            vals, cnt = np.unique(ee, return_counts=True)
            r = {"n": int(ee.size), "exact": float((ee == 0).mean()), "within1": float((np.abs(ee) <= 1).mean()),
                 "within2": float((np.abs(ee) <= 2).mean()), "max": int(np.abs(ee).max()),
                 "histogram": {int(v): int(c) for v, c in zip(vals, cnt)}}
            if i:
                r["where"] = _where(rgb, n, ch, e, k)
                s = np.sign(got[i] - 128)
                r["where"]["errors_by_side"] = {"below_128": int(((e != 0) & k & (s < 0)).sum()),
                                                "at_128": int(((e != 0) & k & (s == 0)).sum()),
                                                "above_128": int(((e != 0) & k & (s > 0)).sum())}
            else:
                clip = (got[0] == 0) | (got[0] == 255)
                r["clipped_pixels"] = int((clip & k).sum())
            res["pictures"][n]["channels"][ch] = r
            print(f"{n:>3} {ch:>2} {r['n']:>9} {100 * r['exact']:>7.3f}% {100 * r['within1']:>7.3f}% "
                  f"{100 * r['within2']:>7.3f}% {r['max']:>4}  {r['histogram']}")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("->", a.out / "results.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
