# Graybox Level Geometry & Metric Standards

Standard architectural and level metrics for building prototyping test gyms.

---

## 1. Universal Prototyping Spatial Metrics (Human Scale: 1.8m)

| Level Element | Metric Dimension (Meters) | Unreal Units (UU) | Prototyping Rule |
| :--- | :--- | :--- | :--- |
| **Player Collision Capsule** | `Radius: 0.4m, Height: 1.8m` | `R: 40, H: 180` | Standard humanoid reference |
| **Standard Doorway** | `Width: 1.2m, Height: 2.4m` | `W: 120, H: 240` | Comfortably clears 3rd-person camera |
| **Standard Corridor Width** | `Single: 2.0m, Combat: 4.0m` | `W: 200 - 400` | Avoid camera clipping against walls |
| **Step-Up (Walkable Ledge)** | `Height: 0.3m (Max)` | `H: 30` | Traversed automatically without jump |
| **Low Cover (Crouch Fire)** | `Height: 1.0m` | `H: 100` | Player peeks over while aiming |
| **High Cover (Full Stand)** | `Height: 2.2m` | `H: 220` | Completely conceals standing player |
| **Stair Riser / Tread** | `Riser: 0.18m, Tread: 0.30m` | `R: 18, T: 30` | 30-35 degree comfortable incline |

---

## 2. Prototyping Color-Coding Palette

When building Graybox levels, apply flat color-coded grid materials to communicate affordances without texturing:

- 🟤 **Neutral Gray / White (`#808080`)**: Static floors, walls, and non-interactive architecture.
- 🔵 **Vibrant Blue (`#0088FF`)**: Traversal assists (Climbable ledges, ladders, zip lines, jump pads).
- 🟡 **Warm Yellow (`#FFCC00`)**: Objectives, checkpoints, interactive switches, and loot chests.
- 🔴 **Signal Red / Orange (`#FF3300`)**: Hazards, kill volumes, explosive barrels, and enemy spawn spawners.
- 🟢 **Soft Green (`#00CC66`)**: Safe zones, health rejuvenation fountains, and save bonfires.
