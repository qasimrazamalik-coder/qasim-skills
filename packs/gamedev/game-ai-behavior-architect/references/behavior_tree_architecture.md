# Behaviour Tree Architecture

Node taxonomy, tick and interrupt semantics, blackboard design, and a working implementation.

Behaviour trees are simple to describe and consistently implemented wrong in three specific places: **resume semantics**, **abort/cleanup**, and **tick budget**. Each has its own section below.

---

## 1. Node Status

Every node returns one of three statuses per tick:

| Status | Meaning | Parent's obligation |
| :--- | :--- | :--- |
| `Success` | Completed its goal this tick | Advance |
| `Failure` | Cannot complete | Handle or propagate |
| `Running` | In progress, needs more ticks | Stop descending; resume here next tick |

`Running` is the status that makes behaviour trees work and is the source of most bugs. A node that returns `Running` has **claimed the tree** until it resolves or is aborted.

---

## 2. Node Taxonomy

### 2.1 Composites (multiple children)

| Node | Semantics | Reads as |
| :--- | :--- | :--- |
| `Sequence` | Tick children in order. Any `Failure` → `Failure`. All `Success` → `Success`. | **AND** / "do these in order" |
| `Selector` | Tick children in order. Any `Success` → `Success`. All `Failure` → `Failure`. | **OR** / "try these until one works" |
| `Parallel` | Tick all children. Resolve on a policy: `RequireOne` or `RequireAll`. | "do these at once" |
| `RandomSelector` | Selector over a weighted shuffle. | "vary the approach" |

**The root is almost always a Selector**, with children ordered by descending priority: flee → react to damage → attack → approach → patrol → idle. This ordering *is* the AI's priority system, and making it visible to designers is the main reason to use a behaviour tree at all.

### 2.2 Decorators (exactly one child)

| Node | Semantics | Use |
| :--- | :--- | :--- |
| `Inverter` | Flip `Success`/`Failure`; pass `Running` | "if not..." |
| `Succeeder` | Always `Success` once the child resolves | Optional steps in a Sequence |
| `Guard` / `Condition` | Tick child only while a predicate holds | The main gating mechanism |
| `Cooldown` | `Failure` until N seconds since last success | Ability cooldowns |
| `TimeLimit` | `Failure` if child exceeds a duration | Escape hatch for stuck actions |
| `Repeat` | Re-tick child N times or until failure | Bursts |
| `UntilFail` | Re-tick until child fails | Loops |

### 2.3 Leaves

- **Actions** mutate the world: `MoveTo`, `PlayAttack`, `Reload`, `Bark`, `RequestAttackToken`.
- **Conditions** only read: `HasTarget`, `IsInMeleeRange`, `HealthBelow(0.3)`, `HasAttackToken`.

**Never let a Condition mutate.** A condition with a side effect fires an unpredictable number of times per second depending on where it sits in the tree, and the resulting bug appears as "the AI sometimes does the thing twice".

---

## 3. Tick and Resume Semantics

### 3.1 Tick from the root every time

The tree is re-evaluated from the root on every AI tick. This is what makes behaviour trees *reactive*: a high-priority branch (flee at low health) can take over from a lower one (attack) simply by succeeding its guard earlier in the traversal.

The consequence: composites must remember where they were, or a `Sequence` mid-way through a three-step plan restarts at step one on every tick and never finishes.

```
Selector (root)
├── Sequence: Flee            [guard: health < 30%]     <- checked first, every tick
├── Sequence: Attack          [guard: has target + in range]
│   ├── RequestAttackToken
│   ├── FaceTarget
│   ├── PlayWindup            <- returns Running for 0.5 s
│   └── PlayAttack
└── Patrol
```

While `PlayWindup` is `Running`, the next tick still re-evaluates the flee guard first. If health drops below 30% mid-windup, the flee branch takes over — which is exactly the desired reactivity, **and** exactly the case that requires correct aborting.

### 3.2 Abort is not optional

When a higher-priority branch pre-empts a running subtree, every node in that subtree must be told to clean up. Skipping this produces the classic symptoms:

