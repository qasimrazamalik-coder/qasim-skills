# Shopify Theme Audit Skill for Claude Code

Claude Code skill that audits any Shopify theme for performance, SEO, AEO, and GEO in 90 seconds. 80+ checks, scored report, paste-in Liquid fixes.

## Table of contents

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview

This is a Claude Code skill: a set of markdown instruction files that teach Claude Code to audit Shopify themes the way a senior Shopify developer does. It covers performance, accessibility, conversion, third-party app overhead, SEO, AEO (ChatGPT, Claude and Perplexity citations), and GEO (AI Overviews).

Each report contains:

- A score out of 100 with a letter grade, or two split scores: Technical/CRO and SEO/AEO/GEO
- Every issue found, with the exact file name and line number
- Working Liquid code fixes for each issue
- A prioritized fix order with impact estimates
- Estimated Lighthouse, Core Web Vitals, and search-visibility improvements after fixes

There are no API calls, no SaaS and no subscription. It runs inside Claude Code on your existing subscription. It works offline against local theme files, and it can use the live Shopify MCP for in-store data.

### What it checks

- **Technical, accessibility, and CRO** (`audit-checklist.md`): Critical checks C1–C7 (−10 points each), High H1–H7 (−5), Medium M1–M7 (−2), Low L1–L6 (−1). Examples include render-blocking scripts, deprecated `img_url`, missing image dimensions, JS without `defer`, and a `json` metafield over the 2026-04 128KB cap.
- **SEO, AEO, and GEO** (`seo-aeo-geo-checklist.md`): meta tags, hreflang, FAQ, HowTo and Organization schema, `PropertyValue` specs, `dateModified`, review schema, and AI crawler access in robots.txt. It also checks on-domain answer coverage for `site:`-scoped queries and the risk of depending on off-domain content.
- **Third-party app overhead** (`apps-audit.md`): detects and scores 20+ common Shopify apps, including Klaviyo, Judge.me, Loox, Yotpo, Rebuy, Gorgias, Recharge, Smile and LoyaltyLion, by loading strategy, bundle size, and above-fold impact. Checks include a page builder over Shopify's 10-point Lighthouse limit and an installed accessibility overlay.
- **Before/after fixes** (`before-after.md`): `WRONG → RIGHT` Liquid pairs keyed by check ID, so the report contains exact working code.

### AI crawler groups

The skill separates AI bots into three groups. Blocking training bots does not remove you from AI answers.

| Group | Bots | Blocking costs you |
|---|---|---|
| Retrieval | `OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot` | **Citations** |
| User fetch | `ChatGPT-User`, `Claude-User` | Live session fetches |
| Training | `GPTBot`, `ClaudeBot`, `CCBot` | Training corpus **only** |

If you applied the robots.txt fix from v2.0 or v2.1, re-check it. Details are in [CHANGELOG.md](CHANGELOG.md).

## Installation

Install it as a Claude Code skill with one `git clone`. A `SKILL.md` sits at the repo root (since v2.4), so cloning the repo into `.claude/skills/` is the whole setup.

Alternatively, drop the eight files into your Shopify project. The drop-in method still works.

## Usage

Ask Claude Code to audit the theme. You get a scored report with file references, line numbers, and code fixes.

- **Quick-Wins mode:** say "what should I fix first" or "biggest bang for buck" and the report leads with a ranked Impact ÷ Effort table before the full breakdown.
- **Split-score mode:** request an SEO-only or AEO-only audit and get two independent scores.

A full example report is in [examples/sample-audit-report.md](examples/sample-audit-report.md).

## License

MIT. See [LICENSE](LICENSE).

<!-- opensourceads:start -->
<a href="#osa-widget"><img width="100%" alt="erick-bergamini/Shopify-Theme-Audit-Skill growth" src="https://opensourceads.com/api/widget/erick-bergamini/Shopify-Theme-Audit-Skill/card.svg?period=monthly&theme=light&part=stats"></a><br>
<a href="https://opensourceads.com/go/erick-bergamini/Shopify-Theme-Audit-Skill"><img width="100%" alt="erick-bergamini/Shopify-Theme-Audit-Skill sponsor" src="https://opensourceads.com/api/widget/erick-bergamini/Shopify-Theme-Audit-Skill/card.svg?period=monthly&theme=light&part=ad"></a><br>
<a href="https://opensourceads.com"><img width="100%" alt="Powered by OpenSourceAds" src="https://opensourceads.com/api/widget/erick-bergamini/Shopify-Theme-Audit-Skill/card.svg?period=monthly&theme=light&part=footer"></a>
<!-- opensourceads:end -->
