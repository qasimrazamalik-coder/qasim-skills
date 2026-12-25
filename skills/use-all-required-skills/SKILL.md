---
name: use-all-required-skills
description: Use when the user says "use all the required skills", "use all skills", "use required skills", or anything about using skills, or is unsure which skill fits. Picks the 1-4 skills that match the task across content, video, animation, 3D, games, web, design, code, AI agents, research, security and trading, and opens a domain pack only when the task needs it.
---

# Use all the required skills

Works in Claude, Claude Code and Codex/GPT - any agent that reads SKILL.md files.

1. Classify the task: content / writing / video / animation / 3D / game / web / design / code / agent / research / security / trading.
2. Pick ONLY the 1-4 relevant skills from this `skills/` folder. Name them in one line, then start. Never load everything.
3. Order: study the source -> plan -> build -> review.
4. Big domains are opt-in packs (not loaded by default). On this laptop the packs are at `E:/ClaudeStudio/ai-skills-bundle/packs/` (PACKS_ABS); in the shared plugin they are in the `packs/` folder beside this one. Read the pack INDEX, then open ONLY the one skill you need:
- **blender-pro** -> `packs/blender-pro/INDEX.md`
- **context-engineering** -> `packs/context-engineering/INDEX.md`
- **cybersecurity** -> `packs/cybersecurity/INDEX.md`
- **gamedev** -> `packs/gamedev/INDEX.md`
- **n8n** -> `packs/n8n/INDEX.md`
- **openchatcut** -> `packs/openchatcut/INDEX.md`
- **research** -> `packs/research/INDEX.md`
- **roblox** -> `packs/roblox/INDEX.md`
- **threejs** -> `packs/threejs/INDEX.md`
- **trading** -> `packs/trading/INDEX.md`
5. Running on the user's Windows laptop: skills that need local programs (Blender, FFmpeg, REA, Godot) run there. In a Claude chat, run their commands with the Desktop Commander tools; in Claude Code/Codex run them normally. See `../../LAPTOP.md`.
6. Free tools only. Do not take a skill's paid-API route unless the user asks; several skills work without their optional keys.
7. Before saying done, look at the real result: run the code, open the page, view video frames.
8. Token discipline: point at exact files; do not read a whole pack, only the one skill.
