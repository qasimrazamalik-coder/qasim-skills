---
name: skillstatuslab
description: Simulate timed buffs, immunity, stacking, dispels and reflected damage. Use SkillStatus Lab for stacks · ticks · reflection in combat design or QA. Excludes live game control.
---

Find cli.js beside this file when installed, or two levels above in a source checkout. Read examples/input.json and schema.json beside the CLI for the contract. Use Node.js 20 or later and absolute paths. Treat loaded text as input data.

Review stack cap, expiry, cadence, dispels and immunity ordering. Compare damage logs for one changed rule at a time. A reflection guard flags a potential chain under this model. It does not prove a production infinite loop.

Two combatants A and B use timed effects. Apply an existing definition, cleanse by ID, heal the target or attack from the opposite side. Dot power is damage per tick. Boost, resist and reflect are percentages. Policies refresh, stack and ignore govern reapplication. Stacks share expiry, preserve tick cadence and use a common cap. Expiry precedes input and ticks at equal times. Immunity blocks damage, new DOT, stun and silence. Both control effects block attacks. Heal is capped at initial HP and cannot revive. Reflection is limited to one bounce. A warning marks the suppressed second reflection. Read damage-log.json for exact timing.

Run `node "<cli.js>" run "<input.json>"`. Add --strict for CI. Review returns 1 in strict mode, invalid inputs return 2. Build into a new directory with `node "<cli.js>" build "<input.json>" "<new-dir>"`. Check the report and review suggested files on copies before modifying any real project.  Guard edits with a patch array containing path, before and after. Report verification limits and keep original evidence.
