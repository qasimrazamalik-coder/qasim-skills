# Vertical Slice (VS) Definition of Done (DoD) Checklist

A rigorous milestone gate checklist to evaluate if a game build meets publisher-grade Vertical Slice criteria.

**How to use this gate.** Every row is pass/fail with a link to evidence — a build, a video, a signed-off test run. "Mostly there" is a fail: the gate exists to force decisions, not to describe vibes. For non-combat games, substitute the equivalent core interaction per [SKILL.md §0](../SKILL.md) and say you did so; do not report a puzzle game as failing a hit-reaction row.

---

## 1. Core Gameplay & Mechanics Gate
- [ ] **Player Controller**: Locomotion, jumping, dodging, and primary interactions feel fluid and responsive with zero noticeable input lag.
- [ ] **Combat / Primary Interaction**: Full combo chain, hit reactions, hitstop, screen shake, and feedback VFX functioning at final visual quality.
- [ ] **Enemy AI**: At least 2 distinct enemy archetypes (e.g., Melee fodder + Ranged/Elite) displaying functional behavior trees (Patrol, Aggro, Attack, Stun, Death).
- [ ] **Boss / Climax Encounter**: 1 miniboss or climax encounter featuring multi-phase attack patterns and telegraphing cues.
- [ ] **Telegraph fairness floor**: every reactively-dodgeable enemy attack has wind-up ≥ `0.5 s` and ≥ 3 readability channels (see `game-ai-behavior-architect` → `encounter_and_telegraph_design.md`).
- [ ] **Game feel tuning data-driven**: movement/combat parameters tunable at runtime (debug HUD), with the tuned values recorded back into source control.

---

## 2. Art, Visuals & Audio Gate
- [ ] **Visual Benchmark (Hero Area)**: 1 self-contained environment (room, dungeon wing, outdoor biome) fully textured (PBR), lit, and post-processed to final visual target.
- [ ] **Character Models**: Hero character and showcased enemies fully rigged, skinned, and animated with zero mesh stretching or clipping.
- [ ] **Audio Pipeline**: Full dynamic audio integration (footsteps on different physical surfaces, weapon swing/impact SFX, ambient soundscape, and at least 1 interactive music combat stem).
- [ ] **Art bible proven at scale**: the hero area demonstrates the style is repeatable — documented as reusable rules (lighting recipe, material palette, texel density), not one heroic scene.

---

## 3. UI/UX & Flow Gate
- [ ] **Game Loop Flow**: Seamless transition from Title Screen $\rightarrow$ Level Load $\rightarrow$ Gameplay HUD $\rightarrow$ Objective Completion $\rightarrow$ Victory / Game Over screen.
- [ ] **In-Game HUD**: Health, stamina, ability cooldowns, and interaction prompts cleanly anchored with responsive screen scaling.
- [ ] **Pause & Settings Menu**: Functional pause screen with basic audio volume sliders and key remapping display.
- [ ] **Full loop playable start-to-finish by an outsider**: someone who did not build it completes the slice unassisted — the single strongest VS signal.

---

## 4. Technical Performance & Stability Gate
- [ ] **Frame Rate Stability**: Solid 60 FPS on baseline target hardware with zero severe hitching ($<16.6\text{ms}$ frametime).
- [ ] **Zero Crash Tolerance**: 10 consecutive playthroughs completed without a single unhandled exception, crash, or progression-blocking softlock.
- [ ] **Save & Checkpoint**: Checkpoint respawn functioning reliably without state corruption.
- [ ] **Save survives the kill matrix**: save/load verified mid-combat, mid-cutscene, on quit-during-save, and after storage-full (see `game-tech-architect` → `save_load_and_data_persistence.md`).
- [ ] **Memory within budget on baseline hardware**: no unbounded growth across a 30-minute session (soak with memory graph attached).

---

## 5. Production Gate (the part teams skip)
- [ ] **Fun verdict recorded**: the playtest evidence supports an explicit go/no-go/pivot decision on the core loop, written down with reasons — the entire purpose of the slice.
- [ ] **Production velocity measured**: actual SP/sprint from the slice sprints, projected against remaining GDD scope for the Alpha date.
- [ ] **Pipeline proven for every discipline in the milestone**: each discipline demonstrated its asset-to-engine path (concept → engine, record → mix → engine, etc.). A discipline with no pipeline is a milestone risk, not a hiring note.
- [ ] **Cost model updated**: cost-per-minute-of-content derived from the slice, applied to full-game content volume for the budget conversation.
- [ ] **Scope deltas logged**: everything cut or added during the slice, with reasons — this list is the input to the next scope review.

---

## 6. Evidence Bundle (submit with the gate)

| Item | Format |
| :--- | :--- |
| The slice build | Signed, installable, runs on target hardware |
| Unassisted playthrough video | One take, no cuts, with audio |
| Playtest notes | ≥ 5 external testers; fun-verdict quotes + telemetry where available |
| Performance captures | Frametime graph over 10 min; memory graph over 30 min |
| Bug list | Open issues tagged S1–S4 with counts per severity |
| DoD sign-off | This checklist, every row checked with a link |
