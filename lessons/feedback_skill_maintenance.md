---
name: feedback_skill_maintenance
description: "Heuristics for keeping Claude skills lean and safe to edit: line targets, redundancy checks, progressive disclosure, guardrail preservation, backups, and the $<digit> placeholder trap"
metadata:
  type: feedback
---

Apply when editing or refactoring any skill. These are mostly attention prompts: read SKILL.md with the right questions in mind.

**Line targets** (`wc -l SKILL.md`): under 500 is Anthropic's guideline; about 250 to 310 is a realistic floor for a multi-step workflow skill that fires templates inline; about 200 for simpler skills. Over 500 means the design is leaking scope: refactor now.

**Redundancy signals:** the same noun in 3+ headings (overlapping sections); an edge-cases list over about 8 bullets (restating the steps); every bullet starting the same way (condenses to one sentence); worked examples over 50 lines (move them out).

**Progressive disclosure:** SKILL.md is the workflow map; detail goes in `references/`, one level deep, each with a clear "load when..." pointer. Don't move templates that fire every run: that just adds a file read.

**Refactor order** (most lines saved per unit of risk): worked examples, edge cases, methodology explanations (keep one-liners), SQL templates (keep the principle), step instructions last.

**Guardrail preservation:** before a refactor, list the must-keep phrases; after it, `grep -ci` each one in the new file. Hard-won guardrails vanish in big restructures.

**Backups:** `~/.claude/` isn't under git. Copy a skill before restructuring, and never back up inside `~/.claude/skills/`: a `.bak` folder there still registers as a skill.

**`$<digit>` is an argument placeholder.** Claude Code substitutes `$0`, `$1`... anywhere in a SKILL.md body, tables and backticks included, so `$1,000` in a skill run with arguments renders as the argument. Escape as `\$1,000`. Audit: `grep -nE '(^|[^\\])\$[0-9]' SKILL.md`.

**skill-creator** (Anthropic's eval-driven skill) is worth it for critical skills where you want measured before/after quality, or to tune a description's triggering. Skip it for simple structural refactors. Related: [[feedback_data_skill_correctness]].
