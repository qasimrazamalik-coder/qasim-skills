# Debug & Telemetry Runtime HUD Template

A drop-in runtime overlay for tuning physics variables, time-scale, and reading telemetry without recompiling.

---

## 1. Input backend compatibility (read this first)

Unity sets one of two preprocessor symbols from **Project Settings → Player → Active Input Handling**:

| Setting | Symbol defined | `UnityEngine.Input.GetKeyDown` |
| :--- | :--- | :--- |
| Input Manager (Old) | `ENABLE_LEGACY_INPUT_MANAGER` | Works |
| Input System Package (New) | `ENABLE_INPUT_SYSTEM` | **Throws `InvalidOperationException` at runtime** |
| Both | both symbols | Works |

New projects on Unity 6 default to the new Input System, where legacy `Input.GetKeyDown` is not merely deprecated — it throws. A debug HUD gated behind a hotkey that throws on the first keypress is worse than no HUD, so the script below compiles against whichever backend the project actually uses.

---

## 2. Runtime telemetry overlay (Unity C#)

```csharp
using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>
/// Runtime tuning overlay for prototypes. Toggle with F1 or backquote.
/// Editor and development builds only -- see the guard in Awake.
/// </summary>
public class PrototypeDebugHUD : MonoBehaviour {
    [Header("Target References")]
    [SerializeField] private CharacterMotor _playerMotor;

    [Header("Display")]
    [SerializeField] private bool _visibleOnStart = true;

    private bool _showHUD;
    private float _timeScale = 1f;

    // Cached label strings. OnGUI runs at least once per frame (twice, for the
    // layout and repaint passes), and string interpolation allocates on every
    // call. This overlay exists to diagnose hitching, so it must not be a
    // source of GC pressure itself -- an allocating profiler perturbs what it
    // measures. Rebuild the strings on a fixed interval instead.
    private string _fpsLabel = "FPS: --";
    private string _velocityLabel = "Velocity: --";
    private string _groundedLabel = "Grounded: --";
    private float _nextRefreshTime;
    private const float RefreshInterval = 0.1f;

    // Smoothed frame time; instantaneous 1/deltaTime is too noisy to read.
    private float _smoothedDeltaTime;

    private void Awake() {
        // Strip the overlay from release builds. Debug.isDebugBuild is true in
        // the editor and in any build with "Development Build" checked.
        if (!Debug.isDebugBuild) {
            Destroy(this);
            return;
        }
        _showHUD = _visibleOnStart;
        _smoothedDeltaTime = Time.unscaledDeltaTime;
    }

    private void Update() {
        if (WasTogglePressedThisFrame()) _showHUD = !_showHUD;
        if (!_showHUD) return;

        // Exponential moving average over ~30 frames.
        _smoothedDeltaTime += (Time.unscaledDeltaTime - _smoothedDeltaTime) * 0.033f;

        if (Time.unscaledTime >= _nextRefreshTime) {
            _nextRefreshTime = Time.unscaledTime + RefreshInterval;
            RebuildLabels();
        }
    }

    /// <summary>Toggle detection, compiled against whichever input backend is active.</summary>
    private static bool WasTogglePressedThisFrame() {
#if ENABLE_INPUT_SYSTEM
        Keyboard kb = Keyboard.current;
        // Null when no keyboard is connected -- always check, or this NREs on
        // console and mobile devkits.
        if (kb == null) return false;
        return kb.f1Key.wasPressedThisFrame || kb.backquoteKey.wasPressedThisFrame;
#elif ENABLE_LEGACY_INPUT_MANAGER
        return Input.GetKeyDown(KeyCode.F1) || Input.GetKeyDown(KeyCode.BackQuote);
#else
        return false;
#endif
    }

    private void RebuildLabels() {
        float fps = _smoothedDeltaTime > 0f ? 1f / _smoothedDeltaTime : 0f;
        _fpsLabel = $"FPS: {fps:F0}  ({_smoothedDeltaTime * 1000f:F1} ms)";

        if (_playerMotor != null) {
            _velocityLabel = $"Velocity: {_playerMotor.CurrentVelocity.magnitude:F2} m/s";
            _groundedLabel = $"Grounded: {_playerMotor.IsGrounded}";
        }
    }

    private void OnGUI() {
        if (!_showHUD) return;

        GUILayout.BeginArea(new Rect(10, 10, 300, 460), GUI.skin.box);
        GUILayout.Label("--- PROTOTYPE DEBUG HUD ---");
        GUILayout.Label(_fpsLabel);

        // Frame budget reference line: 16.6 ms at 60 FPS, 8.3 ms at 120 FPS.
        if (_smoothedDeltaTime * 1000f > 16.6f) {
            GUILayout.Label("  ^ over 60 FPS budget");
        }

        if (_playerMotor == null) {
            GUILayout.Label("No CharacterMotor assigned.");
            GUILayout.EndArea();
            return;
        }

        GUILayout.Label(_velocityLabel);
        GUILayout.Label(_groundedLabel);

        GUILayout.Space(10);
        GUILayout.Label($"Time Scale: {_timeScale:F2}x");
        _timeScale = GUILayout.HorizontalSlider(_timeScale, 0.05f, 2f);
        Time.timeScale = _timeScale;

        // Physics steps must scale with time, or slow-motion silently changes
        // collision fidelity and the hitboxes you are inspecting are not the
        // ones that ship.
        Time.fixedDeltaTime = 0.02f * _timeScale;

        if (GUILayout.Button("Reset Time Scale")) {
            _timeScale = 1f;
        }

        GUILayout.Space(10);
        GUILayout.Label($"Walk Speed: {_playerMotor.WalkSpeed:F1} m/s");
        _playerMotor.WalkSpeed = GUILayout.HorizontalSlider(_playerMotor.WalkSpeed, 2f, 15f);

        GUILayout.Label($"Jump Height: {_playerMotor.JumpHeight:F2} m");
        _playerMotor.JumpHeight = GUILayout.HorizontalSlider(_playerMotor.JumpHeight, 1f, 6f);

        GUILayout.Label($"Time to Apex: {_playerMotor.TimeToApex:F2} s");
        _playerMotor.TimeToApex = GUILayout.HorizontalSlider(_playerMotor.TimeToApex, 0.15f, 0.7f);

        GUILayout.Label($"Coyote Time: {_playerMotor.CoyoteDuration:F2} s");
        _playerMotor.CoyoteDuration = GUILayout.HorizontalSlider(_playerMotor.CoyoteDuration, 0f, 0.3f);

        GUILayout.Label($"Jump Buffer: {_playerMotor.JumpBufferDuration:F2} s");
        _playerMotor.JumpBufferDuration = GUILayout.HorizontalSlider(_playerMotor.JumpBufferDuration, 0f, 0.3f);

        GUILayout.Space(10);
        if (GUILayout.Button("Reset Player Position")) {
            _playerMotor.Teleport(Vector3.zero);
        }

        GUILayout.EndArea();
    }

    private void OnDisable() {
        // Never leave the game in slow motion or with a mutated physics step
        // because the overlay was toggled off mid-tuning.
        Time.timeScale = 1f;
        Time.fixedDeltaTime = 0.02f;
    }
}
```

