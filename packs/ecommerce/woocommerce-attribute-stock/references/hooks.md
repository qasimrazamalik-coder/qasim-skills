# PHP Hooks Reference

> Verified actions and filters for Attribute Stock for WooCommerce (60 hooks). Full interactive reference: https://mewz.dev/docs/developers/hooks

## Stock Lifecycle

### `mewz_attribute_stock_before_save` (action · since 2.0.0)

Fires right before an Attribute Stock item is saved to the database (including atomic order updates).

```php
do_action( 'mewz_attribute_stock_before_save', AttributeStock $stock );
```

- `$stock` (`AttributeStock`): The Attribute Stock model instance about to be saved.

### `mewz_attribute_stock_saved` (action · since 2.0.0)

Fires immediately after an Attribute Stock item is created or updated.

```php
do_action( 'mewz_attribute_stock_saved', AttributeStock $stock, string $operation, array $changes );
```

- `$stock` (`AttributeStock`): The saved Attribute Stock model instance.
- `$operation` (`string`): Save operation type: 'insert' for new items or 'update' for existing items.
- `$changes` (`array<string, mixed>`): Associative array of modified properties (such as 'quantity', 'sku', or 'status').

### `mewz_wcas_stock_change` (action · since 2.0.0)

Fires after one or more Attribute Stock items have changed quantity, rules, components, or status and dependent product updates are processed.

```php
do_action( 'mewz_wcas_stock_change', int[] $stock_ids );
```

- `$stock_ids` (`int[]`): List of affected Attribute Stock post IDs.

### `mewz_wcas_stock_affected` (action · since 2.0.0)

Fires when Attribute Stock IDs are queued for background stock-change processing (before dependent product updates run).

```php
do_action( 'mewz_wcas_stock_affected', int[] $stock_ids );
```

- `$stock_ids` (`int[]`): Attribute Stock post IDs queued for processing.

### `mewz_wcas_product_stock_affected` (action · since 2.0.0)

Fires with the batch of WooCommerce product or variation IDs affected by an Attribute Stock change.

```php
do_action( 'mewz_wcas_product_stock_affected', int[] $product_ids );
```

- `$product_ids` (`int[]`): WooCommerce product or variation IDs matched by the changed stock items.

### `mewz_wcas_product_stock_changed` (action · since 2.0.0)

Fires after a linked WooCommerce product or variation has its effective stock recalculated from Attribute Stock.

```php
do_action( 'mewz_wcas_product_stock_changed', int $product_id, WC_Product $product );
```

- `$product_id` (`int`): ID of the WooCommerce product or variation whose effective stock changed.
- `$product` (`WC_Product`): The WooCommerce product object associated with the stock update.

### `mewz_wcas_updated_product_outofstock` (action · since 2.0.0)

Fires after a parent product's outofstock visibility term is synchronized based on its effective Attribute Stock status.

```php
do_action( 'mewz_wcas_updated_product_outofstock', int $product_id, WC_Product $product, bool $is_outofstock, bool $sync_visibility );
```

- `$product_id` (`int`): WooCommerce product ID.
- `$product` (`WC_Product`): WooCommerce product instance.
- `$is_outofstock` (`bool`): Whether the product is now considered out of stock.
- `$sync_visibility` (`bool`): Whether catalog visibility syncing is active.

### `mewz_wcas_sync_variations_outofstock` (filter · since 2.0.0)

Controls whether individual product variations also receive synced outofstock taxonomy terms during catalog visibility sync.

```php
$sync = apply_filters( 'mewz_wcas_sync_variations_outofstock', bool $sync );
```

- `$sync` (`bool`): Whether to sync outofstock terms on child variations in addition to parent variable products.

## Orders & Reservations

### `mewz_wcas_order_stock_update` (action · since 2.0.0)

Fires before Attribute Stock processes stock reductions or restorations for an order.

```php
do_action( 'mewz_wcas_order_stock_update', array $hook_data );
```

- `$hook_data` (`array<string, mixed>`): Context array containing 'order', 'operation' ('reduce' or 'restore'), 'valid_items', 'partial', 'context', and 'changes'.

### `mewz_wcas_order_stock_updated` (action · since 2.0.0)

Fires after Attribute Stock finishes updating stock levels for an order and writing its order note.

```php
do_action( 'mewz_wcas_order_stock_updated', array $hook_data );
```

