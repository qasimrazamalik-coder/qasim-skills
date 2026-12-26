---
name: gtm-meet
description: Second stage of the GTM funnel. Pulls a sales call from Granola and turns it into a recap deck with clear next steps via Gamma, ready to send the moment the call ends. Trigger phrases include "meet recap", "recap the call", "turn my last meeting into a deck", and "/gtm-meet".
---

# GTM Meet (Granola + Gamma)

## Overview

Granola captures the call. Gamma turns it into a recap deck with clear next steps that you send the moment you hang up. The output is a deck link summarizing what was discussed, what was agreed, and what happens next.

This is funnel stage 2 of 4. The others are `gtm-find-and-reach`, `gtm-close`, `gtm-expand`.

## Inputs

| Input | Required | Notes |
|---|---|---|
| `meeting` | no | Which meeting. Default: the most recent one. Accepts a title, date, or attendee name |

## Workflow

### Step 1: Locate the meeting
If no meeting is specified, call Granola `list_meetings` and take the most recent. If the user named a title, date, or attendee, use `query_granola_meetings` to find it. If more than one plausible match exists, show the top 3 and let the user pick. Do not guess between similar meetings.

### Step 2: Pull the content
Call `get_meeting_transcript` (and the meeting summary if available) for the chosen meeting. Ground everything in the transcript. Never invent what was said.

### Step 3: Extract the recap structure
From the transcript, pull:
- The prospect's stated goals and pain points
- Key points discussed
- Decisions or agreements reached
- Objections or open questions raised
- Next steps, each with an owner and a date where one was stated

If next steps were not explicitly agreed on the call, mark them as proposed rather than agreed.

### Step 4: Build the recap deck with Gamma
Call Gamma `generate` for a short recap deck (default 5-7 slides):
1. Thanks + one-line purpose of the call
2. What we heard (their goals and pains, in their words)
3. What we covered
4. What we agreed
5. Open questions
6. Next steps with owners and dates
7. Single clear CTA for the next touch

Content rules: direct statements, no em-dashes, no "no X, no Y" phrasing. Use the prospect's own language from the transcript.

### Step 5: Hand off
Return the deck link plus a short send-now message (2-3 sentences) the user can paste into a follow-up email or chat. Note that the deck is editable in the Gamma editor.

## Constraints
- Every factual claim about the call must come from the transcript, never from memory.
- If the transcript is empty or unavailable, say so and stop. Do not fabricate a recap.
- Default to the latest meeting only when the user gives no hint; otherwise confirm the match.