#!/bin/bash
# Render + upload the given games to Cloudinary, then verify. Only after every
# overview has been looked at. Setting quickRules on prod is a separate step.
#   bash scripts/quick_rules/publish.sh contour frantic
Q="$(dirname "$0")"
for g in "$@"; do
  # drop GIFs of slides that no longer exist, so the count is never stale
  rm -f "$Q/out/$g/${g}_"[0-9]*.gif
  /usr/bin/python3 "$Q/${g}_quick_rules.py" --upload > "$Q/out/$g/publish.log" 2>&1 || echo "FAILED $g: $(tail -1 "$Q/out/$g/publish.log")" &
  while [ "$(jobs -r | wc -l)" -ge 4 ]; do sleep 1; done
done
wait
sleep 5
/usr/bin/python3 "$Q/publish_check.py" "$@"
# the slides now match the game as it is: record that, so qr_drift.py check can tell
# later when the game (rules, logic, decks, art, banner) moves on without them
/usr/bin/python3 "$Q/qr_drift.py" snapshot "$@"
