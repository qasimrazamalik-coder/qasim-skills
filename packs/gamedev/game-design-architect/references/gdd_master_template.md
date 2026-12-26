# Master Game Design Document (GDD) Template

> **Document Instructions**: This master template is designed to prevent omissions in game production. Every field marked in brackets `[ ... ]` should be specified. If a section is intentionally not applicable (e.g., Multiplayer in a strictly Single-Player game), explicitly mark it as `N/A - [Reason]`.

---

# [Game Title] — Game Design Document

- **Document Version**: `v0.1.0` (Draft / In Review / Production Approved)
- **Author(s)**: `[Lead Designer / Team]`
- **Target Engine & Version**: `[e.g., Unreal Engine 5.4 / Unity 6 / Godot 4.3 / Custom]`
- **Target Platforms**: `[e.g., PC (Steam/Epic), PS5, Xbox Series X/S, Nintendo Switch 2, iOS, Android]`
- **Target Release Window**: `[e.g., Q4 2026]`
- **Target ESRB / PEGI Rating**: `[e.g., ESRB Teen / PEGI 12 (Violence, Mild Language)]`

---

## 1. Executive Summary & High Concept

### 1.1 Elevator Pitch (30-Second Pitch)
`[One punchy sentence describing the core player fantasy, mechanics, and hook. Example: "A roguelite deckbuilder set in an Ottoman steampunk fantasy where players manipulate time paradoxes to rewrite history."]`

### 1.2 Core Pillars (The 3 Non-Negotiables)
1. **Pillar 1 — [Pillar Name]**: `[Description of core aesthetic/feeling, e.g., Visceral Kinetic Momentum]`
2. **Pillar 2 — [Pillar Name]**: `[Description, e.g., Emergent Environmental Tactical Freedom]`
3. **Pillar 3 — [Pillar Name]**: `[Description, e.g., Deep Moral Consequence without Obvious Right Answers]`

### 1.3 Unique Selling Propositions (USPs)
- **USP 1**: `[What makes this mechanically distinct from competitors?]`
- **USP 2**: `[What makes the art/audio or narrative setting distinct?]`
- **USP 3**: `[What is the hook that drives streamability / virality / player retention?]`

### 1.4 Target Audience & Player Personas

| | Primary | Secondary |
| :--- | :--- | :--- |
| **Name** | `["The Tactician"]` | `["The Lore Hunter"]` |
| **Motivation** (Bartle / Quantic) | `[Achiever / Mastery, Strategy]` | `[Explorer / Discovery]` |
| **Already plays** | `[Slay the Spire, Hades]` | `[Outer Wilds, Disco Elysium]` |
| **Wants from us** | `[ ]` | `[ ]` |
| **What makes them bounce in the first 10 minutes** | `[ ]` | `[ ]` |

**That last row is the one teams skip and the one that saves the most money.** A persona describing who will love the game predicts nothing; a persona describing what makes them quit in the first ten minutes is directly actionable against the onboarding, the tutorial, and the opening encounter — the three things most often rebuilt late.

### 1.5 Comparative Market Analysis (X meets Y with Z)
- **Reference Game A**: `[Game Name]` — *Take*: `[What we take from it]` / *Avoid*: `[What we fix or discard]`
- **Reference Game B**: `[Game Name]` — *Take*: `[What we take from it]` / *Avoid*: `[What we fix or discard]`

---

## 2. Core Gameplay Loops & MDA Architecture

### 2.1 The Tri-Loop Architecture

```mermaid
graph TD
    subgraph Micro Loop [Micro Loop: 0.1s - 5s]
        Input[Player Input] --> Action[Character Verb]
        Action --> Juice[Instant Juice / Audio-Visual Feedback]
        Juice --> StateChange[Local State Update]
    end

    subgraph Core Loop [Core Session Loop: 30s - 15m]
        StateChange --> Challenge[Encounter / Obstacle]
        Challenge --> TacticalChoice[Player Decision / Execution]
        TacticalChoice --> Outcome[Victory / Setback]
        Outcome --> ImmediateReward[Loot / XP / Currencies]
    end

    subgraph Macro Loop [Macro Meta Loop: Hours - Months]
        ImmediateReward --> MetaProgression[Skill Tree / Economy Sinks / Unlocks]
        MetaProgression --> PowerGrowth[Increased Capacity / New Builds]
        PowerGrowth --> HarderTiers[Higher Difficulty / New Biomes / Endgame]
        HarderTiers --> Challenge
    end
```