- `$hook_data` (`array<string, mixed>`): Context array containing 'order', 'operation', 'valid_items', 'partial', 'context', and the merged 'changes' array.

### `mewz_wcas_order_item_update_allowed` (filter · since 2.0.0)

Controls whether Attribute Stock should reduce or restore stock for a specific order line item.

```php
$allowed = apply_filters( 'mewz_wcas_order_item_update_allowed', bool $update_allowed, array $hook_data );
```

- `$update_allowed` (`bool`): Whether stock adjustments are allowed for this line item.
- `$hook_data` (`array<string, mixed>`): Contains 'order_item', 'product', 'operation', 'quantity', 'reduced_qty', and 'context'.

### `mewz_wcas_order_item_matches` (filter · since 2.0.0)

Filters the matched Attribute Stock items and multipliers about to be deducted, restored, or reserved for an order item.

```php
$matches = apply_filters( 'mewz_wcas_order_item_matches', array $matches, array $hook_data );
```

- `$matches` (`array<int, array<string, mixed>>`): Keyed by stock ID; each entry includes its calculated multiplier and rule metadata.
- `$hook_data` (`array<string, mixed>`): Order item context including 'order_item', 'product', 'operation', 'quantity', and 'context'.

### `mewz_wcas_order_item_adjust_amount` (filter · since 2.0.0)

Filters the exact quantity amount to deduct or restore on an individual Attribute Stock item for an order line item.

```php
$amount = apply_filters( 'mewz_wcas_order_item_adjust_amount', float $adjust_amount, array $hook_data );
```

- `$adjust_amount` (`float`): Calculated quantity adjustment (item quantity × multiplier).
- `$hook_data` (`array<string, mixed>`): Order item context including 'match', 'order_item', 'product', 'operation', and 'quantity'.

### `mewz_wcas_order_item_updated` (action · since 2.0.0)

Fires after Attribute Stock has finished updating stock quantities for a single order line item.

```php
do_action( 'mewz_wcas_order_item_updated', array $hook_data );
```

- `$hook_data` (`array<string, mixed>`): Line item update context including 'order_item', 'product', 'operation', 'quantity', and recorded changes.

### `mewz_wcas_hold_stock_for_checkout` (filter · since 3.0.0)

Controls whether pending checkout stock holds are enabled for Attribute Stock items during checkout.

```php
$enabled = apply_filters( 'mewz_wcas_hold_stock_for_checkout', bool $wc_enabled );
```

- `$wc_enabled` (`bool`): Default state derived from WooCommerce's Hold stock (minutes) setting.

### `mewz_wcas_hold_stock_minutes` (filter · since 3.0.0)

Filters the duration in minutes that Attribute Stock holds pending checkout stock for an order.

```php
$minutes = apply_filters( 'mewz_wcas_hold_stock_minutes', int $minutes, ?WC_Order $order );
```

- `$minutes` (`int`): Configured WooCommerce hold duration in minutes.
- `$order` (`WC_Order|null`): Order being reserved, or null when querying the global hold duration.

### `mewz_wcas_before_reserve_order_stock` (filter · since 3.0.0)

Short-circuit filter fired immediately before Attribute Stock places pending checkout reservations for an order.

```php
$reserve = apply_filters( 'mewz_wcas_before_reserve_order_stock', bool $reserve, WC_Order $order, int $minutes );
```

- `$reserve` (`bool`): Whether to proceed with reserving Attribute Stock for the order.
- `$order` (`WC_Order`): The pending WooCommerce order.
- `$minutes` (`int`): Hold duration in minutes.

### `mewz_wcas_order_stock_reserved` (action · since 3.0.0)

Fires after pending checkout stock holds have been successfully recorded for an order.

```php
do_action( 'mewz_wcas_order_stock_reserved', WC_Order $order, array $note_items, int $minutes );
```

- `$order` (`WC_Order`): The WooCommerce order whose stock was reserved.
- `$note_items` (`array<int, array<string, mixed>>`): List of reserved stock items and quantities.
- `$minutes` (`int`): Hold duration in minutes.

### `mewz_wcas_order_stock_released` (action · since 3.0.0)

Fires after pending checkout stock holds are released for an order (on payment, cancellation, failure, or expiration).

```php
do_action( 'mewz_wcas_order_stock_released', int $order_id );
```

- `$order_id` (`int`): ID of the order whose reserved stock holds were released.

