# Perception, Threat & Group Coordination

Sensing, memory, target selection, and the group-level arbitration that makes multi-enemy combat playable.

---

## 1. Why Binary Detection Fails

`bool canSeePlayer` produces AI that is impossible to make fair:

- Detection is instant, so the player has no window to react to being spotted.
- There is no gradient, so stealth has no tension and no feedback.
- It flickers when line of sight is intermittent, causing the agent to alternate between combat and patrol every frame.
- The player cannot tell how close they are to being caught, so failure feels arbitrary.

**Perception must be a continuous value with hysteresis.** Everything below follows from that.

---

## 2. Graduated Awareness Model

Each agent maintains `awareness ∈ [0, 1]` per potential target. It fills while the target is sensed and decays otherwise.

$$\text{fillRate} = R_{\text{base}} \times f_{\text{dist}} \times f_{\text{angle}} \times f_{\text{stance}} \times f_{\text{light}} \times f_{\text{cover}}$$

| Factor | Formula / values | Notes |
| :--- | :--- | :--- |
| $R_{\text{base}}$ | `1.6 /s` | Tuning knob; 1.6 gives ~0.6 s detection under ideal conditions |
| $f_{\text{dist}}$ | $1 - \left(\dfrac{d}{d_{\max}}\right)^{1.5}$ | Falls off gently near the agent, sharply at the edge |
| $f_{\text{angle}}$ | `1.0` focal (±30°), `0.5` mid (±30–60°), `0.2` peripheral (±60–95°) | Discrete bands read more clearly than a smooth curve |
| $f_{\text{stance}}$ | `1.0` sprinting, `0.8` walking, `0.45` crouched, `0.25` prone/still | The player's main lever |
| $f_{\text{light}}$ | `1.0` lit, `0.55` shadow, `0.3` dark | Sample the light probe at the target |
| $f_{\text{cover}}$ | `1.0` exposed, `0.5` partial | From the multi-point LOS test in §3 |

**Decay:** `0.35 /s` while unsensed, but **only after a 1.5 s grace period**. The grace window is what stops awareness collapsing when the target passes behind a pillar for a fraction of a second, and it is the difference between an agent that seems to have object permanence and one that seems senile.

### 2.1 Thresholds with hysteresis

| Awareness | State | Behaviour | Player feedback |
| :--- | :--- | :--- | :--- |
| `0.0 – 0.25` | Unaware | Patrol / idle | None |
| `0.25 – 0.60` | Suspicious | Stop, turn toward stimulus, bark "…what was that?" | Meter appears, low |
| `0.60 – 0.99` | Investigating | Move to last known position, search | Meter high, directional indicator |
| `1.0` | Alerted | Full combat, propagate alert to allies | Meter full, alert sting |

Exit thresholds sit **below** entry thresholds: leave Alerted at `0.75`, leave Investigating at `0.40`. Without this the agent oscillates at the boundary.

### 2.2 Show the meter

**If the player cannot see their awareness level, stealth is guesswork, not a mechanic.** The detection meter is not a UI accessibility concession; it is the mechanic's only feedback channel. Games that hide it produce players who reload saves rather than play the system.

---

## 3. Sight Implementation

### 3.1 Multi-point line of sight

A single raycast to the target's centre produces two visible bugs: an enemy that sees you through a knee-high wall (centre visible, body hidden), and one that cannot see you when only your head is exposed.

```csharp
// Sample three points. Cheap, and resolves both partial-cover cases correctly.
private static readonly Vector3[] SamplePoints = {
    new(0f, 1.65f, 0f),   // head
    new(0f, 1.05f, 0f),   // chest
    new(0f, 0.35f, 0f),   // legs
};

/// <summary>Returns the fraction of sample points with clear line of sight, 0..1.</summary>
private float EvaluateVisibility(Transform target) {
    Vector3 eye = _eyeTransform.position;
    int visible = 0;

    for (int i = 0; i < SamplePoints.Length; i++) {
        Vector3 point = target.position + SamplePoints[i];
        Vector3 delta = point - eye;

        // QueryTriggerInteraction.Ignore matters: trigger volumes for audio
        // zones and quest regions would otherwise block sight.
        if (!Physics.Raycast(eye, delta.normalized, delta.magnitude,
                             _sightBlockerMask, QueryTriggerInteraction.Ignore)) {
            visible++;
        }
    }
    return (float)visible / SamplePoints.Length;
}
```

Map the result onto $f_{\text{cover}}$: `0` → unsensed, `0.33–0.66` → partial (`0.5`), `1.0` → exposed (`1.0`).

