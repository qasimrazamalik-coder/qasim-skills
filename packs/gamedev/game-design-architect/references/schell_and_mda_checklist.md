# Jesse Schell's Lenses & MDA Zero-Omission Audit Checklist

This audit checklist is used to pressure-test Game Design Documents (GDD) against game design theory (MDA Framework by Robin Hunicke, Marc LeBlanc, Robert Zubek, and *The Art of Game Design: A Book of Lenses* by Jesse Schell).

---

## 1. The MDA (Mechanics - Dynamics - Aesthetics) Audit

Every feature in the GDD must have an unbroken chain connecting Developer Mechanics to Player Aesthetics.

```
[Developer Rules/Code]  --->  [Player Behavior in Run-time]  --->  [Emotional & Sensory Experience]
     MECHANICS                            DYNAMICS                             AESTHETICS
```

### Aesthetic Targets Inspection
Verify that the intended aesthetics are explicitly documented from the standard taxonomy:
- [ ] **Sensation**: Does the game deliver pleasure through sights, sounds, tactile controller haptics, and game juice?
- [ ] **Fantasy**: Does the world, lore, and visual framing make the player believe they are someone/somewhere extraordinary?
- [ ] **Narrative**: Does the sequence of events and emergent player actions form a compelling story?
- [ ] **Challenge**: Are obstacles calibrated to test motor skills, strategic reasoning, or resource management fairly?
- [ ] **Fellowship / Social**: Do multiplayer/social dynamics encourage cooperation, healthy rivalry, or mutual support?
- [ ] **Discovery**: Are there hidden mechanics, easter eggs, unexplored biomes, and lore secrets rewarding curious players?
- [ ] **Expression**: Can players express their personality via character customization, varied builds, cosmetic flair, or playstyles?
- [ ] **Submission / Abnegation**: Is there an engaging, meditative loop for relaxing, grinding, or entering a zen state?

---

## 2. Jesse Schell's Elemental Tetrad Audit

Evaluate if all four pillars of Schell's Tetrad support each other harmoniously:

1. **Mechanics**: The procedures and rules of the game. Are they goal-oriented and clearly defined without conflicting with the story?
2. **Story**: The sequence of events that unfolds. Does it justify why the player is performing the mechanics?
3. **Aesthetics**: How the game looks, sounds, and feels. Does the visual and acoustic tone match the emotional weight of the story?
4. **Technology**: The hardware, engine, and code constraints. Does the tech enable the mechanics without crippling performance?

---

## 3. High-Priority Design Lenses Checklist

Review the GDD against these key lenses before finalizing:

### A. The Core Experience & Game Feel
- **Lens 1: Essential Experience**: What do you want the player to feel? Is every single system in the GDD serving this core feeling?
- **Lens 7: The Elemental Tetrad**: If any one of Mechanics, Story, Aesthetics, or Tech changes, are the other three updated accordingly?
- **Lens 9: The Core Loop**: Is the core loop fast, rewarding, and repeatable hundreds of times without causing player fatigue?
- **Lens 15: Juice**: Does every action have exaggerated visual, sonic, and haptic feedback (screen shake, sparks, punchy audio, hitstop)?

### B. Flow, Balance & Pacing
- **Lens 19: The Flow State**: Does the difficulty ramp up in proportion to player skill acquisition (Csikszentmihalyi's Flow Channel)?
- **Lens 20: Time / Pacing**: Does the game alternate between high-tension peaks (bosses, time trials) and low-tension valleys (safe rooms, lore codex, inventory sorting)?
- **Lens 22: Problem Solving**: Are players presented with interesting dilemmas where there is no single dominant strategy ("No trivial solution")?
- **Lens 26: Fairness**: When a player fails or dies, do they immediately understand why it happened and believe it was their own fault rather than cheap design?

### C. Player Motivation & Psychology
- **Lens 36: Motivation**: Are there intrinsic motivations (curiosity, mastery, expression) backing up extrinsic rewards (XP, loot, achievements)?
- **Lens 38: The Avatar**: Is the player character a blank slate (self-expression) or a defined persona with unique voice and flaws?
- **Lens 41: Freedom vs. Guidance**: Does the player feel they are making meaningful autonomous choices while staying subtly guided along the golden path?
- **Lens 44: Economy**: Are sources (faucets) and drains (sinks) of all currencies balanced so wealth accumulation does not break late-game challenges?

### D. Production & QA Verification
- **Lens 69: The Machine (Tech Constraints)**: Are poly budgets, texture memory limits, and draw calls documented for engineering?
- **Lens 73: The World**: Does the world follow internally consistent physical, magical, or scientific laws?
- **Lens 90: Accessibility**: Can the game be played comfortably by gamers with visual, auditory, cognitive, or physical impairments?