## Matching & Limits

### `mewz_wcas_limit_product_stock` (filter · since 2.0.0)

Controls whether Attribute Stock loads frontend product stock limits on the current request.

```php
$limit = apply_filters( 'mewz_wcas_limit_product_stock', bool $limit_product_stock, string $modify_product_stock );
```

- `$limit_product_stock` (`bool`): Whether product stock limits will be enabled for this request.
- `$modify_product_stock` (`string`): Global 'Modify product stock' setting value ('auto', 'yes', or 'no').

### `mewz_wcas_limit_product_stock_auto_hooks` (filter · since 2.0.0)

Registers additional WordPress actions or AJAX hooks where 'Auto' mode temporarily enables Attribute Stock product limits inside admin requests.

```php
$hooks = apply_filters( 'mewz_wcas_limit_product_stock_auto_hooks', array $hooks );
```

- `$hooks` (`array<int, string|string[]>`): List of hook names where ProductLimits should activate automatically.

### `mewz_wcas_product_stock_matches` (filter · since 2.0.0)

Filters the resolved Attribute Stock item matches and multipliers for a product or variation.

```php
$matches = apply_filters( 'mewz_wcas_product_stock_matches', array $stock_matches, WC_Product $product, array $attributes, array $raw_matches, string $context );
```

- `$stock_matches` (`array<int, array<string, mixed>>`): Matched stock items keyed by stock ID with resolved multipliers and rule data.
- `$product` (`WC_Product`): The product or variation being matched.
- `$attributes` (`array<string, mixed>`): Evaluated product/variation attribute terms.
- `$raw_matches` (`array<int, mixed>`): Raw rule rows returned from the database before post-processing.
- `$context` (`string`): Lookup context (e.g. 'limit', 'order', or 'admin').

### `mewz_wcas_validate_stock_filters` (filter · since 2.0.0)

Filters whether an Attribute Stock item's include/exclude filters permit it to match a given product.

```php
$valid = apply_filters( 'mewz_wcas_validate_stock_filters', bool $valid, AttributeStock $stock, WC_Product $product );
```

- `$valid` (`bool`): Whether the stock item passed its configured product, category, and product-type filters.
- `$stock` (`AttributeStock`): The Attribute Stock item being evaluated.
- `$product` (`WC_Product`): The product being tested against the stock item's filters.

### `mewz_wcas_product_stock_limits` (filter · since 2.0.0)

Filters the per-stock-item limit breakdown calculated for a product before it is cached.

```php
$limits = apply_filters( 'mewz_wcas_product_stock_limits', array $stock_limits, WC_Product $product, array $attributes, ?WC_Product_Variation $variation, array $matches );
```

- `$stock_limits` (`array<int, array<string, mixed>>`): Array of calculated stock limit entries per matched Attribute Stock item.
- `$product` (`WC_Product`): The product being evaluated.
- `$attributes` (`array<string, mixed>`): Evaluated attributes.
- `$variation` (`WC_Product_Variation|null`): Variation object when evaluating a variable product variation.
- `$matches` (`array<int, array<string, mixed>>`): Underlying stock matches.

### `mewz_wcas_product_stock_limit` (filter · since 2.0.0)

Filters the final aggregated stock limit (effective quantity, backorders, SKU, and image) applied to a product or variation.

```php
$limit = apply_filters( 'mewz_wcas_product_stock_limit', array|false $stock_limit, array $stock_limits, WC_Product $product, ?WC_Product_Variation $variation );
```

- `$stock_limit` (`array<string, mixed>|false`): Final resolved limit array ('quantity', 'backorders', 'sku', 'image_id', etc.), or false if no non-internal stock limits apply.
- `$stock_limits` (`array<int, array<string, mixed>>`): All individual matched stock item limits.
- `$product` (`WC_Product`): The product being evaluated.
- `$variation` (`WC_Product_Variation|null`): Variation object if applicable.

### `mewz_wcas_inherit_product_backorders` (filter · since 2.0.0)

Controls whether a product inherits backorder settings from matching Attribute Stock items.

```php
$inherit = apply_filters( 'mewz_wcas_inherit_product_backorders', bool $inherit_backorders, WC_Product $product );
```

- `$inherit_backorders` (`bool`): Whether the product should inherit Attribute Stock backorder settings.
- `$product` (`WC_Product`): The product or parent variable product being evaluated.