| Missing cleanup | Symptom |
| :--- | :--- |
| `MoveTo` not cancelled | Agent keeps walking to a stale destination while playing an unrelated animation |
| Attack token not released | The token pool drains; other enemies stand and stare forever |
| Windup timer not reset | Next attack fires instantly with no telegraph — an unfair hit with no visible cause |
| Animation not cancelled | Animation and behaviour desynchronise permanently |
| Navmesh reservation held | Agents cannot path through a slot nobody occupies |

**The attack-token leak is the highest-severity version.** It converts a reactive AI into a frozen one, minutes after combat starts, and looks like a completely unrelated bug.

### 3.3 Implementation

```csharp
using System.Collections.Generic;

public enum NodeStatus { Success, Failure, Running }

/// <summary>
/// Base behaviour tree node. Nodes are stateful per agent -- a tree instance is
/// never shared between agents.
/// </summary>
public abstract class BtNode {
    protected bool _isRunning;

    public NodeStatus Tick(BtContext ctx) {
        if (!_isRunning) {
            OnEnter(ctx);
            _isRunning = true;
        }

        NodeStatus status = OnTick(ctx);

        if (status != NodeStatus.Running) {
            OnExit(ctx, status);
            _isRunning = false;
        }
        return status;
    }

    /// <summary>
    /// Pre-empted by a higher-priority branch. Must release every resource and
    /// reset every timer this node owns, then recurse into children.
    /// Called on nodes that are Running, never on idle nodes.
    /// </summary>
    public virtual void Abort(BtContext ctx) {
        if (!_isRunning) return;
        OnExit(ctx, NodeStatus.Failure);
        _isRunning = false;
    }

    protected virtual void OnEnter(BtContext ctx) { }
    protected abstract NodeStatus OnTick(BtContext ctx);
    protected virtual void OnExit(BtContext ctx, NodeStatus status) { }
}

/// <summary>Runs children in order until one fails. Remembers its position across ticks.</summary>
public class Sequence : BtNode {
    private readonly List<BtNode> _children;
    private int _current;

    public Sequence(params BtNode[] children) => _children = new List<BtNode>(children);

    protected override void OnEnter(BtContext ctx) => _current = 0;

    protected override NodeStatus OnTick(BtContext ctx) {
        while (_current < _children.Count) {
            NodeStatus status = _children[_current].Tick(ctx);

            // Resume here next tick rather than restarting from child 0.
            if (status == NodeStatus.Running) return NodeStatus.Running;

            if (status == NodeStatus.Failure) {
                AbortFrom(ctx, _current + 1);
                return NodeStatus.Failure;
            }
            _current++;
        }
        return NodeStatus.Success;
    }

    public override void Abort(BtContext ctx) {
        if (!_isRunning) return;
        // Only the child that was actually running holds resources.
        if (_current < _children.Count) _children[_current].Abort(ctx);
        base.Abort(ctx);
    }

    private void AbortFrom(BtContext ctx, int index) {
        for (int i = index; i < _children.Count; i++) _children[i].Abort(ctx);
    }
}

/// <summary>Runs children in order until one succeeds. Priority ordering lives here.</summary>
public class Selector : BtNode {
    private readonly List<BtNode> _children;
    private int _current;

    public Selector(params BtNode[] children) => _children = new List<BtNode>(children);

    protected override void OnEnter(BtContext ctx) => _current = 0;

    protected override NodeStatus OnTick(BtContext ctx) {
        // Re-evaluate from the highest priority every tick. If a child with a
        // lower index than the running one can now succeed, the running one is
        // aborted -- this is the reactivity the whole structure exists for.
        for (int i = 0; i < _current; i++) {
            if (_children[i] is IReactiveGuard guard && guard.ShouldPreempt(ctx)) {
                _children[_current].Abort(ctx);
                _current = i;
                break;
            }
        }

        while (_current < _children.Count) {
            NodeStatus status = _children[_current].Tick(ctx);
            if (status == NodeStatus.Running) return NodeStatus.Running;
            if (status == NodeStatus.Success) return NodeStatus.Success;
            _current++;
        }
        return NodeStatus.Failure;
    }

    public override void Abort(BtContext ctx) {
        if (!_isRunning) return;
        if (_current < _children.Count) _children[_current].Abort(ctx);
        base.Abort(ctx);
    }
}

/// <summary>Implemented by guard-fronted branches that may interrupt a lower-priority sibling.</summary>
public interface IReactiveGuard {
    bool ShouldPreempt(BtContext ctx);
}
```