**Use a dedicated `sightBlockerMask`.** Casting against `AllLayers` means foliage, dropped items, corpses, and other enemies block vision, producing an AI that is blind in a crowd.

### 3.1a Unconditional proximity detection

A sight cone alone produces an agent that is genuinely blind to someone standing directly behind it, touching it. That is correct for a stealth game's *stated* rules and absurd everywhere else — players read it as broken, not as exploitable.

```csharp
// Inside this radius, detection ignores the FOV cone entirely. Breathing,
// footsteps, and body heat are all plausible in-fiction justifications; the
// real reason is that the alternative looks stupid.
[SerializeField] private float _proximityDetectRadius = 4f;

private bool IsWithinProximityDetection(Transform target) {
    // Still requires line of sight -- a target on the other side of a wall
    // one metre away must not be detected.
    if (Vector3.SqrMagnitude(target.position - transform.position)
        > _proximityDetectRadius * _proximityDetectRadius) return false;
    return EvaluateVisibility(target) > 0f;
}
```

Feed it as a full-strength awareness contribution, bypassing $f_{\text{angle}}$ but **not** $f_{\text{cover}}$. Tune the radius against the stealth fantasy: `4 m` for a brute, `1.5 m` for a game where back-stabbing is a core verb.

### 3.2 Cost control

Sight checks are the second-largest AI cost after pathfinding.

- Early-out on **range** before **angle** before **raycast**, in that order — each is an order of magnitude cheaper than the next.
- Only test the player and squad-relevant targets; do not do all-pairs.
- Throttle to the AI tick rate, not the frame rate.
- Off-screen agents beyond ~40 m can drop to one sample point.

---

## 4. Hearing, Memory and Search

### 4.1 Noise events

Hearing is an event system, not a query. Emitters publish; listeners in range respond.

| Noise | Radius | Awareness contribution |
| :--- | :--- | :--- |
| Silent movement (prone) | `0 m` | — |
| Crouch walk | `3 m` | `+0.10` |
| Walk | `8 m` | `+0.20` |
| Sprint | `16 m` | `+0.35` |
| Melee impact | `12 m` | `+0.50` |
| Suppressed gunshot | `20 m` | `+0.60` |
| Unsuppressed gunshot | `60 m` | `1.0` (instant alert) |
| Body fall / breaking object | `18 m` | `+0.70` |
| Thrown distraction object | `14 m` | `+0.40`, and sets last-known-position to the **impact point** |

Attenuate through geometry: reduce the effective radius by ~50% per wall between emitter and listener, using the same blocker mask as sight. Hearing that ignores walls means players cannot reason about it.

The distraction row is the important one: a thrown object must set the investigation target to where it *landed*, not where it was thrown from. Getting this backwards makes the distraction mechanic actively harmful to the player.

### 4.2 Memory and search

```csharp
public struct PerceptionMemory {
    public Vector3 LastKnownPosition;
    public Vector3 LastKnownVelocity;
    public float   LastSeenTime;
    public bool    IsValid;
}
```

Search behaviour, in order:

1. **Move to last known position.** Non-negotiable — an agent that loses sight and immediately returns to patrol makes breaking line of sight trivially safe.
2. **Extrapolate.** Search a cone in the direction of `LastKnownVelocity`, out to `speed × timeSinceSeen`, capped (~8 m). This is what makes "they're actually looking for me" legible.
3. **Sweep nearby cover.** Pick 2–4 cover points near the last known position, visit in nearest-first order.
4. **Give up after a timeout** (12–20 s). Return to patrol with an elevated baseline awareness (`0.25`) for a further 60 s, so the area stays "hot".

**Never let an agent give up instantly, and never let it search forever.** The first makes stealth trivial; the second makes a failed stealth attempt unrecoverable, forcing a reload — which players experience as the game refusing to let them continue.

### 4.3 Alert propagation

| Rule | Value | Reason |
| :--- | :--- | :--- |
| Propagation requires line of sight or a shout radius | `20 m` | Telepathic alerting is the most-complained-about stealth failure |
| Propagation delay | `0.4 – 0.8 s` | Gives the player a window to silence the spotter |
| Received awareness | `0.6`, not `1.0` | Allies investigate rather than instantly locking on |
| Received last-known-position | Copied from the spotter | Allies converge on the right place |
| Propagation hops | Max 2 | Prevents one shout alerting the whole level |

---

## 5. Threat Tables and Target Selection

Needed as soon as the player is not the only possible target (companions, summons, multiplayer).

$$\text{threat}_{i} = \sum \left( \text{damage} \times w_d + \text{healing} \times w_h \right) \times \text{decay}(t) + \text{taunt} + \text{proximityBonus}$$

