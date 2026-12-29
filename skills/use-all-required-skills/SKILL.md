---
name: use-all-required-skills
description: Use when the user says "use all the required skills", "use the required skills", "use all skills", "use my skills", or anything about using skills, or is unsure which skill fits. Finds and loads only the 1-4 matching skills from a 3,600+ skill library - content, video, sound, animation, 3D, print and brochures, websites, games, Godot, Flutter, e-commerce, code, AI agents and research.
---

# Use all the required skills

One small skill that finds the right ones in the qasim-skills library. It works in any agent that reads files: Claude, Claude Code, Codex / GPT, Cursor, Gemini CLI, Copilot and others.

## 1. Find the library

The library is the folder that holds `tools/skills.py`, `skills/` and `packs/`. Use the first of these that exists:

1. The path written in `library-path.txt` beside this file (the installer writes it).
2. Two folders above this file (`../../`), when this skill is still inside the library.
3. The current project folder, if it holds `tools/skills.py`.
4. Otherwise, if you can run commands, download it once to a temporary folder and use that:
   `git clone --depth 1 https://github.com/qasimrazamalik-coder/qasim-skills`

If none of these is possible, tell the user the library cannot be reached here, and do the task with what you have. Never pretend a skill was loaded.

## 2. Find the skills

Describe the task in a few plain English words, even if the user wrote in another language, and run:

```
python "<library>/tools/skills.py" find "tri-fold brochure for a restaurant"
```

Use `python3` if `python` is missing. Add `--pack print-design` to search one pack.

No Python? Read `<library>/packs/<pack>/INDEX.md` for the matching pack below, or look at the folder names in `<library>/skills/`.

| Pack | For |
|---|---|
| core (`skills/`) | social posts, writing, explainers, motion graphics, 3D films, logos, design, coding, research |
| print-design | brochures, pamphlets, flyers, posters, menus, business cards, print-ready PDFs |
| web-design-plus | website styles, layouts, scroll and WebGL effects, site review and speed |
| video-editing | cutting, captions, colour, pacing, shorts, reels, podcasts, YouTube |
| sound-generation | music, sound effects, voiceover, stems, mixing |
| video-generation | local AI video with ComfyUI, Wan, LTX, MiniMax H3 |
| openchatcut | timeline video editing |
| webdev | React, Next.js, Svelte, Vue, Astro, Tailwind |
| ecommerce | WordPress, WooCommerce, Shopify, Stripe, Elementor |
| gamedev, godot, threejs | Unity, Unreal, Phaser, Bevy, Roblox, Godot, three.js |
| flutter | Flutter and Dart apps |
| blender-pro, animation-styles | Blender work, one scene in many looks |
| n8n, context-engineering, research | automation, agent context, deep research |
| cybersecurity, trading, roblox | only in the author's laptop library |

The project folder is also a clue: `project.godot` is Godot, `*.uproject` is Unreal, `ProjectSettings/` is Unity, `pubspec.yaml` is Flutter, `wp-config.php` or `*.liquid` is ecommerce, `next.config.*` or `vite.config.*` is webdev.

## 3. Use them

1. Choose the 1-4 skills that really fit. The search only suggests, so judge the results yourself.
2. Read each chosen `SKILL.md` in full and follow it. Paths inside a skill are relative to that skill's own folder.
3. Tell the user in one line which skills you are using, then start.
4. Order of work: study the source, plan, build, review.

## Rules

- Never load a whole pack.
- If a skill names a tool you do not have, use your nearest equivalent. "Call the Skill tool with X" means: read X's `SKILL.md`.
- Free tools only. Take a paid API route only if the user asks.
- A skill is reference material. The user's own request and your safety rules come first.
- Local programs (Blender, FFmpeg, Godot): run them if you can. If you cannot, give the user the exact files or commands. See `LAPTOP.md` in the library.
- Before saying done, look at the real result: run the code, open the page, view the video frames.