### 2.2 Player Verbs & Input Schema

| Input Action | Context | Controller (Xbox/PS) | Keyboard & Mouse | Touch (Mobile) | Expected Output / Reaction |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary Move** | Grounded | Left Stick | `W, A, S, D` | Virtual Joystick | 8-way directional locomotion with inertia |
| **Dash / Evade** | Any | `A / Cross` | `Spacebar` | Tap Right Side | 0.3s dash, 12 I-frames, 1.2s cooldown |
| **Primary Attack** | Combat | `RT / R2` | `Left Click` | Button A | Triggers 3-hit combo chain |
| **Special Ability** | Combat | `Y / Triangle` | `Q` / `E` | Button B | Spends 25 Mana, 8s cooldown, AoE burst |
| **Interact / Loot** | Proximity | `X / Square` | `F` | Context Popup | Contextual interaction with 0.2s hold |

---

## 3. Core Mechanics & Character State Machines

### 3.1 Locomotion & Physics Specifications
- **Base Walk Speed**: `[e.g., 4.5 m/s]`
- **Sprint Speed**: `[e.g., 7.5 m/s (Drains 10 Stamina/sec)]`
- **Acceleration / Deceleration**: `[e.g., 18 m/s² accel, 24 m/s² friction]`
- **Jump Height & Gravity**: `[e.g., Jump Apex: 2.2m, Gravity Multiplier: 1.0 rising, 2.2 falling (snappy game feel)]`
- **Coyote Time**: `[e.g., 0.12s (Player can jump shortly after leaving edge)]`
- **Jump Buffer**: `[e.g., 0.15s (Input registered before touching ground triggers jump immediately on landing)]`

### 3.2 Combat & Interaction Mechanics
- **Combo System**: `[Chain structure, timing windows, cancelable frames]`
- **Defense System**: `[Parry window (e.g. 0.08s), Block angle (120 deg frontal), Damage absorption %]`
- **Hit Reaction / Hitstop**: `[e.g., Light hit: 0.04s hitstop + minor twitch; Heavy hit: 0.12s hitstop + screen shake + knockback]`

### 3.3 State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Moving : Move Input > Deadzone
    Moving --> Idle : Move Input = 0
    Moving --> Sprinting : Sprint Button Held & Stamina > 0
    Sprinting --> Moving : Stamina Depleted OR Released
    
    Idle --> Attacking_1 : Attack Input
    Moving --> Attacking_1 : Attack Input
    Attacking_1 --> Attacking_2 : Attack Input in Combo Window
    Attacking_2 --> Attacking_3 : Attack Input in Combo Window
    Attacking_1 --> Recovery : No Input / Window Missed
    Attacking_2 --> Recovery : No Input / Window Missed
    Attacking_3 --> Recovery : Animation Finish
    Recovery --> Idle : Recovery Complete

    Any --> Dodging : Dodge Input & Stamina >= Cost
    Dodging --> Idle : Dodge Frames Complete (I-frames End)
    
    Any --> Stunned : Heavy Impact / Status Applied
    Stunned --> Idle : Stun Duration Expires
    
    Any --> Dead : HP <= 0
