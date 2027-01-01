#!/bin/bash
# Run before a commit. Syntax of every module in src and tools, then names that were never declared (one such name in world.js once stopped the whole page).
# usage: tools/check.sh            ESLINT=/path/to/eslint if it is not on the path
cd "$(dirname "$0")/.." || exit 2; bad=0
while read -r f; do o=$(node --input-type=module --check < "$f" 2>&1) || { echo "SYNTAX $f"; echo "$o" | head -5 | cut -c1-200; bad=1; }; done < <(find src tools -name '*.js' -o -name '*.mjs' -path 'tools/*')
L=${ESLINT:-$(command -v eslint || echo /opt/node22/bin/eslint)}
if [ -x "$L" ]; then "$L" --no-ignore -c tools/eslint.config.mjs 'src/**/*.js' || bad=1; else echo "eslint not found: names were NOT checked"; bad=1; fi
[ $bad = 0 ] && echo "check ok"; exit $bad
