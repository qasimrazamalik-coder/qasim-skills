---
name: game-prototype-scaffolder
description: >-
  Rapid game prototyping, Graybox/Whitebox level scaffolder, kinematic physics tuner, and gameplay feel (Juice) engineer.
  Use this skill whenever building a fast proof-of-concept (PoC), scaffolding a Graybox level blockout, tuning character controller physics (Jump curves, Coyote time, Jump buffering, Inertia), implementing runtime Debug & Telemetry HUDs, or verifying core gameplay fun before full production.
---

# Game Prototype Scaffolder & Graybox Engine

A rapid, mechanics-first framework for building playable **Proof-of-Concepts (PoC)** and **Graybox testbeds** to evaluate game feel, pacing, and core loop fun in record time.

---

## 0. Establish Context First

**Applicability check before anything else.** Everything in this skill assumes a **player-controlled character motor** — jump arcs, coyote time, slope projection, ground snapping. If the game has no character to move (card game, puzzle, strategy, management sim) or moves something with different physics (vehicle, aircraft, boat), say so in one sentence and stop: the formulas here will produce a controller nobody needs. Vehicle handling, grid movement, and cursor-driven input are out of scope.

Then infer, recommend, and ask only what's left:

| Must establish | Recommend if unstated |
| :--- | :--- |
| **2D or 3D, and camera** | Ask — it changes every number in the baseline table |
| Engine and input backend | Read from the repo; the debug HUD needs the input backend specifically |
| Desired jump height & time to apex | `2.5 m` / `0.35 s` for 2D, `1.8 m` / `0.42 s` for 3D — then tune from feel |
| Whether combat exists yet | Assume movement-only for the first gym; add the combat arena when there are verbs to test |
| Target frame rate | 60 FPS, and derive the physics step from it |

**Produce the unblocked work in the same reply.** Do not end on "tell me 2D or 3D and I'll start". Without that answer you can still deliver: the graybox metric table, the colour-coding convention, the debug HUD script (it is dimension-agnostic), and the derivation *formulas* with both baseline columns filled in so the user picks a row rather than answering a question.

State the derived values before writing code — `g_rise`, `v_jump`, terminal velocity, and max designed gap — so the designer can reject the arc before it is implemented rather than after.

---

## 1. The Prototyping Prime Directive

1. **No Premature Art or Lore**: Test pure verbs and mechanics using untextured cubes, capsules, and placeholder primitives (*Grayboxing*).
2. **Prioritize "Juice" Early**: A mechanic feels clunky if it lacks responsive input buffering, asymmetric gravity, screen shake, and hitstop. Polish game feel *before* expanding scope.
3. **Live Variable Tuning (No Recompiling)**: Expose all movement, jump, and combat parameters in an in-game Debug HUD or Inspector so balance tweaks take seconds, not hours.
4. **Fail Fast & Pivot**: If the core loop isn't inherently satisfying with gray cubes in 3 days, no amount of 4K textures or orchestral music will save it.

---

## 2. Prototyping Pipeline

```mermaid
graph TD
    A[GDD Core Verbs] --> B[Phase 1: Kinematic Character Motor & Physics]
    B --> C[Phase 2: Graybox Gym & Obstacle Course]
    C --> D[Phase 3: Core Loop Feedback & Juice Layer]
    D --> E[Phase 4: Runtime Debug HUD & Variable Tuning]
    E --> F[Go / No-Go Fun Evaluation]
```

### Phase 1: Kinematic Motor & Responsive Physics
Implement the foundational controller using the exact equations in [movement_and_physics_math.md](./references/movement_and_physics_math.md):
- Calculate gravity and jump velocity from desired **Jump Height ($H$)** and **Time to Apex ($T$)**.
- Implement **Coyote Time** (`0.10s - 0.15s`) and **Jump Buffering** (`0.10s - 0.20s`).
- Implement asymmetric fall gravity ($g_{\text{fall}} = 2.0 \times g_{\text{rise}}$) for snappy game feel.

### Phase 2: Graybox Gym (Test Environment)
Construct a modular testing level adhering to the standard dimensional metrics in [graybox_standards.md](./references/graybox_standards.md):
- Standard traversal blocks (Step-up height, Max jump gap, Wall bounce distance).
- Combat arena with cover obstacles and line-of-sight blockers.
- Color-coded prototype materials (e.g., Orange: Interactive/Hazard, Blue: Climbable, Gray: Static floor).

### Phase 3: Telemetry & In-Game Debug HUD
Equip the prototype with an on-screen runtime tweak interface using [debug_and_telemetry_hud.md](./references/debug_and_telemetry_hud.md):
- Sliders for Walk/Run speed, Jump height, Gravity, Dash cooldown, and Hitstop duration.
- Time-scale toggle (`0.1x`, `0.5x`, `1.0x`) for inspecting frame-by-frame hitbox collisions.
- Real-time FPS, input latency, and physics velocity graphs.

---

## 3. Reference Library

- **[Movement & Physics Math](./references/movement_and_physics_math.md)**: Kinematic formulas for jump apex, variable jump height, coyote time, and slope projection.
- **[Graybox Level Standards](./references/graybox_standards.md)**: Dimensional standards for doorways, corridors, stairs, cover heights, and jump clearances.
- **[Debug & Telemetry HUD](./references/debug_and_telemetry_hud.md)**: In-game GUI overlay templates for live parameter tuning and telemetry logging.
