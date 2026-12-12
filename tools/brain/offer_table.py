"""Prints offer_refusals.py's cases as one line each (the 14 not offered in full, the 11 offered in one line).

    python tools/brain/offer_table.py
"""
import json
from pathlib import Path

W = Path("F:/dev/maple-corpus/work/utility-plan/step2a/offer")
rows = json.loads((W / "offer_cases.json").read_text(encoding="utf-8"))


def tline(d):
    if d is None:
        return "none"
    if d.get("cut"):
        return "CUT"
    tg = d.get("target") or {}
    if not tg.get("present"):
        return f"target absent (raw {tg.get('raw')})"
    return (f"tgt x {tg['x']} dx_cast {tg['dx_cast']} dx_back {tg['dx_back']} dx_x {tg['dx_x']} dy {tg['dy']} "
            f"half {tg['half']} far {tg['far_end']} near {tg['near_end']} seen {tg['seen']} left {tg['left']} fly {tg['flying']}")


for off in (False, True):
    print("=== offered" if off else "=== NOT offered")
    for r in rows:
        if r["offered"] != off:
            continue
        d, c = r["dec"], r["cast"]
        print(f"{r['spec']:6} t {r['t']:8.2f} f {r['f']:+d} f_dec {r['f_dec']:+d} tid {r['tid']} tdx {r['tdx']} kind7 "
              f"{r['kind7']} flight {r['flight']} scope {r['scope']} choice {(r['choice'] or {}).get('name')}")
        if d and not d.get("cut"):
            print(f"    DEC t {d['t_tick']} place {d['place']} x {d['x']} x_cast {d['x_cast']} x_back {d['x_back']} "
                  f"floor [{d['floor_lo']}, {d['floor_hi']}] room {d.get('room_behind')}/{d.get('room_need')} vx "
                  f"{d['vx']} facing {d['facing']} free_in {d['free_in']} rise_back {d['rise_back']}")
            print(f"    DEC fails {d['fails']} target_fails {d.get('target_fails')} box_back {d.get('box_back')}")
            print(f"    DEC {tline(d)}")
            print(f"    DEC opts {d['opts']}  floor {d.get('floor')} floor_y {d['floor_y']} front {r['front']} back {r['back']}")
            for m in d.get("near") or ():
                print(f"       near {m}")
        else:
            print(f"    DEC {d}")
        if c and not c.get("cut"):
            print(f"    CAST place {c['place']} x {c['x']} x_cast {c['x_cast']} {tline(c)}  fails {c['fails']} "
                  f"tfails {c.get('target_fails')} floor {c.get('floor')} floor_y {c['floor_y']}")
            if not off:
                for m in c.get("near") or ():
                    print(f"       cast-near {m}")
