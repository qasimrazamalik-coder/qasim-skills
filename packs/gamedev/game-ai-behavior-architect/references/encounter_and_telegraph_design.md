# Encounter & Telegraph Design

Telegraph timing derived from human reaction latency, attack readability rules, boss phase structure, and the difficulty axes that preserve fairness.

---

## 1. The Reaction Latency Budget

A telegraph is not "long enough to see". It must cover the entire chain from photons to the player's avatar actually being invulnerable. Budget every link.

| Link | Duration | Notes |
| :--- | :--- | :--- |
| Display latency | `8 – 25 ms` | Panel + frame presentation |
| Visual perception | `~80 ms` | Stimulus reaches conscious processing |
| **Simple reaction** (one known response) | `200 – 250 ms` | Total, including the perception above |
| **Choice reaction** (which of several responses) | `350 – 450 ms` | The relevant figure for combat with multiple attack types |
| Input polling + engine processing | `16 – 33 ms` | One to two frames at 60 Hz |
| Dodge startup frames before invulnerability | `50 – 100 ms` | From the character controller spec |

**Working floor for a reactively-dodgeable attack that requires identifying *which* attack it is:**

$$T_{\text{telegraph}} \ge 400\text{ ms (choice reaction)} + 33\text{ ms (input)} + 80\text{ ms (dodge startup)} \approx 510\text{ ms}$$

Round to **`0.5 s` as the absolute minimum** and treat `0.6 – 0.7 s` as the comfortable target for a standard attack. These are population averages; a competitive audience sits below them and an accessibility-conscious design sits well above.

### 1.1 Attack tiers

| Tier | Wind-up | Reactively dodgeable? | Intended counterplay |
| :--- | :--- | :--- | :--- |
| **Poke / jab** | `0.20 – 0.35 s` | **No** | Spacing and pre-emption. Must do low damage — it will land. |
| **Standard** | `0.45 – 0.65 s` | Yes | Dodge or block on reaction |
| **Heavy** | `0.80 – 1.20 s` | Yes, comfortably | Dodge and punish during recovery |
| **Unblockable / signature** | `1.20 – 2.00 s` | Requires a *specific* response | Unique cue; positional or mechanical answer |

**The poke tier is the one designers get wrong.** A `0.3 s` attack is below the choice-reaction floor, so it *will* connect against an attentive player. That is acceptable only if its damage is priced as unavoidable chip damage. A fast attack with heavy damage is a random damage event wearing an animation.

### 1.2 Recovery is as important as wind-up

$$T_{\text{recovery}} \ge T_{\text{player punish window}}$$

An enemy that recovers faster than the player's fastest attack can land cannot be punished, so dodging yields nothing and the fight becomes attrition. Heavy attacks need recovery windows of `0.4 – 0.8 s` — long enough for one or two player hits. This is what makes dodging *rewarding* rather than merely *necessary*.

---

## 2. Readability: Four Channels

Every attack must be identifiable through **at least three** of these, because any single channel can be missed or unavailable.

| Channel | Implementation | Fails when |
| :--- | :--- | :--- |
| **Silhouette** | Distinct wind-up pose readable at gameplay distance, in shadow, from behind | Camera is close, VFX occludes, or two attacks share a pose |
| **Colour / VFX** | Convention-consistent glow on the weapon or body | Player is colour-blind, or the scene is visually noisy |
| **Audio** | Unique, front-of-mix sting at wind-up start | Player has audio off, is deaf, or the mix is crowded |
| **Timing rhythm** | Consistent cadence per attack type | Attack speed is randomised |

**Silhouette first.** It is the only channel that works at every distance, in every lighting condition, with audio off, and for colour-blind players. If an attack is only distinguishable by its VFX colour, it is not readable.

### 2.1 Colour convention

Pick one and hold it across the entire game:

| Colour | Meaning |
| :--- | :--- |
| **Red / orange** | Unblockable — must dodge or move |
| **Blue / white flash** | Parryable — precise timing rewarded |
| **Yellow** | Blockable, chip damage through guard |
| **Purple / green** | Status or debuff application |

**Never encode meaning in colour alone** (per `game-design-architect` → `edge_cases_and_accessibility.md`). Pair each colour with a distinct shape or particle motif: red with an upward spike burst, blue with a concentric ring. A colour-blind player then reads shape; everyone else reads both.

### 2.2 Anti-readability patterns

| Pattern | Why it breaks |
| :--- | :--- |
| Shared wind-up animation with different outcomes | The player learns the tell, then is punished for using it. Reads as cheating. |
| Randomised wind-up duration | Destroys learnable timing; converts skill into a coin flip |
| Telegraph VFX spawned behind the enemy relative to the camera | Invisible exactly when it matters |
| Attack that tracks the player through its entire wind-up | Removes dodging-by-movement; only i-frames work |
| Off-screen attack with no directional audio | Unavoidable by definition |
| Telegraph shorter than the player's own animation lock | Player is punished for a commitment they already made |

That last row is the subtlest: if the player's attack animation locks them for `0.5 s` and the enemy has a `0.4 s` telegraph, attacking is punished by something the player could not have avoided. **Enemy telegraph duration must exceed the player's longest common commitment.**

