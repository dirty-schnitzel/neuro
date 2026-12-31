"""Movement plan, item 0, K3: by eye - the hits found through the potion slot's count (mv_i0_card.healed) and the potions
with no hit seen beside them -> I0/hidden_hits_K3.png (8 hits, then 8 potions alone), 0.15 s after the HP change.

    python tools/brain/mv_i0_look3.py [K3]
"""
import sys

import cv2
import numpy as np

import mv_i0_card as I

s = (sys.argv[1:] or ["K3"])[0]
I.register(s)
I.allow_card_clips()
import frames as F  # noqa: E402
from amend_move_lib import C  # noqa: E402
from capload import Cap  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402

c, cp = C(s), Cap(I.CARD[s])
run, _ = stay_dir(I.CARD[s])
hid, alone = c.healed["hidden"], c.healed["alone"]
pick = [(t, f"hit {h:.0f}? net {n:+.0f}") for t, h, n in (hid[i] for i in np.linspace(0, len(hid) - 1, 8).astype(int))]
pick += [(t, "potion alone") for t, _ in alone[:8]]
tiles = []
for t, txt in pick:
    k = c.at(t) + 9
    p = F.picture(run, f"{k:06d}.png")
    m = c.me[max(0, k - 60):k + 1]
    m = m[np.isfinite(m[:, 0])]
    x, y = (int(m[-1][0] - cp.cam[k][0]), int(m[-1][1] - cp.cam[k][1])) if len(m) else (683, 400)
    q = cv2.copyMakeBorder(p, 260, 260, 260, 260, cv2.BORDER_CONSTANT)[y + 20:y + 300, x + 80:x + 440].copy()
    cv2.putText(q, f"{s} {t:.1f} {txt}", (4, 14), 0, 0.5, (0, 255, 255), 1)
    tiles.append(q)
cv2.imwrite(str(I.OUT / f"hidden_hits_{s}.png"), np.vstack([np.hstack(tiles[a:a + 4]) for a in range(0, len(tiles) // 4 * 4, 4)]))