### `mewz_wcas_inherit_product_sku` (filter · since 2.0.0)

Controls whether a product without its own SKU inherits the SKU from matching Attribute Stock items with Product SKU enabled.

```php
$inherit = apply_filters( 'mewz_wcas_inherit_product_sku', bool $inherit_sku, WC_Product $product );
```

- `$inherit_sku` (`bool`): Whether SKU inheritance is enabled for this product.
- `$product` (`WC_Product`): The product being evaluated.

### `mewz_wcas_inherit_product_image` (filter · since 2.0.0)

Controls whether a product or variation without its own image inherits the Stock Image from matching Attribute Stock items with Product image enabled.

```php
$inherit = apply_filters( 'mewz_wcas_inherit_product_image', bool $inherit_image, WC_Product $product );
```

- `$inherit_image` (`bool`): Whether image inheritance is enabled for this product.
- `$product` (`WC_Product`): The product being evaluated.

### `mewz_wcas_validate_add_to_cart` (filter · since 2.0.0)

Filters the shared-stock validation result when a customer adds an item to the WooCommerce cart.

```php
$valid = apply_filters( 'mewz_wcas_validate_add_to_cart', bool $valid, WC_Product $product, ?string $cart_item_key, float|int $quantity, array $variation );
```

- `$valid` (`bool`): Whether the add-to-cart action passed shared Attribute Stock checks.
- `$product` (`WC_Product`): Product or variation being added.
- `$cart_item_key` (`string|null`): Existing cart item key if updating a cart row, or null when adding.
- `$quantity` (`float|int`): Quantity being added.
- `$variation` (`array<string, string>`): Selected variation attributes.

### `mewz_wcas_cart_add_stock_error` (filter · since 2.0.0)

Filters the customer-facing error message shown when adding a product to the cart would exceed a shared Attribute Stock pool.

```php
$message = apply_filters( 'mewz_wcas_cart_add_stock_error', string $message, WC_Product $product, float|int $quantity, array $over_limit, ?string $cart_item_key );
```

- `$message` (`string`): Default WooCommerce stock limit error message.
- `$product` (`WC_Product`): The product being added to cart.
- `$quantity` (`float|int`): Requested quantity.
- `$over_limit` (`array<string, mixed>`): Details about the limiting stock pool ('stock_qty', 'cart_qty', 'stock_id').
- `$cart_item_key` (`string|null`): Existing cart item key, if updating.

## Multipliers & Components

### `mewz_wcas_product_multiplier` (filter · since 2.0.0)

Filters the stock multiplier resolved on a product or variation.

```php
$multiplier = apply_filters( 'mewz_wcas_product_multiplier', string|float $value, WC_Product $product, string $type );
```

- `$value` (`string|float`): Configured multiplier value (empty string if unset).
- `$product` (`WC_Product`): The product or variation being inspected.
- `$type` (`string`): Multiplier target type: 'product' (native product stock) or 'attribute' (Attribute Stock).

### `mewz_wcas_use_product_multiplier` (filter · since 2.0.0)

Controls whether a product or variation's stock multiplier should be used for a given multiplier context.

```php
$use = apply_filters( 'mewz_wcas_use_product_multiplier', bool $use_multiplier, WC_Product $product, string $type );
```

- `$use_multiplier` (`bool`): Whether the product's stock multiplier applies.
- `$product` (`WC_Product`): The product or variation being evaluated.
- `$type` (`string`): Target type: 'product' or 'attribute'.

### `mewz_wcas_match_product_multiplier` (filter · since 2.0.0)

Filters the final multiplier resolved for a product and its attributes (combining product, variation, and term multipliers).

```php
$multiplier = apply_filters( 'mewz_wcas_match_product_multiplier', float|int|string $multiplier, WC_Product $product, array $attributes, bool $match_any_range, float|int $default );
```

- `$multiplier` (`float|int|string`): Resolved multiplier value.
- `$product` (`WC_Product`): The product or variation being evaluated.
- `$attributes` (`array<string, mixed>`): Product attributes used for term multiplier lookup.
- `$match_any_range` (`bool`): Whether evaluating min/max range across an 'Any' variation.
- `$default` (`float|int`): Fallback multiplier if none is set.

### `mewz_wcas_term_multipliers` (filter · since 2.0.0)

Filters the map of all global attribute term multipliers loaded from term meta.

