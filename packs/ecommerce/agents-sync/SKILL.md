---
name: agents-sync
description: Keep one source of truth for agent instructions and sync it to CLAUDE.md, AGENTS.md (Codex), .cursor/rules, .github/copilot-instructions.md and GEMINI.md. Use when the user works with more than one AI coding tool, says "my rules are out of sync", "set up AGENTS.md", or edits project instructions.
---

# Agents Sync

Teams and solo builders who use several coding agents keep duplicate instruction files that drift apart. This skill makes one file the source and generates the others from it.

## Setup (first run)
1. Find every existing instruction file: `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/*.mdc`, `.github/copilot-instructions.md`, `.windsurfrules`.
2. Read them all and merge into `AI_RULES.md` at the project root:
   - Keep every rule that appears in any file.
   - If two files contradict each other, list the conflict and ask the user which one wins. Do not pick silently.
   - Tool-specific lines (for example Claude slash commands) go into a section `## Only for <tool>`.
3. Show the user the merged `AI_RULES.md` and wait for an OK before writing the targets.

## Sync (every run)
Generate each target from `AI_RULES.md`:

| Target | Content |
|---|---|
| `CLAUDE.md` | shared rules + "Only for Claude Code" section |
| `AGENTS.md` | shared rules + "Only for Codex" section |
| `GEMINI.md` | shared rules + "Only for Gemini" section |
| `.cursor/rules/project.mdc` | frontmatter `alwaysApply: true`, shared rules + Cursor section |
| `.github/copilot-instructions.md` | shared rules + Copilot section |

Put this header at the top of every generated file:
`<!-- Generated from AI_RULES.md by agents-sync. Edit AI_RULES.md, not this file. -->`

Only create targets for tools the project actually uses (ask once, remember the answer in `AI_RULES.md` under `## Targets`).

## Drift check
If a generated file was edited by hand (its content differs from what sync would produce), show the diff and ask whether to pull that change back into `AI_RULES.md` before overwriting.

## Optional: keep it automatic
Offer to add a git pre-commit hook that fails when `AI_RULES.md` changed but the targets were not regenerated. Only add it if the user says yes.

---
Free skill by [Genzlabs](https://genzlabs.de/en/). More pro skills: https://genzlabs.de/en/skills/
