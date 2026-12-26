# Common Setups & Recipes

> Five real-world Attribute Stock blueprints mirrored from demo.mewz.dev — custom printed apparel, bulk coffee and tea by weight, 3-level gift hampers, custom coaster multi-packs, and internal packaging.

Each recipe below mirrors a live setup running in our interactive sandbox at [demo.mewz.dev](https://demo.mewz.dev/). Use them as blueprints for your own store, or launch the demo to inspect every rule, multiplier, and component live in WordPress Admin.

---

## 1. Custom printed tees (shared blanks + premade-first + 2-pack bundle)

**Scenario:** You sell **Mountain Graphic Tee** and **Sunset Graphic Tee** printed on the same blank t-shirt inventory. You hold a couple of premade Mountain tees on the shelf, press additional tees to order from shared blanks and design transfers, and also sell a **Mountain + Sunset 2-Pack Bundle** (simple product).

### How it is configured

1. **Shared blank pools:** Create Attribute Stock items for each blank size — for example, `Blank Shirt — Ladies 20` (`qty: 10`) and `Blank Shirt — Men's L` (`qty: 8`, with per-item **Allow backorders** set to `Allow, but notify customer`).
2. **Design transfer pools:** Create stock items for each transfer — `Transfer — Mountain (XL)` (`qty: 6`) and `Transfer — Sunset (XL)` (`qty: 8`).
3. **Premade-first parent stock items:**
   - Create `Mountain Tee — Ladies 20 (Premade)` (`qty: 2`), match it to `Product: Mountain Graphic Tee` + `Style: Ladies` + `Size: 20`, and add `Blank Shirt — Ladies 20` (`×1`) + `Transfer — Mountain (XL)` (`×1`) as **child components**.
   - Create `Sunset Tee — Ladies 20 (Made-to-Order)` (`qty: 0`), match it to `Product: Sunset Graphic Tee` + `Style: Ladies` + `Size: 20`, and add `Blank Shirt — Ladies 20` (`×1`) + `Transfer — Sunset (XL)` (`×1`) as **child components**.
4. **2-Pack bundle rule:** On `Blank Shirt — Ladies 20`, add a direct product rule targeting `Mountain + Sunset 2-Pack` with rule multiplier **`2`**. On both XL transfers, add a direct rule targeting `Mountain + Sunset 2-Pack` with multiplier **`1`**.

### Result

- **Mountain Ladies 20** shows `2 premade + min(10 blanks, 6 transfers) = 8` available. Ordering `3` deducts `2` premade + `1` blank + `1` transfer.
- **Sunset Ladies 20** shares the exact same `Blank Shirt — Ladies 20` pool.
- **2-Pack Bundle** shows `floor(10 / 2) = 5` packs available and deducts `2` blanks + `1` Mountain transfer + `1` Sunset transfer per pack.

[Try this live in the Demo →](https://demo.mewz.dev/)

---

## 2. Bulk coffee & tea by weight (decimal pools & product multipliers)

**Scenario:** You sell **Colombian Roast Coffee** in `250g`, `500g`, and `1kg` bags *plus* a simple **Roaster's Trio Box** (`3 × 500g = 1.5 kg`), all packed from a single `12.5 kg` bulk bean pool. You also sell **Artisan Loose-Leaf Tea** in `100g`, `250g`, and `500g` pouches from its own dedicated `5.5 kg` tea stock.

### How it is configured

**Shared Coffee Pool (Attribute Stock + Term & Product Multipliers):**
1. Under **Products → Attributes → Bag Weight**, set **Term multipliers**: `250g` = `0.25`, `500g` = `0.5`, `1kg` = `1`.
2. Create one Attribute Stock item: `Colombian Roast Beans (kg)` (`qty: 12.5`).
3. Add two match rules (leave rule multipliers blank so they inherit):
   - Rule 1: `Product: Colombian Roast Coffee`
   - Rule 2: `Product: Roaster's Trio Box`
4. On the **Roaster's Trio Box** simple product, set **Stock multiplier** to `1.5` under its Inventory tab.

**Dedicated Tea Stock (Native Decimal Product Stock — Zero Attribute Stock Items):**
1. Under **Products → Attribute Stock → Settings**, set **Product stock format** to **Decimal (Show whole numbers)**.
2. On **Artisan Loose-Leaf Tea**, enable parent **Stock management** with quantity `5.5`, and set variation multipliers `0.1` (`100g`), `0.25` (`250g`), and `0.5` (`500g`).

### Result

- Coffee shows `50` (`250g`), `25` (`500g`), `12` (`1kg`), and `8` (`Roaster's Trio Box`), and blocks carts whose combined weight exceeds `12.5 kg`.
- Tea shows `55` (`100g`), `22` (`250g`), and `11` (`500g`) directly from native WooCommerce stock.

[Try this live in the Demo →](https://demo.mewz.dev/)

---

## 3. Multi-level gift hampers (3-level nested components)

**Scenario:** You sell a **Holiday Gift Hamper Kit** that includes a **Hand-Poured Soy Candle**, a **Kraft Gift Box**, and `0.5 m` of **Satin Ribbon**. The candle is also sold standalone and is made from `1` **Glass Candle Jar** and `0.25 kg` of **Natural Soy Wax**.

### How it is configured

1. Create raw-material stock items (no match rules required):
   - `Glass Candle Jar` (`qty: 6`, low stock threshold `8`)
   - `Natural Soy Wax (kg)` (`qty: 4.5`)
   - `Satin Ribbon Roll (m)` (`qty: 25`)
   - `Kraft Gift Box` (`qty: 15`)
2. Create sub-assembly `Hand-Poured Soy Candle` (`qty: 0`), match it to the standalone candle product, and add children: `Glass Candle Jar` (`×1`) + `Natural Soy Wax (kg)` (`×0.25`).
3. Create `Holiday Gift Hamper Kit` (`qty: 0`), match it to the hamper product, and add children: `Hand-Poured Soy Candle` (`×1`) + `Kraft Gift Box` (`×1`) + `Satin Ribbon Roll (m)` (`×0.5`).

### Result

- `Glass Candle Jar` (`6`) acts as the limiting component, automatically capping **both** the standalone candle and the hamper at `6`.
- Ordering `1` standalone candle drops both products to `5`; ordering `1` hamper deducts all 4 raw materials atomically.

[Try this live in the Demo →](https://demo.mewz.dev/)

---

## 4. Custom coaster 3-pack ("Any" variations + multiplex matching)

**Scenario:** Customers build a **Custom Coaster Set (3-Pack)** by picking any color (`Coral`, `Sage`, `Slate`) for `Coaster 1`, `Coaster 2`, and `Coaster 3` — including picking the same color twice or three times.

### How it is configured

1. Create three global attributes (`Coaster 1`, `Coaster 2`, `Coaster 3`) each containing the terms `Coral`, `Sage`, and `Slate`.
2. On **Custom Coaster Set**, create just **one `"Any"` variation** (`Any Coaster 1` + `Any Coaster 2` + `Any Coaster 3`) instead of 27 separate variations.
3. Create three Attribute Stock items (`Coaster — Coral`, `Coaster — Sage`, `Coaster — Slate`), enable **Multiplex matching** on each, and add 3 match rules per color:
   - Rule 1: `Coaster 1: Coral` (multiplier `1`)
   - Rule 2: `Coaster 2: Coral` (multiplier `1`)
   - Rule 3: `Coaster 3: Coral` (multiplier `1`)

### Result

- All 27 color combinations work from 1 variation row.
- If a shopper selects `Coral + Coral + Sage`, **Multiplex matching** evaluates all matching rules and sums them — checking for at least `2` Coral coasters and `1` Sage coaster, and deducting `2×` Coral + `1×` Sage on checkout.

[Try this live in the Demo →](https://demo.mewz.dev/)

---

## 5. Internal packaging, dynamic SKU/image overrides & product exclusion

**Scenario:** You want to silently track **Shipping Mailer Boxes** across every shipped product without ever blocking storefront sales, dynamically swap SKUs and product images on an `"Any"` variation **Ceramic Mug**, and keep a limited-edition **Collector's Mug** completely outside Attribute Stock.

### How it is configured

1. **Internal Mailer Box:** Create `Shipping Mailer Box (Internal)` (`qty: 120`), enable **Internal stock** and **Lock multipliers**, and add a match rule covering your shipped products with multiplier `1`.
2. **Dynamic SKU & Image Overrides:** On your **Ceramic Mug** variable product (using one `"Any"` variation across `Color` × `Finish`), create stock items `Mug — Coral` (`SKU: MUG-COR`), `Mug — Sage` (`SKU: MUG-SAG`), and `Mug — Charcoal` (`SKU: MUG-CHR`, `qty: 0`). Assign a featured **Stock image** to each and enable both **Product SKU** and **Product image**.
3. **Opting out one product:** On **Collector's Mug**, enable native WooCommerce stock (`qty: 5`) and check **Ignore attribute stock** in the product's Inventory tab.

### Result

- Every qualifying order silently deducts `1` Shipping Mailer Box (even on `1.5×` coffee trio boxes, thanks to **Lock multipliers**), while never hiding products if boxes hit `0`.
- Selecting `Coral` vs. `Sage` on **Ceramic Mug** updates the storefront SKU and product image immediately, while `Charcoal` shows out of stock.
- **Collector's Mug** tracks its own WooCommerce stock (`5`) and ignores all Attribute Stock rules — including the internal mailer box.

[Try this live in the Demo →](https://demo.mewz.dev/)
