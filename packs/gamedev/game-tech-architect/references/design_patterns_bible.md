# Game Programming Design Patterns Bible

Implementation standards and production patterns for game development, eliminating spaghetti code and tight coupling.

Every pattern here is paired with the failure mode it produces when implemented naively, because the naive version of each of these is what actually ships and then leaks, double-frees, or throws on scene load.

---

## 1. The State Machine Pattern (Locomotion & Combat)

### Context & State Implementation
```csharp
public interface ICharacterState {
    void Enter(CharacterContext ctx);
    void HandleInput(CharacterContext ctx);
    void Update(CharacterContext ctx);
    void FixedUpdate(CharacterContext ctx);
    void Exit(CharacterContext ctx);
}

public class CharacterStateMachine {
    private ICharacterState _currentState;
    private readonly CharacterContext _context;

    // Guards against a state calling TransitionTo from inside its own Enter/Exit,
    // which would otherwise recurse and run Exit hooks out of order.
    private bool _isTransitioning;
    private ICharacterState _queuedState;

    public ICharacterState CurrentState => _currentState;

    public CharacterStateMachine(CharacterContext context, ICharacterState initialState) {
        _context = context;
        TransitionTo(initialState);
    }

    public void TransitionTo(ICharacterState nextState) {
        if (nextState == null || _currentState == nextState) return;

        // Re-entrant transition: defer instead of nesting. The outer transition
        // will drain the queue once it finishes, preserving Exit -> Enter ordering.
        if (_isTransitioning) {
            _queuedState = nextState;
            return;
        }

        _isTransitioning = true;
        try {
            _currentState?.Exit(_context);
            _currentState = nextState;
            _currentState.Enter(_context);
        } finally {
            _isTransitioning = false;
        }

        if (_queuedState != null) {
            var queued = _queuedState;
            _queuedState = null;
            TransitionTo(queued);
        }
    }

    public void Update() => _currentState?.Update(_context);
    public void FixedUpdate() => _currentState?.FixedUpdate(_context);
}
```

**Why the re-entrancy guard:** the single most common state machine bug in gameplay code is a state that transitions from `Enter` — for example `StunnedState.Enter` seeing zero HP and jumping to `DeadState`. Without the guard, `DeadState.Enter` runs, then control returns to the outer call which overwrites `_currentState` back to `StunnedState`. The character is now dead and stunned simultaneously, and `DeadState.Exit` will never run.

---

## 2. Strongly-Typed Event Bus Pattern (Pub/Sub)

Prevents UI, Audio, and Gameplay systems from calling each other directly.

### 2.1 The lifetime problem you must solve first

A `static` event bus in Unity outlives everything. Statics survive scene loads, and with Domain Reload disabled (the default for fast Enter Play Mode) they survive **exiting and re-entering Play Mode in the editor**. Consequences of the naive implementation:

- A `MonoBehaviour` that subscribed in `OnEnable` and was destroyed on scene change stays in the subscriber list. The next `Publish` invokes a handler whose `this` is a destroyed object → `MissingReferenceException`, or worse, silent writes to a dead component.
- Subscriber lists grow every scene load. Load the same level ten times and every event fires ten times.
- In the editor, handlers registered in a previous Play session fire in the next one.

**Rule: every `Subscribe` must have a matching `Unsubscribe` in the mirrored lifecycle callback (`OnEnable`/`OnDisable`, not `Start`/`OnDestroy`), and the bus must expose an explicit reset hook wired to scene teardown.**

### 2.2 Implementation

