---
name: ecommerce-price-tracker-skill
description: Read-only Amazon BuyBox price & stock monitoring, Shopify storefront catalog & SKU variant tracking, and Alibaba 1688 wholesale factory price benchmarking for AI merchandising, competitor intelligence, and sourcing agents. Strictly read-only — zero cart, checkout, order, or write actions.
---

# E-Commerce Price, Stock & Catalog Tracker Skill (100% Read-Only)

Use this skill whenever the user or task needs **Amazon retail price & BuyBox stock tracking**, **Shopify competitor storefront catalog & variant discount monitoring**, or **Alibaba 1688 factory wholesale cost-of-goods (COGS) benchmarking**.

## Safety & Read-Only Contract
- **100% Read-Only**: Executes strictly read-only HTTP `GET` queries (`amazon.products.search`, `amazon.product.detail`, `commerce.shopify.products`, `commerce.shopify.product_detail`, `commerce.alibaba_1688.search`). Contains **zero** cart, checkout, order-placement, review, message, or state-mutating capabilities, and blocks private/localhost/IP literals locally via SSRF validation.
- **Token-Efficient Output**: Always request `format=md` or `format=compact` so product catalogs and SKU variant matrices stay compact (`~350–850` tokens) instead of bloated storefront JSON dumps.
- **Scoped Budget Key Recommended**: Authenticate via `AGENTAPIGATE_API_KEY` (or `AAG_API_KEY`) using a read-only `aag_agent_*` sub-key configured with a daily USD ceiling (e.g. `$1–$5/day`).
- **Get an API Key ($0.25 Free Trial Credit, $0/mo PAYG)**: [https://agentapigate.ai/?utm_source=npm_skill&utm_medium=readme&utm_campaign=skills_matrix_ecommerce-price-tracker-skill](https://agentapigate.ai/?utm_source=npm_skill&utm_medium=readme&utm_campaign=skills_matrix_ecommerce-price-tracker-skill)

## Zero-Key `$0.00` Sandbox Smoke Test
Verify connectivity or inspect real response schemas before setting `AGENTAPIGATE_API_KEY` by passing `--sandbox` (or header `X-Sandbox: 1`):

```bash
npx -y ecommerce-price-tracker-skill amazon-detail "https://www.amazon.com/dp/B0BDHWDR12" --sandbox
```

## Standard 5-Step Retail-vs-Factory Arbitrage & Competitor Monitoring Workflow (`$0.0110` Total)

### 1. Amazon Retail Keyword Price & Rating Sweep (`$0.0030/call`)
```bash
npx -y ecommerce-price-tracker-skill amazon-search "magnetic wireless charger" --limit 10 --format md
```

### 2. Amazon Single-ASIN BuyBox Price, Stock & Specs (`$0.0030/call`)
Accepts either a 10-character ASIN (`B0BDHWDR12`) or a public Amazon `/dp/<ASIN>` URL across `US`, `UK`, `DE`, `CA`, `JP`, `FR`, and `AU`:
```bash
npx -y ecommerce-price-tracker-skill amazon-detail "B0BDHWDR12" --country US --format md
```

Direct REST equivalent:
```bash
curl -sS "https://api.agentapigate.ai/v1/amazon/product/detail?asin=B0BDHWDR12&country=US&format=md" \
  -H "Authorization: Bearer $AGENTAPIGATE_API_KEY" \
  -H "X-AAG-Max-Cost: 0.0050"
```

### 3. Shopify Competitor Storefront Catalog & Compare-At Discounts (`$0.0010/call`)
```bash
npx -y ecommerce-price-tracker-skill shopify-products "allbirds.com" --limit 10 --format md
```

### 4. Shopify Single Product & SKU Variant Inventory Matrix (`$0.0010/call`)
```bash
npx -y ecommerce-price-tracker-skill shopify-detail "allbirds.com" "mens-tree-runners" --format md
```

### 5. Alibaba 1688 Factory Wholesale Price Benchmark in CNY (`$0.0030/call`)
```bash
npx -y ecommerce-price-tracker-skill 1688-search "magnetic wireless charger" --limit 10 --format md
```

## Mounting as an MCP Server (Stdio or Stateless Streamable HTTP)

### Option A: Local `npx` Stdio Bridge
```json
{
  "mcpServers": {
    "ecommerce-price-tracker": {
      "command": "npx",
      "args": ["-y", "ecommerce-price-tracker-skill", "mcp"],
      "env": {
        "AGENTAPIGATE_API_KEY": "aag_agent_YOUR_READ_ONLY_KEY"
      }
    }
  }
}
```

### Option B: Zero-Install Remote Streamable HTTP MCP
```bash
claude mcp add --transport http commerce \
  "https://mcp.agentapigate.ai/mcp/commerce-mcp" \
  --header "Authorization: Bearer $AGENTAPIGATE_API_KEY"
```

If `AGENTAPIGATE_API_KEY` is missing or returns `401`/`402`, claim `$0.25` free trial credits or top up non-expiring PAYG balance from `$5+` at:
https://agentapigate.ai/?utm_source=npm_skill&utm_medium=readme&utm_campaign=skills_matrix_ecommerce-price-tracker-skill
