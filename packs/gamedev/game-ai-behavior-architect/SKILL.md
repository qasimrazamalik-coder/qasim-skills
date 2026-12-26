---
name: game-ai-behavior-architect
description: >-
  Enemy AI architect, behaviour tree engineer, perception and stealth system designer, and combat encounter tuner.
  Use this skill whenever designing or implementing enemy AI, behaviour trees, finite state machines for NPCs, GOAP or utility-based AI, blackboards, perception and sensor systems, line of sight, stealth detection, aggro and threat tables, group combat coordination, patrol and search behaviour, pathfinding and navmesh usage, attack telegraphing, boss phase design, difficulty scaling, or debugging AI that gets stuck, swarms the player, or reacts unfairly.
---

# Enemy AI & Behaviour Architect

A framework for building enemy AI that is **readable, fair, and debuggable** — in that order of priority.

The purpose of enemy AI in a game is not to be intelligent. It is to be *legible*: the player must be able to predict what an enemy will do, be surprised in ways that feel fair, and understand why they died. An AI that plays optimally and cannot be read is a worse game than one that plays predictably and can.

---

## 0. Establish Context First

**Applicability.** This skill covers **individual agents in real-time combat or stealth** — melee and ranged encounters, perception, telegraphs, small-squad coordination. It does **not** cover: RTS or 4X unit AI at scale (flow fields, formation movement, build-order planning, economy AI), adversarial board and card game AI (minimax, MCTS, evaluation functions), racing AI (racing line, rubber-banding), or large-population simulation agents. If the request is one of those, say so plainly and name what is missing rather than substituting a behaviour tree for a search algorithm.

Infer, recommend, ask what's left:

| Must establish | Why it changes the output | Recommend if unstated |
| :--- | :--- | :--- |
| **Real-time or turn-based** | Turn-based combat needs no telegraphs, perception gradients, or attack tokens — almost none of this applies | Ask if unclear from the pitch |
| **Melee, ranged, or both** | Decides spacing, engagement slots, and whether cover matters | Ask — the archetype table needs it |
| **How many enemies fight at once** | Below 2, skip the whole squad coordination layer; at 5+ it is the dominant design problem | Ask. This is the highest-leverage answer |
| **Does stealth exist as a mechanic?** | If yes, graduated awareness must be visible to the player and is a UI deliverable | Not unless stated |
| **Player's longest animation commitment** | Sets the telegraph floor — enemy wind-ups must exceed it | `0.5 s`; state the assumption because every timing depends on it |
| **Difficulty range and accessibility targets** | Whether the telegraph multiplier and cadence gap need to be data-driven | Expose both as data regardless — one float each |

**Produce the unblocked work in the same reply.** The reaction-latency budget, the four readability channels, the fairness constraints, and the debug overlay requirements do not depend on any answer above. Deliver them with the questions.

**Always state the derived telegraph floor before giving any attack timings**, so a designer can reject the reaction budget rather than discovering it in playtesting.

### Translating to turn-based combat

If the game is turn-based, say so once and then translate rather than refusing — the concepts map, the numbers do not:

| Real-time concept | Turn-based equivalent |
| :--- | :--- |
| Behaviour tree | **Bounded search**: enumerate `(destination tile × action × target)` candidates, score, commit, repeat while action points remain. Nothing pre-empts anything inside a turn, so tree reactivity is dead weight |
| Telegraph wind-up against the reaction floor | **Intent display before commit** — highlight affected tiles and show the path ghost. Buys legibility, not dodgeability. **Do not derive it from the 0.5 s reaction floor; that number is meaningless here** |
| Attack tokens (concurrency cap) | **Focus-fire cap** — how many enemies may target one party member per round. 2 is readable, 3 is hard, unbounded means a character dies before the player acts |
| Cadence deconfliction | Gap between consecutive enemy actors (~0.25 s), and a per-actor turn cap (~6 s) with fast-forward past it |
| Graduated awareness | Applies **fully out of combat**. In combat it becomes a **knowledge model**: per-enemy last-known tile with staleness, and position uncertainty that grows each stale round |
| "Never read player input" | Never score against a hidden unit's true position. An enemy that hits an invisible character's real tile is the same violation, and players detect it every time |
| Reaction-time-based difficulty | **Decision-quality noise**: add uniform noise to candidate scores — roughly ±35% easy, ±15% normal, ±4% hard. Far better than buffing enemy health, and it preserves readability completely |
| Per-frame tick budget | **Per-decision latency cap** — soft ~100 ms, hard ~400 ms wall-clock per actor, computed off the render thread and hidden inside the camera pan. Commit best-so-far when the cap is hit |