```csharp
using System;
using System.Collections.Generic;

/// <summary>
/// Strongly-typed publish/subscribe broker. Event payloads are structs so that
/// Publish performs no heap allocation and can be called from Update.
/// </summary>
public static class EventBus {
    private static readonly Dictionary<Type, List<Delegate>> _subscribers = new();

    // Scratch buffer reused by Publish so that iterating a snapshot costs no
    // allocation. Publish is not re-entrant across event types by design.
    private static readonly List<Delegate> _dispatchBuffer = new(32);
    private static bool _isPublishing;

    public static void Subscribe<T>(Action<T> handler) where T : struct {
        if (handler == null) return;
        var type = typeof(T);
        if (!_subscribers.TryGetValue(type, out var handlers)) {
            handlers = new List<Delegate>();
            _subscribers[type] = handlers;
        }
        // Double-subscribe is almost always a lifecycle bug (OnEnable running
        // twice, or Subscribe in both Awake and OnEnable). Silently allowing it
        // makes the handler fire twice per event, which is very hard to trace.
        if (handlers.Contains(handler)) {
            UnityEngine.Debug.LogWarning($"[EventBus] Duplicate subscription to {type.Name} ignored.");
            return;
        }
        handlers.Add(handler);
    }

    public static void Unsubscribe<T>(Action<T> handler) where T : struct {
        if (handler == null) return;
        if (_subscribers.TryGetValue(typeof(T), out var handlers)) {
            handlers.Remove(handler);
        }
    }

    public static void Publish<T>(in T eventData) where T : struct {
        if (!_subscribers.TryGetValue(typeof(T), out var handlers) || handlers.Count == 0) return;

        // Snapshot before dispatching. A handler is allowed to subscribe or
        // unsubscribe in response to an event -- common when a UI panel closes
        // itself -- and mutating the list mid-iteration would skip handlers or
        // throw. Iterating the live list backwards is not sufficient: it only
        // tolerates removals at or above the cursor, not insertions.
        bool nested = _isPublishing;
        List<Delegate> buffer = nested ? new List<Delegate>(handlers) : _dispatchBuffer;
        if (!nested) {
            _dispatchBuffer.Clear();
            _dispatchBuffer.AddRange(handlers);
            _isPublishing = true;
        }

        try {
            for (int i = 0; i < buffer.Count; i++) {
                // One throwing subscriber must not prevent the rest from being
                // notified, or an exception in the analytics listener silently
                // breaks the audio and UI listeners behind it.
                try {
                    ((Action<T>)buffer[i])(eventData);
                } catch (Exception e) {
                    UnityEngine.Debug.LogException(e);
                }
            }
        } finally {
            if (!nested) _isPublishing = false;
        }
    }

    /// <summary>
    /// Drops every subscription. Call from scene teardown and from a
    /// [RuntimeInitializeOnLoadMethod] so that stale handlers from a previous
    /// Play Mode session or scene cannot survive into the next one.
    /// </summary>
    public static void Clear() {
        _subscribers.Clear();
        _dispatchBuffer.Clear();
        _isPublishing = false;
    }

    /// <summary>Diagnostic: non-zero counts after teardown indicate a leak.</summary>
    public static int SubscriberCount<T>() where T : struct =>
        _subscribers.TryGetValue(typeof(T), out var h) ? h.Count : 0;
}
```

### 2.3 Wiring the reset

```csharp
public static class EventBusLifetime {
    // Runs before the first scene loads, in the editor AND in builds. With
    // Domain Reload disabled this is the only thing that clears statics
    // between Play Mode sessions.
    [UnityEngine.RuntimeInitializeOnLoadMethod(UnityEngine.RuntimeInitializeLoadType.SubsystemRegistration)]
    private static void ResetOnPlay() => EventBus.Clear();
}
```

### 2.4 Correct subscriber lifecycle

```csharp
public class HealthBarView : MonoBehaviour {
    // OnEnable/OnDisable, not Start/OnDestroy: a pooled or deactivated object
    // must stop receiving events while inactive, and resume when reactivated.
    private void OnEnable()  => EventBus.Subscribe<PlayerDamagedEvent>(OnPlayerDamaged);
    private void OnDisable() => EventBus.Unsubscribe<PlayerDamagedEvent>(OnPlayerDamaged);

    private void OnPlayerDamaged(PlayerDamagedEvent e) { /* update fill amount */ }
}
```

**Do not subscribe with a lambda.** `EventBus.Subscribe<T>(e => Handle(e))` allocates a fresh delegate every call, so the matching `Unsubscribe` receives a *different* delegate instance, removes nothing, and leaks the subscription permanently. Always pass a named method or a cached delegate field.

---

## 3. High-Performance Generic Object Pool Pattern

Eliminates runtime Garbage Collection (GC) pauses caused by `Instantiate` and `Destroy`.

### 3.1 The double-release problem

The naive pool exposes `Release(instance)` that pushes onto a stack with no bookkeeping. Two independent code paths releasing the same projectile — a timeout coroutine *and* a collision handler, which is the normal case — push it twice. The pool now holds two references to one object, hands it to two callers, and the two callers fight over its transform. Symptoms: bullets teleporting, enemies spawning "inside each other", effects playing at the wrong position. It is very hard to diagnose from the symptom.

**A pool must be able to answer "is this instance currently mine?" in O(1).**

