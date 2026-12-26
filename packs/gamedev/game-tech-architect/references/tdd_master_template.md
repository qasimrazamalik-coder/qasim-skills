# Master Technical Design Document (TDD) Template

> **Purpose**: The Technical Design Document (TDD) serves as the engineering blueprint for implementing the systems defined in the Game Design Document (GDD).

---

# [Game Title] — Technical Design Document (TDD)

- **Document Version**: `v0.1.0`
- **Lead Technical Architect**: `[Name / Team]`
- **Target Engine**: `[Unity 6 / Unreal Engine 5.4 / Godot 4.3]`
- **Target Platforms**: `[PC Windows/Mac, PlayStation 5, Xbox Series X/S, Switch 2, iOS/Android]`
- **Scripting Standard**: `[C# .NET Standard 2.1 / C++20 / GDScript]`

---

## 1. System Architecture & Namespace Hierarchy

### 1.1 High-Level Architecture Diagram

```mermaid
graph TD
    subgraph Core Framework [Core Framework & Infrastructure]
        GameManager[Game & State Manager]
        SaveSystem[Save & Persistence System]
        AudioService[Audio Dispatcher & Ambience]
        InputService[Input Broker / Rebinding]
        EventBus[Global Event Bus / Message Broker]
    end

    subgraph Gameplay Layer [Gameplay & Entity Subsystems]
        PlayerController[Player Entity & State Machine]
        CombatSystem[Combat & Hit Detection Engine]
        InventoryManager[Inventory & Item Database]
        AISystem[Enemy AI & Behavior Tree Agent]
    end

    subgraph Presentation Layer [Presentation & UI Layer]
        HUDPresenter[HUD View-Presenter]
        MenuManager[Modal & Menu Stack]
        VFXBridge[VFX & Particle Dispatcher]
    end

    InputService --> PlayerController
    PlayerController --> CombatSystem
    CombatSystem --> EventBus
    EventBus --> HUDPresenter
    EventBus --> AudioService
    EventBus --> VFXBridge
    InventoryManager --> SaveSystem
    GameManager --> SaveSystem
```

### 1.2 Module & Namespace Organization
```text
ProjectRoot/
├── Scripts/
│   ├── Core/               # Game loop, Singletons/Services, Scene Loader, State Machine base
│   ├── Events/             # Event bus structs, event channels, ScriptableObject events
│   ├── Data/               # ScriptableObject definitions, DataTables, DTOs, Enums
│   ├── Persistence/        # Save/Load managers, encryption, JSON/Binary serializers
│   ├── Gameplay/
│   │   ├── Characters/     # Player/Enemy controllers, Motor, Locomotion, Hitboxes
│   │   ├── Combat/         # Damage calculation, Projectiles, Buffs, Status effects
│   │   ├── Inventory/      # Inventory slots, Item instances, Crafting recipes
│   │   └── Environment/    # Triggers, Hazards, Checkpoints, Doors, Moving platforms
│   ├── UI/                 # UI Presenters, Canvas controllers, Tooltips, HUD widgets
│   └── Utilities/          # Object Pooler, Math helpers, Non-alloc extensions, Profiler tags
```

---

## 2. Core Subsystems Specification

### 2.1 Character State Machine System
- **Pattern**: Hierarchical State Machine (HSM).
- **Base Interface / Class**:
  ```csharp
  public interface IState {
      void Enter();
      void Update();
      void FixedUpdate();
      void Exit();
  }
  ```
- **State Transition Rules**: Evaluated in `Update` / `FixedUpdate` based on input buffers and physics flags.

### 2.2 Event & Messaging Infrastructure
- **Pattern**: Strongly-typed Message Broker (Pub/Sub) to ensure zero coupling between subsystems.
  ```csharp
  public readonly struct PlayerDamagedEvent {
      public readonly int EntityId;
      public readonly float DamageAmount;
      public readonly DamageType Type;
      public readonly Vector3 ImpactPoint;
      public PlayerDamagedEvent(int entityId, float damage, DamageType type, Vector3 point) {
          EntityId = entityId;
          DamageAmount = damage;
          Type = type;
          ImpactPoint = point;
      }
  }
  ```

### 2.3 Object Pooling Infrastructure
- **Pattern**: Generic `ObjectPool<T>` with pre-warm allocation at scene initialization.
- **Pooled Entities**: Projectiles, Blood/Spark FX, Floating Combat Text, Footstep Decals, Common Ammo.
- **Rules**: Must call `OnSpawn()` and `OnDespawn()` lifecycle hooks; instances must reset all internal fields when returned to pool.

---

## 3. Data Persistence & Save Schema