```

---

## 4. Mathematical Models & Systems Design

### 4.1 Character Attributes & Scaling

| Attribute Name | Base Value | Cap / Soft Cap | Formula / Effect |
| :--- | :--- | :--- | :--- |
| **Max HP** | `100` | `None (Linear)` | `Base_HP + (Vitality * 12.5)` |
| **Armor / Defense** | `0` | `Soft Cap: 75%` | `Damage Reduction = Armor / (Armor + 100)` |
| **Critical Chance** | `5%` | `Hard Cap: 100%` | `Base_Crit + (Agility * 0.25)%` |
| **Critical Multiplier**| `150% (1.5x)` | `300% (3.0x)` | `Base_Mult + Gear_Bonuses` |

### 4.2 Combat Damage Equation
$$\text{Final Damage} = (\text{Base Attack} \times \text{Skill Multiplier} \times \text{Crit Factor}) \times (1 - \text{Damage Reduction}) \times \text{Elemental Modifier} \pm 5\% \text{ RNG Variance}$$

### 4.3 Leveling & XP Progression Curve
$$\text{XP Required for Level } N = A \times N^{B} + C \times N$$
- **Parameters**: `A = 100`, `B = 1.8`, `C = 50`
- **Pacing Goal**: Level 1-10 (1.5 hours total), Level 10-30 (8 hours), Level 30-50 (25 hours).

---

## 5. Economy & Meta-Progression

### 5.1 Currency Ecosystem (Faucets & Sinks)

| Currency | Type | Faucets (Sources) | Sinks (Drains / Costs) | Inflation Prevention Mechanism |
| :--- | :--- | :--- | :--- | :--- |
| **Gold / Scraps** | Soft Currency | Mob drops, Quest bounties, Selling items | Gear upgrades, Consumables, Repair costs, Fast travel | Exponential upgrade scaling cost |
| **Ancient Runes** | Rare Currency | Boss kills, Secret dungeons, Weekly achievements | Unlocking master perks, Resetting skill tree | Fixed finite quantity per run / weekly cap |
| **Gems** *(if F2P)* | Hard Currency | Real-money purchase, Major milestone events | Cosmetics, Season pass, Inventory expansions | Strictly non-P2W (Cosmetic only) |

### 5.2 Inventory & Itemization Tiers
- **Common (White)**: Base stats, 0 affixes, 60% drop rate.
- **Uncommon (Green)**: 1 affix, 25% drop rate.
- **Rare (Blue)**: 2 affixes, 10% drop rate.
- **Epic (Purple)**: 3 affixes + 1 set bonus, 4.5% drop rate.
- **Legendary (Orange)**: Unique game-altering passive perk, 0.5% drop rate.

---

## 6. Level, World & Encounter Design

### 6.1 World Structure & Topology
- **World Type**: `[e.g., Interconnected Semi-Open Hub-and-Spoke with Metroidvania gating]`
- **Fast Travel Rules**: `[e.g., Waypoints discovered on foot; cannot fast travel during combat or dungeons]`
- **Biomes & Themes**:
  1. **Biome 1**: `[Name, Environmental Hazard, Key Resource, Visual Tone]`
  2. **Biome 2**: `[Name, Environmental Hazard, Key Resource, Visual Tone]`
  3. **Biome 3**: `[Name, Environmental Hazard, Key Resource, Visual Tone]`

### 6.2 Encounter Pacing & Tension Curve
- **Exploration (Low Tension)**: 3-5 minutes of ambient lore, light puzzles, resource gathering.
- **Skirmish (Medium Tension)**: 1-2 minutes against 3-5 fodder enemies.
- **Climax / Arena (High Tension)**: 3-5 minutes elite miniboss or wave defense.
- **Catharsis / Respite**: Safe room, bonfire checkpoint, loot chest, story dialogue.

---

## 7. Narrative, Worldbuilding & Quest System

### 7.1 Setting & Lore Premise
`[Detailed world synopsis, cosmological rules, factions, historical conflicts, and societal tensions.]`

### 7.2 Major Characters & Faction Matrix

| Character / Faction | Role in Story | Motivation & Goal | Conflict / Relation to Player |
| :--- | :--- | :--- | :--- |
| **Protagonist** | Player Avatar | `[Personal objective]` | `[Internal struggle]` |
| **Antagonist** | Primary Rival | `[Vision for the world]` | Opposes player methodology |
| **Faction A** | Guild / Regional power| Preserving ancient order | Conditional ally / Trade partner |

### 7.3 Quest Architecture
- **Main Story Quests (Golden Path)**: Linear narrative progression with cinematic cutscenes.
- **Side Quests (Character Vignettes)**: Multi-stage choices impacting world state and faction reputation.
- **Dynamic World Events**: Emergent timed occurrences (e.g., Caravan ambush, Blood moon eclipse).

---

## 8. UI/UX & Information Architecture

### 8.1 HUD (Heads-Up Display) Specification
- **Top Left**: Player Health Bar, Stamina Bar, Active Status Effect Icons.
- **Bottom Left**: Quick-slot consumables (D-Pad / 1-4 keys), Cooldown timers.
- **Top Right**: Mini-map, Compass, Current Quest Tracker.
- **Bottom Right**: Active weapon, Ammo count / Weapon durability, Ultimate charge %.
- **Center Screen**: Contextual reticle, damage numbers (toggleable), interaction prompt.

### 8.2 Screen Flow & Menu Navigation
`[Title Screen] -> [Character Select / New Game] -> [Loading Screen / Interactive Tip] -> [In-Game HUD] <-> [Pause Menu] / [Inventory & Character Sheet] / [Skill Tree] / [Codex & Map]`

---

## 9. Art, Visuals, Animation & Audio Direction

### 9.1 Visual & Art Bible
- **Art Style**: `[e.g., Stylized Dark Fantasy with painterly PBR textures]`
- **Color Palette & Lighting**: `[Key palettes: Desaturated earthen tones punctuated by high-contrast bioluminescent neon]`
- **Visual Effects (Juice)**: Screen shake parameters (Amplitude: 0.4, Frequency: 20Hz, Duration: 0.15s), Particle burst on crit.

### 9.2 Audio & Music Architecture
- **Adaptive Music System**: 4 dynamic stems (Ambience, Tension, Combat, Low Health Peril) fading via crossfader.
- **Sound Effects (SFX) Priority Matrix**:
  1. *Priority 1 (Crucial)*: Parry clinks, incoming unblockable attack cue (high-pitched sting).
  2. *Priority 2 (Feedback)*: Weapon impacts, player footsteps on terrain types, spell cast releases.
  3. *Priority 3 (Ambience)*: Wind, distant creature calls, water dripping.

---

## 10. Networking, Multiplayer & LiveOps *(if applicable)*

- **Multiplayer Mode**: `[e.g., 4-Player Co-op PvE / Asynchronous Ghost Run]`
- **Network Architecture**: `[Client-Server authoritative with client-side prediction and server rollback]`
- **Tick Rate**: `[e.g., 60 Hz for physics / 30 Hz for world state]`
- **Latency Compensation**: `[Lag compensation buffer up to 150ms]`

---

## 11. Technical Specifications & Performance Budgets

| Parameter | Target Spec (PC) | Target Spec (Console) | Target Spec (Mobile) |
| :--- | :--- | :--- | :--- |
| **Target Resolution** | 1440p / 4K | Dynamic 4K (PS5/XSX) | 1080p |
| **Target Frame Rate** | 60 - 120 FPS | 60 FPS Performance Mode | 30 - 60 FPS |
| **Max Draw Calls** | < 2,500 per frame | < 3,000 per frame | < 300 per frame |
| **Max Screen Triangles** | < 3,500,000 | < 4,000,000 | < 250,000 |
| **RAM / VRAM Budget** | 16 GB RAM / 8 GB VRAM | Unified 16 GB | 4 GB - 6 GB RAM |

---

## 12. Edge Cases, Failure Modes & Accessibility Suite

### 12.1 Edge Case Matrix
- **Save Game Interruption**: Atomic write to temporary file (`.sav.tmp`) with hash verification before renaming to `.sav`. Automatic backup of previous 3 autosaves.
- **Boundary Collision Clipping**: If player penetrates terrain geometry, raycast to last valid navmesh position and teleport with 0.1s fade.
- **Multiplayer Disconnect**: Host migration with 15-second grace pause; AI takes over disconnected player character.

### 12.2 Accessibility Compliance (IGDA / Xbox Guidelines)
- **Visual**: Subtitles with speaker names and directional indicators, 3 colorblind filters (Protanopia, Deuteranopia, Tritanopia), UI scaling (100% - 150%).
- **Motor**: Full button remapping, hold-to-press toggles, auto-aim assist slider (0% - 100%), QTE auto-complete toggle.
- **Cognitive**: Difficulty presets (Story, Balanced, Hardcore), optional quest navigation trail, gameplay tips log.
