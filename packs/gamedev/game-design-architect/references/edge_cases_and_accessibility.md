# Edge Cases, Failure Modes & Accessibility Matrix

A comprehensive reference to guarantee that technical edge cases, error states, and accessibility standards are explicitly covered in every Game Design Document.

---

## 1. System Edge Cases & Failure Mode Matrix

| Scenario / Trigger | Failure Risk | System Specification & Recovery Behavior |
| :--- | :--- | :--- |
| **Mid-Write Crash or Power Loss** | Save file corruption | **Atomic Save Routine**: Write payload to `save.tmp`, compute CRC32/SHA256 checksum, verify validity, then atomically rename to `save.dat`. Retain rotating backup slots (`save.bak1`, `save.bak2`). |
| **Physics Boundary Penetration (Clipping)** | Player falls indefinitely through geometry | **Fall-Catch Volume & Raycast**: Detect Z-velocity threshold $< -50\text{m/s}$ or entering deadzone trigger. Instantly raycast upwards to the nearest valid NavMesh node and teleport player with a 0.2s black screen fade. |
| **Controller Disconnection Mid-Combat** | Unfair player death | **Auto-Pause Interrupt**: Instantly trigger game freeze / modal pause menu displaying *"Controller Disconnected — Reconnect to Resume"*. Mute non-ambient SFX. |
| **Multiplayer Packet Loss / Lag Spike** | Rubberbanding / De-sync | **Client-Side Prediction with Rollback Buffer**: Simulate client actions locally for up to 150ms buffer. Interpolate non-critical entity transforms using Hermite spline smoothing. |
| **Resolution / Aspect Ratio Change** | UI elements clipped or distorted | **Responsive Anchor Grid & Canvas Scaler**: HUD elements must anchor to corners/center with minimum safe zones (90% title safe for TV displays). Support ultrawide 21:9 and 32:9 with pillarbox in cinematics if pre-rendered. |
| **Inventory / Resource Overflow** | Item loss or crash | **Excess Mailbox / Overflow Buffer**: When picking up items with full inventory, drop item on ground as physics pickup or route to a temporary "Lost & Found" postal chest with a 7-day expiration timer. |
| **Simultaneous Mutual Kill (PvP/PvE)** | Ambiguous victory state | **Frame-Window Rule**: If both entities deal lethal damage within the same tick ($\le 16.6\text{ms}$ at 60Hz), resolve all damage first, then run death checks in a documented order (entity ID). Write down whether the player wins ties — recommended, it produces fewer bug reports. |
| **Two Systems Claim One Input In A Frame** | Dropped or doubled input; a menu press that also fires a weapon | **Single Input Router With A Priority Stack**: `Modal UI > Pause > Cutscene Skip > Gameplay`. Exactly one consumer per input per frame. Without a router this bug reappears every time a new UI screen is added. |
| **Quit Or Crash During A Reward Grant** | Duplicated or lost reward | **Idempotent Grants Keyed By Source ID**: mutate state, *then* autosave, in that order. On load, replay any grant whose source ID is recorded as pending. A grant written before its state is a duplication exploit; after, a lost reward. |
| **Missing Or Corrupt Asset In A Shipped Build** | Hard crash on content the player already paid for | **Per-Type Placeholder Fallback**: magenta mesh, silent SFX, `MISSING_STRING` tag, plus a log line. **A shipping build must never crash on content.** Editor builds may assert loudly; release builds degrade visibly and keep running. |
| **Disk Full Or No Write Permission** | Silent progress loss | **Pre-Flight Free-Space Check**: require ~3× the save payload before writing. On failure show a modal with Retry and keep the session alive — never return the player to the menu, which discards the very progress that failed to save. |
| **8-Hour Continuous Session** | Float precision drift, unbounded memory growth | Store elapsed time as `double`, never `float`. Rebase the world origin if streaming a large space. Run an 8-hour soak before ship — this is also a console certification requirement. |
| **First Launch On Unknown Hardware** | Crash or unplayable defaults before the player reaches settings | Ship a **known-good low preset** as the default. Detect hardware and *offer* a higher preset; never auto-apply above the baseline. A first-run crash has no recovery path because settings are behind the crash. |
| **Window Loses Focus / Alt-Tab** | Unfair damage taken while away, audio bleed | Auto-pause on focus loss (on by default, toggleable for streamers), duck audio to zero over `0.1s`. |
| **Input Device Hot-Swap** | Wrong button glyphs shown | Track the last-used device and swap every on-screen glyph within one frame. Players switch mid-session more often than designs assume. |

---

## 2. Accessibility Guidelines (IGDA & Xbox Compliance)

To ensure the game is accessible to all players, design every feature against the 4 accessibility pillars:

### 2.1 Visual Accessibility
- **Colorblind Support**: Separate shader modes for *Protanopia* (Red-weak), *Deuteranopia* (Green-weak), and *Tritanopia* (Blue-weak). Never convey critical gameplay info (e.g. enemy element, puzzle wires) *only* by color—always pair colors with distinct icons/shapes.
- **Subtitles & Closed Captions**:
  - Text size scalable from 16pt to 36pt.
  - Optional high-contrast semi-transparent black background behind text box.
  - Speaker identification with colored name tags (e.g., `[Elena (Radio)]: Look out!`).
  - Directional indicator arrows showing where off-screen sounds originate.
- **Visual Glare & Motion Sickness Controls**:
  - Toggles for Screen Shake intensity (0% to 100%).
  - Toggles for Motion Blur, Film Grain, and Chromatic Aberration.
  - Adjustable Field of View (FOV) slider (70° to 110° on PC/Console).
  - Optional persistent center-screen dot to alleviate nausea in first-person cameras.

### 2.2 Motor & Physical Accessibility
- **Full Input Remapping**: Every button and axis on Gamepad, Keyboard, and Mouse must be remappable without hardcoded exclusions.
- **Hold vs. Toggle**: Provide toggles for actions that traditionally require holding buttons (e.g., Sprint, Crouch, Aim Down Sights, Interact/Gather).
- **Auto-Aim & Target Magnetism**: Adjustable strength slider from 0% (off) to 100% (snap-to-target).
- **QTE (Quick Time Event) Assist**: Option to replace rapid button mashing with a single press or auto-succeed.

### 2.3 Auditory Accessibility
- **Independent Volume Channels**: Master, Music, Sound Effects (SFX), Dialogue/Voice, Ambience, and UI clicks must have separate 0-100% volume sliders.
- **Mono Audio Output**: Toggle for downmixing stereo/surround audio into a single mono channel for players with single-sided hearing.

### 2.4 Cognitive & Difficulty Customization
- **Modular Difficulty Settings**: Instead of rigid presets, allow customizing individual sliders:
  - *Enemy Damage Multiplier* (0.5x to 2.0x)
  - *Player Damage Multiplier* (0.5x to 2.0x)
  - *Parry / Dodge Timing Window* (Standard 0.1s vs. Generous 0.3s)
  - *Death Penalty* (Keep all gear vs. Lose XP vs. Permadeath)
- **Wayfinding & Objective Assist**: Optional visual guidance trails leading to the active objective marker.
