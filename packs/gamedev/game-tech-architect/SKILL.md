---
name: game-tech-architect
description: >-
  Technical Game Architect, Technical Design Document (TDD) writer, and engine-level code architect.
  Use this skill whenever translating a Game Design Document (GDD) into scalable code architecture, drafting a Technical Design Document (TDD), implementing game design patterns (State Machine, Event Bus, Object Pool, Service Locator), designing Save/Load serialization schemas, managing memory and garbage collection (GC) budgets, or preventing spaghetti code in game engineering.
---

# Game Technical Architect & TDD Engine

A rigorous, production-grade framework for converting game design requirements into **clean, decoupled, testable, and high-performance game code architectures**.

This skill ensures that game systems scale gracefully from early prototype to full multi-platform release without succumbing to technical debt, tight coupling, or performance bottlenecks.

---

## 0. Establish Context First

**Applicability.** The patterns, persistence, and budgets here are **genre-agnostic** — they apply equally to a card game and a shooter. Two known thin spots: **networking** (this skill covers architecture boundaries, not netcode — no rollback, prediction, or lockstep implementation) and **engine coverage** (all code is Unity C#; the patterns port, the APIs do not).

Infer, recommend, ask what's left:

| Must establish | Why it changes the output | Recommend if unstated |
| :--- | :--- | :--- |
| **Engine and language version** | Decides which APIs and language features are available | Read from the repo. Never guess — `Rigidbody.velocity` vs `linearVelocity` alone breaks a build |
| **Existing architecture** | Whether this is greenfield or must fit conventions already in the codebase | Read the repo and match its idiom; a pattern that fights the surrounding code loses |
| **Target platforms** | Memory ceiling, frame budget, whether console cert constraints are architectural | Ask if console is in scope — it changes the save and lifecycle design |
| **Multiplayer** | Whether state must be server-authoritative from the start | Single-player. Retrofitting authority is expensive, so confirm rather than assume silently |
| **Team size** | Whether DI containers and heavy abstraction earn their cost | Solo/small: prefer a service locator with `Clear()` over a DI framework |
| **Save complexity** | Whether migration infrastructure is needed on day one | Include `SaveVersion` and the atomic write regardless; add the migration pipeline when the second version ships |

**Produce the unblocked work in the same reply.** The atomic save routine, the anti-pattern checklist, the frame budget table, and the pattern-selection matrix are engine- and team-independent. Deliver them with the questions.

**Scale the recommendation to the team.** A full event bus, DI container, migration pipeline, and pooling layer is correct for a 15-person team and actively harmful for one person shipping in three months. Say which patterns to skip and why — then implement the ones that remain properly rather than all of them shallowly.

---

## 1. Core Architectural Principles

1. **Decoupling via Event-Driven & Interface-First Design**: Game systems (Combat, UI, Audio, Analytics, Quest) must never have hard bilateral dependencies. Use Event Buses, ScriptableObject Architecture, or Interfaces.
2. **Zero-Allocation in the Game Loop**: The inner game loop (`Update`, `FixedUpdate`, `Tick`) must generate **zero Garbage Collection (GC) allocations** per frame to prevent stutter and frame drops.
3. **Single Source of Truth & Data-Driven Logic**: Separate logic from data. Stats, weapon properties, and loot tables belong in data assets (ScriptableObjects, DataTables, JSON/Scriptable Singletons), not hardcoded inside MonoBehaviour/Actor scripts.
4. **Deterministic State & Atomic Persistence**: All persistent game state must be serializable into structured data payloads with automated version migration and hash verification.

---

## 2. Technical Architecture Workflow (GDD to Engine)

```mermaid
graph TD
    A[GDD Systems & Mechanics] --> B[Phase 1: Architecture Selection & Namespace Hierarchy]
    B --> C[Phase 2: Data Model & Scriptable Schemas]
    C --> D[Phase 3: Core Subsystems & Design Patterns]
    D --> E[Phase 4: Save/Load, Networking & Performance Budgets]
    E --> F[TDD Documentation & Code Scaffolding]
```

### Phase 1: Architecture & Subsystem Hierarchy
Define the structural boundaries for the project:
- **Core Engine Systems**: Time Manager, Input Handler, Audio Dispatcher, Scene/Level Loader.
- **Gameplay Systems**: Character Controller, Combat Manager, Status Effect Manager, Inventory & Equipment.
- **Data & Persistence**: Save Manager, Serialization Formatter, Cloud Sync, User Profile.
- **UI & Presentation**: View-Controller bindings (MVVM / MVP), Modal Manager, Localization.

### Phase 2: Design Pattern Selection
Apply the appropriate pattern for each subsystem:
- **State Transitions**: Hierarchical State Machine (HSM) or Finite State Machine (FSM) for character locomotion and combat states.
- **Communication**: Lightweight Event Bus / Observer pattern to decouple systems (e.g., `OnPlayerDamagedEvent` notifying UI and Audio without direct references).
- **Spawn Management**: Generic Object Pool for projectiles, particle effects, floating damage text, and fodder enemies.
- **Global Services**: Service Locator or Dependency Injection (Zenject/VContainer for Unity, Subsystems in Unreal) instead of unsafe static Singletons.

### Phase 3: Performance & Memory Architecture
- **Object Pooling**: Pre-allocate all frequently spawned entities during scene initialization.
- **Memory Budgets**: Lock down max texture memory, audio channel limits, draw call limits, and vertex budgets.
- **GC Management**: Replace `string` concatenations, LINQ, and dynamic runtime arrays in `Tick/Update` with cached buffers, structs, and non-alloc physics queries (`RaycastNonAlloc`, `OverlapSphereNonAlloc`).

---

## 3. Reference Library

- **[Master TDD Template](./references/tdd_master_template.md)**: Exhaustive Technical Design Document template covering architecture, namespaces, data schemas, and API contracts.
- **[Design Patterns Bible](./references/design_patterns_bible.md)**: Concrete implementation patterns for State Machines, Event Buses, Object Pools, and Service Locators — each paired with the failure mode its naive version produces (listener leaks, double-release, re-entrant transitions).
- **[Save/Load & Data Persistence](./references/save_load_and_data_persistence.md)**: Atomic file writes via `File.Replace`, load-side fallback chains, HMAC integrity with an honest threat model, schema migration, and cloud save conflict resolution.
- **[Performance & Memory Budgets](./references/performance_and_memory_budget.md)**: GC zero-allocation rules, CPU frame budgeting (16.6ms at 60 FPS), draw call batching, and LOD scaling rules.
- **[Worked Example: combat & save TDD excerpt](./examples/combat_save_tdd_example.md)** — the two systems that decide whether the codebase survives its first year, at implementation-ready precision: event-driven combat resolution with a fixed ordering, and a crash-safe save schema with every field traceable to the failure mode it prevents.

### Companion Skills

- **`game-ai-behavior-architect`** — behaviour trees, blackboards, perception, and AI tick budgeting. Enemy decision-making is deliberately out of scope here; nested `if` chains in `Update` is the anti-pattern this skill exists to prevent.
- **`game-quest-narrative-architect`** — quest state machines and their persistence contract. The save DTO in the TDD template includes a `QuestState` block for a reason: a save that omits quest progress softlocks on reload.
- **`game-ship-and-cert`** — build pipeline, version control for binary assets, symbol archiving, crash reporting, and the platform requirements (suspend/resume, storage handling, input hot-swap) that are architectural and must be designed at Alpha.

> **Note on engine coverage.** All code in this skill's references is Unity C#. The patterns are engine-agnostic; the APIs are not. Unreal C++ and Godot GDScript implementations are welcome contributions.

---

## 4. Code Standards & Quality Assurance

When generating code or scaffolding technical architectures:
- Include explicit access modifiers (`public`, `private`, `protected`).
- Avoid god-classes; keep files under 400 lines of focused code adhering to Single Responsibility (SRP).
- Provide xml/docstring comments for all public APIs and event signatures.
