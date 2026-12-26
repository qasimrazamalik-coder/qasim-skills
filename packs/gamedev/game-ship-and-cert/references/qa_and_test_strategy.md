# QA & Test Strategy

Severity taxonomy, triage, test types, what can actually be automated in a game, and the playtest protocol.

---

## 1. Severity Taxonomy

**Severity describes player impact. Priority describes when it gets fixed. They are separate fields and conflating them is the most common QA process failure.**

| Severity | Definition | Ship? |
| :--- | :--- | :--- |
| **S1 — Blocker** | Crash or hang; save data loss or corruption; progression blocked with no workaround; certification requirement violation; security or payment defect; legally required element missing | **Never** |
| **S2 — Critical** | A core feature does not work; a major system is exploitable; severe performance failure in normal play; a workaround exists but is non-obvious; audio or VO missing in a critical path | Only with a recorded waiver and a day-one patch commitment |
| **S3 — Major** | Noticeable defect with an obvious workaround; visual or audio error a player will see in normal play; balance outlier; localization error that changes meaning | Case by case |
| **S4 — Minor** | Cosmetic; rare; requires unusual steps; typo in non-critical text; minor clipping | Yes, tracked to a post-launch list |

### 1.1 Severity is not difficulty

A one-line fix for a progression blocker is S1. A two-week fix for a texture seam is S4. Teams that let estimated effort influence severity ship crashes and polish cosmetics — this is not a hypothetical failure mode, it is the default one without an explicit rule.

### 1.2 Priority matrix

| | Frequent | Occasional | Rare |
| :--- | :--- | :--- | :--- |
| **S1** | P0 — stop the line | P0 | P1 |
| **S2** | P1 | P1 | P2 |
| **S3** | P2 | P2 | P3 |
| **S4** | P3 | P3 | Backlog |

**Frequency must be measured, not guessed.** "Crashes sometimes" is not actionable. "Crashed on 7 of 20 attempts" is, and it also tells you whether a fix worked.

---

## 2. Bug Report Standard

A report missing any of these costs a round trip, and during cert a round trip can cost a submission window.

| Field | Requirement |
| :--- | :--- |
| Title | `[System] Symptom under condition` — greppable, no vague "broken" |
| Build number | Exact. "Latest" is unusable a day later |
| Platform / config | Device, OS version, graphics settings, input device |
| Repro steps | Numbered, from a clean boot, including any required save state |
| Frequency | `n/m attempts`. If not reproducible, say so explicitly |
| Expected vs actual | Both. "Doesn't work" omits the specification |
| Attachments | Video for anything visual; save file; full log; crash dump |
| Regression | Last known good build, if known — turns hours of bisecting into minutes |

**Attach the save file.** For a game, a save that reproduces the state is worth more than the repro steps, and it is the single highest-value habit to establish in a QA team.

---

## 3. Test Types

| Type | What it catches | When |
| :--- | :--- | :--- |
| **Functional** | Feature does not behave as specified | Continuous from Alpha |
| **Regression suite** | Previously fixed bugs returning | Every build |
| **Compliance / TRC** | Platform requirement violations | From Alpha (architectural ones), fully at RC |
| **Soak / stability** | Memory leaks, handle leaks, long-session drift | Nightly from Beta |
| **Compatibility** | Hardware and driver specific failures | Beta onward |
| **Performance** | Frame time regressions, hitching, load times | Every build, automated |
| **Save/load matrix** | Corruption, migration, cross-version, cloud conflict | Every build |
| **Localization (LQA)** | Truncation, overlap, wrong context, encoding | After content lock, in-game |
| **Accessibility** | Colour-only information, unremappable input, subtitle failures | Beta onward |
| **Balance / tuning** | Difficulty spikes, dominant strategies, economy drift | Continuous |
| **Monkey / fuzz** | Crashes from input the design never considered | Nightly, automated |

### 3.1 Soak testing specifics

Cert requires stability over durations no manual tester will sit through.

| Scenario | Duration | Pass criteria |
| :--- | :--- | :--- |
| Idle in menu | 24 h | No crash; flat memory |
| Idle in gameplay | 24 h | No crash; flat memory; no accumulating entities |
| Paused | 8 h | No crash; correct resume |
| Suspended / sleep | 8 h | Correct resume, no state loss (**cert requirement**) |
| Repeated level load | 500 cycles | Flat memory; no handle growth |
| Repeated save/load | 1,000 cycles | No corruption; flat memory |
| Combat loop | 12 h | Flat memory; pool sizes stable |

**"Flat memory" means the graph, not the endpoint.** A build that ends at the same figure it started may still have leaked and been rescued by a GC that will not happen on a memory-constrained console. Capture and inspect the curve.

