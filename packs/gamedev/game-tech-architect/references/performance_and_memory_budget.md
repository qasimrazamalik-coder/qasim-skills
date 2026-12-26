# Performance & Garbage Collection (GC) Budgeting

A technical manual for enforcing zero-allocation game loops, frame time predictability, and draw call management.

---

## 1. Zero-Allocation Rules for Update / FixedUpdate Loops

1. **No String Operations**: Never use `string.Format`, `+` concatenation, or `.ToString()` inside `Update()`. Use cached character arrays or string builders initialized once. Debug HUDs are the usual offender: format the string only when a displayed value *changed*, not every frame.
2. **No Dynamic Array Allocations (`new List<T>()` / `new int[]`)**: Allocate fixed-size buffers during `Awake()` / `Start()` and reuse them with count offsets.
3. **No LINQ Expressions**: LINQ (`Where`, `Select`, `OrderBy`, `Any`) instantiates iterator objects on the heap per call. Replace with explicit standard `for` loops.
4. **Use Non-Alloc Physics Queries**:
   - ❌ `Physics.OverlapSphere(pos, radius)` (Allocates a new array on heap every frame)
   - ✅ `Physics.OverlapSphereNonAlloc(pos, radius, _cachedColliderBuffer, layerMask)` (Zero allocations)
5. **Cache Delegates & Lambdas**: Avoid passing inline lambda expressions `() => { ... }` inside loops because closures allocate compiler-generated classes. Subscriptions that capture `this` in a lambda allocate once per subscribe — cache the `System.Action` in a field and unsubscribe with the same instance, or the unsubscribe silently does nothing.
6. **No boxing in the loop**: `object` params, non-generic collections, `enum` → `object`, and string interpolation of structs all box. The event bus must publish `in`/readonly structs via generic overloads, never `object` payloads.
7. **Coroutines allocate.** A `yield return` allocates a class instance per `StartCoroutine`. For per-frame work use an explicit `Update` tick; cache the `WaitForSeconds` instance if coroutines are unavoidable (reusing one instance across waits is safe).
8. **Measure, then optimize**: the Profiler window lies less than intuition. GC.Alloc column, not vibes.

### 1.1 Why this matters: the spike mechanism

The GC does not free memory at allocation; it lets the heap grow until a *generation trigger*, then stops the world and collects. Ten frames of `new List` inside `Update` produce no visible cost — then a `40 ms` hitch once every few seconds, always "at random". That is why the rule is zero-*allocation*, not "allocation is cheap": the cost is real, it is just deferred and bursty.

---

## 2. Frame Time & CPU Budget Breakdown

| Frame Budget | 60 FPS Target (`16.66 ms` Total) | 120 FPS Target (`8.33 ms` Total) |
| :--- | :--- | :--- |
| **Physics & FixedUpdate** | $\le 3.0\text{ ms}$ | $\le 1.5\text{ ms}$ |
| **Animation & Inverse Kinematics** | $\le 3.5\text{ ms}$ | $\le 1.8\text{ ms}$ |
| **Gameplay Systems & AI** | $\le 4.5\text{ ms}$ | $\le 2.2\text{ ms}$ |
| **UI & HUD Updating** | $\le 1.5\text{ ms}$ | $\le 0.8\text{ ms}$ |
| **Audio Processing** | $\le 1.0\text{ ms}$ | $\le 0.5\text{ ms}$ |
| **Render Submission / Overhead** | $\le 3.1\text{ ms}$ | $\le 1.5\text{ ms}$ |

Rules that make the table real:

- **Assign every row an owner.** An unowned budget is a suggestion; the owner profiles their row each milestone and signs it off in the DoD evidence bundle.
- **Assert in dev builds.** A subsystem exceeding its row logs a warning with a profiler capture attached. Budgets nobody measures are wishes.
- **Spikes count, not just averages.** The budget is a *p99* target: a subsystem averaging 2 ms but hitting 9 ms every 30 frames is failing, and the average will not show it. Profile with the frame graph, not the summary.
- **The AI budget is shared with the tick-rate decision** — see `game-ai-behavior-architect` → `behavior_tree_architecture.md` §5 for LOD and staggering that make 60 agents fit inside the 4.5 ms gameplay row.

---

## 3. Draw Call Batching & GPU Budgets

- **Static Batching**: Mark all non-moving terrain and architectural meshes as `Static`.
- **Texture Atlasing & Material Sharing**: Combine UI icons and modular environmental assets into unified texture sheets to minimize material switches.
- **Occlusion Culling & LODs**: Every 3D mesh $>500$ tris must possess at least 3 Level of Detail (LOD) stages (LOD0: 100%, LOD1: 50%, LOD2: 20%, Culling at distance $D$).

### 3.1 The draw call math (why batching is the lever)

At 60 FPS the GPU-side budget is generous; the CPU cost of *submitting* draws is what kills scenes. Rule of thumb: `1–2 ms per 1,000 draw calls` on mid-range PC hardware, worse on Switch-class devices. A scene at 6,000 draw calls spends most of its render-submission row on submission, not on pixels. This is why material count — not triangle count — is the number to police in level reviews.

### 3.2 GPU-side budgets (target hardware, 60 FPS)

| Resource | Budget | Enforcement |
| :--- | :--- | :--- |
| Frame GPU time | `≤ 14 ms` (leave headroom under the 16.6 ms frame) | GPU profiler capture per milestone |
| Render passes per frame | ≤ 8 (forward+, no gratuitous post stacks) | Render pipeline audit |
| Transparent overdraw | ≤ 2 full-screen layers | Overdraw debug view in level reviews |
| Texture memory | `1.5–2 GB` total (PC baseline; console per-platform table) | Build report diff on every asset batch |
| Post-processing stack | ≤ 3 full-screen effects in gameplay | Art bible sign-off |

---

## 4. Memory Budgets & Fragmentation

- **Set a total memory ceiling per platform at Alpha** and track it in the build report: PC baseline `~70%` of minimum-spec RAM (leave the OS and shader caches room), consoles per-platform.
- **Fragmentation is the late-project killer.** Long sessions with mixed allocation sizes fragment the heap until a load fails *with free memory available*. Defences: pool everything long-lived, load scenes additively in a fixed order, and run the overnight soak (see `game-ship-and-cert` → `qa_and_test_strategy.md`) with a memory graph — a flat line is the pass condition, a sawtooth or a ramp is a bug.
- **Asset audit cadence**: every content batch ships with a build-report diff. Texture at 4K that renders at 1 m on screen is a bug, not a style choice; enforce max-resolution-on-screen via the mip streaming report.
- **Load-time budget**: every scene loads in ≤ N seconds on baseline hardware (set N per project; 10 s is a common ceiling) with a progress bar shown past 1 s — a silent load reads as a crash.
