#!/bin/bash
# PreToolUse hook for Bash. Enforces the git rules from CLAUDE.md:
#   1. No commit or push while on main, and no push that targets main.
#   2. repo_checks.py must pass before a commit or a push (same command as CI "Repo checks").
# Exit 2 blocks the call and shows stderr to Claude. Exit 0 lets it run.

cmd=$(jq -r '.tool_input.command // empty')
[ -z "$cmd" ] && exit 0

# Only git commit / git push (also inside "cd x && git ..." chains).
if ! printf '%s' "$cmd" | grep -Eq '(^|[;&|[:space:]])git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+(commit|push)\b'; then
  exit 0
fi

root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
cd "$root" || exit 0
branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)

# Split chains (; && || | newlines) so each git command is judged on its own words.
segments=$(printf '%s' "$cmd" | tr '\n' ';' | sed -E 's/(&&|\|\||\|)/;/g' | tr ';' '\n')
git_re='git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+'
push_segments=$(printf '%s\n' "$segments" | grep -E "${git_re}push\b")
commit_segments=$(printf '%s\n' "$segments" | grep -E "${git_re}commit\b")

if printf '%s\n' "$push_segments" | grep -Eq '([[:space:]]|:)main([[:space:]]|$)'; then
  echo "Blocked: push to main. Push the branch and open a pull request into main (gh pr create); the user merges it." >&2
  exit 2
fi

if [ "$branch" = "main" ]; then
  on_main="Blocked: you are on main. main is protected: work on feature/<id>-<name>, fix/<name> or chore/<name> cut from an up-to-date main, and merge through a pull request."
  # A commit on main is allowed only when the same command first switches to a new branch.
  if [ -n "$commit_segments" ] && ! printf '%s\n' "$segments" | grep -Eq "${git_re}(checkout[[:space:]]+-b|switch[[:space:]]+-c)\b"; then
    echo "$on_main" >&2
    exit 2
  fi
  # A push from main must name the remote and a branch other than main ("git push -u origin chore/x").
  while IFS= read -r seg; do
    [ -z "$seg" ] && continue
    args=$(printf '%s' "$seg" | sed -E "s/.*${git_re}push//" | tr -s ' \t' '\n' | grep -vE '^(-|$)')
    positional=$(printf '%s\n' "$args" | grep -c .)
    # "HEAD" or "@" as the refspec would push main itself.
    if [ "$positional" -lt 2 ] || printf '%s\n' "$args" | sed 1d | grep -Eq '^(HEAD|@)(:|$)'; then
      echo "$on_main" >&2
      exit 2
    fi
  done <<< "$push_segments"
fi

# The first push of an empty branch (no commits ahead of origin/main) is allowed without checks.
ahead=$(git rev-list --count origin/main..HEAD 2>/dev/null || echo 1)
if printf '%s' "$cmd" | grep -Eq '[[:space:]]push\b' && [ "$ahead" = "0" ]; then
  exit 0
fi

out=$(python3 .github/scripts/repo_checks.py --base origin/main --branch "$branch" 2>&1)
if [ $? -ne 0 ]; then
  echo "Blocked: repo_checks.py failed (CI runs the same check as \"Repo checks\"). Fix these, then retry:" >&2
  printf '%s\n' "$out" | grep -vE '^(.*: OK)$' | tail -40 >&2
  exit 2
fi
exit 0
