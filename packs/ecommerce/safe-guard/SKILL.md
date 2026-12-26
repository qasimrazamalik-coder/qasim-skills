---
name: safe-guard
description: Install a Claude Code PreToolUse hook that blocks destructive commands (rm -rf on wide paths, DROP/TRUNCATE, git push --force to main, git reset --hard, firebase/terraform destroy, deleting .env) unless the user confirms, and checks a fresh backup exists before database changes. Use when the user asks to make Claude Code safer, after an agent deleted something, or before letting an agent run unattended.
---

# Safe Guard

Agents occasionally run a destructive command with full confidence. This skill adds a small, readable safety net using Claude Code hooks. It never weakens existing settings.

## What it blocks (asks for confirmation)
- `rm -rf` / `rm -r` on `/`, `~`, `..`, `*`, the project root, or any path outside the project
- SQL: `DROP DATABASE`, `DROP TABLE`, `TRUNCATE`, `DELETE FROM` without `WHERE`
- `git push --force` / `-f` to `main` or `master`, `git reset --hard`, `git clean -fdx`, `git branch -D main`
- `firebase firestore:delete --all-collections`, `terraform destroy`, `gcloud ... delete`, `kubectl delete namespace`
- Deleting or overwriting `.env*`, `*.pem`, `serviceAccount*.json`
- `chmod -R 777`, `curl ... | sh` from unknown hosts

## Steps
1. Copy `hooks/safe_guard.py` and `hooks/test_safe_guard.py` from this skill folder to `.claude/hooks/` in the project (they are ready and tested: 17 must-catch, 10 harmless commands). Only write your own if they are missing. The script works like this:
   - Read the hook JSON from stdin, take `tool_input.command`.
   - Match it against the patterns above (case-insensitive, also inside `&&`, `;`, `|` chains).
   - On a match, print this JSON to stdout and exit 0, so Claude Code asks the user:
     `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "safe-guard: DROP TABLE detected. Make sure a backup exists."}}`
   - Otherwise exit 0 and let the command run.
   - Keep the script dependency-free (Python stdlib only) and under 120 lines.
2. Register it in `.claude/settings.json` under `hooks.PreToolUse` with matcher `Bash`. Merge with existing hooks, never replace them. Show the diff before saving.
3. Add `.claude/hooks/test_safe_guard.py` with at least 15 test commands (8 that must be caught, 7 harmless ones like `rm -rf node_modules`, `git push`, `DELETE FROM t WHERE id=1`) and run it. Report the result.
4. Tell the user how to turn it off (remove the hook entry) and that it is a safety net, not a sandbox.

## Rules
- Ask, never silently deny: the user stays in control.
- No network calls, no logging of command contents to external services.
- Do not touch the user's global settings unless they ask; install per project by default.

---
Free skill by [Genzlabs](https://genzlabs.de/en/). More pro skills: https://genzlabs.de/en/skills/