| Term | Baseline | Notes |
| :--- | :--- | :--- |
| $w_d$ damage weight | `1.0` | |
| $w_h$ healing weight | `0.5` | Healers draw attention without dominating |
| decay | `×0.5` per `10 s` | Old damage stops mattering |
| taunt | `+9999`, expires | Hard override for tank mechanics |
| proximityBonus | `+20%` within `3 m` | Melee enemies prefer reachable targets |

### 5.1 Switching hysteresis

```csharp
// A challenger must beat the incumbent by a clear margin, and the incumbent must
// have been held for a minimum dwell time. Without both, two similar targets
// cause the enemy to pivot every tick, which reads as a broken animation.
private const float SwitchThreshold = 1.25f;   // 25% higher threat required
private const float MinTargetDwell  = 1.5f;    // seconds

private bool ShouldSwitchTarget(Actor challenger, float challengerThreat) {
    if (_currentTarget == null) return true;
    if (Time.time - _targetAcquiredTime < MinTargetDwell) return false;
    return challengerThreat > GetThreat(_currentTarget) * SwitchThreshold;
}
```

---

## 6. Group Coordination

**This is the single highest-impact system in this reference.** Eight enemies each independently deciding to attack produces eight simultaneous attacks, which no player can read or respond to. The fix is arbitration at the squad level.

### 6.1 Attack tokens

A squad holds a fixed number of attack permits. An agent must hold one to commit to an attack.

**Limiting the token count is necessary but not sufficient.** Two token holders can still land their active frames in the same 100 ms, which is exactly the unreadable simultaneous hit the system exists to prevent. A complete coordinator arbitrates on three axes: **how many** may attack, **when** their damage windows may land, and **whose turn** it is.

```csharp
/// <summary>
/// Squad-level attack arbitration on three axes: concurrency, cadence, and fairness.
/// The token count is the primary difficulty dial and the primary readability dial
/// simultaneously.
/// </summary>
public class SquadCoordinator {
    private class TokenGrant {
        public float GrantedAt;
        public int   AttacksUsed;
    }

    private readonly int   _maxConcurrentAttackers;
    private readonly float _tokenTimeout;
    private readonly int   _maxAttacksPerGrant;
    private readonly float _yieldCooldown;
    private readonly float _minCadenceGap;

    private readonly Dictionary<Actor, TokenGrant> _tokenHolders = new();
    private readonly Dictionary<Actor, float> _ineligibleUntil = new();
    private readonly Dictionary<Actor, float> _lastAttackTime = new();

    // When the most recent committed attack's damage window is scheduled to open.
    private float _lastCommittedWindowTime = float.NegativeInfinity;

    public SquadCoordinator(
        int maxConcurrentAttackers = 2,
        float tokenTimeout = 4f,
        int maxAttacksPerGrant = 2,
        float yieldCooldown = 1.5f,
        float minCadenceGap = 0.4f) {
        _maxConcurrentAttackers = maxConcurrentAttackers;
        _tokenTimeout = tokenTimeout;
        _maxAttacksPerGrant = maxAttacksPerGrant;
        _yieldCooldown = yieldCooldown;
        _minCadenceGap = minCadenceGap;
    }

    public bool TryAcquireAttackToken(Actor agent) {
        if (_tokenHolders.ContainsKey(agent)) return true;   // idempotent re-request

        ExpireStaleTokens();

        if (_ineligibleUntil.TryGetValue(agent, out float until) && Time.time < until) return false;
        if (_tokenHolders.Count >= _maxConcurrentAttackers) return false;

        _tokenHolders[agent] = new TokenGrant { GrantedAt = Time.time, AttacksUsed = 0 };
        return true;
    }

    /// <summary>
    /// Cadence gate. Called by the agent immediately before committing to a
    /// wind-up, with the delay until its damage window opens. Denies the commit
    /// if that window would land too close to the previous one.
    ///
    /// Without this, two token holders whose wind-ups differ in length can open
    /// their damage windows in the same frame. The player sees two unrelated
    /// animations and takes two hits with one reaction opportunity, which reads
    /// as unfair regardless of how well each attack is individually telegraphed.
    /// </summary>
    public bool TryCommitAttack(Actor agent, float windupDuration) {
        if (!_tokenHolders.TryGetValue(agent, out var grant)) return false;

        float windowOpensAt = Time.time + windupDuration;
        if (windowOpensAt - _lastCommittedWindowTime < _minCadenceGap) return false;

        _lastCommittedWindowTime = windowOpensAt;
        _lastAttackTime[agent] = Time.time;
        grant.AttacksUsed++;

        // Rotate the token after N attacks so one agent cannot monopolise it
        // while its squadmates stand and watch.
        if (grant.AttacksUsed >= _maxAttacksPerGrant) {
            ReleaseAttackToken(agent);
            _ineligibleUntil[agent] = Time.time + _yieldCooldown;
        }
        return true;
    }

    public void ReleaseAttackToken(Actor agent) => _tokenHolders.Remove(agent);

    /// <summary>
    /// Fairness score for a pending request. Higher wins when several agents
    /// contend for the same free token.
    ///
    /// The starvation term is the load-bearing part: pure first-come or
    /// pure nearest-first grants let a badly-positioned agent wait forever,
    /// which players read as broken AI rather than as restraint.
    /// </summary>
    public float ScoreRequest(Actor agent, Vector3 targetPos) {
        float distance = Vector3.Distance(agent.transform.position, targetPos);
        float proximityScore = Mathf.Clamp01(1f - distance / 12f);

        float last = _lastAttackTime.GetValueOrDefault(agent, float.NegativeInfinity);
        float waited = float.IsNegativeInfinity(last) ? 10f : Time.time - last;
        float starvationScore = Mathf.Clamp01(waited / 8f);

        return proximityScore + starvationScore * 1.5f;
    }

    /// <summary>
    /// Safety net for the leak described in behavior_tree_architecture.md 3.2.
    /// An agent that dies, is stunned, or is aborted without releasing would
    /// otherwise hold a token forever and freeze the encounter.
    /// </summary>
    private void ExpireStaleTokens() {
        if (_tokenHolders.Count == 0) return;
        float now = Time.time;
        // Iterate a snapshot: removing during enumeration invalidates the enumerator.
        foreach (var pair in _tokenHolders.ToArray()) {
            if (pair.Key == null || !pair.Key.IsAlive || now - pair.Value.GrantedAt > _tokenTimeout) {
                _tokenHolders.Remove(pair.Key);
            }
        }
    }
}
```

