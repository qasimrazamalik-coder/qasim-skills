# Movement & Kinematic Physics Formulas for Game Feel

Formulas and parameters that convert floaty, sluggish movement into crisp, responsive gameplay.

---

## 1. Calculating Gravity & Jump Velocity from Designer Values

Instead of guessing arbitrary gravity and impulse numbers, derive them from **Desired Jump Height ($H$)** and **Desired Time to Apex ($T_{\text{apex}}$)**. These are the two values a designer can actually reason about and playtest against.

$$g_{\text{rise}} = \frac{2H}{T_{\text{apex}}^2}$$
$$v_{\text{jump}} = \frac{2H}{T_{\text{apex}}} = g_{\text{rise}} \times T_{\text{apex}}$$

### Example
- Desired Jump Height $H = 2.5\text{ m}$
- Desired Time to Apex $T_{\text{apex}} = 0.35\text{ s}$
- Upward gravity: $g_{\text{rise}} = \dfrac{2 \times 2.5}{0.35^2} \approx 40.82\text{ m/s}^2$
- Initial velocity: $v_{\text{jump}} = 40.82 \times 0.35 \approx 14.29\text{ m/s}$

**Do not use Unity's default `-9.81` gravity for a platformer.** Real-world gravity gives a ~0.71 s apex for a 2.5 m jump, which reads as floaty. Shipped platformers commonly run 2–5× Earth gravity. Expose `H` and `T_apex` in the inspector and compute the rest in `Awake`.

### Horizontal jump distance
Given a run speed $v_x$ and symmetric arc, the gap the player can clear is:

$$D_{\text{gap}} = v_x \times \left(T_{\text{apex}} + T_{\text{fall}}\right), \quad T_{\text{fall}} = T_{\text{apex}} \sqrt{\frac{g_{\text{rise}}}{g_{\text{fall}}}}$$

Use this to size level geometry from the controller values rather than tuning gaps by hand. With the example above at $v_x = 8$ m/s and $g_{\text{fall}} = 2 g_{\text{rise}}$: $T_{\text{fall}} \approx 0.247$ s, so $D_{\text{gap}} \approx 8 \times 0.597 \approx 4.8$ m. Set the **maximum** designed gap to ~85% of that so the jump does not feel pixel-perfect.

---

## 2. Asymmetric Falling Gravity (Snappy Arc)

Platformers feel floaty if rising and falling take equal time. Apply a higher gravity multiplier when descending, or when the jump button is released early (variable jump height):

```csharp
// Evaluated once per FixedUpdate, before integrating vertical velocity.
float GetActiveGravity(float verticalVelocity, bool isJumpHeld) {
    if (verticalVelocity > 0f) {
        // Rising. Releasing the button cuts the arc short for a short hop.
        return isJumpHeld ? _gravityRise : _gravityRise * _lowJumpMultiplier; // e.g. 2.5x
    }
    // Falling (or at the apex, where verticalVelocity == 0).
    return _gravityRise * _fallMultiplier; // e.g. 2.0x
}
```

**Clamp terminal velocity.** Without a cap, a long fall accumulates enough speed to tunnel through thin colliders between two physics steps:

```csharp
_verticalVelocity -= GetActiveGravity(_verticalVelocity, _isJumpHeld) * Time.fixedDeltaTime;
_verticalVelocity = Mathf.Max(_verticalVelocity, -_terminalVelocity); // e.g. -50 m/s
```

A collider of thickness $t$ is safe only while $v_{\max} \times \Delta t < t$. At 50 m/s and a 0.02 s fixed step the character moves 1 m per step, so any floor thinner than 1 m needs either continuous collision detection or a lower terminal velocity.

---

## 3. Game Feel Buffers (Coyote Time & Jump Buffering)

These two buffers are the highest-value-per-line change in any platformer controller. Both compensate for human reaction latency, and players do not consciously notice them — they only notice their absence, which they describe as "the controls are unresponsive".

### 3.1 Combined implementation

Order of operations matters, so both timers are handled in one place:

```csharp
[SerializeField] private float _coyoteDuration = 0.12f;      // 0.10 - 0.15 s
[SerializeField] private float _jumpBufferDuration = 0.15f;  // 0.10 - 0.20 s

private float _coyoteTimer;
private float _jumpBufferTimer;
private bool _isJumpConsumed;

private void Update() {
    float dt = Time.deltaTime;

    // --- Coyote timer: refilled while grounded, drained in the air ---
    if (_isGrounded) {
        _coyoteTimer = _coyoteDuration;
        // Rearm only once actually back on the ground, so a single press cannot
        // produce two jumps during the coyote window after take-off.
        _isJumpConsumed = false;
    } else {
        _coyoteTimer -= dt;
    }

    // --- Jump buffer: set on press, drained otherwise ---
    if (_jumpPressedThisFrame) {
        _jumpBufferTimer = _jumpBufferDuration;
    } else {
        _jumpBufferTimer -= dt;
    }

    // --- Resolve ---
    bool wantsJump = _jumpBufferTimer > 0f;
    bool canJump = !_isJumpConsumed && (_isGrounded || _coyoteTimer > 0f);

    if (wantsJump && canJump) {
        ExecuteJump();
        _isJumpConsumed = true;
        _jumpBufferTimer = 0f;   // consume the buffered input
        _coyoteTimer = 0f;       // consume the grace window
    }
}
```