Note the pre-emption loop in `Selector.OnTick`. Without it, a `Running` child holds the tree until it resolves and the flee branch never fires — the tree becomes a slow state machine. This is the mechanism Unreal exposes as *Observer Aborts: Lower Priority*.

### 3.4 A resource-holding action, done correctly

```csharp
/// <summary>Requests a group attack token, holding it for the duration of the attack.</summary>
public class RequestAttackToken : BtNode {
    protected override NodeStatus OnTick(BtContext ctx) =>
        ctx.Squad.TryAcquireAttackToken(ctx.Agent) ? NodeStatus.Success : NodeStatus.Failure;

    // The token is acquired here but released by the enclosing Sequence's exit,
    // so every path out -- success, failure, or abort -- returns it.
    protected override void OnExit(BtContext ctx, NodeStatus status) {
        if (status == NodeStatus.Failure) ctx.Squad.ReleaseAttackToken(ctx.Agent);
    }

    public override void Abort(BtContext ctx) {
        ctx.Squad.ReleaseAttackToken(ctx.Agent);
        base.Abort(ctx);
    }
}
```

Every resource acquisition needs the release wired into **both** `OnExit` and `Abort`. Wiring only `OnExit` leaks on pre-emption, which is the common case in combat.

---

## 4. Blackboard Design

The blackboard is the agent's working memory and the only channel between nodes.

```csharp
/// <summary>
/// Typed blackboard. Keys are static readonly handles, not strings: a mistyped
/// string key compiles, silently reads a default, and produces an AI that does
/// nothing for reasons no log will reveal.
/// </summary>
public sealed class Blackboard {
    private readonly Dictionary<int, object> _values = new();

    public void Set<T>(BbKey<T> key, T value) => _values[key.Id] = value;

    public T Get<T>(BbKey<T> key) =>
        _values.TryGetValue(key.Id, out var raw) ? (T)raw : default;

    public bool TryGet<T>(BbKey<T> key, out T value) {
        if (_values.TryGetValue(key.Id, out var raw)) { value = (T)raw; return true; }
        value = default; return false;
    }

    public void Clear<T>(BbKey<T> key) => _values.Remove(key.Id);
}

public sealed class BbKey<T> {
    private static int _next;
    public readonly int Id = ++_next;
    public readonly string Name;
    public BbKey(string name) => Name = name;
}

public static class Bb {
    public static readonly BbKey<Transform> Target          = new("Target");
    public static readonly BbKey<Vector3>   LastKnownPos    = new("LastKnownPos");
    public static readonly BbKey<float>     Awareness       = new("Awareness");
    public static readonly BbKey<Vector3>   HomePosition    = new("HomePosition");
    public static readonly BbKey<bool>      HasAttackToken  = new("HasAttackToken");
    public static readonly BbKey<float>     LastDamagedTime = new("LastDamagedTime");
}
```

### 4.1 What belongs where

| Data | Location | Why |
| :--- | :--- | :--- |
| Current target, last known position, awareness | Agent blackboard | Per-agent state |
| Attack tokens, engagement slots, alert level | **Squad** blackboard | Shared arbitration — see the perception reference §5 |
| Max health, attack range, aggression | ScriptableObject config | Design data, never mutated at runtime |
| Node-internal timers | The node | Reset on `OnEnter`/`Abort`, never leaked to the blackboard |

**Do not store references to destroyed objects.** A blackboard holding a `Transform` for a despawned enemy fails Unity's null check only via the overloaded `==` operator; a plain `!= null` on a boxed reference returns true. Store instance IDs, or null the key explicitly on death.

---

## 5. Tick Budget and AI LOD

A behaviour tree of 40 nodes ticked every frame for 60 agents at 60 Hz is 144,000 node evaluations per second doing almost nothing. The frame budget for gameplay AI is roughly **4.5 ms at 60 FPS** (see `game-tech-architect` → `performance_and_memory_budget.md`).

