#!/bin/bash
# PreToolUse hook for Edit/Write. Files on the CLAUDE.md stop list (app.json, AppSourceCop.json,
# rulesets) need the user's yes: this asks for permission instead of letting the edit run silently.

path=$(jq -r '.tool_input.file_path // empty')
[ -z "$path" ] && exit 0

case "$(basename "$path")" in
  app.json|AppSourceCop.json|*.ruleset.json)
    reason="$(basename "$path") is on the CLAUDE.md stop list (app.json changes, AppSourceCop.json, rulesets). Approve only if you asked for this change."
    jq -n --arg r "$reason" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"ask",permissionDecisionReason:$r}}'
    ;;
esac
exit 0