What does **not** transfer: reaction-latency budgeting, dodge windows, hyperarmor and poise, engagement slots, and staggered approach. What still applies unchanged: legibility over optimality, threat tables with switching hysteresis, the debug overlay (show candidate scores and the top rejected plans), and the rule that every scoring input must be something the player can also see.

Out of scope entirely, and worth naming rather than improvising: tactical grid pathfinding with zone-of-control, action-point economy design, and full utility-function term weighting.

---

## 1. Core Operating Principles

1. **Legibility over optimality.** Every AI decision must be inferable from what the player can see and hear. An enemy that dodges perfectly with no tell is indistinguishable from a cheating enemy. When in doubt, make the AI worse and more readable.

2. **The player must always know why they were hit.** If the answer requires knowledge the player did not have — an off-screen attacker, an untelegraphed move, a hitbox that did not match the animation — the encounter is broken regardless of how it profiles.

3. **Behaviour is data, not code.** Designers must be able to retune aggression, spacing, cooldowns, and reaction delays without a programmer or a recompile. AI tuning is dozens of iterations; anything requiring an engineer per iteration will be tuned twice and then abandoned.

4. **Coordinate at the group level, not the individual level.** Eight enemies each independently deciding to attack produces eight simultaneous attacks and an unreadable fight. Group-level arbitration (attack tokens, engagement slots) is what makes multi-enemy combat playable, and it cannot be retrofitted onto individually-greedy agents.

5. **Every AI must be observable at runtime.** A debug overlay showing current node, blackboard values, perception state, and target selection is not a nice-to-have. Without it, AI bugs are diagnosed by guessing.

6. **Deliberate imperfection is a feature.** Reaction delays, aim error, and hesitation windows are what convert a functional AI into a fair opponent. Budget them explicitly rather than letting engine latency supply them accidentally.

---

## 2. Architecture Selection

Choose before implementing. Retrofitting a different paradigm is a rewrite.

| Paradigm | Use when | Avoid when | Cost |
| :--- | :--- | :--- | :--- |
| **FSM** | ≤ 8 states, transitions are obvious, behaviour is animation-driven (fodder enemies, turrets, critters) | State count will grow; you need shared interrupt logic | Lowest |
| **HFSM** | Locomotion and combat layers that interrupt cleanly; **committed root-motion attacks** | Behaviour is goal-driven rather than state-driven | Low |
| **HFSM + utility action selector** | Few coarse states, but many attacks/abilities to choose between within one of them | The choice is genuinely a priority order rather than a score | Low-medium |
| **Behaviour Tree** | 3+ archetypes sharing sub-behaviours; designers must author and reorder priorities; behaviour is *reactive* | One trivial enemy type; or behaviour is dominated by long uninterruptible commitments | Medium |
| **Utility AI** | Many simultaneously-valid options scored against context (sims, strategy, companion AI) | Behaviour must be exactly predictable; scoring is hard to debug | Medium-high |
| **GOAP** | Emergent multi-step plans over a large action set; systemic sandbox | Deterministic readable combat; planning cost is per-agent and scales badly | High |

### 2.1 The behaviour tree is not an automatic default

A behaviour tree earns its cost through **reactivity** — re-evaluating from the root every tick so a high-priority branch can pre-empt a running one. When the behaviour you are modelling is mostly *long committed actions*, that reactivity is working against you, and you spend the tree's complexity budget writing guards to suppress it.

The clearest case is a heavy melee enemy whose attacks are 1–2 s of uninterruptible root motion. Such an agent has perhaps eight coarse states, and the interesting decision is not "what branch has priority" but "which of six attacks fits the current distance, angle, and cooldown state". That is a **scoring** problem, not a priority-ordering problem:

```
score = base × distanceCurve(d) × angleCurve(θ) × cooldownGate × contextMultiplier
```

`contextMultiplier` is where the character lives — boost a grab if the player has held block for over ~1.2 s, boost a charge if distance exceeds 6 m with clear line of sight. Designers tune weights and curves rather than dragging nodes, and the resulting behaviour is legible because the score inputs are all things the player can also see.

**Heuristic:**