### 5.1 AI does not need a 60 Hz tick

| Agent state | Tick rate | Rationale |
| :--- | :--- | :--- |
| In combat, on screen | 10–20 Hz | Player cannot perceive decisions faster than this |
| In combat, off screen | 5 Hz | Only positional plausibility matters |
| Idle/patrol, within ~30 m | 2–5 Hz | |
| Idle/patrol, distant | 0.5–1 Hz | |
| Beyond simulation radius | 0 Hz — sleep | Wake on player proximity or noise |

**Movement and animation still update every frame.** Only *decision-making* is throttled. This distinction is what makes low tick rates invisible: the agent still moves smoothly, it just re-decides ten times a second instead of sixty.

### 5.2 Stagger the ticks

```csharp
private void Awake() {
    // Without an offset every agent spawned in the same frame ticks on the same
    // frame forever, producing a periodic spike instead of a flat cost.
    // Derive the phase from the instance id -- deterministic, and no RNG needed.
    _tickPhase = (GetInstanceID() & 0x7FFFFFFF) % _tickIntervalFrames;
}

private void Update() {
    if ((Time.frameCount + _tickPhase) % _tickIntervalFrames != 0) return;
    _tree.Tick(_context);
}
```

### 5.3 Pathfinding is the real cost

Behaviour tree evaluation is cheap; `CalculatePath` is not. Rules:

- **Never request a path every tick.** Re-path when the destination moves more than a threshold (~1–2 m), or on a fixed interval (~0.5 s), whichever is less frequent.
- **Budget path requests globally**, not per agent. Cap N requests per frame and queue the rest; 30 agents all re-pathing when the player moves is a frame spike.
- **Handle failure explicitly.** `NavMeshPath.status == PathPartial` means the destination is unreachable. Choose the per-archetype fallback: hold and shoot, move to the nearest reachable point, or teleport to a leash anchor if off-screen.

```csharp
if (!NavMesh.CalculatePath(transform.position, destination, NavMesh.AllAreas, _path)
    || _path.status != NavMeshPathStatus.PathComplete) {
    // Partial or failed. Never silently keep the previous destination -- that is
    // the "enemy walks into a wall forever" bug.
    return NodeStatus.Failure;   // let the Selector fall through to a fallback branch
}
```

---

## 6. Debug Overlay

Non-negotiable. Without it, every AI bug is diagnosed by guessing.

| Display | Purpose |
| :--- | :--- |
| Active node path (`Root > Selector > Attack > PlayWindup`) | Answers "why is it doing that" instantly |
| Blackboard dump | Reveals stale targets and null keys |
| Perception state — awareness meter, last known position, sight cone gizmo | The only way to debug stealth |
| Current path + destination gizmo | Shows partial-path and stuck cases |
| Attack token holders, squad-wide | Makes token leaks visible immediately |
| Per-agent tick rate and last decision time | Confirms LOD is working |
| Node status history, last ~20 transitions | Catches oscillation between two branches |

The last row is worth its cost: an AI flickering between two branches every tick looks like a stutter or an animation bug, and the history log is what identifies it as an unstable guard condition.

---

## 7. Common Mistakes

| Mistake | Symptom |
| :--- | :--- |
| Composites restart from child 0 each tick | Multi-step plans never finish; agent twitches |
| No `Abort` implementation | Token leaks, stale destinations, telegraph-less attacks |
| String blackboard keys | Typo produces a silently inert AI |
| Conditions with side effects | Non-deterministic behaviour depending on tree position |
| Ticking at 60 Hz | AI eats the frame budget doing nothing |
| Path request per tick | Frame spikes proportional to agent count |
| Ignoring `PathPartial` | Agents walk into walls or stand still permanently |
| Blackboard holds destroyed objects | Null-check passes; NRE on use |
| Tree instance shared between agents | Agents overwrite each other's running state |
| No debug overlay | Every AI bug costs hours instead of minutes |
| Guard conditions with no hysteresis | Branch oscillation every tick at the threshold |

That last one deserves a note: a guard of `health < 30%` on an agent regenerating across the boundary flips branches every tick. Give thresholds hysteresis — enter flee at 30%, exit at 45% — or a minimum dwell time in the branch.
