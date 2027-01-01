<p align="center">
  <img src="assets/banner.svg" alt="qasim-skills" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-7c5cff">
  <img src="https://img.shields.io/badge/core%20skills-169-2de2b6">
  <img src="https://img.shields.io/badge/add--on%20packs-17-4da3ff">
  <img src="https://img.shields.io/badge/skills%20in%20packs-3000%2B-ff8a3d">
  <img src="https://img.shields.io/badge/works%20in-Claude%20%7C%20Codex%20%7C%20Gemini%20%7C%20Ollama-0b1020">
  <img src="https://img.shields.io/badge/cost-%240%20free%20%26%20open--source-2de2b6">
  <img src="https://img.shields.io/badge/PRs-welcome-7c5cff">
</p>

<h3 align="center">One place for every free, open-source Agent Skill — call them all with one sentence.</h3>

<p align="center"><b><code>use all the required skills</code></b> &nbsp;·&nbsp; and the dispatcher picks the 1&ndash;4 that fit your task.</p>

---

## Contents

- [Why](#why)
- [How it works](#how-it-works)
- [⭐ Most important skills](#-most-important-skills)
- [Install](#install)
- [What's inside](#whats-inside)
- [Add-on packs](#add-on-packs)
- [Running skills that need local programs](#running-skills-that-need-local-programs)
- [Credits &amp; licence](#credits--licence)

---

## Why

Agent Skills are scattered across hundreds of GitHub repos. This bundle gathers the best **free, open-source** ones into a single, token-aware library that works the same in **Claude**, **Claude Code** and **Codex / GPT** — anything that reads `SKILL.md` files.

You never have to remember skill names. Say **"use all the required skills"** (or *"use all skills"*, *"use required skills"*) and a small dispatcher reads your task, names the 1&ndash;4 skills that fit, and runs them in order.

## How it works

```
                 you: "use all the required skills — make a 30s explainer"
                                        │
                        ┌───────────────▼───────────────┐
                        │   use-all-required-skills      │   ← the only always-on brain
                        │   (classifies + routes)        │
                        └───────────────┬───────────────┘
            ┌───────────────────────────┼───────────────────────────┐
            ▼                           ▼                           ▼
   skills/  (169 core)          packs/  (opt-in)             LAPTOP programs
   one best skill per need      opened only when the         Blender, FFmpeg, REA…
   always available             task needs that domain       run locally when needed
```

- **`skills/`** &mdash; 169 curated skills, one best per need, always available.
- **`packs/`** &mdash; large domain packs (cybersecurity, gamedev, context-engineering…). **Not** always-on; the dispatcher opens a pack's `INDEX.md` only when that domain comes up, so your sessions stay fast and fit Codex's skill-list budget.

## ⭐ Most important skills

The ones worth knowing by name:

| Skill | What it does |
|---|---|
| **use-all-required-skills** | The dispatcher. Picks and runs the right skills for any task. |
| **linkedin-post-writer** *(+ 11 more)* | Posts, hooks, comments, replies, profile, content plan — in your voice. |
| **humanizer** / **ai-slop-detector** | Strip the AI tells from writing; flag AI-looking copy. |
| **explainer-video** | Vox / Kurzgesagt / 3Blue1Brown-style explainers in pure code. |
| **claude-3d-animator** | 30 3D film styles (cel, claymation, low-poly) in C++ — no Blender. |
| **zach-d-films** / **cinematic-film** | Zack D. Films-style and cinematic shorts from code. |
| **blender-anything** / **blender-kiln** | Real Blender work: photo/video → 3D, modelling, render. |
| **city-3d** | Build any real city in 3D from OpenStreetMap, export to Blender. |
| **ffmpeg-skill** / **video-use** | Cut, caption, resize, edit real footage. |
| **impeccable** / **taste-skill** / **ui-ux-pro-max** | Top-tier UI / design critique and build. |
| **scroll-craft** / **web-design-engineer** | Premium scroll-driven and production web design. |
| **reverse-engineer-anything** | REA: reverse-engineer apps, binaries, firmware, sites. |
| **watch-video-skill** / **hear** | Give the agent eyes for video and ears for audio. |
| **geo-sleuth** / **forenskill** | Find where a photo was taken; forensic disk analysis. |
| **agent-browser** | Drive a real browser from the agent. |
| **motion-forge** *(author's own)* | Motion-graphics production skill. |
| **tinyasr-voice** *(author's own)* | Offline speech to text in 75 languages, translation, Pashto, voices, speaker names and two-language subtitles, with Telegram's TinyASR. |
| **seadive** *(author's own)* | Open-source computer-use agent. |

## Install

### Claude Code, Codex / GPT, Gemini CLI and other agents
1. Download this repo: green **Code** button → **Download ZIP**, then extract it. Or `git clone https://github.com/qasimrazamalik-coder/qasim-skills`.
2. Put the folder where it will stay.
3. **Windows:** double-click **`INSTALL.cmd`**. **macOS / Linux:** run `sh install.sh`. Needs Python 3.8+.
4. Restart your AI tool and say **"use the required skills"** + your task.

The installer adds **one** small skill to `~/.agents/skills` and `~/.claude/skills` and points it at this library. It also adds a short marked note to `~/.codex/AGENTS.md` if you use Codex, because Codex hides skills when very many are installed. Your other skills are not touched, and an older copy of the same skill is backed up in `_backup/`.

### Claude (web / desktop) — plugin
Download **`qasim-skills.plugin`** from the [latest release](../../releases/latest) and add it under **Customize → Plugins → Add → Upload plugin**. It is small on purpose: in a chat that can run code, it downloads this library when a task needs it.

### Ollama (local models)
Start Ollama, then double-click **`OLLAMA-CHAT.cmd`** and type your task, or run:
```bash
python tools/skills.py ollama "make a tri-fold brochure for a cafe" --model qwen3:8b
```
A local model reads the skill and writes the answer. It cannot run programs by itself.

### Any other chat AI
```bash
python tools/skills.py prompt "your task"
```
Paste the result into the chat. An agent that opens this folder reads `AGENTS.md`, `CLAUDE.md` or `GEMINI.md` by itself.

### Find and check skills
```bash
python tools/skills.py find "remove silence from a video"
python tools/skills.py check      # confirms every skill can be found and read
```

> Keep `packs/`, `skills/` and `tools/` together. After adding skills of your own, run `python tools/skills.py index`.

## What's inside

**169 core skills**, grouped:

- **Content & social** — LinkedIn (12), Instagram (13), humanizer, ai-slop-detector, hooks, repurposing
- **Video & animation** — explainer, documentary, cinematic, motion graphics, Zack D, Kurzgesagt, Vox, claymation, C++ 3D styles, ffmpeg, video-use
- **3D** — Blender (anything / kiln / studio), city-3D, gaussian splat, effekseer VFX
- **Web & design** — impeccable, taste, ui-ux-pro-max, scroll-craft, garden web-design, gsap, lottie, three.js
- **Code & agents** — REA, clone-website, tdd, codebase-design, planning, godogen
- **See & hear** — watch-video, hear
- **Research & forensics** — deep research, geo-sleuth, forenskill
- **Author's own** — motion-forge, seadive

## Add-on packs

Opened only when the task needs them:

| Pack | Skills | For |
|---|---|---|
| ecommerce | 1438 | WordPress, WooCommerce, Shopify, Stripe, Elementor, ACF, Liquid, storefront + web platforms |
| gamedev | 1159 | Unity, Unreal, Phaser, Bevy, three.js, Roblox + design / art / audio / Steam & itch ship workflows |
| flutter | 210 | Flutter / Dart app development |
| godot | 156 | Godot engine & GDScript |
| context-engineering | 68 | Agent context & prompt engineering |
| web-design-plus | 122 | Distinctive website styles, layouts, scroll and WebGL effects, site review and speed |
| video-editing | 81 | Cutting, captions, colour, pacing, shorts, reels, podcasts, YouTube |
| video-generation | 15 | Local AI video with ComfyUI, Wan, LTX, MiniMax H3 |
| sound-generation | 8 | Music, sound effects, voiceover, stems, mixing |
| print-design | 14 | Brochures, pamphlets, flyers, posters, menus, business cards, print-ready PDFs |
| webdev | 40 | React, Next.js, Svelte, Vue, Astro, Tailwind, WebGL |
| openchatcut | 32 | Timeline video editing |
| blender-pro | 28 | Deep Blender workflows |
| threejs | 18 | React Three Fiber, shaders, post-processing |
| n8n | 15 | n8n workflow automation |
| animation-styles | 11 | One scene in many looks |
| research | 5 | Structured deep research |

The **gamedev** pack includes the 82-skill multi-engine game router (Godot / Unity / Unreal / web) — describe the game you want and it loads the engine + task skills for you.

> Two more packs — **cybersecurity** (818) and **trading** (87) — ship in the full laptop bundle but are kept out of this public repo for size. The **roblox** pack and any GPL/AGPL-licensed skills are also excluded here for licence hygiene; the public repo is MIT-clean, third-party skills under their own permissive licences.

## Running skills that need local programs

Some skills (Blender, FFmpeg, REA, Godot) run programs on your machine. In **Claude Code / Codex** they run normally; in a **Claude chat** they run through the desktop tools. Paths are in [`LAPTOP.md`](LAPTOP.md).

## Credits &amp; licence

This bundle stands on the work of **many open-source authors** — see [`CREDITS.md`](CREDITS.md). Each skill is its author's property under its own licence (in `licenses/` and inside each skill). The original work here — the dispatcher, the author's own skills, and the docs — is **MIT** ([`LICENSE`](LICENSE)). Not affiliated with Anthropic. See [`NOTICE.md`](NOTICE.md).

<p align="center"><sub>Made by <a href="https://github.com/qasimrazamalik-coder">Qasim Raza Malik</a> · PRs and new skills welcome</sub></p>
