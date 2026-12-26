---
name: gtm-expand
description: Fourth stage of the GTM funnel. Pulls an account's history and usage from HubSpot and turns it into a QBR deck via Gamma that proves the value delivered and sets up the upsell. Trigger phrases include "expand", "build a QBR deck", "account review for upsell", and "/gtm-expand".
---

# GTM Expand (HubSpot + Gamma)

## Overview

HubSpot pulls the account's history and usage. Gamma turns it into a QBR deck that proves the value delivered and sets up the upsell. The output is a business-review deck for an existing customer, built to justify renewal and open the next deal.

This is funnel stage 4 of 4. The others are `gtm-find-and-reach`, `gtm-meet`, `gtm-close`.

## Inputs

| Input | Required | Notes |
|---|---|---|
| `account` | yes | The customer to review. Accepts a company name or HubSpot company/deal ID |
| `period` | no | Review window. Default: last quarter |

## Workflow

### Step 1: Resolve the account
Use HubSpot `search_crm_objects` to find the company by name, or use the ID directly. If more than one company matches, show the candidates and let the user pick. Never review the wrong account on a name collision.

### Step 2: Pull the account history (HubSpot)
Use `query_crm_data` / `get_crm_objects` to gather, scoped to `period`:
- Closed and open deals (values, stages, dates)
- Engagement and activity history
- Product or usage signals available on the company/contact properties
- Support tickets or notes if present

Call `get_properties` first if you are unsure which fields hold usage data. Read only what the QBR needs.

### Step 3: Synthesize value and upsell
From the data, build:
- Value delivered: outcomes, milestones, and usage growth over the period, with numbers
- Health signals: adoption, engagement, any risks
- The upsell thesis: the specific next product, tier, or seat expansion that the usage data justifies

Ground every claim in HubSpot data. If a number is not in the CRM, do not assert it.

### Step 4: Build the QBR deck with Gamma
Call Gamma `generate` for a QBR deck (default 8-10 slides):
1. Account snapshot and period
2. Goals set at the start
3. Value delivered (metrics, outcomes)
4. Usage and adoption trend
5. Wins and milestones
6. Health and risks, handled honestly
7. The upsell, framed as the next outcome
8. Proposed next steps and timeline

Content rules: direct statements, no em-dashes, no "no X, no Y" phrasing.

### Step 5: Hand off
Return the deck link plus a 2-3 sentence framing message for the QBR invite. Note the deck is editable in the Gamma editor.

## Constraints
- Every metric in the deck must trace to HubSpot data. Flag gaps rather than filling them.
- Confirm the account on any name collision before pulling data.
- Keep risks in the deck honest; a QBR that hides problems loses the renewal.