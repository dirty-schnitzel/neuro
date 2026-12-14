"""M3 of PLAN-wide-view: grep both trees for frame-size assumptions (read only).

Runs `git grep` on HEAD (dev) and on origin/utility-build for literal size constants and
screen-geometry words, and writes every hit (tree, file, line, pattern, text) to
F:/dev/maple-corpus/work/wide-view-plan/m3/grep_hits.json, plus per-file counts to stdout.
The utility-build hits are only the files that differ from dev (git diff --name-only).

    .venv\\Scripts\\python.exe tools\\wide\\m3_grep.py
"""
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path("F:/dev/maple-corpus/work/wide-view-plan/m3")
PATHS = ["neuro", "tools", "tests", ".claude/rules", "docs/state_model.md", "docs/game_rules.md"]
PATTERNS = {
    "size_lit": r"\b(1366|768|683|384|1365|767|1367|769)\b",
    "play_h": r"\b(700|699|698|701|690|630|468)\b",
    "alias": r"\b(PLAY_H|HOFF|SCREEN_W|SCREEN_H|SW|SH|FRAME_W|FRAME_H|VIEW_W|VIEW_H|NATIVE)\b",
    "shape": r"shape\[[01]\]|shape\[:2\]",
    "edge": r"(on_screen|onscreen|off_screen|in_view|edge_px|EDGE|edge_margin|view_margin|screen_edge|at_edge|_edge\b)",
    "cam": r"\b(cam_x|cam_y|camera|cam\.|scr_to_map|map_to_scr|to_screen|to_map)\b",
}


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def grep(tree, pat, paths):
    args = ["grep", "-nE", pat]
    if tree != "HEAD":
        args.append(tree)
    out = git(*args, "--", *paths)
    hits = []
    for line in out.splitlines():
        if tree != "HEAD" and line.startswith(tree + ":"):
            line = line[len(tree) + 1:]
        m = re.match(r"([^:]+):(\d+):(.*)", line)
        if m:
            hits.append((m.group(1), int(m.group(2)), m.group(3).strip()[:200]))
    return hits


def main():
    ub = "origin/utility-build"
    changed = [p for p in git("diff", "--name-only", "HEAD", ub, "--", *PATHS).splitlines() if p]
    rows = []
    for name, pat in PATTERNS.items():
        for f, ln, txt in grep("HEAD", pat, PATHS):
            rows.append(dict(tree="dev", file=f, line=ln, pattern=name, text=txt))
        if changed:
            for f, ln, txt in grep(ub, pat, changed):
                rows.append(dict(tree="utility-build", file=f, line=ln, pattern=name, text=txt))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "grep_hits.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    per = defaultdict(Counter)
    for r in rows:
        per[(r["tree"], r["file"])][r["pattern"]] += 1
    for (t, f), c in sorted(per.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"{t:13s} {f:60s} " + " ".join(f"{k}={v}" for k, v in sorted(c.items())))
    print(len(rows), "hits;", len(changed), "files differ on utility-build")


if __name__ == "__main__":
    main()
