"""PLAN-wide-view measurement M4 (read only): what the bank and the kept replays store, and their sizes.

    python tools/wide/m4_bank.py schema CAP [CHUNK]    one kept replay chunk: every row field, its type and a sample
    python tools/wide/m4_bank.py sizes                 video bytes / minute per stay (manifest), kept replay bytes /
                                                       minute (meta.json), video.json w x h over every stay
    python tools/wide/m4_bank.py pkl PATH              the structure of any pickle (chains.pkl, a tool's cache)
Writes JSON to F:/dev/maple-corpus/work/wide-view-plan/m4/.
"""
import json
import pickle
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
CORPUS = Path("F:/dev/maple-corpus")
OUT = CORPUS / "work" / "wide-view-plan" / "m4"


def shape(v, depth=0):
    """A short description of v: type + sample (lists: the first element's shape)."""
    if depth > 4:
        return type(v).__name__
    if isinstance(v, dict):
        return {str(k): shape(x, depth + 1) for k, x in list(v.items())[:40]}
    if isinstance(v, (list, tuple)):
        if not v:
            return f"{type(v).__name__}[0]"
        if all(isinstance(x, (int, float)) for x in v) and len(v) <= 8:
            return f"{type(v).__name__}{list(v)}"
        return {f"{type(v).__name__}[{len(v)}] of": shape(v[0], depth + 1)}
    if hasattr(v, "shape") and hasattr(v, "dtype"):
        return f"ndarray{tuple(v.shape)} {v.dtype}"
    if isinstance(v, bytes):
        return f"bytes[{len(v)}]"
    if isinstance(v, float):
        return round(v, 3)
    if hasattr(v, "__dict__"):
        return {f"<{type(v).__name__}>": shape(vars(v), depth + 1)}
    return v


def schema(cap, chunk=0):
    d = CORPUS / "work" / cap / "track"
    rows = pickle.loads((d / f"rows_{chunk:03d}.pkl").read_bytes())
    # pick a row rich in content: most fields non-empty
    def richness(r):
        f = r.get("facts") or {}
        return sum(bool(f.get(k)) for k in ("fit", "drops", "tags", "patches", "fit_hints")) + bool(r.get("mobs")) \
            + bool(r.get("shadow")) + bool(r.get("shadow_ev")) + bool(r.get("sp_ev"))
    best = max(rows[::50], key=richness)
    keys = {}
    for r in rows[::50]:
        for k, v in r.items():
            keys.setdefault(k, 0)
            keys[k] += v is not None and v != [] and v != {}
    bts = pickle.loads((d / f"bits_{chunk:03d}.pkl").read_bytes())
    b0 = next(b for b in bts if b[1] is not None)
    import zlib
    import numpy as np
    raw = np.frombuffer(zlib.decompress(b0[1]), np.uint8)
    res = {"cap": cap, "chunk": chunk, "rows": len(rows), "row_n": best["n"], "keys_nonempty_of_sampled": keys,
           "sample_row": shape(best), "bits_entry": [type(x).__name__ for x in b0],
           "bits_unpacked_bytes": int(raw.size), "bits_bits": int(raw.size * 8), "play_h_x_w": 700 * 1366}
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"schema_{cap.replace('#', '_')}_{chunk}.json"
    p.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str)[:20000])


