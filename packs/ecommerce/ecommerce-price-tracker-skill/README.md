# `ecommerce-price-tracker-skill`

**100% Read-Only Amazon BuyBox Price & Stock Monitoring, Shopify Storefront Catalog & SKU Variant Tracking, and Alibaba 1688 Factory Wholesale Price Search `SKILL.md` + MCP Bridge** for Claude Code, Cursor, OpenAI Codex, Windsurf, and OpenClaw.

- **Zero Runtime Dependencies**: Lightweight ESM package (`Node.js >= 18`), works instantly via `npx`.
- **100% Strictly Read-Only (`readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`)**: Exposes 5 read-only e-commerce monitoring tools (`amazon_products_search`, `amazon_product_detail`, `shopify_store_products`, `shopify_product_detail`, `alibaba_1688_wholesale_search`) with built-in local SSRF & private-network blocking. Zero cart, checkout, order, review, or state-mutating operations.
- **Full Retail-vs-Factory Price Audit for `$0.0110`**: Benchmark Amazon retail search (`$0.0030`) & ASIN BuyBox detail (`$0.0030`), competitor D2C Shopify catalogs (`$0.0010`) & SKU variants (`$0.0010`), and Alibaba 1688 CNY wholesale offers (`$0.0030`) in compact LLM Markdown (`format=md`).
- **`$0/mo` Non-Expiring PAYG + `$0.00` Zero-Key Sandbox**: Test immediately with `--sandbox` (`$0.00`), or claim `$0.25` free trial credits at **[AgentAPIGate.ai](https://agentapigate.ai/?utm_source=npm_skill&utm_medium=readme&utm_campaign=skills_matrix_ecommerce-price-tracker-skill)**.

---

## Quick Start

### 1. Install `SKILL.md` into Claude Code, Cursor, Codex, or Antigravity

Using the open `skills` CLI (`skills.sh` compatible):
```bash
npx skills add agentapigate-dev/ecommerce-price-tracker-skill
```

Or install directly via `npx` into `.agents/skills/` and `.claude/skills/`:
```bash
npx -y ecommerce-price-tracker-skill install-skill
```

### 2. Instant `$0.00` Zero-Key Sandbox Test
```bash
npx -y ecommerce-price-tracker-skill amazon-search "mechanical keyboard wireless" --sandbox
npx -y ecommerce-price-tracker-skill amazon-detail "https://www.amazon.com/dp/B0BDHWDR12" --sandbox
npx -y ecommerce-price-tracker-skill shopify-products "allbirds.com" --limit 5 --sandbox
npx -y ecommerce-price-tracker-skill shopify-detail "allbirds.com" "mens-tree-runners" --sandbox
npx -y ecommerce-price-tracker-skill 1688-search "wireless charger magnetic" --limit 5 --sandbox
```

### 3. Get Your Read-Only API Key (`$0.25` Free Trial Credit)
1. Sign in at **[https://agentapigate.ai/?utm_source=npm_skill&utm_medium=readme&utm_campaign=skills_matrix_ecommerce-price-tracker-skill](https://agentapigate.ai/?utm_source=npm_skill&utm_medium=readme&utm_campaign=skills_matrix_ecommerce-price-tracker-skill)** to receive `$0.25` in free live trial credits (`$0/month` subscription; `$0.00` charged on empty or failed requests).
2. Recommended safety best practice: mint a scoped `aag_agent_*` sub-key locked to `read_only=true` and a daily USD cap (e.g. `$2.00/day`).
3. Export your key:
```bash
export AGENTAPIGATE_API_KEY="aag_agent_your_read_only_key"
```

---

## Mounting as an MCP Server

### Claude Code CLI (1 Command)
```bash
claude mcp add ecommerce-price-tracker -e AGENTAPIGATE_API_KEY=$AGENTAPIGATE_API_KEY -- npx -y ecommerce-price-tracker-skill mcp
```

Or connect directly over stateless Streamable HTTP with zero local process:
```bash
claude mcp add --transport http commerce \
  "https://mcp.agentapigate.ai/mcp/commerce-mcp" \
  --header "Authorization: Bearer $AGENTAPIGATE_API_KEY"
```

### Cursor / Claude Desktop / Windsurf (`mcp.json`)
```json
{
  "mcpServers": {
    "ecommerce-price-tracker": {
      "command": "npx",
      "args": ["-y", "ecommerce-price-tracker-skill", "mcp"],
      "env": {
        "AGENTAPIGATE_API_KEY": "aag_agent_your_read_only_key"
      }
    }
  }
}
```

---

## Exposed Read-Only Tools

| Tool Name | Underlying Endpoint | Price (PAYG) | Description |
| :--- | :--- | :---: | :--- |
| `amazon_products_search` | `GET /v1/amazon/products/search` | `$0.0030 / call` | Live Amazon retail product prices, star ratings, review counts, and product URLs. |
| `amazon_product_detail` | `GET /v1/amazon/product/detail` | `$0.0030 / call` | Single-ASIN BuyBox price, stock availability, specs, and marketplace (`US/UK/DE/CA/JP/FR/AU`). |
| `shopify_store_products` | `GET /v1/commerce/shopify/products` | `$0.0010 / call` | SSRF-guarded Shopify storefront catalog, SKU variants, compare-at discounts, and stock status. |
| `shopify_product_detail` | `GET /v1/commerce/shopify/product_detail` | `$0.0010 / call` | Single Shopify product option matrix, variant SKUs, weights, live prices, and inventory flags. |
| `alibaba_1688_wholesale_search` | `GET /v1/commerce/alibaba_1688/search` | `$0.0030 / call` | Alibaba 1688 factory wholesale unit prices in CNY, translated English titles, and sales volume. |

Empty result sets, HTTP 4xx/5xx upstream errors, and `sandbox: true` calls always settle at **`$0.0000`**.

---

## License

MIT © `agentapigate-dev`
