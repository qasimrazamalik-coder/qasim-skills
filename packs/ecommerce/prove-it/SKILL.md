---
name: prove-it
description: Before saying a task is done, prove it - run the build, tests, type check and a real check of the changed feature, and report evidence instead of claims. Use when the user says "is it really done", "prove it", "verify", "it said done but it doesn't work", or at the end of any coding task.
---

# Prove It

"Done!" from an agent often means "I wrote code". This skill turns every finish into evidence the user can trust.

## Steps
1. **List the claims.** Write down what the task promised (from the user's request), one line each. Example: "Login with Google works", "Price is calculated on the server".
2. **Find the checks.** Detect what the project has: `package.json` scripts (build, test, lint, typecheck), `pytest`, `go test`, `flutter test`, `xcodebuild test`, Firebase emulators, a dev server.
3. **Run them for real.** Build, type check, lint, tests. Paste the last lines of each output. If a check is missing, say so instead of skipping silently.
4. **Check each claim directly.** For every claim, do the most direct check possible:
   - API: call the endpoint (curl against the dev server) and show status and body
   - UI: start the dev server and load the page (or a headless screenshot if available)
   - Data rules: run an emulator or rules test that should be denied and one that should pass
   - Bug fix: reproduce the original bug first, then show it is gone
5. **Report with a table:**

| Claim | Check | Result |
|---|---|---|
| Login with Google works | curl /api/auth/google → 302 to accounts.google.com | ✅ |
| Price calculated on server | rules test: client sets price → denied | ✅ |
| Mobile layout | not checked: no browser available | ❓ |

6. If anything is ❌ or ❓, the task is **not done**. Fix what you can and run the checks again, or tell the user exactly what they need to check by hand.

## Rules
- Never write "should work". Either it was checked, or it was not.
- Never edit tests to make them pass unless the user agrees the test was wrong.
- Keep the report short: the table plus the last lines of failing output.

---
Free skill by [Genzlabs](https://genzlabs.de/en/). More pro skills: https://genzlabs.de/en/skills/
