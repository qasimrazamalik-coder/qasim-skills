---
name: game-production-planner
description: >-
  Game Production Manager, Vertical Slice milestone auditor, and Agile Task Breakdown architect.
  Use this skill whenever breaking down a Game Design Document (GDD) into actionable engineering/art/audio tasks, planning development sprints, establishing Definition of Done (DoD) for a Vertical Slice or Alpha milestone, identifying production risks, or structuring game backlog roadmaps.
---

# Game Production Planner & Milestone Engine

A structured production framework for translating creative game designs into **actionable sprint backlogs, milestone gating criteria, and publisher-grade Vertical Slice delivery schedules**.

---

## 0. Establish Context First

**Applicability.** The milestone structure, WBS disciplines, and sprint cadence are **genre-agnostic**. The Vertical Slice DoD is not: it assumes combat, combo chains, hitstop, and enemy archetypes. For a non-combat game, substitute the equivalent core interaction and say you are doing so — do not report a puzzle game as failing a DoD item about hit reactions.

Infer, recommend, ask what's left:

| Must establish | Why it changes the output | Recommend if unstated |
| :--- | :--- | :--- |
| **Team size and disciplines** | A WBS across four disciplines is meaningless for a solo developer who is all four | Ask. It determines whether tickets are assigned or sequenced |
| **Deadline and its hardness** | A publisher pitch date behaves differently from "when it's ready" | Ask if a date was mentioned; treat any external date as hard |
| **Current milestone** | Where the plan starts | Read the repo; infer from what exists |
| **Funding model** | Whether a Vertical Slice gate exists at all — self-funded projects often skip it | Ask if a publisher or investor is mentioned; otherwise assume self-funded |
| **Platforms** | Whether `game-ship-and-cert` obligations enter the schedule, and when | PC-only unless stated; console adds weeks of cert to the critical path |

**Produce the unblocked work in the same reply.** The milestone gate definitions, the Vertical Slice DoD, and the WBS discipline split apply regardless of team size or date. Deliver them with the questions.

**Two estimation traps to flag proactively**, because they are the most common source of a slipped slice: "implement enemy AI" and "implement quests" are each a *system*, not a task, and each has its own dedicated skill. If either appears in a backlog as a single ticket, say so and break it down before estimating.

---

## 1. Production Milestones & Gating Pipeline

```mermaid
graph LR
    A[GDD & Prototype] --> B[Pre-Production: Vertical Slice]
    B --> C[Production: Alpha]
    C --> D[Hardening: Beta]
    D --> E[Mastering: Gold Release]
```

1. **Pre-Production / Vertical Slice (VS)**:
   - Deliver 10-15 minutes of polished, bug-free gameplay with final-quality art, audio, UI, and core mechanics.
   - Proves production velocity, asset pipeline viability, and game marketability (*Greenlight Gate*).
2. **Alpha (Feature Complete)**:
   - 100% of game mechanics, systems, and UI screens implemented. Placeholder assets allowed for secondary content.
3. **Beta (Content Complete)**:
   - 100% of art assets, music, voiceover, and levels integrated. Focus shifts strictly to bug fixing, balancing, and performance optimization.
4. **Gold Master / Release**:
   - Zero critical/blocking bugs (TRC/TCR compliance for Sony/Xbox/Nintendo), day-1 patch ready.

---

## 2. Work Breakdown Structure (WBS) Discipline Mapping

When breaking down GDD features into actionable tickets, categorize them across the 4 core disciplines:

- 💻 **Engineering (Dev)**: Architecture, character physics, AI state trees, save system, UI data bindings, performance profiling.
- 🎨 **Art & Animation (Visual)**: Concept art, 3D modeling/sculpting, retopology/UV, rigging, animations (Mocap/Keyframe), VFX shaders, lighting.
- 🔊 **Audio & Narrative (Acoustic)**: Sound effects, dynamic music stems, voice acting recordings, foley, dialogue scripting.
- 🎮 **Design & Balancing (Systems)**: Level blockouts, combat encounters, loot drop tables, curve balancing, playtesting telemetry.

---

## 3. Reference Library

- **[Vertical Slice Definition of Done (DoD)](./references/vertical_slice_definition_of_done.md)**: Exhaustive checklist of requirements to pass the Vertical Slice milestone.
- **[Task Breakdown & Sprint Matrix](./references/task_breakdown_and_sprint_matrix.md)**: Sprint template and epic breakdown matrix converting GDD chapters into trackable tasks.

---

## 4. Scope Boundary

**This skill covers planning up to and through the Vertical Slice gate.** The Alpha → Beta → Gold milestones listed in §1 are the *shape* of the remaining schedule, not its content — and they are where 60–80% of a project's calendar and budget actually go.

For the execution detail of those phases, use **`game-ship-and-cert`**: test strategy and bug triage, build pipeline and version control, platform certification requirements (several of which are architectural and must be built at Alpha), age ratings, compliance, and the launch runbook.

Two dependencies worth planning around explicitly:

| Vertical Slice DoD item | Requires |
| :--- | :--- |
| "Enemy AI displaying functional behaviour trees" | `game-ai-behavior-architect` — behaviour tree architecture, perception, and telegraph timing |
| Any quest, objective, or dialogue content in the slice | `game-quest-narrative-architect` — quest state machine and save serialization |

Both are commonly scheduled as a single "implement AI" or "implement quests" ticket and both are systems, not tasks. Estimate them as such.
