---
name: use-all-required-skills
description: Use when the user says "use all the required skills", "use all skills", "use required skills", or anything about using skills, or is unsure which skill fits. Reads the task (and the project) and loads only the 1-4 skills that match across content, video, animation, 3D, games, Godot, Flutter, web, e-commerce (WordPress/WooCommerce/Shopify/Stripe), design, code, AI agents, research, security and trading - opening a domain pack only when the task needs it.
---

# Use all the required skills — the intelligent skill caller

Works in **any agent that reads SKILL.md**: Claude, Claude Code, Codex / GPT, Cursor, Gemini CLI, Copilot, Cline, Windsurf, DeepSeek-driven agents, and more. Nothing to convert.

## How to route

1. **Read the task and detect the stack.** Use what the user said plus signals in the project folder:
   - `project.godot` / `.gd` files → **godot** pack
   - `*.uproject` → Unreal (**gamedev**); `ProjectSettings/` or `.unity` → Unity (**gamedev**); `package.json` with phaser/babylon/three/pixi, or a web game → **gamedev** / **webdev**
   - `pubspec.yaml` / `.dart` → **flutter** pack
   - `wp-config.php`, `style.css` with a WordPress header, `woocommerce`, a Shopify theme (`*.liquid`, `config/settings_schema.json`), or Stripe integration → **ecommerce** pack
   - `next.config.*`, `svelte.config.*`, `vite.config.*`, `astro.config.*`, `tailwind.config.*`, React/Vue project → **webdev** pack
   - no engine/stack → pick by topic (content, video, 3D, design, research, security, trading).
2. **Pick ONLY the 1-4 skills that fit. Name them in one line, then start. Never load everything.**
3. Order of work: study the source → plan → build → review.
4. Say it back the user's way: if they describe the result, describe what they'll see; if they talk engine/code, be precise.

## Domain packs (opt-in — never loaded by default)

Read the pack's `INDEX.md` first, then open ONLY the one skill you need. In the shared repo the packs are in the `packs/` folder beside this one; on the author's laptop they are under `packs/` of the cloned repo (or `E:/ClaudeStudio/ai-skills-bundle/packs/`).

- **print-design** → `packs/print-design/INDEX.md` — brochures, pamphlets, flyers, posters, menus, business cards, print-ready PDFs
- **web-design-plus** → `packs/web-design-plus/INDEX.md` — distinctive website styles, layouts, scroll and WebGL effects, site review and speed
- **video-editing** → `packs/video-editing/INDEX.md` — cutting, captions, colour, pacing, shorts, reels, podcasts, YouTube
- **ecommerce** → `packs/ecommerce/INDEX.md` — WordPress, WooCommerce, Shopify, Stripe, Elementor, ACF, Liquid, storefront, web platforms
- **gamedev** → `packs/gamedev/INDEX.md` — Unity, Unreal, Phaser, Bevy, three.js, Roblox + design/art/audio/ship; includes the multi-engine game router
- **godot** → `packs/godot/INDEX.md` — Godot engine & GDScript
- **flutter** → `packs/flutter/INDEX.md` — Flutter / Dart apps
- **webdev** → `packs/webdev/INDEX.md` — React, Next.js, Svelte, Vue, Astro, Tailwind, WebGL
- **context-engineering** → `packs/context-engineering/INDEX.md`
- **openchatcut** → `packs/openchatcut/INDEX.md` — timeline video editing
- **blender-pro** → `packs/blender-pro/INDEX.md`
- **threejs** → `packs/threejs/INDEX.md`
- **n8n** → `packs/n8n/INDEX.md`
- **animation-styles** → `packs/animation-styles/INDEX.md`
- **research** → `packs/research/INDEX.md`
- **cybersecurity** / **trading** / **roblox** → laptop bundle only (not in the public repo).

## Rules

5. **Describe-your-goal, not skill names.** For a game, the gamedev router detects the engine and loads the matching engine + task skills; for a store, the ecommerce pack covers the platform. The user never has to name a skill.
6. Local programs (Blender, FFmpeg, Godot, REA): in Claude Code / Codex run normally; in a Claude chat run them through the desktop tools. See `../../LAPTOP.md`.
7. Free tools only. Don't take a skill's paid-API route unless the user asks; many skills work without their optional keys.
8. Before saying done, look at the real result: run the code, open the page, play the scene, view video frames.
9. Token discipline: point at exact files; read one pack's INDEX, then one skill — never a whole pack.
