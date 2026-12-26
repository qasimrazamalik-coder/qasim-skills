#!/usr/bin/env python3
"""safe-guard: Claude Code PreToolUse hook. Asks before destructive shell commands.
Stdlib only. Free by Genzlabs (https://genzlabs.de). MIT."""
import json, re, sys

RULES = [
    (r"\brm\s+(-[a-z]*r[a-z]*f?|-[a-z]*f[a-z]*r)[a-z]*\s+(/|~|\.\.|\*|\$HOME|/\S*\s*$)(\s|$)", "rm -rf on a wide path"),
    (r"\brm\s+-[a-z]*r[a-z]*\s+(/|~|\.\.)(\s|/|$)", "recursive delete outside the project"),
    (r"\bdrop\s+(database|schema|table)\b", "DROP statement"),
    (r"\btruncate\s+(table\s+)?\w+", "TRUNCATE statement"),
    (r"\bdelete\s+from\s+[\w.\"`]+\s*(;|$|\"|')", "DELETE without WHERE"),
    (r"\bgit\s+push\b[^;&|]*(\s--force\b|\s-f\b|\s--force-with-lease\b)[^;&|]*\b(main|master)\b", "force push to main"),
    (r"\bgit\s+push\b[^;&|]*\b(main|master)\b[^;&|]*(\s--force\b|\s-f\b)", "force push to main"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard"),
    (r"\bgit\s+clean\s+-[a-z]*f[a-z]*d|\bgit\s+clean\s+-[a-z]*d[a-z]*f", "git clean -fd"),
    (r"\bgit\s+branch\s+-D\s+(main|master)\b", "deleting main branch"),
    (r"\bfirebase\s+firestore:delete\b.*--all-collections", "deleting all Firestore data"),
    (r"\bterraform\s+destroy\b", "terraform destroy"),
    (r"\bgcloud\b.*\bdelete\b", "gcloud delete"),
    (r"\bkubectl\s+delete\s+(namespace|ns)\b", "kubectl delete namespace"),
    (r"\b(rm|mv|truncate|>)\s*[^;&|]*(\.env(\.[\w-]+)?|\.pem|serviceaccount[\w-]*\.json)\b", "touching secrets files"),
    (r"\bchmod\s+-R\s+777\b", "chmod -R 777"),
    (r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?(ba|z)?sh\b", "piping a download into a shell"),
]
SAFE = [r"\brm\s+-rf?\s+(\./)?(node_modules|dist|build|\.next|\.turbo|coverage|__pycache__|\.dart_tool)(/)?(\s|$)"]

def check(cmd: str):
    c = cmd.lower()
    if any(re.search(p, c) for p in SAFE) and not re.search(r"&&|;|\|", c):
        return None
    for pat, why in RULES:
        if re.search(pat, c, re.IGNORECASE | re.MULTILINE):
            return why
    return None

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    why = check(str((data.get("tool_input") or {}).get("command", "")))
    if why:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
              "permissionDecisionReason": f"safe-guard: {why} detected. Check it and make sure a backup exists."}}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