def sizes():
    man = [json.loads(l) for l in (CORPUS / "manifest.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    per = []
    for m in man:
        root = (CORPUS / m["path"]) if (CORPUS / m["path"]).exists() else None
        vj = None
        if root is not None and (root / "video.json").exists():
            vj = json.loads((root / "video.json").read_text(encoding="utf-8"))
        mins = m.get("minutes") or 0
        fps = (m["n_frames"] / ((m["t"][1] - m["t"][0]) or 1)) if m.get("t") else None
        per.append({"seg": m["seg"], "group": m.get("group"), "minutes": mins, "bytes": m.get("bytes"),
                    "fps_frames_over_t": round(fps, 1) if fps else None,
                    "mb_per_min": round(m["bytes"] / 1e6 / mins, 1) if mins and m.get("bytes") else None,
                    "w": vj and vj.get("w"), "h": vj and vj.get("h"), "vfps": vj and vj.get("fps"),
                    "codec": vj and next((vj["cmd"][i + 1] for i, x in enumerate(vj.get("cmd", [])) if x == "-c:v"),
                                         None),
                    "has_video_json": vj is not None, "exists": root is not None})
    full = [p for p in per if p["mb_per_min"] and p["fps_frames_over_t"] and p["fps_frames_over_t"] > 45
            and p["minutes"] >= 1.0]
    def spread(xs):
        xs = sorted(xs)
        return {"n": len(xs), "min": xs[0], "median": st.median(xs), "max": xs[-1]} if xs else None
    kept = []
    for d in sorted((CORPUS / "work").glob("*#*")):
        for mj in d.glob("*/meta.json"):
            try:
                m = json.loads(mj.read_text(encoding="utf-8"))
            except Exception:
                continue
            if "frames" not in m or not m.get("t"):
                continue
            files = [p for p in mj.parent.iterdir() if p.is_file()]
            tot = sum(p.stat().st_size for p in files)
            rows_b = sum(p.stat().st_size for p in files if p.name.startswith("rows_"))
            bits_b = sum(p.stat().st_size for p in files if p.name.startswith("bits_"))
            mins = (m["t"][1] - m["t"][0]) / 60
            if mins <= 0:
                continue
            kept.append({"cap": d.name, "folder": mj.parent.name, "minutes": round(mins, 2), "frames": m["frames"],
                         "fps": round(m["frames"] / (mins * 60), 1), "bytes": tot,
                         "mb_per_min": round(tot / 1e6 / mins, 1), "rows_mb_per_min": round(rows_b / 1e6 / mins, 1),
                         "bits_mb_per_min": round(bits_b / 1e6 / mins, 1)})
    kfull = [k for k in kept if k["fps"] > 45 and k["minutes"] >= 1.0]
    res = {"stays": len(per), "stays_with_video_json": sum(p["has_video_json"] for p in per),
           "frame_sizes": sorted({f"{p['w']}x{p['h']}" for p in per if p["has_video_json"]}),
           "codecs": sorted({str(p["codec"]) for p in per}),
           "video_mb_per_min_full_rate_ge1min": spread([p["mb_per_min"] for p in full]),
           "video_mb_per_min_all": spread([p["mb_per_min"] for p in per if p["mb_per_min"]]),
           "video_total_gb": round(sum(p["bytes"] or 0 for p in per) / 1e9, 1),
           "kept_replays": len(kept), "kept_mb_per_min_full_rate_ge1min": spread([k["mb_per_min"] for k in kfull]),
           "kept_rows_mb_per_min": spread([k["rows_mb_per_min"] for k in kfull]),
           "kept_bits_mb_per_min": spread([k["bits_mb_per_min"] for k in kfull]),
           "per_stay": per, "per_kept": kept}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sizes.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("per_")}, indent=1))
    for p in per:
        if p["fps_frames_over_t"] and p["fps_frames_over_t"] <= 45:
            print("low rate:", p["seg"], p["fps_frames_over_t"], p["mb_per_min"])


