---
name: memory-dream-check
description: Use when the user wants their Claude Code memory notes audited against what has happened since they were written - "dream check", "check my memories", "are my memory notes still right", "audit memory", "memory review", or the quarterly upkeep reminder. Read-only first pass that checks every note against later session transcripts and files on disk, writes a tiered report of proposed changes, and applies only what the user approves.
---

# Memory dream check

A memory note is a prediction: "next time this comes up, this is true". Notes go
stale quietly, and a wrong note gets trusted. This skill replays the notes
against everything that happened after they were written and proposes fixes.
It is the local, approval-gated version of what Anthropic calls dreaming.

**Never edit during the check.** The first pass is read-only and ends in a
report. Changes are applied only after the user picks what to apply.

## 1. Inventory

- Memory folder: `~/.claude/projects/<cwd with every non-alphanumeric char as '-'>/memory/`.
  Ask which project if the user works in several.
- List notes by type (`reference_`, `project_`, `feedback_`, `user_`) with their
  `modified` date and `originSessionId` from the frontmatter where present.
- Default scope: `reference_` and `project_` notes (facts that drift).
  `feedback_` notes are rules from the user; check them only for dead paths.
- Run `claude-kit-check-memory-index.sh --plain <dir>` first and fix structural
  problems separately; this check is about content.

## 2. Gather the evidence

Sources, strongest first:
1. **Files on disk** the note names: does the path, skill, script, flag, table
   or model still exist and still say what the note claims? (`ls`, `grep`, the
   transformation repo, the skill's current SKILL.md, `git log` for when it changed.)
2. **Later session transcripts** in `~/.claude/projects/<key>/*.jsonl` (and
   the backup snapshots if older ones were cleaned up). Search them with
   python, not grep -o with long context (it hits regex complexity limits).
3. **Live systems** only if the user asks: a query to re-check a figure is
   a separate, approved step, never part of the read-only pass.

**Method trap:** `MEMORY.md` loads into every session, so nearly every
transcript mentions every note's keywords. Count a session as "later use" only
when its own tool calls or queries touched the topic, not when the index text
appears in it.

For more than ~15 notes, split them into 4 to 6 topic groups and give each to a
subagent in parallel. Each agent gets: the note paths, the folders to search,
the method trap above, and this output format per note:

```
- note: <name> | status: OK | WRONG | OUTDATED | MINOR | DUPLICATE | confidence: high/med/low
  finding: <what changed, one or two sentences>
  evidence: <file:line, or transcript id + date + quoted row/sentence>
  proposed change: <exact old text -> new text>
```

Agents report; they never edit.

## 3. Verify before reporting

Agent findings are hypotheses. Re-check every WRONG item yourself against its
evidence, and as many OUTDATED items as practical. Mark each item in the report
as **Verified** (you re-checked it) or **Agent** (taken from the agent's
evidence). Any figure in the report comes from the evidence or a script, never
from arithmetic in your head.

## 4. Report

Write `<outputs folder>/memory_dream_check_<YYYY-MM-DD>.md`:

- One-line result: N notes checked, X need changes, Y fine.
- **Tier 1 - factually wrong** (fix these): table of note, what's wrong, evidence, Verified/Agent.
- **Tier 2 - out of date**: things that were true and changed.
- **Tier 3 - minor additions**: accuracy, low risk.
- **Tier 4 - duplicates**: content repeated across notes; trim one to a `[[link]]`.
- **Open questions**: anything only a live query or the user can settle.
- **Outside memory**: stale lines found in CLAUDE.md, skills or scripts.
- **Portable lesson candidates**: lessons in these notes that would hold at any
  company. Offer to add a company-neutral version to the claude-kit `lessons/`
  folder (the kit's guard will block anything employer-specific).
- **Fine as is**: the list, so the user sees coverage.

Then ask which tiers to apply. If the user corrects a finding, the correction
wins: update the proposal before applying.

## 5. Apply (only what was approved)

1. Copy the memory folder to a dated backup outside it first.
2. Apply each change as an exact-match replacement that asserts the old text
   occurs exactly once (a short python script is the safe way). Abort on any
   mismatch rather than guessing.
3. Update the `MEMORY.md` index line of any note whose headline fact changed.
4. Correct in place and say so: "(Corrected YYYY-MM-DD: was X, query rows show Y)".
   Don't silently overwrite; the correction is information.
5. Run the index checker; it must be silent.
6. Mark the report: which tiers were applied, the backup path, what's still open.

## Cadence

Quarterly, or after any big restructure (a job change, a system migration, a
renamed repo). The first run on an old memory folder is the big one; later runs
are small.
