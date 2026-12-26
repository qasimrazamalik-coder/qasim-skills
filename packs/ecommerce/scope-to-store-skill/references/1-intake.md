# Stage 1: Intake

## Get the scope
Use whatever exists, in this order:
1. **Project tool** (ClickUp, Jira, Asana, Linear, Trello, Notion, Slack, Basecamp): use a connector/MCP server if your tool has one; otherwise ask for an export or the tool's API token (stored in `.env`). Read the whole item: description, comments, checklists, attachments, subtasks, dates. Read only, do not post or edit.
2. **PDF or document**: read every page. If it is cut off or a page cannot be read, say where it stopped and ask for the rest.
3. **Pasted text or call notes**.

If none exists, interview the user (questions below).

## Write `BRIEF.md`
- Business, products, audience, market, currency, languages
- Devices (share of mobile)
- Pages and features, split into **must / nice / out of scope**
- Brand assets available: logo, fonts, colours, photography
- Current site and platform, theme name and version
- Integrations: payments, apps, reviews, chat, analytics
- Contradictions and unknowns
- Acceptance criteria

## Questions when information is missing (ask together, with defaults)
1. What do you sell and who buys it?
2. Mostly phone or desktop visitors? (default: phone first)
3. Which sites do you like, and what exactly in them?
4. Which features are non-negotiable?
5. Who supplies photos and text?

**Gate:** show a short summary of `BRIEF.md` and wait for confirmation.