---

## 2.3 Poise: the interrupt budget

Telegraph and recovery describe what the enemy does to the player. **Poise describes what the player can do to the enemy mid-attack**, and without an explicit model you get one of two degenerate results: every hit staggers, so committed enemy attacks never land and heavy enemies are trivial; or nothing staggers, so player attacks have no felt impact and combat is a damage race.

```
poiseMax          120     # total interrupt resistance
poiseRegenDelay   2.0 s   # after last hit taken
poiseRegenRate    20 /s
staggerDuration   1.1 s   # on break
```

| Player action | Poise damage |
| :--- | :--- |
| Light attack | 15 |
| Heavy attack | 40 |
| Charged / weapon art | 60 |
| Parry | Full break |

At these numbers a light-attack build needs 8 hits to stagger a brute, a heavy build needs 3, and a parry is always the answer. That distribution *is* the build diversity — it is defined here, not in the weapon stats.

**Hyperarmor during the active frames** is the other half. An enemy whose attack can be interrupted during its damage window cannot threaten a player who simply attacks into it, which deletes the spacing game entirely.

| Phase | Interruptible by |
| :--- | :--- |
| Wind-up, first ~25% | Any hit (this is the punish window for reading the tell early) |
| Wind-up, remainder | Stagger break only |
| Active frames | Stagger break only (hyperarmor) |
| Recovery | Any hit — this is the reward for dodging |

Publish the poise numbers alongside the attack table. A designer tuning weapon damage without them will produce a weapon that either staggers everything or nothing, and will not be able to tell which knob caused it.

---

## 3. Boss Encounter Structure

### 3.1 Phases

| Element | Guidance |
| :--- | :--- |
| Phase count | 2 for a mini-boss, 3 for a major boss. 4+ overstays unless the fight is the finale |
| Trigger | HP thresholds (`70%`, `35%`) or a mechanical event. Never a timer alone — it punishes cautious play and makes the fight unlearnable |
| Transition | Always telegraphed and always invulnerable-with-a-pause. An untelegraphed phase change kills players to something they had no way to anticipate |
| Move set | **Add**, do not replace. Replacing discards what the player just learned |
| Arena | Optional change in the final phase — new hazards or reduced space, not a new layout to relearn mid-fight |
| Checkpoint | Immediately before the fight, never before a cutscene. An unskippable cutscene on retry is the most-cited frustration in boss design |

### 3.2 The learning contract

A boss fight is a teaching sequence. Phase 1 introduces each attack in isolation with generous spacing; later phases combine them. If phase 1 opens with the full pattern at full density, the player cannot build the model the fight requires, and difficulty becomes attrition on retry count instead of mastery.

### 3.3 Reset cost

| Rule | Reason |
| :--- | :--- |
| Retry within `≤ 5 s` of death | Every second above that converts challenge into tedium |
| Skippable intro cutscene on retry | Mandatory on the second attempt onwards |
| Resources restored on retry | Otherwise the fight becomes unwinnable through a resource death spiral |
| Preserve phase progress **only** in very long fights | Generally do not: it undermines the learning contract |

---

## 4. Difficulty Scaling

### 4.1 Axes that preserve fairness

| Axis | Effect | Notes |
| :--- | :--- | :--- |
| **Cadence gap between damage windows** | Protects or removes the player's reaction opportunity | **Best single lever** — see the perception reference §6.1a. Raising it never hurts readability |
| **Concurrent attacker tokens** | Pressure without reducing readability | Strong, but has a ceiling past which fights become unparseable |
| **Decision-quality noise** | Enemies choose worse options without becoming slower or weaker | See §4.1a below. Preserves readability completely |
| Enemy damage | Raises stakes per mistake | Watch for one-shot thresholds; being killed with no chance to react is not difficulty |
| Enemy aggression / cooldowns | Less downtime | Keep telegraphs constant |
| Enemy composition | Forces prioritisation | Adding a support enemy changes a fight more than doubling health |
| Reaction delay (`0.5 s` → `0.2 s`) | Sharper opponents | Never below `0.2 s` |
| Aim error cone | Ranged lethality | Never to zero |
| Resource scarcity | Raises decision weight | |
| Checkpoint density | Raises cost of failure | |
| Enemy health | Longer fights | **Weakest lever** — inflates duration, not challenge. Use sparingly |

### 4.1a Decision-quality noise: the underused lever

Most difficulty scaling makes enemies **stronger** (more health, more damage) or **faster** (shorter telegraphs). Both have costs: health inflation lengthens fights without deepening them, and shortening telegraphs crosses the fairness line. A third option makes enemies **worse at deciding**, which costs nothing in readability.

Wherever the AI scores options — utility selection, target choice, ability choice, position choice — add uniform noise to the score before picking the maximum:

```csharp
/// <summary>
/// Perturbs an option score so lower difficulties pick suboptimally without
/// being slower, weaker, or less readable.
/// </summary>
private float ApplyDifficultyNoise(float score) {
    // _noiseFactor: 0.35 easy, 0.15 normal, 0.04 hard, 0 for a boss that should
    // never fumble. Deterministic per decision, not per frame, or the choice
    // flickers while the agent deliberates.
    return score * (1f + UnityEngine.Random.Range(-_noiseFactor, _noiseFactor));
}
```