```csharp
using System;
using System.Collections.Generic;
using UnityEngine;

public interface IPoolable {
    void OnSpawn();
    void OnDespawn();
}

/// <summary>
/// Pre-warmed pool with double-release detection and a hard ceiling.
/// </summary>
public class GenericObjectPool<T> where T : Component, IPoolable {
    private readonly T _prefab;
    private readonly Transform _parent;
    private readonly Stack<T> _available = new();

    // Identity set of instances currently inside the pool. Reference equality,
    // so it is immune to Equals/GetHashCode overrides on the component.
    private readonly HashSet<T> _pooled = new(ReferenceEqualityComparer<T>.Instance);

    private readonly int _maxSize;
    private int _liveCount;

    /// <param name="maxSize">
    /// Ceiling on total instances. A pool with no ceiling is a memory leak with
    /// extra steps: one runaway spawner and the pool grows until the platform
    /// OOM-kills the process. When the ceiling is hit, Get returns null and the
    /// caller must degrade gracefully (skip the effect, reuse the oldest).
    /// </param>
    public GenericObjectPool(T prefab, int prewarmCount, Transform parent = null, int maxSize = 512) {
        if (prefab == null) throw new ArgumentNullException(nameof(prefab));
        if (prewarmCount > maxSize) throw new ArgumentException("prewarmCount exceeds maxSize.");

        _prefab = prefab;
        _parent = parent;
        _maxSize = maxSize;

        for (int i = 0; i < prewarmCount; i++) {
            T obj = UnityEngine.Object.Instantiate(_prefab, _parent);
            obj.gameObject.SetActive(false);
            _available.Push(obj);
            _pooled.Add(obj);
            _liveCount++;
        }
    }

    public int AvailableCount => _available.Count;
    public int LiveCount => _liveCount;

    /// <summary>Rents an instance. Returns null if the pool ceiling is reached.</summary>
    public T Get(Vector3 position, Quaternion rotation) {
        T instance;
        if (_available.Count > 0) {
            instance = _available.Pop();
            _pooled.Remove(instance);
        } else {
            if (_liveCount >= _maxSize) {
                Debug.LogWarning($"[Pool<{typeof(T).Name}>] Ceiling of {_maxSize} reached; returning null.");
                return null;
            }
            instance = UnityEngine.Object.Instantiate(_prefab, _parent);
            _liveCount++;
        }

        Transform t = instance.transform;
        t.SetPositionAndRotation(position, rotation);
        instance.gameObject.SetActive(true);
        instance.OnSpawn();
        return instance;
    }

    /// <summary>Returns an instance. Safe to call twice; the second call is a no-op.</summary>
    public void Release(T instance) {
        if (instance == null) return;

        // The guard that makes the pool correct. Without it the same instance is
        // handed to two callers simultaneously.
        if (_pooled.Contains(instance)) {
            Debug.LogWarning($"[Pool<{typeof(T).Name}>] Double release ignored on {instance.name}. " +
                             "Two code paths are releasing the same instance -- fix the caller.");
            return;
        }

        instance.OnDespawn();
        instance.gameObject.SetActive(false);
        _available.Push(instance);
        _pooled.Add(instance);
    }

    /// <summary>Destroys every pooled instance. Call on scene teardown.</summary>
    public void Dispose() {
        while (_available.Count > 0) {
            T obj = _available.Pop();
            if (obj != null) UnityEngine.Object.Destroy(obj.gameObject);
        }
        _pooled.Clear();
        _liveCount = 0;
    }
}

/// <summary>Reference-identity comparer, so pooling never depends on value equality.</summary>
public sealed class ReferenceEqualityComparer<T> : IEqualityComparer<T> where T : class {
    public static readonly ReferenceEqualityComparer<T> Instance = new();
    public bool Equals(T a, T b) => ReferenceEquals(a, b);
    public int GetHashCode(T obj) => System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(obj);
}
```

### 3.2 Pooling contract for the instance

`OnDespawn` must reset **every** mutable field, not just the obvious ones. A pooled object carries its previous life's state into the next one otherwise:

```csharp
public class Projectile : MonoBehaviour, IPoolable {
    [SerializeField] private TrailRenderer _trail;
    private Rigidbody _rb;
    private float _damage;
    private int _pierceRemaining;

    private void Awake() => _rb = GetComponent<Rigidbody>();

    public void OnSpawn() {
        _pierceRemaining = 3;
    }

    public void OnDespawn() {
        // Velocity survives SetActive(false). Without this the next projectile
        // launches with the previous one's momentum already applied.
        _rb.linearVelocity = Vector3.zero;
        _rb.angularVelocity = Vector3.zero;

        // Trails and particle systems keep their emitted history and will draw
        // a streak from the old position to the new spawn point.
        _trail.Clear();

        _damage = 0f;
        _pierceRemaining = 0;
        CancelInvoke();       // pending timeout callbacks
        StopAllCoroutines();  // otherwise a coroutine releases us a second time
    }
}
```

Note the last two lines: a pending `Invoke`/coroutine that calls `Release` is precisely how the double-release in §3.1 happens.

---

## 4. ScriptableObject Architecture / Data Assets