def pkl(path):
    v = pickle.loads(Path(path).read_bytes())
    print(json.dumps(shape(v), indent=1, default=str)[:8000])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "schema":
        schema(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    elif cmd == "sizes":
        sizes()
    elif cmd == "pkl":
        pkl(sys.argv[2])


def labels():
    """Every label file of the bank: per set the captures, frames, labelled things, the feet's ranges (screen px)."""
    from collections import defaultdict
    agg = defaultdict(lambda: {"caps": set(), "frames": 0, "mobs": 0, "unsure": 0, "false": 0, "us": 0, "tags": 0,
                               "drops": 0, "slots": 0, "meters": 0, "fx": [], "fy": [], "keys": set(), "mob_keys": set()})
    files = list((CORPUS / "labels").glob("*/labels/*.json")) + list((CORPUS / "labels").glob("*/labels.json"))
    for p in files:
        cap = p.parts[-3] if p.parent.name == "labels" else p.parts[-2]
        set_ = p.stem if p.parent.name == "labels" else "labels.json(v2 old)"
        d = json.loads(p.read_text(encoding="utf-8"))
        if set_ in ("cams", "patches"):
            a = agg[set_]
            a["caps"].add(cap)
            a["frames"] += len(d)
            a["keys"] |= set(next(iter(d.values())).keys()) if isinstance(next(iter(d.values())), dict) else {"[cx, cy]"}
            continue
        a = agg[set_]
        a["caps"].add(cap)
        for n, fr in (d.get("frames") or {}).items():
            a["frames"] += 1
            a["keys"] |= set(fr.keys())
            for m in fr.get("mobs", []):
                a["mobs"] += 1
                a["mob_keys"] |= set(m.keys())
                a["fx"].append(m["feet"][0]); a["fy"].append(m["feet"][1])
                a["meters"] += "meter" in m
            a["unsure"] += len(fr.get("unsure", [])); a["false"] += len(fr.get("false", []))
            if fr.get("us"):
                a["us"] += 1
                if fr["us"].get("feet"):
                    a["fx"].append(fr["us"]["feet"][0]); a["fy"].append(fr["us"]["feet"][1])
            if isinstance(fr.get("tags"), list) and fr["tags"] and isinstance(fr["tags"][0], dict):
                a["tags"] += len(fr["tags"])
                for t in fr["tags"]:
                    a["fx"].append(t["box"][0]); a["fy"].append(t["box"][1] + t["box"][3])
            if fr.get("drop"):
                a["drops"] += 1
            if fr.get("slots"):
                a["slots"] += 1
    out = {}
    for k, a in sorted(agg.items()):
        fx, fy = a.pop("fx"), a.pop("fy")
        out[k] = {**{x: (sorted(v) if isinstance(v, set) else v) for x, v in a.items()}, "n_caps": len(a["caps"]),
                  "x_range": [min(fx), max(fx)] if fx else None, "y_range": [min(fy), max(fy)] if fy else None,
                  "x_outside_0_1366": sum(not 0 <= x < 1366 for x in fx), "y_ge_700": sum(y >= 700 for y in fy),
                  "points": len(fx)}
    (OUT / "labels.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out.items():
        print(k, {x: y for x, y in v.items() if x != "caps"})


if __name__ == "__main__" and sys.argv[1] == "labels":
    labels()


def vr():
    """Per map of the bank (manifest), the client's view bounds (assets/mcw/maps/<id>/map.json vrBounds; else the
    footholds' extent is not used: None) against a 1366x768 and a 1920x1080 view."""
    mcw = ROOT.parents[2] / "assets" / "mcw" / "maps" if not (ROOT / "assets" / "mcw" / "maps").exists() \
        else ROOT / "assets" / "mcw" / "maps"
    man = [json.loads(l) for l in (CORPUS / "manifest.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    maps = {}
    for m in man:
        if m.get("map") is None:
            continue
        e = maps.setdefault(m["map"], {"name": m["name"], "group": m.get("group"), "minutes": 0.0, "stays": 0})
        e["minutes"] += m.get("minutes") or 0
        e["stays"] += 1
    for mid, e in maps.items():
        p = mcw / str(mid) / "map.json"
        if not p.exists():
            e["vr"] = None
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        b = d.get("vrBounds") or {}
        if "left" in b:
            b = {"VRLeft": b["left"], "VRTop": b["top"], "VRRight": b["right"], "VRBottom": b["bottom"]}
        if all(k in b for k in ("VRLeft", "VRTop", "VRRight", "VRBottom")):
            w, h = b["VRRight"] - b["VRLeft"], b["VRBottom"] - b["VRTop"]
            e.update(vr=[b["VRLeft"], b["VRTop"], b["VRRight"], b["VRBottom"]], vr_w=w, vr_h=h,
                     w_lt_1920=w < 1920, h_lt_1080=h < 1080, w_lt_1366=w < 1366, h_lt_768=h < 768)
        else:
            e["vr"] = None
    (OUT / "vr.json").write_text(json.dumps(maps, indent=1), encoding="utf-8")
    for mid, e in sorted(maps.items(), key=lambda x: x[1].get("vr_w") or 0):
        print(mid, e["name"][:34].ljust(34), e["group"], round(e["minutes"], 1), e.get("vr_w"), e.get("vr_h"),
              "W<1920" if e.get("w_lt_1920") else "", "H<1080" if e.get("h_lt_1080") else "")


if __name__ == "__main__" and sys.argv[1] == "vr":
    vr()