| Difficulty | Noise | Player-visible effect |
| :--- | :--- | :--- |
| Story / assist | `±35%` | Enemies attack the wrong target, choose poor positions, waste cooldowns |
| Normal | `±15%` | Occasional visible mistakes; feels human |
| Hard | `±4%` | Near-optimal; punishes the player's own mistakes instead of its own |
| Boss / signature | `0%` | Deliberate, never fumbles — part of the character |

Two refinements worth the effort:

- **Drop a scoring term entirely at low difficulty** rather than only adding noise. Removing the "prefer the weakest target" term makes easy enemies spread damage harmlessly instead of focusing the fragile character down, which is far more forgiving than any health multiplier.
- **Never noise the fairness terms.** An enemy may pick a worse target or a worse position at any difficulty, but it must never noise its way into attacking from off-screen or ignoring the cadence gate. Noise applies to *preference*, never to *permission*.

### 4.2 Axes that must never scale

- **Telegraph duration below the `0.5 s` reaction floor.** This is the line between "hard" and "unfair", and it is a measurable line, not a matter of taste.
- **Perception through geometry.** No difficulty setting justifies an enemy seeing through a wall.
- **Aim accuracy to perfect.** A hitscan enemy that cannot miss is a scripted damage event.
- **Removing player counterplay.** Disabling dodge i-frames on higher difficulty invalidates the mechanic the game taught.
- **Attacks that track through the full wind-up.** Removes positional counterplay entirely.
- **Damage above a one-shot threshold from an unavoidable source.**

### 4.3 Accessibility interacts with all of it

The reaction-time floor is a *population average*. Players with motor or visual impairments, and older players, sit above it. Expose separately:

- Telegraph duration multiplier (`1.0×` – `2.0×`)
- Enemy damage multiplier
- Parry/dodge window multiplier
- Concurrent attacker cap
- Auto-dodge or slow-time assist toggle

Scaling the telegraph multiplier is the highest-value accessibility control in an action game, and it costs one float in the attack data.

---

## 5. Encounter Composition

| Principle | Application |
| :--- | :--- |
| **One new thing per encounter** | Introduce a new enemy alone before combining it |
| **Role mixing over count scaling** | 1 shielder + 2 ranged is more interesting than 5 melee |
| **Space defines the fight** | The same roster in a corridor versus an arena is two different encounters. Design space first |
| **Sightline control** | Ranged enemies need cover-able firing lines, or they are either trivial or oppressive |
| **Pacing valley after peak** | Per `game-design-architect`'s tension curve — a peak with no recovery reads as exhausting |
| **Legible entry** | The player should be able to survey the encounter before committing. Ambushes are a deliberate spice, not a default |

### 5.1 The introduction pattern

For every new enemy type:

1. **Isolate** — one instance, safe space, no time pressure. The player learns the tell.
2. **Pair** — with a familiar enemy. The player learns to prioritise.
3. **Combine** — with pressure or in a constrained space.
4. **Subvert** — a variant that breaks the learned rule, only after mastery is established.

Skipping step 1 is the most common encounter-design error. A new enemy first met inside a chaotic fight is never learned; it is only survived, and the player forms no model of it.

---

## 6. Fairness Audit

Run per enemy archetype and per boss before content lock.

### 6.1 Per attack

- [ ] Wind-up duration measured in-engine, not estimated, and at or above the tier floor
- [ ] Readable through **silhouette** at maximum gameplay camera distance
- [ ] Readable with **audio muted**
- [ ] Readable in a **colour-blind simulation** of all three types
- [ ] Distinct from every other attack in the same move set on at least two channels
- [ ] Recovery window long enough for at least one player punish
- [ ] Telegraph exceeds the player's longest common animation commitment
- [ ] Hitbox matches the visual — verified frame-by-frame with hitbox rendering enabled
- [ ] Cannot be initiated from off-screen without a directional audio cue
- [ ] Does not track the player through the entire wind-up

### 6.2 Per encounter

- [ ] Concurrent attacker cap enforced, verified with the token overlay
- [ ] No unavoidable damage at any point
- [ ] The player can always break line of sight from somewhere reachable
- [ ] Enemies do not spawn inside the player's melee range or behind them without a cue
- [ ] Death cause is identifiable from the last 2 seconds of footage
- [ ] Every enemy has counterplay the player has already been taught
- [ ] Encounter is completable at the minimum expected gear and level

### 6.3 The five-question death review

Record playtest deaths and answer, for each:

1. Could the player perceive the threat before it landed?
2. Did they have time to react, measured against §1?
3. Did they have a tool to respond with, and had the game taught it?
4. Can they articulate what killed them?
5. Do they blame themselves or the game?

**Question 5 is the one that matters.** A player who says "I should have dodged" will retry. A player who says "that came out of nowhere" will not, and the fix is never to make the attack weaker — it is to make it legible.