Separates immutable design data from mutable runtime state.

```csharp
[CreateAssetMenu(fileName = "WeaponData_", menuName = "Data/Weapon Data")]
public class WeaponDataSO : ScriptableObject {
    [Header("Identity")]
    public string WeaponId;
    public string DisplayNameKey;   // localization key, never a literal display string

    [Header("Base Properties")]
    public float BaseDamage = 25f;
    public float AttackSpeed = 1.2f;
    public float StaminaCost = 15f;

    [Header("Juice & Audio")]
    public AudioClip SwingSfx;
    public AudioClip HitImpactSfx;
    public GameObject HitVfxPrefab;
}
```

**Never write to a ScriptableObject field at runtime.** In the editor the change persists to the asset on disk and silently rewrites your design data — a bug that only appears after someone commits the modified asset. In a build it does not persist, so the behaviour differs between editor and build, which makes it doubly confusing. Runtime state belongs in a separate instance class:

```csharp
/// <summary>Mutable per-instance state. The SO stays read-only design data.</summary>
public class WeaponInstance {
    public readonly WeaponDataSO Data;
    public float CurrentDurability;
    public int UpgradeLevel;

    public WeaponInstance(WeaponDataSO data) {
        Data = data;
        CurrentDurability = 100f;
    }

    public float EffectiveDamage => Data.BaseDamage * (1f + 0.1f * UpgradeLevel);
}
```

---

## 5. Service Locator with Explicit Lifetime

Preferred over `static Instance` singletons because it can be reset and stubbed in tests.

```csharp
using System;
using System.Collections.Generic;

public static class ServiceLocator {
    private static readonly Dictionary<Type, object> _services = new();

    public static void Register<T>(T service) where T : class {
        if (service == null) throw new ArgumentNullException(nameof(service));
        // Overwriting a registered service silently is how two AudioManagers end
        // up alive with one of them orphaned and inaudible.
        if (_services.ContainsKey(typeof(T))) {
            throw new InvalidOperationException($"{typeof(T).Name} is already registered. Unregister first.");
        }
        _services[typeof(T)] = service;
    }

    public static void Unregister<T>() where T : class => _services.Remove(typeof(T));

    public static T Get<T>() where T : class {
        if (_services.TryGetValue(typeof(T), out var service)) return (T)service;
        throw new InvalidOperationException(
            $"{typeof(T).Name} was requested before registration. Check bootstrap ordering.");
    }

    public static bool TryGet<T>(out T service) where T : class {
        if (_services.TryGetValue(typeof(T), out var raw)) { service = (T)raw; return true; }
        service = null; return false;
    }

    /// <summary>Wire to the same teardown path as EventBus.Clear().</summary>
    public static void Clear() => _services.Clear();
}
```

**Throw on missing, do not return null.** A null service produces a `NullReferenceException` at some unrelated call site later; an explicit throw names the missing service and points at bootstrap ordering, which is always the actual bug.

---

## 6. Pattern Selection Quick Reference

| Problem | Pattern | Do not use |
| :--- | :--- | :--- |
| Character locomotion / combat phases | Hierarchical State Machine | `bool isAttacking` flag soup |
| Cross-system notification (UI, audio, analytics react to damage) | Event Bus with struct payloads | Direct references between managers |
| Frequent spawn/despawn (bullets, VFX, damage numbers) | Object Pool with release guard | `Instantiate`/`Destroy` per shot |
| Design data (weapon stats, loot tables, enemy configs) | ScriptableObject / DataTable | Values hardcoded in MonoBehaviours |
| Global access to managers | Service Locator with `Clear()` | `public static Instance` singleton |
| Enemy decision making | Behaviour Tree (see `game-ai-behavior-architect`) | Nested `if` chains in `Update` |
| Undoable actions, input replay, netcode rollback | Command pattern | Mutating state in place |

---

## 7. Anti-Patterns Checklist

Reject a pull request that contains any of these:

- [ ] `FindObjectOfType` / `GameObject.Find` in `Update` or `FixedUpdate` — cache in `Awake`.
- [ ] `Subscribe` with no matching `Unsubscribe` in the mirrored lifecycle callback.
- [ ] Lambda passed to `Subscribe` (unremovable — see §2.4).
- [ ] `Release` called from more than one code path with no ownership rule.
- [ ] Runtime writes to `ScriptableObject` fields.
- [ ] `static` mutable state with no `Clear()` wired to teardown.
- [ ] A state machine state that transitions from inside `Enter` with no re-entrancy guard.
- [ ] `catch (Exception) { }` with an empty body — swallows the bug and reports nothing.
- [ ] `GetComponent` inside a loop body.