### 3.1 Save File Data Transfer Object (DTO)
```json
{
  "SaveVersion": 1,
  "TimestampUtc": "2026-08-20T01:15:00Z",
  "PlaytimeSeconds": 41520,
  "DeviceId": "pc-primary",
  "PlayerData": {
    "Level": 12,
    "CurrentXP": 4500,
    "Health": 85.0,
    "Position": { "x": 142.5, "y": 12.0, "z": -84.2 },
    "InventoryItems": [
      { "ItemId": "wpn_curved_saber_01", "Quantity": 1, "Durability": 94.0 },
      { "ItemId": "con_health_elixir", "Quantity": 5, "Durability": 100.0 }
    ]
  },
  "QuestState": {
    "Active": [
      {
        "QuestId": "sq_blacksmith_debt",
        "StageIndex": 2,
        "ObjectiveProgress": { "obj_collect_ore": 4, "obj_talk_creditor": 0 },
        "StartedAtPlaytimeSeconds": 38210,
        "ExpiresAtPlaytimeSeconds": null
      }
    ],
    "Completed": ["mq_prologue_escape", "sq_lost_lamb"],
    "Failed": ["sq_caravan_rescue"],
    "TurnedInCounts": { "rq_bounty_wolves": 3 }
  },
  "WorldFlags": {
    "Dungeon_01_Boss_Defeated": true,
    "Village_Bridge_Repaired": false,
    "Faction_Guild_Reputation": 145
  },
  "Integrity": { "Algorithm": "HMACSHA256", "Tag": "base64..." }
}
```

**`QuestState` is not optional.** A save that persists position and inventory but not quest progress is the most common shipped save bug in narrative games: the player reloads, the quest log is empty or reset to stage 0, and any world change the quest already made is still present — so the objective is unachievable and the save is permanently softlocked. Note the four distinct collections: active quests carry per-objective counters, completed and failed are separate (a failed quest must not be re-offered as available), and `TurnedInCounts` supports repeatable quests. See `game-quest-narrative-architect` for the full schema and the state machine that produces it.

Two further requirements:
- **`Failed` must be distinguishable from "never started".** Merging them makes failure invisible and lets the game re-offer a quest the player already lost.
- **Record `PlaytimeSeconds`, not just wall-clock time.** Quest expiry driven by `TimestampUtc` can be bypassed by changing the device clock, and penalises a player who put the game down for a month.

### 3.2 Atomic Write & Corrupt Recovery Pipeline
1. Serialize DTO to a memory buffer.
2. Compute an HMAC-SHA256 tag over the payload (integrity + casual tamper resistance).
3. Write payload + tag to `SaveGame_Slot1.sav.tmp`.
4. `stream.Flush(flushToDisk: true)` — an `fsync`. A plain managed `Flush()` only pushes to the OS write cache and guarantees nothing across power loss.
5. **`File.Replace(tmp, sav, bak)`** — a single atomic operation that demotes the current save to `.bak` and promotes the temp file to `.sav`.
6. Read back `.sav` and verify the tag before reporting "Saved" to the player.

> **Do not implement step 5 as two separate renames** (`sav` → `bak`, then `tmp` → `sav`). A crash between them leaves no file at the primary save path, and any loader that only checks that path reports the slot as empty — which players experience as a deleted save. `File.Replace` wraps `ReplaceFile` (Windows) / `rename(2)` (POSIX), and POSIX `rename` guarantees the destination path never ceases to exist.

**Load side is mandatory, not optional:** resolve in order `sav` → `sav.bak` → `sav.tmp`, verifying the integrity tag on each, and only offer "New Game" when all three fail. Full implementation in [save_load_and_data_persistence.md](./save_load_and_data_persistence.md).

---

## 4. Hardware Budgets & Performance Profile (Target: 60 FPS / 16.6ms)

| Subsystem | CPU Time Budget (ms) | Allocation Target (Bytes/Frame) | Notes |
| :--- | :--- | :--- | :--- |
| **Physics & Collision** | `3.0 ms` | `0 Bytes` | Use `Physics.OverlapSphereNonAlloc` |
| **Gameplay & AI Logic** | `4.5 ms` | `0 Bytes` | Cache all collections, no LINQ |
| **Animation & Rigging** | `3.5 ms` | `0 Bytes` | Use GPU skinning / LOD culling |
| **UI & Canvas Update** | `1.5 ms` | `< 128 Bytes` | Dirty-flag updates only when data changes |
| **Audio & SFX Engine** | `1.0 ms` | `0 Bytes` | Voice priority limits & voice stealing |
| **Engine Overhead & Render**| `3.1 ms` | `0 Bytes` | Total Frame Time $\le 16.6\text{ ms}$ |
