"""Move a closed step's report out of its plan, word for word (claude_architecture.md, section 10).

A plan file holds the plan (the design, the steps, the gates, the prompts: true for the plan's whole life) and the
step reports (needed in full only while their step is open). When the user closes a step, its report goes to
`docs/plans/<topic>/<step>.md` and the plan keeps one stub line, under which the plan manager writes the gate's
row, the decisions that bind later steps, and nothing else.

    python tools/claude/file_step.py PLAN-utility.md --from "## Step 1 (2026-12-10" \
        --to docs/plans/utility/step-1.md --title "Step 1" [--dry-run]
    python tools/claude/file_step.py PLAN-utility.md --from "**2a, the backward moving" \
        --until "**2b-2** = the by-eye loop" --to docs/plans/utility/step-2a.md --title "Step 2a"
    python tools/claude/file_step.py --verify docs/plans/utility/step-2a.md

--from / --until: a line number (1-based), or the text a line opens with - it must open exactly one line.
--until is the first line that STAYS. Without it, a range that starts at a heading ends at the next heading of
the same or a higher level ('#' lines inside a code block are not headings); any other start needs --until.

What it guarantees: the bytes moved are the bytes written (their sha256 is in the report's header and in the
stub; --verify checks it later); every other byte of the plan stays, the mixed line endings included; an
existing report is never overwritten; a range that is not exactly one refuses and writes nothing. It works on
bytes and never decodes the moved text. Run it on the branch that holds the plan's live copy, while no executor
is writing to the plan; start with --dry-run and read the first and last line it prints.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import os
import re
import sys
from pathlib import Path

MARK = b"<!-- moved text below, word for word -->\n"
_HEADING = re.compile(rb"^(#{1,6})\s")
_FENCE = re.compile(rb"^\s{0,3}(```|~~~)")


class FilingError(Exception):
    pass


def _text(line: bytes) -> str:
    return line.decode("utf-8", errors="replace").rstrip("\r\n")


def _headings(lines: list[bytes]) -> dict[int, int]:
    """{line index: level} of the real headings - a '#' line inside a code block is not one."""
    out, fenced = {}, False
    for i, line in enumerate(lines):
        if _FENCE.match(line):
            fenced = not fenced
        elif not fenced and (m := _HEADING.match(line)):
            out[i] = len(m.group(1))
    return out


def _find(lines: list[bytes], spec: str, what: str) -> int:
    if spec.isdigit():
        if not 1 <= int(spec) <= len(lines) + 1:
            raise FilingError(f"{what} {spec}: the file has {len(lines)} lines")
        return int(spec) - 1
    key = spec.encode("utf-8")
    hits = [i for i, line in enumerate(lines) if line.startswith(key)]
    if not hits:
        raise FilingError(f"{what} {spec!r}: no line opens with it")
    if len(hits) > 1:
        raise FilingError(f"{what} {spec!r}: {len(hits)} lines open with it (lines "
                          f"{', '.join(str(i + 1) for i in hits[:8])}) - give more of the line, or its number")
    return hits[0]


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".filing-tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def file_step(plan, start: str, until: str | None, target, title: str, *, today: str | None = None,
              dry_run: bool = False) -> dict:
    plan, target = Path(plan), Path(target)
    today = today or datetime.date.today().isoformat()
    raw = plan.read_bytes()
    lines = raw.splitlines(keepends=True)
    a = _find(lines, start, "--from")
    heads = _headings(lines)
    if until is not None:
        b = _find(lines, until, "--until")
    elif a in heads:
        b = next((i for i in sorted(heads) if i > a and heads[i] <= heads[a]), len(lines))
    else:
        raise FilingError("--from is not a heading: name the first line that stays with --until")
    if b <= a:
        raise FilingError(f"--until (line {b + 1}) is not after --from (line {a + 1}): it comes before or at it")
    if target.exists():
        raise FilingError(f"{target} exists: a filed report is never overwritten")

    moved = b"".join(lines[a:b])
    sha = hashlib.sha256(moved).hexdigest()
    eol = "\r\n" if lines[a].endswith(b"\r\n") else "\n"
    try:
        shown = target.resolve().relative_to(plan.resolve().parent).as_posix()
    except ValueError:
        shown = target.as_posix()
    note = f"moved word for word to `{shown}` ({b - a} lines, sha256 {sha[:12]})."
    if a in heads:      # the heading stays where every other file cites it
        stub = lines[a] + f"Filed {today}: {note}{eol}{eol}".encode("utf-8")
    else:
        stub = f"**{title} - filed {today}:** {note}{eol}".encode("utf-8")
    new_plan = b"".join(lines[:a]) + stub + b"".join(lines[b:])
    header = (f"# {plan.stem}: {title}\n\n"
              f"Moved word for word from `{plan.name}` (lines {a + 1}-{b} of it) on {today}. Not edited after "
              f"the move: `python tools/claude/file_step.py --verify` on this file checks it.\n\n"
              f"sha256: {sha}\n\n").encode("utf-8") + MARK
    result = {"lines": b - a, "bytes": len(moved), "sha256": sha, "from_line": a + 1, "until_line": b + 1,
              "first": _text(lines[a]), "last": _text(lines[b - 1]),
              "stays": _text(lines[b]) if b < len(lines) else "(the end of the file)",
              "plan_bytes": (len(raw), len(new_plan)), "target": str(target)}
    if dry_run:
        return result
    _write(target, header + moved)          # the report first: if the plan's write fails, nothing is lost
    if not verify(target):
        raise FilingError(f"{target} does not verify after the write: the plan was left as it was")
    _write(plan, new_plan)
    return result


def verify(target) -> bool:
    """True when the report's moved text still has the sha256 its header names."""
    head, sep, body = Path(target).read_bytes().partition(MARK)
    m = re.search(rb"^sha256: ([0-9a-f]{64})\s*$", head, re.M)
    return bool(sep and m and hashlib.sha256(body).hexdigest() == m.group(1).decode())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan", nargs="?")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--until")
    ap.add_argument("--to")
    ap.add_argument("--title")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify", metavar="REPORT")
    args = ap.parse_args(argv)
    if args.verify:
        ok = verify(args.verify)
        print(f"{args.verify}: {'word for word, as moved' if ok else 'CHANGED since the move (or no header)'}")
        return 0 if ok else 1
    if not (args.plan and args.start and args.to and args.title):
        ap.error("a move needs the plan, --from, --to and --title")
    try:
        r = file_step(args.plan, args.start, args.until, args.to, args.title, dry_run=args.dry_run)
    except FilingError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(f"{'WOULD MOVE' if args.dry_run else 'moved'} lines {r['from_line']}-{r['until_line'] - 1} "
          f"({r['lines']} lines, {r['bytes']:,} bytes, sha256 {r['sha256'][:12]}) -> {r['target']}")
    print(f"  first moved: {r['first'][:110]}")
    print(f"  last moved:  {r['last'][:110]}")
    print(f"  stays next:  {r['stays'][:110]}")
    print(f"  the plan: {r['plan_bytes'][0]:,} -> {r['plan_bytes'][1]:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
