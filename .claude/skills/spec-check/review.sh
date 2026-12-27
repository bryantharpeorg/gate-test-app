#!/usr/bin/env bash
# Script, then model, then script again. usage: review.sh SPEC.md [BASE] (in the repository; needs claude, python3, git)
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd); spec=$1; base=${2:-origin/main}; out=${OUT:-$(mktemp -d)}
python3 "$here/check_spec.py" facts "$spec" --base "$base" > "$out/facts.json"; code=$?
[ $code = 2 ] || [ ! -s "$out/facts.json" ] && exit 2
if [ $code = 1 ] && [ -z "${ALWAYS_REVIEW:-}" ]; then cat "$out/facts.json"; exit 1; fi
{ echo "Review the spec $spec. The base is $base. The script's list:"; cat "$out/facts.json"; } |
  claude -p --model "${MODEL:-claude-sonnet-5-6}" --output-format json --json-schema "$(cat "$here/review.schema.json")" \
    --append-system-prompt "$(sed '1,/^---$/{/^---$/!d}; 1,/^---$/d' "$here/SKILL.md")" --tools Read,Grep,Glob,Bash \
    --allowedTools 'Read,Grep,Glob,Bash(git log:*),Bash(git show:*),Bash(git diff:*),Bash(git grep:*)' \
    --strict-mcp-config --setting-sources "" --disable-slash-commands --no-session-persistence --max-budget-usd "${BUDGET:-3}" > "$out/model.json"
python3 -c 'import json,sys; json.dump(json.load(open(sys.argv[1]))["structured_output"], open(sys.argv[2],"w"), indent=1, ensure_ascii=False)' "$out/model.json" "$out/review.json" || exit 2
python3 "$here/check_spec.py" verdict "$spec" --base "$base" "$out/review.json" | tee "$out/verdict.json"
