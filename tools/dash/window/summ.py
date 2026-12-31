"""Print a q1 JSON compactly: python summ.py out\\q1_X.json"""
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
print("errors", [e[-300:] for e in d["errors"]])
print("standin", d.get("standin"), "dash", d.get("dash_states"))
for p in d["phases"]:
    extra = {k: v for k, v in p.items() if k not in ("phase", "fg_title")}
    f = d["frames"].get(p["phase"], {})
    print(f'{p["phase"]:28s} dx {f.get("dxcam_bad")}/{f.get("dxcam_frames")} mss {f.get("mss_bad")}/{f.get("mss_frames")} '
          f'max {f.get("max_diff")} foreign {f.get("foreign_frames")} {f.get("first_bad_box", "")} {extra}')
for k in ("start", "drag"):
    if k in d["frames"]:
        print(k, d["frames"][k])
print("band", d.get("band"))
print("guard", d.get("guard_moves"))
