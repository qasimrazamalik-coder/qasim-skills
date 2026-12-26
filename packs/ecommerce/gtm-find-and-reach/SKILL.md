---
name: gtm-find-and-reach
description: First stage of the GTM funnel. Finds the exact buyer at a target account and their verified email via FullEnrich, then builds a personalized pitch deck with Gamma that is ready to send. Trigger phrases include "find and reach", "find the buyer and build a deck", "prospect and pitch", and "/gtm-find".
---

# GTM Find and Reach (FullEnrich + Gamma)

## Overview

This skill turns a target account into a ready-to-send pitch. FullEnrich finds the exact decision maker and their verified email. Gamma builds a deck made specifically for that person and company. The output is a verified email plus a deck link you can paste into one outbound message.

This is funnel stage 1 of 4. The others are `gtm-meet`, `gtm-close`, `gtm-expand`.

## Inputs

| Input | Required | Notes |
|---|---|---|
| `company` | yes | Target account name or domain |
| `role` | no | Target buyer title (default: the most likely economic buyer for the offer) |
| `offer` | no | What you are pitching. Pull from project Memory if present, otherwise ask once |
| `person` | no | If a specific name is already known, skip the search and enrich directly |

Before asking anything, scan project Memory for the user's offer, ICP, and messaging. Confirm what you find rather than re-asking.

## Workflow

### Step 1: Identify the buyer
If `person` is given, skip to Step 2.
Otherwise call FullEnrich `search_people` with `company` and `role` to find the best-fit decision maker (max 10 results). Pick the single strongest match by title seniority and function relevance. Show the user the chosen person and one-line reasoning before enriching.

### Step 2: Enrich (credit-gated)
Call `get_credits` first and tell the user the credit cost. Wait for confirmation before spending credits.
On confirmation, call `enrich_search_contact` to get the verified email (and phone if available). If the email comes back unverified or missing, say so plainly and offer to try the next-best contact rather than sending to a guessed address.

### Step 3: Research context
Gather what the deck needs to feel made-for-them: the company's product, likely pain points, recent signals (funding, hiring, launches), and the buyer's function. Use available web tools. Keep it to what changes the pitch.

### Step 4: Build the deck with Gamma
Call Gamma `generate` to build a short pitch deck (default 7-9 slides) personalized to the buyer and account. Structure:
1. Their challenge, named specifically
2. The cost of leaving it unsolved
3. The offer, framed as the fix
4. How it works
5. Benefits mapped to their pain points
6. Proof (case study or metric)
7. Clear next step / CTA

Content rules for the deck: direct statements, no em-dashes, no "no X, no Y" phrasing.

### Step 5: Hand off
Return one block the user can act on immediately:
- Buyer name, title, verified email
- Deck link
- A 2-3 sentence outbound message that references the deck

Tell the user the deck can be edited directly in the Gamma editor (this skill cannot modify it after generation).

## Constraints
- Never spend FullEnrich credits without confirming the cost first.
- Never send or recommend sending to an unverified email without flagging it.
- One buyer per run by default. For a list, ask whether to batch with `enrich_bulk` first.