```php
$multipliers = apply_filters( 'mewz_wcas_term_multipliers', array $multipliers );
```

- `$multipliers` (`array<int, float|string>`): Associative map of term_id => multiplier value.

### `mewz_wcas_components_before_save` (action · since 2.0.0)

Fires right before parent/child component relationships are saved for an Attribute Stock item.

```php
do_action( 'mewz_wcas_components_before_save', int $stock_id, array $components );
```

- `$stock_id` (`int`): Attribute Stock post ID being updated.
- `$components` (`array<string, mixed>`): Submitted parent and child component arrays with multipliers.

### `mewz_wcas_components_saved` (action · since 2.0.0)

Fires after component relationships have been persisted (or cleared) for an Attribute Stock item.

```php
do_action( 'mewz_wcas_components_saved', int $stock_id, array|false $components );
```

- `$stock_id` (`int`): Attribute Stock post ID.
- `$components` (`array<string, mixed>|false`): Saved component structure, or false if all components were cleared.

## REST API

### `mewz_wcas_override_wc_products_rest_controller` (filter · since 3.0.0)

Controls whether Attribute Stock wraps WooCommerce's /wc/v3/products REST controller to support per-key Products Compatibility Mode.

```php
$override = apply_filters( 'mewz_wcas_override_wc_products_rest_controller', bool $should_override, array $namespaces );
```

- `$should_override` (`bool`): True when at least one WooCommerce REST API key has Products Compatibility Mode enabled.
- `$namespaces` (`array<string, array<string, string>>`): Registered WooCommerce REST API namespace controllers.

### `mewz_wcas_rest_products_request_config` (filter · since 3.0.0)

Filters the active Products REST API Compatibility Mode configuration for the current REST request.

```php
$config = apply_filters( 'mewz_wcas_rest_products_request_config', array $config, int $key_id, ?WP_REST_Request $request );
```

- `$config` (`array{mode: string, type: string, include_internal: bool, allow_delete: bool}`): Resolved per-key configuration ('default', 'include', or 'only').
- `$key_id` (`int`): Authenticated WooCommerce REST API key ID (0 if not authenticated via a WC key).
- `$request` (`WP_REST_Request|null`): Current REST request instance.

### `mewz_wcas_rest_products_include_item` (filter · since 3.0.0)

Controls whether a specific Attribute Stock item is exposed as a virtual product in the WooCommerce /wc/v3/products REST endpoint.

```php
$include = apply_filters( 'mewz_wcas_rest_products_include_item', bool $include, AttributeStock $stock, ?WP_REST_Request $request );
```

- `$include` (`bool`): Whether the Attribute Stock item should appear in virtual /wc/v3/products responses.
- `$stock` (`AttributeStock`): The Attribute Stock instance being evaluated.
- `$request` (`WP_REST_Request|null`): Current REST API request object.

### `mewz_wcas_rest_product_updated` (action · since 3.0.0)

Fires after an Attribute Stock item has been updated through the virtual WooCommerce /wc/v3/products REST endpoint.

```php
do_action( 'mewz_wcas_rest_product_updated', AttributeStock $stock, WP_REST_Request $request );
```

- `$stock` (`AttributeStock`): The updated Attribute Stock object.
- `$request` (`WP_REST_Request`): REST request that performed the update.

### `mewz_wcas_rest_product_deleted` (action · since 3.0.0)

Fires after an Attribute Stock item is trashed or deleted through /wc/v3/products (when Allow delete is enabled on the API key).

```php
do_action( 'mewz_wcas_rest_product_deleted', AttributeStock $stock, WP_REST_Request $request );
```

- `$stock` (`AttributeStock`): The trashed or deleted Attribute Stock object.
- `$request` (`WP_REST_Request`): REST request that performed the deletion.

## Stock History

### `mewz_wcas_stock_history_enabled` (filter · since 3.0.0)

Controls whether Stock History audit logging and the WooCommerce Analytics Attribute Stock report are active.

```php
$enabled = apply_filters( 'mewz_wcas_stock_history_enabled', bool $enabled );
```

- `$enabled` (`bool`): Current value from WooCommerce → Analytics → Settings.

### `mewz_wcas_stock_history_sources` (filter · since 3.0.0)

Filters the registered Stock History event source keys and human-readable labels shown in WooCommerce Analytics.

```php
$options = apply_filters( 'mewz_wcas_stock_history_sources', array $options );
```

