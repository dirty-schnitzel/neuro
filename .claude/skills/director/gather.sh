#!/usr/bin/env bash
# For /director (claude_architecture.md, section 10): every worktree's git facts and the status block of every
# plan that lives there. It only reads, and prints text. A plan's block is printed from its home - the branch
# its own "Home" line names; the copies other branches carry are listed in one line each.
#   bash .claude/skills/director/gather.sh
set -u
git fetch origin --quiet 2>/dev/null || echo "(git fetch failed: the numbers against origin may be old)"
echo "Gathered $(date '+%Y-%m-%d %H:%M'). HANDOFF.md on origin/dev: $(git show origin/dev:HANDOFF.md 2>/dev/null | wc -l | tr -d ' ') lines, $(git show origin/dev:HANDOFF.md 2>/dev/null | wc -c | tr -d ' ') bytes (limits: 150 lines, 15,000), last changed $(git log -1 --format='%ad' --date=format:'%m-%d %H:%M' origin/dev -- HANDOFF.md 2>/dev/null)."

declare -A has_block printed any_copy
no_block=""

block_of() { sed -n '/^<!-- status/,/^<!-- \/status/p' "$1"; }

show_block() {  # $1 worktree, $2 plan file name, $3 note
  local wt="$1" name="$2" block chars planc since own
  block=$(block_of "$wt/$name")
  chars=$(printf '%s' "$block" | wc -c | tr -d ' ')
  planc=$(git -C "$wt" log -1 --format='%h' -- "$name" 2>/dev/null)
  since=$(git -C "$wt" rev-list --count "${planc:-HEAD}..HEAD" 2>/dev/null)
  own=$(git -C "$wt" status --porcelain -- "$name" 2>/dev/null | wc -l | tr -d ' ')
  echo
  echo "### $name$3"
  echo "(the block: $chars bytes, limit 2,000 | the plan file: $(wc -c < "$wt/$name" | tr -d ' ') bytes, last committed $(git -C "$wt" log -1 --format='%ad' --date=format:'%m-%d %H:%M' -- "$name" 2>/dev/null) | commits in this worktree since then: ${since:-?} | the plan file has uncommitted edits: $([ "$own" = 0 ] && echo no || echo YES))"
  printf '%s\n' "$block"
  printed[$name]=1
}

while read -r wt; do
  [ -d "$wt" ] || continue
  br=$(git -C "$wt" rev-parse --abbrev-ref HEAD 2>/dev/null)
  dirty=$(git -C "$wt" status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  last=$(git -C "$wt" log -1 --format='%h %ad %s' --date=format:'%m-%d %H:%M' 2>/dev/null | cut -c1-120)
  if git -C "$wt" rev-parse --verify --quiet "origin/$br" >/dev/null 2>&1; then
    unpushed=$(git -C "$wt" rev-list --count "origin/$br..HEAD" 2>/dev/null)
  else
    unpushed="the branch is not on origin"
  fi
  ahead=$(git -C "$wt" rev-list --count "origin/dev..HEAD" 2>/dev/null)
  behind=$(git -C "$wt" rev-list --count "HEAD..origin/dev" 2>/dev/null)
  echo
  echo "## worktree \`$br\`  ($wt)"
  echo "uncommitted files: $dirty | unpushed commits: $unpushed | against origin/dev: ${ahead:-?} ahead, ${behind:-?} behind"
  echo "last commit: $last"
  copies=""
  for p in "$wt"/PLAN-*.md; do
    [ -f "$p" ] || continue
    name=$(basename "$p")
    block=$(block_of "$p")
    if [ -z "$block" ]; then
      case " $no_block " in *" $name "*) ;; *) no_block="$no_block $name" ;; esac
      continue
    fi
    has_block[$name]=1
    any_copy[$name]="$wt"
    home=$(printf '%s\n' "$block" | grep -m1 -i '^- \*\*Home:\*\*' | grep -o '`[^`]*`' | head -1 | tr -d '`')
    if [ "$home" = "$br" ]; then
      show_block "$wt" "$name" ""
    else
      copies="$copies $name(home: ${home:-not named})"
    fi
  done
  [ -n "$copies" ] && echo "copies of plans that live elsewhere:$copies"
done < <(git worktree list --porcelain | sed -n 's/^worktree //p')

for name in "${!has_block[@]}"; do
  [ -n "${printed[$name]:-}" ] && continue
  echo
  echo "## $name: its Home names no worktree that exists - the copy in ${any_copy[$name]}:"
  show_block "${any_copy[$name]}" "$name" "  (HOME NOT FOUND)"
done

echo
echo "## Plan files with no status block in any worktree (finished plans need none)"
out=""
for name in $no_block; do [ -z "${has_block[$name]:-}" ] && out="$out $name"; done
echo "${out:- none}"
exit 0
