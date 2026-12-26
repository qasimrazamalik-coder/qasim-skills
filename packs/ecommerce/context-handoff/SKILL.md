---
name: context-handoff
description: Write a compact HANDOFF.md so the next Claude Code session, another agent (Codex, Cursor, ChatGPT) or a teammate can continue without re-explaining the project. Use when the user says "save where we are", "new session", "hand this off", "context is getting full", before /compact or /clear, or when switching tools.
---

# Context Handoff

The number one pain with coding agents is re-explaining the project every session. This skill writes the state of the work into one short file that any agent can read in seconds.

## When to run
- Before `/compact`, `/clear` or closing the terminal
- When the context window is getting full
- When switching to another tool (Codex, Cursor, ChatGPT, a teammate)
- At the end of a work block, so tomorrow starts fast

## Steps
1. Look at what actually happened in this session: files changed (`git status`, `git diff --stat`), commands run, tests run and their result. Do not invent progress.
2. Write or update `HANDOFF.md` in the project root with exactly these sections, max ~60 lines total:

```markdown
# Handoff · <project> · <date time>

## Goal
One or two sentences: what we are building and for whom.

## Done this session
- <change> (<file>) — verified by <test/command> | not verified

## Current state
- Branch: <name> · last commit: <hash> <message>
- Works: <what was tested and passed>
- Broken / unknown: <honest list>

## Decisions (and why)
- <decision> — <reason>. Do not undo without asking.

## Next steps (in order)
1. <smallest next action, with file path>
2. ...

## Gotchas
- <env var names needed (never values), ports, commands that must run first>

## Start prompt for the next session
> Read HANDOFF.md and CLAUDE.md. Continue with "Next steps" #1. Ask before changing anything listed under "Decisions".
```

3. Never write secrets, tokens or passwords into the file. Name env vars only.
4. If `CLAUDE.md` exists, add one line there: `See HANDOFF.md for the current state of work.` (only once).
5. Tell the user the file is ready and show the "Start prompt" so they can paste it into the next session or another tool.

## Rules
- Facts only. Mark anything you did not verify as "not verified".
- Keep it short. A handoff nobody reads is worse than none.
- Overwrite the previous HANDOFF.md, but keep its "Decisions" section and merge new decisions into it.

---
Free skill by [Genzlabs](https://genzlabs.de/en/). More pro skills: https://genzlabs.de/en/skills/