- `$options` (`array<string, string>`): Associative map of source keys (e.g. 'order_reduce', 'rest_api') to display labels.

### `mewz_wcas_stock_history_entry` (filter · since 3.0.0)

Filters a Stock History database row right before it is inserted (return false/empty to skip recording the entry).

```php
$row = apply_filters( 'mewz_wcas_stock_history_entry', array $row, array $entry );
```

- `$row` (`array<string, mixed>`): Prepared database row ('stock_id', 'prev_quantity', 'new_quantity', 'delta', 'source', 'user_id', 'object_type', 'object_id', 'meta').
- `$entry` (`array<string, mixed>`): Original raw history payload passed to StockHistory::record().

### `mewz_wcas_stock_history_recorded` (action · since 3.0.0)

Fires immediately after a new Stock History audit row is inserted into the database.

```php
do_action( 'mewz_wcas_stock_history_recorded', int $insert_id, array $row );
```

- `$insert_id` (`int`): Auto-increment ID of the newly inserted stock history row.
- `$row` (`array<string, mixed>`): Recorded row data including stock_id, prev_quantity, new_quantity, delta, and source.

### `mewz_wcas_stock_history_pruned` (action · since 3.0.0)

Fires after the daily retention cron job deletes expired Stock History entries.

```php
do_action( 'mewz_wcas_stock_history_pruned', int $total_deleted, string $cutoff, int $days );
```

- `$total_deleted` (`int`): Total number of expired history rows deleted.
- `$cutoff` (`string`): UTC datetime cutoff string used for pruning.
- `$days` (`int`): Configured retention window in days.

## Multisite

### `mewz_wcas_network_auto_link_stock` (filter · since 3.0.0)

Controls whether saving a subsite Attribute Stock item automatically links it to a Multisite Network Stock Pool by matching SKU.

```php
$auto_link = apply_filters( 'mewz_wcas_network_auto_link_stock', bool $auto_link, AttributeStock $stock );
```

- `$auto_link` (`bool`): Whether SKU auto-linking should run for this stock item.
- `$stock` (`AttributeStock`): The subsite Attribute Stock item being saved.

### `mewz_wcas_network_pool_created` (action · since 3.0.0)

Fires after a new Multisite Network Stock Pool is created.

```php
do_action( 'mewz_wcas_network_pool_created', int $pool_id, object $pool );
```

- `$pool_id` (`int`): Unique ID of the new Network Stock Pool.
- `$pool` (`object`): Cloned pool record containing title, sku, quantity, low_stock, and backorders.

### `mewz_wcas_network_pool_updated` (action · since 3.0.0)

Fires after an atomic update commits changes to a Multisite Network Stock Pool.

```php
do_action( 'mewz_wcas_network_pool_updated', int $pool_id, object $pool, object $prev, array $changed );
```

- `$pool_id` (`int`): Network Stock Pool ID.
- `$pool` (`object`): Updated pool record.
- `$prev` (`object`): Previous pool record prior to the update.
- `$changed` (`string[]`): List of field names that changed in this update.

### `mewz_wcas_network_pool_deleted` (action · since 3.0.0)

Fires after a Multisite Network Stock Pool is deleted and all subsite items are unlinked from it.

```php
do_action( 'mewz_wcas_network_pool_deleted', int $pool_id, array $links );
```

- `$pool_id` (`int`): Deleted Network Stock Pool ID.
- `$links` (`array<int, object>`): Previous subsite stock links that were detached.

### `mewz_wcas_network_stock_linked` (action · since 3.0.0)

Fires when a subsite Attribute Stock item is linked to a Multisite Network Stock Pool.

```php
do_action( 'mewz_wcas_network_stock_linked', int $stock_id, int $pool_id, int $blog_id, int $prev_pool_id );
```

- `$stock_id` (`int`): Local subsite Attribute Stock post ID.
- `$pool_id` (`int`): Target Network Stock Pool ID.
- `$blog_id` (`int`): WordPress Multisite blog ID.
- `$prev_pool_id` (`int`): Previous Network Stock Pool ID (0 if previously unlinked).

### `mewz_wcas_network_stock_mirrored` (action · since 3.0.0)

Fires on a subsite after network pool values are mirrored onto local linked Attribute Stock items.

```php
do_action( 'mewz_wcas_network_stock_mirrored', int[] $stock_ids, ?object $pool, int $blog_id );
```

