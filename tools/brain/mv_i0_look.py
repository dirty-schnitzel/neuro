"""Movement plan, item 0: by eye - the hits hidden by the pet's potion (HP rises by 250 - the hit): our surroundings 0.2 s
after the rise, 5 cases of K1 and 7 of K2 -> I0/hidden_hits.png. The purple number over us is the hit; the caption says
what the rise makes of it.

    python tools/brain/mv_i0_look.py
"""
import cv2
import numpy as np

import mv_i0_card as I

I.register("K1", "K2", align=False)
I.allow_card_clips()
import frames as F  # noqa: E402
from amend_move_lib import C  # noqa: E402
from capload import Cap  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402

tiles = []
for s, n in (("K1", 5), ("K2", 7)):
    c, cp = C(s), Cap(I.CARD[s])
    run, _ = stay_dir(I.CARD[s])
    z = [h for h in c.hpch if 100 < h[2] < 250]
    for h in [z[i] for i in np.linspace(0, len(z) - 1, n).astype(int)]:
        k = h[3] + 6
        p = F.picture(run, f"{k:06d}.png")
        m = c.me[max(0, k - 60):k + 1]
        m = m[np.isfinite(m[:, 0])][-1]
        x, y = int(m[0] - cp.cam[k][0]), int(m[1] - cp.cam[k][1])
        q = cv2.copyMakeBorder(p, 200, 200, 200, 200, cv2.BORDER_CONSTANT)[y + 200 - 190:y + 200 + 30, x + 200 - 150:x + 200 + 150].copy()
        cv2.putText(q, f"{s} {c.T[k]:.1f} hit {250 - int(h[2])}?", (4, 14), 0, 0.5, (0, 255, 255), 1)
        tiles.append(q)
cv2.imwrite(str(I.OUT / "hidden_hits.png"), np.vstack([np.hstack(tiles[a:a + 4]) for a in (0, 4, 8)]))