| Behaviour is dominated by… | Use |
| :--- | :--- |
| Reacting to changing conditions | Behaviour Tree |
| Committing to long actions, then choosing the next one | HFSM + utility selector |
| Both, in different layers | HFSM for the layer, BT inside the reactive state |

**For a first game or a vertical slice:** FSM for fodder, HFSM + utility for committed-attack melee, Behaviour Tree for anything whose interest comes from reacting. Do not start with GOAP because it sounds sophisticated; its output is hard to make legible, which violates principle 1.

---

## 3. Design Pipeline

```mermaid
graph TD
    A[GDD Combat & Enemy Roster] --> B[Phase 1: Archetype Roles & Counterplay]
    B --> C[Phase 2: Perception Model]
    C --> D[Phase 3: Behaviour Tree / FSM per Archetype]
    D --> E[Phase 4: Group Coordination & Encounter Composition]
    E --> F[Phase 5: Telegraph Timing & Fairness Audit]
    F --> G[Phase 6: Debug Tooling & Difficulty Scaling]
```

### Phase 1: Archetype Roles & Counterplay
Every enemy must answer: **what player behaviour does this punish, and what does the player do about it?**

An enemy with no counterplay is a damage tax. An enemy that punishes nothing is decoration. Write both answers before designing behaviour:

| Archetype | Punishes | Counterplay |
| :--- | :--- | :--- |
| Rusher | Passivity, healing, reloading | Spacing, crowd control, interrupt |
| Ranged sniper | Standing still, open ground | Cover, closing distance, breaking LOS |
| Shielder | Frontal spam | Flanking, guard-break, unblockable |
| Swarm | Single-target focus | Area damage, chokepoints |
| Support / healer | Ignoring priority | Target triage, burst |
| Zoner / area-denier | Camping favourable ground | Repositioning |

### Phase 2: Perception Model
Build sensing before behaviour — see [perception_and_threat.md](./references/perception_and_threat.md). Behaviour written against binary "can see player" is impossible to make fair or to build stealth on.

### Phase 3: Behaviour Tree per Archetype
Implement against [behavior_tree_architecture.md](./references/behavior_tree_architecture.md), sharing subtrees across archetypes. Interrupt semantics are the part that is always wrong on the first attempt.

### Phase 4: Group Coordination & Encounter Composition
Attack-token arbitration, engagement slots, and role mixing rules. Covered in the perception reference §5.

### Phase 5: Telegraph Timing & Fairness Audit
Run the audit in [encounter_and_telegraph_design.md](./references/encounter_and_telegraph_design.md). This phase produces the numbers that make a fight fair; it is not polish.

### Phase 6: Debug Tooling & Difficulty Scaling
Ship the overlay. Then scale difficulty along the axes that preserve readability, and never along the ones that destroy it.

---

## 4. Reference Library

- **[Behaviour Tree Architecture](./references/behavior_tree_architecture.md)** — node taxonomy, tick and interrupt semantics, blackboard design, a complete implementation, and the paradigm decision matrix in depth.
- **[Perception & Threat](./references/perception_and_threat.md)** — sight cones and LOS, graduated awareness, hearing and occlusion, memory and search, threat tables, and group attack-token coordination.
- **[Encounter & Telegraph Design](./references/encounter_and_telegraph_design.md)** — telegraph timing against human reaction latency, attack readability rules, boss phase structure, difficulty scaling axes, and the fairness audit.
- **[Worked Example: full melee enemy spec](./examples/melee_enemy_full_spec_example.md)** — one archetype at implementation-ready precision: HFSM + utility selection with full scorer term values, telegraph timings derived from the reaction floor, poise, group arbitration, and the fairness audit pass.

---

## 5. Output Guidelines

When specifying AI:
- **State reaction delays explicitly in seconds.** "The enemy notices the player" is not implementable. `0.35 s` acquisition delay, `0.15 s` aim settle is.
- **Give every attack a telegraph budget** — wind-up duration, the audio cue, the visual tell, and the earliest frame the player can react. An attack without these three is not designed.
- **Specify what happens when navigation fails.** Every pathfinding call can fail. The fallback (hold position, direct-line approach, teleport-to-leash, despawn) must be chosen per archetype, not left undefined.
- **Declare the group arbitration rules** — how many enemies may attack simultaneously, how many may occupy melee range, and what the others do while waiting.
- **Never specify AI that reads unavailable state.** An enemy that dodges based on the player's input buffer is cheating, and players detect it even when they cannot articulate it.