Keep the timeout even after the abort paths are correct. It converts a class of hard-freeze bugs into a brief hesitation, which is the right trade in a shipped build.

### 6.1a Cadence gap values

| Difficulty | `minCadenceGap` | Player experience |
| :--- | :--- | :--- |
| Story / assist | `0.8 s` | Every incoming hit gets its own reaction window |
| Normal | `0.4 s` | Attacks feel like a conversation, not a pile-on |
| Hard | `0.15 s` | Overlapping pressure, still individually parseable |
| No gate | — | Simultaneous hits; unreadable regardless of telegraph quality |

**The cadence gap is a better difficulty lever than the token count**, because raising it protects readability while raising the token count eventually destroys it. Tune the gap first.

### 6.1b Enforce the off-screen rule in the token gate

The fairness constraint "no attacks from where the player cannot see them" (§7) is usually written as a checklist item and then violated by a system that does not know about it. **Make the token system enforce it:**

```csharp
/// <summary>
/// Denies attack tokens to agents outside the player's view arc. They reposition
/// into view instead, which converts an unfair hit into visible pressure.
/// </summary>
private bool IsEligibleByArc(Actor agent, Transform player) {
    Vector3 toAgent = agent.transform.position - player.position;
    float angle = Vector3.Angle(player.forward, toAgent);

    // Inside the player's front arc: always eligible.
    if (angle <= _frontArcDegrees * 0.5f) return true;   // e.g. 140 degrees total

    // Behind the player: eligible only once they have had ample opportunity to
    // look around. Without this escape hatch, a stationary player is immune to
    // everything behind them and the encounter stalls into a stalemate.
    return _playerStationaryTime > _backArcGraceSeconds;  // e.g. 3 s
}
```

This is strictly better than only capping how many agents may occupy the front slots: the slot cap controls *where they stand*, this controls *who may hurt you*, and the second is the one the player experiences as fair or unfair.

### 6.1c Separate token pools per attack class

One pool for everything means a high-impact signature move competes with a routine swing and lands as often. Give scarce attacks their own scarcer pool:

| Pool | Count | Governs |
| :--- | :--- | :--- |
| `melee` | 2 | Routine attacks |
| `charge` | 1 | Gap-closers and dashes — two simultaneous charges from different angles is unavoidable by construction |
| `signature` | 1 | Slow unblockables, grabs, area denial |

A single global cadence gate still applies **across** pools, or a charge and a melee swing can still land together.

### 6.1d Gate telegraph audio to token holders

Five agents each playing a wind-up sting produces noise in which no individual tell is audible — the telegraph channel is destroyed precisely when the encounter needs it most.

