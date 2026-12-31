"""tools/claude/file_step.py: a closed step's report leaves its plan word for word (claude_architecture.md,
section 10). The plan keeps one stub line; every other byte of it - the mixed line endings included - stays."""
import hashlib
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("file_step", ROOT / "tools" / "claude" / "file_step.py")
fs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fs)

# Mixed endings on purpose: this repo's plans hold CRLF and LF in one file.
PLAN = (b"# PLAN-x\r\n"
        b"\r\n"
        b"## Steps\n"
        b"the list\n"
        b"\n"
        b"## Step 1 (closed): DONE\r\n"
        b"measured 419 / 443 / 310 \xe2\x80\x94 as built\r\n"
        b"```\n"
        b"# a comment inside a code block, not a heading\n"
        b"## neither is this\n"
        b"```\n"
        b"### 1a, a part\n"
        b"**For the user:** (1) accept?\r\n"
        b"**Answered (the user):** yes\n"
        b"\n"
        b"## Step 2: open\n"
        b"**2a, the first part** - text\n"
        b"more of 2a\r\n"
        b"**2b, the second part** - text\n"
        b"## Stop rules\n"
        b"rule 1\n")


def _plan(tmp_path):
    p = tmp_path / "PLAN-x.md"
    p.write_bytes(PLAN)
    return p


def _body(target):
    return target.read_bytes().split(fs.MARK, 1)[1]


def test_a_heading_is_moved_up_to_the_next_heading_of_its_level(tmp_path):
    plan, target = _plan(tmp_path), tmp_path / "docs" / "plans" / "x" / "step-1.md"
    r = fs.file_step(plan, "## Step 1", None, target, "Step 1", today="2026-12-19")
    start, end = PLAN.index(b"## Step 1"), PLAN.index(b"## Step 2")
    moved = PLAN[start:end]
    assert _body(target) == moved                       # word for word, the fenced '#' lines and '### 1a' inside
    assert r["lines"] == moved.count(b"\n") and r["sha256"] == hashlib.sha256(moved).hexdigest()
    new = plan.read_bytes()
    assert new.startswith(PLAN[:start]) and new.endswith(PLAN[end:])     # every other byte stays
    stub = new[len(PLAN[:start]):len(new) - len(PLAN[end:])].decode("utf-8")
    assert stub.startswith("## Step 1 (closed): DONE\r\n")               # the heading stays, with its own ending
    assert "docs/plans/x/step-1.md" in stub and r["sha256"][:12] in stub and "2026-12-19" in stub


def test_a_range_between_two_line_prefixes_is_moved(tmp_path):
    plan, target = _plan(tmp_path), tmp_path / "step-2a.md"
    fs.file_step(plan, "**2a, the first part**", "**2b, the second part**", target, "2a", today="2026-12-19")
    start, end = PLAN.index(b"**2a, the first"), PLAN.index(b"**2b, the second")
    assert _body(target) == PLAN[start:end]
    new = plan.read_bytes()
    assert new.startswith(PLAN[:start]) and new.endswith(PLAN[end:])
    stub = new[len(PLAN[:start]):len(new) - len(PLAN[end:])].decode("utf-8")
    assert stub.startswith("**2a - filed 2026-12-19:**") and stub.endswith("\n") and "step-2a.md" in stub


def test_line_numbers_work_as_the_range(tmp_path):
    plan, target = _plan(tmp_path), tmp_path / "out.md"
    fs.file_step(plan, "17", "19", target, "2a", today="2026-12-19")
    assert _body(target) == b"**2a, the first part** - text\nmore of 2a\r\n"


@pytest.mark.parametrize("start, until, why", [
    ("## Step", None, "3 lines"),                       # "## Steps", "## Step 1" and "## Step 2" open with it
    ("## Step 9", None, "no line"),
    ("**2a, the first part**", None, "--until"),        # not a heading: the end must be named
    ("**2b, the second part**", "**2a, the first part**", "before"),
])
def test_a_range_that_is_not_exactly_one_is_refused_and_nothing_is_written(tmp_path, start, until, why):
    plan, target = _plan(tmp_path), tmp_path / "out.md"
    with pytest.raises(fs.FilingError, match=why):
        fs.file_step(plan, start, until, target, "t", today="2026-12-19")
    assert plan.read_bytes() == PLAN and not target.exists()


def test_an_existing_report_is_never_overwritten(tmp_path):
    plan, target = _plan(tmp_path), tmp_path / "out.md"
    target.write_bytes(b"an earlier report")
    with pytest.raises(fs.FilingError, match="exists"):
        fs.file_step(plan, "## Step 1", None, target, "t", today="2026-12-19")
    assert plan.read_bytes() == PLAN and target.read_bytes() == b"an earlier report"


def test_a_dry_run_writes_nothing(tmp_path):
    plan, target = _plan(tmp_path), tmp_path / "out.md"
    r = fs.file_step(plan, "## Step 1", None, target, "t", today="2026-12-19", dry_run=True)
    assert r["first"].startswith("## Step 1") and r["last"] == "" and r["lines"] == 10
    assert plan.read_bytes() == PLAN and not target.exists()


def test_verify_tells_a_report_that_was_changed_after_the_move(tmp_path):
    plan, target = _plan(tmp_path), tmp_path / "out.md"
    fs.file_step(plan, "## Step 1", None, target, "t", today="2026-12-19")
    assert fs.verify(target)
    target.write_bytes(target.read_bytes().replace(b"419", b"420"))
    assert not fs.verify(target)
