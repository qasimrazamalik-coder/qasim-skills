# Task Breakdown & Sprint Planning Matrix

A standardized framework for mapping Game Design Document (GDD) systems into Agile epics, user stories, and sprint tasks.

---

## 1. From GDD Modules to Epics

Each GDD module becomes one epic — never a ticket. An epic that maps to a system with a dedicated skill (`game-ai-behavior-architect`, `game-quest-narrative-architect`) must be broken down against that skill's pipeline phases before estimation, because "implement AI" and "implement quests" are the two most common single-ticket estimates in game production and both are off by an order of magnitude.

| GDD Module | Epic | Typical ticket count |
| :--- | :--- | :--- |
| 02 Core Loops | Player controller & locomotion | 6–12 |
| 03 Mechanics | Combat system | 10–20 |
| 04 Math Models | Stats, damage, progression curves | 4–8 |
| 05 Economy | Inventory, items, vendors | 8–15 |
| 06 World | Level blockouts, encounters | scales with content |
| 07 Narrative | Quest system + content pipeline | 8–15 (system) + per-quest content |
| — | Enemy AI (per archetype) | 5–10 per archetype |
| — | Save/persistence | 5–10 |
| 08 UI/UX | Screens, HUD, menus | 8–15 |
| 09 Art/Audio | Asset production & integration | scales with content |

**The two estimation traps** (see [SKILL.md §0](../SKILL.md)): if "implement enemy AI" or "implement quests" appears as one ticket, stop and expand it before estimating. A minimal quest system alone is: state machine, objective evaluation, log/tracker UI, save serialization, reward granting, failure handling — six tickets minimum before any *content*.

---

## 2. Feature-to-Task Conversion Matrix Template

### Epic: Combat System Implementation

| Task ID | Discipline | Summary / User Story | Acceptance Criteria | Est. Story Points | Dependencies |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ENG-101` | **Engineering** | Implement Character State Machine base & locomotion states | Player transitions between Idle, Walk, Run, Dodge cleanly | 5 SP | Input Service |
| `ENG-102` | **Engineering** | Implement 3-hit light attack combo chain with cancel windows | Attack hits register frame-accurate damage to target hitboxes | 8 SP | `ENG-101` |
| `ENG-103` | **Engineering** | Hitstop, screen shake, and damage VFX hooks on hit confirm | All melee hits produce feedback within 1 frame of damage application | 3 SP | `ENG-102` |
| `ART-101` | **Art / Anim** | Create high-poly sculpt & PBR texture for Protagonist | Passes poly budget ($\le 35\text{K}$ tris) and PBR validation | 8 SP | Concept Approved |
| `ART-102` | **Art / Anim** | Animate 3-hit sword combo, dodge roll, and hit reactions | Root motion curves aligned with code frame data | 5 SP | Rig complete |
| `AUD-101` | **Audio** | Design Foley & weapon impact SFX for light/heavy strikes | Normalized to `-6\text{ dB}`, dynamic pitch variance $\pm 5\%$ | 3 SP | None |
| `DES-101` | **Design** | Balance weapon base damage, stamina drain, and scaling curves | Level 1 player defeats fodder enemy in 4 light strikes | 3 SP | `ENG-102` |

### Epic: Enemy AI — one archetype (Rusher)

Broken down per the `game-ai-behavior-architect` pipeline. Note the acceptance criteria reference *observable behaviour*, not implementation:

| Task ID | Discipline | Summary | Acceptance Criteria | Est. | Dependencies |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ENG-201` | Engineering | FSM skeleton + perception hook (sight cone, awareness fill) | Awareness reaches 1.0 in ~1 s standing in cone centre; debug overlay shows fill rate | 5 SP | — |
| `ENG-202` | Engineering | Attack telegraphs wired (wind-up/active/recovery timings as data) | All wind-ups ≥ `0.5 s` reaction floor; timings tunable without recompile | 3 SP | `ENG-201` |
| `ENG-203` | Engineering | Attack-token request/release with abort cleanup | Token released on every exit path (kill, stagger, pre-emption); 30-min soak shows zero leaks | 5 SP | Squad manager |
| `DES-201` | Design | Rusher tuning pass vs player dodge | ≥ 70% of playtesters report dodging as "reactive, not lucky" in survey | 3 SP | `ENG-202` |
| `QA-201` | QA | Fairness audit checklist run on final build | All checklist rows pass; violations filed with repro steps | 2 SP | `DES-201` |

---

## 3. Estimation Rules

