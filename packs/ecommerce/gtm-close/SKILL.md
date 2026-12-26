---
name: gtm-close
description: Third stage of the GTM funnel. Turns a winning Gamma deck into a sales page with a Stripe checkout button baked in, so the prospect reads the pitch and pays on the same link. Trigger phrases include "close", "turn the deck into a sales page", "add Stripe checkout to my deck", and "/gtm-close".
---

# GTM Close (Gamma + Stripe)

## Overview

Gamma turns the winning deck into a sales page with Stripe checkout baked in. The prospect reads the pitch and pays on the same link, no separate quote or invoice step.

This is funnel stage 3 of 4. The others are `gtm-find-and-reach`, `gtm-meet`, `gtm-expand`.

## Stripe note (read first)

There is no Stripe connector in this session, so checkout is wired with a **Stripe Payment Link**, not a live API call. The user creates the Payment Link once in the Stripe dashboard (Products → Payment Links), and this skill embeds it as the buy button on the page. If a Stripe MCP connector is later added, prefer generating the link programmatically.

## Inputs

| Input | Required | Notes |
|---|---|---|
| `deck` | yes | The winning Gamma deck. Accepts a Gamma file ID or pasted deck content |
| `payment_link` | yes | A Stripe Payment Link URL for the offer |
| `price` | no | Headline price to show on the page. Pull from the Payment Link context if not given |

## Workflow

### Step 1: Read the winning deck
If `deck` is a Gamma file ID, call `read_gamma` to pull its content. If it is pasted content, use that. Identify the core pitch: the prospect's problem, the offer, the proof, and the price.

### Step 2: Confirm the Stripe Payment Link
Ask for the Stripe Payment Link if not provided. Validate it is a real Stripe URL (`buy.stripe.com` or a custom Stripe domain). Do not invent a link and do not proceed to publish without one. Confirm the price shown on the page matches the Payment Link amount.

### Step 3: Build the sales page with Gamma
Call Gamma `generate` with a webpage format. Reshape the deck into a one-page sell:
1. Headline outcome (what they get)
2. The problem, named
3. The offer and what is included
4. Proof (case study, metric, or testimonial)
5. Price + the Stripe checkout button using `payment_link`
6. A short FAQ / risk reversal
7. A second checkout button at the bottom

The Stripe Payment Link must be the primary call to action, placed as a clear buy button.

Content rules: direct statements, no em-dashes, no "no X, no Y" phrasing.

### Step 4: Hand off
Return the published page link. Tell the user to test the checkout button once before sending, and that the page is editable in the Gamma editor.

## Constraints
- Never publish a checkout page without a validated Stripe Payment Link.
- The price on the page must match the Payment Link. Flag any mismatch instead of guessing.
- This skill cannot process payments or read Stripe data; it only embeds the provided link.