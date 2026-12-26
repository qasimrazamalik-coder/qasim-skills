# System Design Mathematical Models & Formulas

This reference contains industry-standard formulas, curves, and balancing models for game economy, combat calculations, progression scaling, and loot drop distributions.

---

## 1. Combat & Damage Calculation Models

### 1.1 Hyperbolic Armor / Damage Reduction (League of Legends / Warcraft III style)
Prevents defense from ever reaching 100% invulnerability while keeping each point of armor equally valuable in terms of "Effective Hit Points" (EHP).

$$\text{Damage Reduction (DR)} = \frac{\text{Armor}}{\text{Armor} + K}$$
$$\text{Damage Taken} = \text{Raw Damage} \times (1 - \text{DR}) = \text{Raw Damage} \times \frac{K}{\text{Armor} + K}$$
$$\text{Effective HP (EHP)} = \text{Max HP} \times \left(1 + \frac{\text{Armor}}{K}\right)$$

*Where $K$ is the balancing constant (commonly $K = 100$).*
- Armor = 50 $\rightarrow$ DR = 33.3% $\rightarrow$ EHP = 1.5x Max HP
- Armor = 100 $\rightarrow$ DR = 50.0% $\rightarrow$ EHP = 2.0x Max HP
- Armor = 200 $\rightarrow$ DR = 66.7% $\rightarrow$ EHP = 3.0x Max HP

### 1.2 Flat Subtraction with Minimum Floor (Dark Souls / JRPG style)
Creates stark power thresholds where under-leveled enemies deal minimal scratch damage, while high-tier weapons pierce defenses dramatically.

$$\text{Damage Taken} = \max(\text{Raw Damage} - \text{Armor}, \text{Min Damage Floor})$$
$$\text{Min Damage Floor} = \max(1, 0.05 \times \text{Raw Damage})$$

### 1.3 Critical Hit Multiplier Model
$$\text{Expected Damage Multiplier} = 1 + (\text{Crit Chance} \times (\text{Crit Multiplier} - 1))$$
*Example: With 25% Crit Chance and 2.0x Crit Multiplier:*
$$\text{Expected Multiplier} = 1 + (0.25 \times (2.0 - 1)) = 1.25 \text{ (a 25% overall DPS increase)}$$

---

## 2. Character Progression & XP Level Curves

### 2.1 Polynomial Progression Model
Gives fine-grained control over early-game speed and late-game leveling requirements.

$$\text{XP Required for Level } L = A \cdot L^B + C \cdot L + D$$

**Standard Preset Parameters**:
- $A = 100$ (Exponential scaling factor)
- $B = 1.7$ (Steepness exponent, typically between $1.5$ and $2.2$)
- $C = 50$ (Linear offset)
- $D = 0$ (Base constant)

All values below are computed from those exact parameters, cumulative column included. **Recompute this table whenever you change a parameter** — a progression table that does not reproduce from its own formula is worse than no table, because engineering will implement the formula and design will balance against the table.

| Level | XP to Next Level | Cumulative Total XP | Design Target Playtime | Implied Avg XP/hour |
| :--- | :--- | :--- | :--- | :--- |
| **1** | 150 | 150 | 6 min | 1,500 |
| **5** | 1,793 | 4,420 | 45 min | 5,900 |
| **10** | 5,512 | 23,888 | 3 h | 7,960 |
| **20** | 17,284 | 139,375 | 8 h | 17,400 |
| **30** | 33,942 | 400,088 | 15 h | 26,700 |
| **40** | 54,906 | 851,426 | 32 h | 26,600 |
| **50 (Cap)** | 79,812 | 1,534,335 | 60 h | 25,600 |

**Read the last column, not the second-to-last.** Playtime is a design *target*; the derived XP/hour is the *constraint it places on encounter rewards*. Here the requirement climbs steeply to level 30 and then plateaus near 26k XP/hour, which is a coherent shape: the player's clear rate improves through the early game as they gain power and mastery, then stabilizes. If your intended pacing produced a column that kept climbing, the curve is asking for grind that the moment-to-moment gameplay cannot deliver, and players will feel the wall long before the level cap.

**Verification snippet** — run this after any parameter change and paste the output back into the table:

```python
A, B, C, D = 100, 1.7, 50, 0
xp = lambda L: A * (L ** B) + C * L + D

cumulative = 0
for level in range(1, 51):
    cumulative += xp(level)
    print(f"L{level:>3}  to_next={round(xp(level)):>8,}  cumulative={round(cumulative):>10,}")
```

---

## 3. Game Economy: Faucet & Sink Balancing Model

An in-game economy remains stable if and only if **Drain Rate $\ge$ Inflow Rate** over the player lifecycle.

$$\frac{d(\text{Gold Stock})}{dt} = \sum \text{Faucets}(t) - \sum \text{Sinks}(t)$$

### 3.1 Economy Sink Matrix

| Tier | Sink Category | Cost Formula | Target Retention Goal |
| :--- | :--- | :--- | :--- |
| **Recurring / Daily** | Consumables, Potions, Repairs | $\text{Flat Rate} \times \text{Player Level}$ | Burns 15-25% of daily session earnings |
| **Mid-Term Progression**| Gear Upgrades, Crafting Fees | $\text{Base} \times 1.25^{\text{Gear Rank}}$ | Drains 60-70% of accumulated soft currency |
| **Endgame Luxury** | Vanity Titles, Housing, Transmog | $\text{Fixed High Value (e.g. 1M Gold)}$ | Drains hoarders and hyper-dedicated players |

---

## 4. Probability & Loot Drop Mathematics

### 4.1 Loot Distribution Table Template

| Rarity Tier | Drop Probability ($P$) | Visual Color | Affix Slots | Power Multiplier |
| :--- | :--- | :--- | :--- | :--- |
| **Common (White)** | 65.0% | `#CCCCCC` | 0 | 1.0x |
| **Uncommon (Green)** | 22.0% | `#10B981` | 1 | 1.25x |
| **Rare (Blue)** | 9.0% | `#3B82F6` | 2 | 1.60x |
| **Epic (Purple)** | 3.5% | `#8B5CF6` | 3 | 2.10x |
| **Legendary (Gold)** | 0.5% | `#F59E0B` | 4 + Unique Perk | 3.00x |

### 4.2 Pseudo-Random Distribution (PRD) / Bad-Luck Protection
To eliminate frustrating streaks of bad RNG, use dynamic probability scaling:

$$P_N = N \times C$$
- $N$ is the number of attempts since the last success.
- $C$ is the baseline increment calculated such that the average success rate equals the advertised drop rate.
- If an item has a 10% drop rate, $C \approx 0.0147$.
  - Attempt 1: 1.47% chance
  - Attempt 5: 7.35% chance
  - Attempt 10: 14.7% chance
  - Attempt 20: 29.4% chance
  - Attempt 50: 73.5% chance
  - On drop: $N$ resets to 1.
