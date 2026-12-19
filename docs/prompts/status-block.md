# Bring a running plan under the status block (for its manager session)

Paste into each plan manager session that was started before 2026-12-19:
"Run `git fetch origin`, then follow `git show origin/dev:docs/prompts/status-block.md`."

You are this plan's manager, and you stay it. The layout around you changed on 2026-12-19
(`git show origin/dev:claude_architecture.md`, section 10): every running plan now opens with a short status
block that you keep true, a new session - the director - reads all the blocks and reports to the user across
the plans, and a closed step's report leaves the plan. Nothing of your plan's content changes.

## Now, in this turn
1. Read your role as it is written down now: `git show origin/dev:.claude/skills/manager/SKILL.md` - above all
   "The status block: yours to keep true" and "Closing a step".
2. **Write the status block** at the top of the plan's live copy, right under its title line, in exactly the
   shape the skill gives. Fill it from what you know - that knowledge is the reason you write it and not
   somebody else. Under 2,000 characters; every field one line; "nothing" / "nobody" written out.
3. **Write `## Decisions in force`** right under the block: one line for each decision of the steps closed so
   far that binds a later step or another plan - the decision, the date, the user's words when short, the
   section it comes from. Leave out what only explains how a closed step went.
4. Show both to the user. On their OK, commit the plan file alone
   (`git commit -m "<subject>" -- <the plan file>`) and push. Do not `git add -A`: an executor may have
   uncommitted work in the same worktree.

An older status paragraph, or a manager's prompt written into the plan, now says what the block or the skill
says. Shorten it only as "Taking anything else out of the plan" in the skill says: what binds is recorded
first, the text is moved word for word, and the cut is its own commit after the block's.

## From now on
- Rewrite the block in place whenever one of its lines stops being true, and commit it at once.
- **Do not write HANDOFF.md any more.** The director writes the plan's row from your block. What another plan
  must know goes on your "Touches other plans" or "Blocked by" line.
- When the user closes a step: "Closing a step" in the skill.

## Later, on the user's word: the reports of the steps already closed
Only while no executor is writing to the plan. `tools/claude/file_step.py` reaches your branch with its next
merge of `dev`; before that, `git show origin/dev:tools/claude/file_step.py` into your scratch folder and run it
from there (it needs only Python's own library). One closed step at a time, `--dry-run` first: read the first
and the last line it prints and the line that stays, then the move, then the gate's row under the stub. Where a
big section has no headings (PLAN-utility's "Steps 2a-2c" marks its parts with bold lead-ins), give `--from` and
`--until` as the text those lines open with.

Delete this file when every running plan has its block (it stays in git).