- `$stock_ids` (`int[]`): Local subsite Attribute Stock post IDs that received updated values.
- `$pool` (`object|null`): Source Network Stock Pool record, or null during bulk sync-all passes.
- `$blog_id` (`int`): Target subsite blog ID.

## Notifications & Admin

### `mewz_wcas_trigger_stock_notification` (action · since 2.0.0)

Fires when an Attribute Stock quantity update may have crossed a low-stock or out-of-stock notification threshold.

```php
do_action( 'mewz_wcas_trigger_stock_notification', AttributeStock $stock, float $previous_quantity );
```

- `$stock` (`AttributeStock`): The Attribute Stock item whose quantity changed.
- `$previous_quantity` (`float`): Stock quantity prior to the change.

### `mewz_wcas_allow_low_stock_email` (filter · since 2.0.0)

Controls whether Attribute Stock sends a low-stock notification email for a specific stock item.

```php
$allow = apply_filters( 'mewz_wcas_allow_low_stock_email', bool $allow, AttributeStock $stock, array $args );
```

- `$allow` (`bool`): Whether to send the low-stock email.
- `$stock` (`AttributeStock`): The Attribute Stock item that dropped below its low-stock threshold.
- `$args` (`array<string, mixed>`): Prepared email arguments ('to', 'subject', 'message', 'headers').

### `mewz_wcas_low_stock_email_args` (filter · since 2.0.0)

Filters the recipient, subject, body, and headers of low-stock Attribute Stock notification emails.

```php
$args = apply_filters( 'mewz_wcas_low_stock_email_args', array $args, AttributeStock $stock );
```

- `$args` (`array{to: string, subject: string, message: string, headers: string|array}`): Email arguments passed to wp_mail().
- `$stock` (`AttributeStock`): The low-stock Attribute Stock item.

### `mewz_wcas_allow_no_stock_email` (filter · since 2.0.0)

Controls whether Attribute Stock sends an out-of-stock notification email for a specific stock item.

```php
$allow = apply_filters( 'mewz_wcas_allow_no_stock_email', bool $allow, AttributeStock $stock, array $args );
```

- `$allow` (`bool`): Whether to send the out-of-stock email.
- `$stock` (`AttributeStock`): The Attribute Stock item that hit its out-of-stock threshold.
- `$args` (`array<string, mixed>`): Prepared email arguments ('to', 'subject', 'message', 'headers').

### `mewz_wcas_no_stock_email_args` (filter · since 2.0.0)

Filters the recipient, subject, body, and headers of out-of-stock Attribute Stock notification emails.

```php
$args = apply_filters( 'mewz_wcas_no_stock_email_args', array $args, AttributeStock $stock );
```

- `$args` (`array{to: string, subject: string, message: string, headers: string|array}`): Email arguments passed to wp_mail().
- `$stock` (`AttributeStock`): The out-of-stock Attribute Stock item.

### `mewz_wcas_broad_stock_threshold` (filter · since 3.0.0)

Filters the number of out-of-stock products required before Attribute Stock triggers a Broad Zero-Stock Safety Warning in WordPress Admin.

```php
$threshold = apply_filters( 'mewz_wcas_broad_stock_threshold', int $threshold, int $total );
```

- `$threshold` (`int`): Default product-count threshold computed from catalog size (capped between 5 and 10).
- `$total` (`int`): Total number of published products in the store.

### `mewz_wcas_export_fields` (filter · since 2.0.0)

Filters the list of CSV columns included when exporting Attribute Stock items.

```php
$fields = apply_filters( 'mewz_wcas_export_fields', array $fields, int[] $stock_ids );
```

- `$fields` (`array<string, string>`): Associative map of CSV column keys to default empty values.
- `$stock_ids` (`int[]`): Attribute Stock post IDs being exported.

### `mewz_wcas_import_data` (filter · since 2.0.0)

Filters parsed Attribute Stock property data for each CSV row before saving during CSV import.

```php
$data = apply_filters( 'mewz_wcas_import_data', array $data, AttributeStock $stock, array $row );
```

- `$data` (`array<string, mixed>`): Normalized stock properties to save on the stock item.
- `$stock` (`AttributeStock`): Matched existing Attribute Stock item, or a new unsaved instance.
- `$row` (`array<string, string>`): Raw CSV row values keyed by lowercase column name.