**Note the `Time.fixedDeltaTime` coupling.** Setting `Time.timeScale = 0.1f` without scaling `fixedDeltaTime` leaves physics running 10× more steps per game-second, so collisions resolve at a fidelity the shipping build never uses. Frame-by-frame hitbox inspection under those conditions is misleading.

---

## 3. Tuning session protocol

Live sliders are only useful if the resulting values survive the session. `OnGUI` writes to the component instance, and **that write is lost when Play Mode exits** — this is the single most common way a good tuning pass gets thrown away.

1. Tune with the sliders until the feel is right.
2. Log the values before stopping: add a `Log Current Values` button that prints a copy-pasteable block.
3. Paste into the prefab / ScriptableObject and commit that.

```csharp
if (GUILayout.Button("Log Current Values")) {
    Debug.Log($"[Tuning] walk={_playerMotor.WalkSpeed:F2} " +
              $"jumpH={_playerMotor.JumpHeight:F2} apex={_playerMotor.TimeToApex:F2} " +
              $"coyote={_playerMotor.CoyoteDuration:F2} buffer={_playerMotor.JumpBufferDuration:F2}");
}
```

---

## 4. Recommended alternatives for longer-lived projects

`OnGUI` is fine for a two-week prototype and a liability past that: it allocates, it does not scale to dozens of parameters, and it cannot be driven from a build without a keyboard.

| Need | Tool |
| :--- | :--- |
| Many parameters, searchable, works in builds | Runtime inspector package (e.g. `RuntimeInspector`), or an ImGui binding (`uimgui`) |
| Console/mobile devkit tuning without a keyboard | Remote parameter tuning over the network, driven from the editor |
| Recording tuning history across sessions | Write values to a JSON profile in `Application.persistentDataPath`, load on start |
| Verifying frame budget claims | Unity Profiler with `ProfilerMarker` scopes around each subsystem — the overlay above gives a headline number, not attribution |

---

## 5. Telemetry worth capturing during playtests

The overlay answers "how does it feel right now". These answer "where did the tester actually struggle", which is what changes design decisions.

| Signal | Why it matters |
| :--- | :--- |
| Death position heatmap | Concentrated clusters mark unfair or unreadable encounters |
| Time-to-first-input on each new mechanic | Long delay means the affordance is not being communicated |
| Retry count per encounter | Distinguishes "hard and fun" (retries then success) from "opaque" (retries then quit) |
| Session exit point | Where players stop playing is where the pacing failed |
| Unused verbs | A mechanic no tester used is either undiscoverable or dominated by another option |

Log these as newline-delimited JSON to `Application.persistentDataPath` and collect the file after the session. Do not build a backend for a prototype.