**Only token holders play telegraph audio.** Waiting agents are conveyed visually (posture, position, movement) and by low-priority barks. This costs one condition and preserves the audio channel that §2 of the encounter reference depends on.

### 6.2 Token counts

| Encounter | Concurrent attackers | Effect |
| :--- | :--- | :--- |
| Tutorial / early | `1` | Player learns one attack pattern at a time |
| Standard | `2` | Readable; forces target prioritisation |
| Hard difficulty | `3` | Near the ceiling of what is parseable |
| Swarm design | `4+`, low individual damage | Pressure through positioning, not per-hit threat |

Raising the token count is a **better** difficulty lever than raising enemy damage or health: it increases pressure without reducing readability or lengthening fights.

### 6.3 Engagement slots (spacing)

Agents without a token must not crowd the player — they should hold a ring position, which also makes them visible threats rather than an indistinct clump.

```csharp
/// <summary>
/// Reserves an angular slot around the target so waiting agents spread out
/// instead of stacking. Slot count typically 6-8 for a humanoid player.
/// </summary>
public Vector3 ReserveEngagementSlot(Actor agent, Vector3 targetPos, float radius) {
    int slot = _slotAssignments.TryGetValue(agent, out int existing)
        ? existing
        : AssignNearestFreeSlot(agent, targetPos);

    float angle = slot * (360f / _slotCount) * Mathf.Deg2Rad;
    return targetPos + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * radius;
}
```

Assign the **nearest free** slot rather than the next index, or agents visibly run around the player to reach an arbitrary position.

Two supporting rules:

- **Cap how many slots may occupy the front arc.** Without it, all eight agents crowd the player's facing and the flanks stay empty. Roughly 3 of 8 within the front 180°.
- **Differentiate navigation avoidance priority.** Token holders need to reach the player; waiters must yield. In Unity, lower `NavMeshAgent.avoidancePriority` wins — give holders `30` and waiters `60`, with a separation radius around `1.4 m`. Without this, a waiting agent physically blocks the attacker and the encounter stalls with nobody able to act.

### 6.3a Bark arbitration

Barks are squad state too. Five agents each firing an aggro line on the same frame produces noise, not characterisation.

Route every bark through a single squad-level queue: **one bark playing at a time, minimum ~2.5 s between them, and priority by specificity** (a reactive line about something the player just did outranks a generic aggro shout). Drop rather than queue anything stale — a bark about an event from six seconds ago is worse than silence.

This composes with the per-line `maxPlaysPerSave` rule in `game-quest-narrative-architect` → `dialogue_system_design.md` §5.

### 6.4 Squad behaviours worth the cost

| Behaviour | Effect | Cost |
| :--- | :--- | :--- |
| Flank assignment (one agent circles) | Punishes tunnel vision; teaches situational awareness | Low |
| Suppression + advance pairing | Reads as competence; creates real tactical pressure | Medium |
| Retreat when squad drops below 30% | Makes enemies feel alive; creates chase content | Medium |
| Call for reinforcements | Escalation pressure; must be capped or it snowballs | Low |
| **Friendly fire between enemies** | Sweeps and AoE stagger other enemies. Rewards the player for grouping them, and makes big attacks legible as dangerous to everyone | Very low |
| Staggered approach (arrive over 1–2 s, not simultaneously) | Removes the "wall of enemies" feel | Very low |

The last two rows are nearly free and disproportionately effective.

**Staggered approach:** a `0.2–0.6 s` randomised delay before each agent begins its approach transforms how an encounter reads, for one float.

**Friendly fire** is the more interesting one. Letting a brute's sweep stagger the brute beside it does three things at once: it teaches the player that positioning is a weapon, it makes the enemy's own big attacks feel physically real rather than player-targeted, and it gives crowded encounters a self-relieving valve. Restrict it to stagger and knockback rather than full damage — enemies killing each other removes player agency instead of rewarding it.

---

## 7. Fairness Constraints

Perception rules that must hold regardless of difficulty setting:

- [ ] No detection through geometry, ever — including by "elite" or "boss" enemies.
- [ ] No alert propagation without line of sight or an audible shout the player can hear.
- [ ] Ranged attacks only from agents the player could have seen; no shots from off-screen with no audio cue.
- [ ] Awareness gain is visible to the player before it completes.
- [ ] Reaction delay of at least `0.2 s` between the player entering view and the first hostile action.
- [ ] Agents never read player input, camera direction, or inventory state.
- [ ] Aim error is non-zero at all difficulties — a perfectly accurate hitscan enemy is indistinguishable from a scripted damage event.
- [ ] Losing the player is possible from every reachable position. If an arena has no breakable line of sight, stealth failure there is unrecoverable.
