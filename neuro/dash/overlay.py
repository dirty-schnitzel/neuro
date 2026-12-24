"""The GPU pass that draws the bot's boxes over the hole's picture (PLAN-dashboard.md D5, step 5): inside view.Flip's own
`show`, after the picture and before its Present, so that both reach the screen as one.

    over = Overlay(flip, digits)        on the Flip's device; `digits`: the digits' picture, uint8 (DIGIT_H, 10 x DIGIT_W,
                                        4): red = the digit's own cover, green = its dark edge's (board.digits draws it)
    flip.show(cut, lambda: over.draw(verts))     `verts`: boxes.triangles' array

It leaves the device as it found it: with nothing to draw the picture is the Flip's own to the bit."""
import ctypes
import struct

import numpy as np

from ..card.view import BufDesc, P, SubData, TexDesc, U, call

MAX_V = 24_000                          # vertices a picture: ~40 mobs with dashed boxes and every other layer
STRIDE = 32

SHADER = b"""
Texture2D<float4> digits : register(t1);
struct V { float4 p : SV_Position; float2 t : TEXCOORD; float4 c : COLOR; };
V vs(float2 p : POSITION, float2 t : TEXCOORD, float4 c : COLOR) {
    V o; o.p = float4(p.x / WIDE - 1, 1 - p.y / HIGH, 0, 1); o.t = t; o.c = c; return o; }
float4 ps(V i) : SV_Target {
    if (i.t.x < 0) return i.c;
    float2 m = digits.Load(int3(i.t, 0)).rg;
    float a = max(m.r, m.g * 0.82);
    return float4(i.c.rgb * m.r / max(a, 0.001), a * i.c.a);
}"""


class Element(ctypes.Structure):
    _fields_ = [("name", ctypes.c_char_p), ("index", U), ("format", U), ("slot", U), ("at", U), ("cls", U), ("step", U)]


class Overlay:
    def __init__(self, flip, digits: np.ndarray):
        self.flip = flip
        dev = flip.dev
        code = SHADER.replace(b"WIDE", b"%d.0" % (flip.w // 2)).replace(b"HIGH", b"%d.0" % (flip.h // 2))
        comp = ctypes.WinDLL("d3dcompiler_47")
        self.vs, self.ps, self.layout, self.blend, self.raster, self.buf, tex, self.srv = (P() for _ in range(8))
        for entry, target, make, out in ((b"vs", b"vs_4_0", 12, self.vs), (b"ps", b"ps_4_0", 15, self.ps)):
            blob, err = P(), P()
            hr = comp.D3DCompile(code, len(code), None, None, None, entry, target, 0, 0, ctypes.byref(blob), ctypes.byref(err))
            if hr < 0:
                raise OSError(ctypes.string_at(call(err, 3, res=P)).decode(errors="replace"))
            at, size = call(blob, 3, res=P), call(blob, 4, res=ctypes.c_size_t)
            call(dev, make, at, size, None, ctypes.byref(out), types=(P, ctypes.c_size_t, P, P))
            if entry == b"vs":
                els = (Element * 3)(Element(b"POSITION", 0, 16, 0, 0, 0, 0), Element(b"TEXCOORD", 0, 16, 0, 8, 0, 0),
                                    Element(b"COLOR", 0, 2, 0, 16, 0, 0))
                call(dev, 11, els, 3, at, size, ctypes.byref(self.layout), types=(P, U, P, ctypes.c_size_t, P))
            call(blob, 2, res=U)
        # the colour over the picture by its alpha; the target's own alpha left as it is
        blend = struct.pack("<2I", 0, 0) + struct.pack("<7IB3x", 1, 5, 6, 1, 1, 2, 1, 15) * 8
        call(dev, 20, blend, ctypes.byref(self.blend), types=(ctypes.c_char_p, P))
        raster = struct.pack("<3Ii2f4I", 3, 1, 0, 0, 0.0, 0.0, 1, 0, 0, 0)               # filled, both windings
        call(dev, 22, raster, ctypes.byref(self.raster), types=(ctypes.c_char_p, P))
        call(dev, 3, ctypes.byref(BufDesc(MAX_V * STRIDE, 2, 1, 0x10000, 0, 0)), None, ctypes.byref(self.buf),
             types=(P, P, P))                                                             # dynamic, a vertex buffer
        self._digits = np.ascontiguousarray(digits)
        h, wide = digits.shape[:2]
        call(dev, 5, ctypes.byref(TexDesc(wide, h, 1, 1, 28, 1, 0, 1, 8, 0, 0)),
             ctypes.byref(SubData(self._digits.ctypes.data, wide * 4, 0)), ctypes.byref(tex), types=(P, P, P))
        call(dev, 7, tex, None, ctypes.byref(self.srv), types=(P, P, P))
        self._com = [self.vs, self.ps, self.layout, self.blend, self.raster, self.buf, tex, self.srv]
        self._stride, self._at, self._full = U(STRIDE), U(0), (ctypes.c_float * 4)(1, 1, 1, 1)
        self.cut = 0                                            # pictures whose vertices were more than MAX_V

    def draw(self, verts: np.ndarray) -> None:
        from ..card.view import Mapped
        n = len(verts)
        if n > MAX_V:
            n, self.cut = MAX_V, self.cut + 1
        if not n:
            return
        c, m = self.flip.ctx, Mapped()
        call(c, 14, self.buf, 0, 4, 0, ctypes.byref(m), types=(P, U, U, U, P))             # Map, WRITE_DISCARD
        ctypes.memmove(m.data, verts.ctypes.data, n * STRIDE)
        call(c, 15, self.buf, 0, types=(P, U), res=None)
        call(c, 17, self.layout, types=(P,), res=None)                                     # IASetInputLayout
        call(c, 18, 0, 1, ctypes.byref(self.buf), ctypes.byref(self._stride), ctypes.byref(self._at),
             types=(U, U, P, P, P), res=None)                                              # IASetVertexBuffers
        call(c, 11, self.vs, None, 0, types=(P, P, U), res=None)
        call(c, 9, self.ps, None, 0, types=(P, P, U), res=None)
        call(c, 8, 1, 1, ctypes.byref(self.srv), types=(U, U, P), res=None)                # PSSetShaderResources, slot 1
        call(c, 35, self.blend, self._full, 0xFFFFFFFF, types=(P, P, U), res=None)         # OMSetBlendState
        call(c, 43, self.raster, types=(P,), res=None)                                     # RSSetState
        call(c, 13, n, 0, types=(U, U), res=None)
        call(c, 35, None, None, 0xFFFFFFFF, types=(P, P, U), res=None)
        call(c, 43, None, types=(P,), res=None)
        call(c, 17, None, types=(P,), res=None)

    def close(self) -> None:
        com, self._com = self._com, []
        for o in reversed(com):
            if o:
                call(o, 2, res=U)