The repeated-level-load and combat-loop rows are where object pool and event bus leaks surface — precisely the defects covered in `game-tech-architect` → `design_patterns_bible.md`.

### 3.2 The save/load matrix

Test every cell, not the diagonal:

| | Save in | Load in |
| :--- | :--- | :--- |
| Same build | ✓ | ✓ |
| Older build → newer | — | ✓ migration path |
| Newer build → older | — | ✓ must refuse gracefully, not corrupt |
| Mid-cutscene / mid-transition | ✓ | ✓ |
| Storage full | ✓ must fail gracefully | — |
| Storage removed mid-write | ✓ must not corrupt | — |
| Cloud conflict (divergent) | — | ✓ must prompt, never auto-pick |
| Corrupted primary | — | ✓ must fall back to backup |

The "newer build → older" row is skipped almost universally and is a real scenario: players roll back after a bad patch, or switch off a beta branch.

---

## 4. What Can Actually Be Automated

Games resist end-to-end automation, but the parts that *are* automatable are the parts that break silently.

### 4.1 High value, low cost

| Target | Approach |
| :--- | :--- |
| **Pure logic** — damage formulas, XP curves, economy math, crit expectation | Unit tests. Fast, stable, and they catch balance regressions from a "harmless" refactor |
| **Save migration** | One test per migrator against a **captured real save** from that version, stored as a fixture |
| **Quest graph validity** | The validator in `game-quest-narrative-architect/scripts/` in CI |
| **Data asset validation** | Every item has an icon, every localization key resolves, every prefab reference is non-null |
| **Boot smoke test** | Launch, load each level, idle 30 s, exit cleanly. Catches most integration breaks within minutes |
| **Performance capture** | Fixed camera path per level, capture frame times, fail the build on a regression beyond a threshold |
| **Monkey test** | Random input at high rate. Finds crashes no designed test would; run nightly on every level |

### 4.2 Low value or infeasible

- Whether the game is fun. Not automatable and not worth attempting.
- Most visual correctness. Screenshot comparison has a false-positive rate that trains teams to ignore it; restrict it to UI layout, where it works well.
- Full playthrough scripted bots. Extremely brittle against content change; the maintenance cost exceeds the value except for a very short critical path.
- Feel and game juice. Human evaluation only.

### 4.3 Performance regression gate

```
Per commit, per platform target:
  1. Load the perf test level
  2. Run the fixed camera path (60 s, deterministic)
  3. Capture: mean frame time, 95th percentile, 99th percentile, peak GC/allocation
  4. Fail if any metric regresses > 5% versus the rolling baseline
```

**Gate on the 99th percentile, not the mean.** A build with an unchanged mean and a doubled 99th percentile is a build that now hitches, and hitching is what players perceive as bad performance.

---

## 5. Playtest Protocol

Playtesting produces bad data when run casually. The rules exist to stop the team contaminating the result.

| Rule | Reason |
| :--- | :--- |
| Fresh players for onboarding tests | Anyone who has seen the build cannot evaluate first-time comprehension |
| **Do not help. Do not answer questions during play** | Every hint destroys the data point you are there to collect |
| Record screen and face/audio | Where they look and when they sigh is the finding |
| Think-aloud protocol | Ask them to narrate intent; the gap between intent and action is the design defect |
| No developers in the room, or silent if present | Testers self-censor and try to please |
| Timestamp confusion, do not interpret it live | Interpretation happens after, from the recording |
| Ask questions only after the session | Questions during play change behaviour |
| Test one hypothesis per session | "Is it fun?" yields nothing. "Do they find the grapple without prompting?" yields a decision |

### 5.1 Signals worth more than opinions

| Signal | Interpretation |
| :--- | :--- |
| Time to first successful use of a mechanic | Affordance clarity |
| Number of retries before quitting an encounter | Distinguishes hard-and-fun from opaque |
| Where the session ended | Where pacing failed |
| Verbs never used | Undiscoverable, or dominated by an alternative |
| Menu re-opens per minute | UI comprehension failure |
| Death location clusters | Unfair or unreadable encounters |

**What players say they want and what the telemetry shows they do will conflict.** Design for the behaviour; use the stated preference to understand the motivation behind it.

---

## 6. Triage Cadence

| Phase | Cadence | Attendees |
| :--- | :--- | :--- |
| Alpha | Twice weekly | QA lead, tech lead, producer |
| Beta | Daily | Add discipline leads |
| Content lock → RC | Daily, plus a standing bug-bar review | Full leads group |
| Cert | Twice daily | Whoever can decide |

**Define the bug bar in writing before Beta.** "Which S3s ship" is a decision that must be made once, as a policy, rather than re-argued per bug for eight weeks. The policy is the artefact; the individual decisions follow from it.