**Why `_isJumpConsumed` is required.** On the frame a jump starts, `_isGrounded` is usually still `true` — the character has not moved yet, and ground checks run against the previous physics state. Both `_jumpBufferTimer` and `_coyoteTimer` are zeroed above, but if the player is still holding the button the next `_jumpPressedThisFrame`… is false, so that alone is fine. The real failure is the reverse case: a press that arrives one frame *before* leaving the ground refills the buffer while `_coyoteTimer` is still full, firing a second jump mid-ascent. The consumed flag closes it, and clearing the flag only in the grounded branch guarantees one air jump per landing.

### 3.2 Read input in `Update`, apply physics in `FixedUpdate`

`FixedUpdate` does not run every frame. Polling `GetButtonDown` there drops presses whenever a frame contains no physics step — roughly 2 of every 3 frames at 144 Hz render / 50 Hz physics. Latch in `Update`, consume in `FixedUpdate`:

```csharp
private bool _jumpPressedThisFrame;

private void Update() {
    // Latch, never overwrite with false: a press must survive until a physics
    // step actually consumes it.
    if (_input.JumpPressedThisFrame) _jumpPressedThisFrame = true;
}

private void FixedUpdate() {
    ProcessJump(_jumpPressedThisFrame);
    _jumpPressedThisFrame = false; // consume exactly once
}
```

---

## 4. Slope Projection & Ground Clamping

To stop the character launching off downward slopes while running, project the desired movement onto the surface plane.

### 4.1 Preserve input magnitude

```csharp
/// <summary>
/// Projects a movement vector onto the plane of the surface being walked on.
/// </summary>
/// <param name="moveDirection">
/// Desired movement, whose magnitude carries the analog stick deflection
/// (0..1) and therefore the intended speed.
/// </param>
Vector3 ProjectOnSlope(Vector3 moveDirection, Vector3 surfaceNormal) {
    float magnitude = moveDirection.magnitude;

    // Below the stick deadzone there is no direction to preserve, and
    // normalizing a near-zero vector produces garbage.
    if (magnitude < 1e-4f) return Vector3.zero;

    Vector3 projected = Vector3.ProjectOnPlane(moveDirection, surfaceNormal);

    // Degenerate case: moving straight into the surface normal (a wall) leaves
    // nothing in the plane. Returning zero is correct -- do not renormalize.
    if (projected.sqrMagnitude < 1e-8f) return Vector3.zero;

    // Restore the original magnitude. Returning `projected.normalized` here is
    // the common bug: it discards the analog deflection, so a 20% stick tilt
    // moves at full run speed and walking becomes impossible on any slope.
    return projected.normalized * magnitude;
}
```

The distinction only shows up on a gamepad — with keyboard input the magnitude is always 1, so the bug is invisible in testing until a controller is plugged in.

### 4.2 Slope limits and ground snapping

```csharp
[SerializeField] private float _maxSlopeAngle = 45f;   // above this, slide instead of walk
[SerializeField] private float _snapProbeDistance = 0.3f;

bool IsWalkable(Vector3 surfaceNormal) =>
    Vector3.Angle(surfaceNormal, Vector3.up) <= _maxSlopeAngle;

/// <summary>
/// Pulls the character onto the ground when it would otherwise leave the
/// surface over a convex crest -- the "bunny hop over every bump" artifact.
/// Skipped while rising so it cannot cancel a real jump.
/// </summary>
void ApplyGroundSnap() {
    if (_verticalVelocity > 0f) return;

    if (Physics.Raycast(transform.position, Vector3.down, out RaycastHit hit,
                        _snapProbeDistance, _groundLayers, QueryTriggerInteraction.Ignore)
        && IsWalkable(hit.normal)) {
        transform.position = hit.point;
        _verticalVelocity = 0f;
    }
}
```

---

## 5. Acceleration Curves & Turn Response

Instant velocity changes read as robotic; slow ramps read as sluggish. Use different rates for accelerating, braking, and reversing:

| Parameter | Baseline | Effect |
| :--- | :--- | :--- |
| Ground acceleration | `18 m/s²` | Time to reach full run speed |
| Ground deceleration | `24 m/s²` | Skid distance on release; higher = tighter |
| Turn deceleration | `40 m/s²` | Applied when input opposes current velocity |
| Air acceleration | `~40%` of ground | Some air control, but commitment to the jump arc |

```csharp
float GetAccelerationRate(Vector3 currentVelocity, Vector3 desiredVelocity) {
    if (desiredVelocity.sqrMagnitude < 1e-4f) return _deceleration;

    // Reversing direction: brake hard so the turnaround is crisp rather than
    // a wide arc. Dot < 0 means the input opposes current motion.
    bool isReversing = Vector3.Dot(currentVelocity, desiredVelocity) < 0f;
    if (isReversing) return _turnDeceleration;

    return _acceleration;
}
```

Use `Vector3.MoveTowards(current, desired, rate * Time.fixedDeltaTime)` rather than `Lerp`. `Lerp` with a constant `t` is framerate-dependent and never actually reaches the target; `MoveTowards` moves at a defined rate in m/s², which is what the table above specifies.

---

## 6. Baseline Values for a First Playable

Start here, then tune against playtest feel rather than deriving further.

| Parameter | 2D Platformer | 3D Third-Person Action |
| :--- | :--- | :--- |
| Walk speed | `6 m/s` | `4.5 m/s` |
| Run speed | `9 m/s` | `7.5 m/s` |
| Jump height | `2.5 m` | `1.8 m` |
| Time to apex | `0.35 s` | `0.42 s` |
| Fall gravity multiplier | `2.0x` | `1.6x` |
| Low-jump (release) multiplier | `2.5x` | `2.0x` |
| Coyote time | `0.12 s` | `0.10 s` |
| Jump buffer | `0.15 s` | `0.12 s` |
| Terminal velocity | `-40 m/s` | `-50 m/s` |
| Max walkable slope | `n/a` | `45°` |
