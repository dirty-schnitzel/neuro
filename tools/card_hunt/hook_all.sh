#!/usr/bin/env bash
# The three arrangements of hook_bot.py, each with its injector (hook_inject.py), then hook_read.py over them.
#   bash tools/card_hunt/hook_all.sh [A] [B] [C]       (from the repo root; outputs in F:\dev\maple-corpus\work\card-hunt-plan\hook\)
P=/c/Users/Yoav/dev/neuro/.venv/Scripts/python.exe
H=F:/dev/maple-corpus/work/card-hunt-plan/hook
pair() {   # DIR BOTARGS... -- INJECTARGS...
  local O=$1; shift
  local bot=() inj=()
  while [ "$1" != "--" ]; do bot+=("$1"); shift; done; shift
  inj=("$@")
  mkdir -p "$O"; rm -f "$O/ready" "$O/done" "$O/looking"
  $P tools/card_hunt/hook_inject.py "$O/inject.json" --stop-file "$O/done" "${inj[@]}" > "$O/inject.log" 2>&1 &
  local ip=$!
  $P tools/card_hunt/hook_bot.py "${bot[@]}" "$O" > "$O/bot.log" 2>&1
  wait $ip
}
for x in "$@"; do
  case $x in
    A) pair $H/A idle --seconds 260 -- --wait-file $H/A/ready --blocks 3:185,10:62 ;;
    B) pair $H/B loop --look 470 -- --wait-file $H/B/looking --blocks 0:30,3:45,10:30 --cycles 4 ;;
    C) for k in 1 2 3 4 5; do pair $H/C$k loop --look 15 -- --wait-file $H/C$k/ready --blocks 10:300 --seed $k; done ;;
  esac
done