1. **Estimate in relative story points, convert to calendar only via measured velocity.** Three sprints of data beats any upfront conversion table. Before the first sprint closes, plan in ranges (5 SP = 3–8 days for a solo dev) and say so.
2. **A ticket is estimable only if its acceptance criteria are checkable by someone other than its author.** "Make combat feel good" is not a ticket; "fodder dies in 4 light hits, hitstop ≥ 60 ms on confirm" is.
3. **Content tickets and system tickets never sit in the same estimate.** "10 quests" is content; "quest system" is the platform it runs on. Estimate the platform first — content estimates are meaningless until the schema exists.
4. **Reserve 20% of every sprint for unplanned work** — bugs from the previous sprint's features, playtest findings, integration surprises. A sprint planned at 100% capacity is a sprint that slips.
5. **Re-estimate anything untouched for two sprints.** A stale ticket's estimate is a guess about a codebase that no longer exists.

---

## 4. Sprint Cadence (Standard 2-Week Cycle)

- **Day 1 (Monday)**: Sprint Planning & Task Estimation (Planning Poker).
- **Day 2 - 8**: Core Development & Daily Standups (15 min).
- **Day 9 (Thursday)**: Feature Freeze & Internal Playtesting Build.
- **Day 10 (Friday)**: Sprint Review Demo & Retrospective.

**Rules that keep the cadence honest:**

- **The Day-9 build must run on the target platform**, not just the editor. A build that only exists in the editor has untested every platform-specific behaviour.
- **The sprint review shows gameplay, not slides.** Ten minutes of someone playing beats forty slides about what was built.
- **Definition of Done per ticket**: code reviewed (even solo — self-review against the checklist), acceptance criteria demonstrated, zero new warnings, and no known regressions. "Done but untested" is "not done".
- **Carry-over limit**: more than ~30% carry-over two sprints running means the sprint size or the estimation process is wrong — fix the process, not the plan.

---

## 5. Milestone-to-Sprint Mapping

Work backwards from the milestone gate, reserving the end:

| Milestone gate | Sprint structure |
| :--- | :--- |
| **Vertical Slice** | All VS DoD features complete **2 sprints before the gate**; final sprints are polish, bug-fix, and the DoD audit itself (see [vertical_slice_definition_of_done.md](./vertical_slice_definition_of_done.md)) |
| **Alpha** | Last sprint before the gate is systems-integration only — no new features, wire everything together end to end |
| **Publisher pitch** | Build + deck frozen one week before the meeting; the final week is rehearsal and build verification on the demo machine |

---

## 6. Risk Tracking

Maintain a live top-5 risk list with an owner and a trigger per risk. A risk without a trigger is a worry, not a plan:

| Risk | Signal (trigger) | Response |
| :--- | :--- | :--- |
| Core loop not fun at graybox stage | Day-3 playtest (see prototype skill's fail-fast rule) | Pivot or stop — before art production starts |
| Scope exceeds solo/small-team capacity | Sprint carry-over > 30% twice running | Cut scope against the GDD's priority list, not velocity |
| Key discipline missing (no animator, no audio) | Vertical Slice DoD items unownable | Descope to what the team can execute; adjust the DoD explicitly, not silently |
| Engine/tech unknown (custom netcode, new engine version) | Spike task exceeds its timebox | Timeboxed spike (≤ 1 sprint); if inconclusive, choose the boring option |
| Milestone date external and hard | Schedule health check: remaining SP ÷ velocity vs calendar | Cut scope weekly; never compress testing at the end |

---

## 7. Scope Boundary

**This skill covers planning up to and through the Vertical Slice gate.** The Alpha → Beta → Gold milestones are the *shape* of the remaining schedule, not its content — and they are where 60–80% of a project's calendar and budget actually go.

For the execution detail of those phases, use **`game-ship-and-cert`**: test strategy and bug triage, build pipeline and version control, platform certification requirements (several of which are architectural and must be built at Alpha), age ratings, compliance, and the launch runbook.

Two dependencies worth planning around explicitly:

| Vertical Slice DoD item | Requires |
| :--- | :--- |
| "Enemy AI displaying functional behaviour trees" | `game-ai-behavior-architect` — behaviour tree architecture, perception, and telegraph timing |
| Any quest, objective, or dialogue content in the slice | `game-quest-narrative-architect` — quest state machine and save serialization |

Both are commonly scheduled as a single "implement AI" or "implement quests" ticket and both are systems, not tasks. Estimate them as such.
