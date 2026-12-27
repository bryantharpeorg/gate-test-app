#!/usr/bin/env bash
# Script, then model, then script again. usage: review.sh SPEC.md [BASE] (in the repository; needs claude, python3, git)
# With OLLAMA_API_KEY set, Ollama Cloud runs the review with Kimi K3.1 Pro; without it, the account Claude Code is signed in to, with
# Sonnet. MODEL picks another model. BUDGET is a rough stop: Claude Code counts Ollama's tokens at its own, much higher prices.
set -uo pipefail
if [ -n "${OLLAMA_API_KEY:-}" ]; then
  MODEL=${MODEL:-kimi-k3.1-pro} BUDGET=${BUDGET:-12}
  export ANTHROPIC_BASE_URL=https://ollama.com ANTHROPIC_AUTH_TOKEN=$OLLAMA_API_KEY ANTHROPIC_API_KEY=""
  export ANTHROPIC_DEFAULT_HAIKU_MODEL=$MODEL CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1; unset OLLAMA_API_KEY
fi
here=$(cd "$(dirname "$0")" && pwd); spec=$1; base=${2:-origin/main}; out=${OUT:-$(mktemp -d)}
python3 "$here/check_spec.py" facts "$spec" --base "$base" > "$out/facts.json"; code=$?
[ $code = 2 ] || [ ! -s "$out/facts.json" ] && exit 2
if [ $code = 1 ] && [ -z "${ALWAYS_REVIEW:-}" ]; then cat "$out/facts.json"; exit 1; fi
{ echo "Review the spec $spec. The base is $base. The script's list:"; cat "$out/facts.json"; } |
  claude -p --model "${MODEL:-claude-sonnet-5-6}" --output-format json --json-schema "$(cat "$here/review.schema.json")" \
    --append-system-prompt "$(sed '1,/^---$/{/^---$/!d}; 1,/^---$/d' "$here/SKILL.md")" --tools Read,Grep,Glob,Bash \
    --allowedTools 'Read,Grep,Glob,Bash(git log:*),Bash(git show:*),Bash(git diff:*),Bash(git grep:*)' \
    --strict-mcp-config --setting-sources "" --disable-slash-commands --no-session-persistence --max-budget-usd "${BUDGET:-3}" > "$out/model.json"
python3 - "$out/model.json" "$out/review.json" <<'END' || exit 2
import json, re, sys
try: answer = json.load(open(sys.argv[1]))
except ValueError: sys.exit("no answer from the model")
review, text = answer.get("structured_output"), answer.get("result") or ""
if review is None and not answer.get("is_error"):    # some models write the review as plain text; check_spec.py checks its form
    try: review = json.loads(re.search(r"\{.*\}", text, re.S)[0])
    except (TypeError, ValueError): pass
if review is None: sys.exit("no review from the model: " + text[:300])
json.dump(review, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
END
python3 "$here/check_spec.py" verdict "$spec" --base "$base" "$out/review.json" | tee "$out/verdict.json"
