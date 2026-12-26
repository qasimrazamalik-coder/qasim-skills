# Copy-paste prompts

Agents with skill support (Claude Code, Codex, Cursor) read the files themselves once installed (see README). Chat-only models (ChatGPT, DeepSeek, Gemini and others): attach `SKILL.md` plus the reference file for your current stage, and your scope PDF.

## Start
```
Use the Scope to Store skill (SKILL.md). My scope is attached / is in <tool + link>.
Run stage 1 only: read all of it, write BRIEF.md, list contradictions and unknowns, then stop.
```

## Direction
```
Run stage 2. References I like: <links, or "none, suggest some">.
Audience is mostly on <phone/desktop>. Style: <minimal/editorial/retail/bold/not sure>.
3D or motion: <none/subtle/one hero/product 3D>. Propose tokens and layout, then stop.
```

## Mockup
```
Run stage 3 for the approved direction. Static HTML/CSS/vanilla JS, mobile first,
all pages and states in references/3-mockup.md. Then run references/qa.md and report what passed and what you could not test.
```

## Changes
```
Feedback:
1. ...
2. ...
Fix every item, change nothing else, and answer item by item.
```

## Preview
```
Run stage 4. I want <localhost / Vercel>. Walk me through anything I have to do myself.
```

## Shopify
```
The mockup is approved. Run stage 5. Theme: <name + version>, export in <folder>.
First describe how this theme works, then port as a namespaced layer to an unpublished theme.
Do not publish and do not change store data without asking.
```

## Exact match
```
Match <my mockup / design I have rights to> exactly, following references/mirror.md.
Show a section-by-section difference list until it is empty.
```

## Resume in a new chat or another model
```
Read PROJECT.md and SKILL.md, tell me the current stage and what is pending, then continue.
```

## If you only have a chat window
```
You cannot run commands. Give me one step at a time: full file contents with their paths,
the exact command to run, and what output to expect. Wait for my output before the next step.
```
