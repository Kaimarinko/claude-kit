---
name: claude-consolidate
description: Use when the user wants their existing Claude Code setup reviewed and tidied under the claude-kit structure - "consolidate my Claude setup", "audit my Claude structure", "what's misplaced in my CLAUDE.md / memory / skills", "health check my Claude setup", or after installing claude-kit on a machine that was already in use. Phase 1 only - a read-only inventory and a placement report. Changes nothing.
---

# Claude consolidate (phase 1: inventory and placement report)

Existing Claude setups grow by accident: a hard rule ends up in a memory note
that only loads when recalled, a 40-line procedure sits in CLAUDE.md costing
context every session, the same lesson lives in three places, a skill exists in
two repos and only one copy is maintained. This skill finds those and proposes
where each thing belongs.

**It sorts, it doesn't centralise.** Things stay at the level they're scoped to
(global vs project, per-folder memory). It only proposes moving an item to the
right *kind* of home.

**Phase 1 changes nothing.** It ends in a report. Applying changes is phase 2,
done item by item with the user's approval (the dream-check apply procedure:
backup, exact-match edits, lint, mark the report).

## 1. Run the inventory

```
claude-kit-inventory \
  --own-git-owner <your git host username> \
  --out <outputs folder>/claude_setup_inventory_<YYYY-MM-DD>.md \
  --json <scratchpad>/inventory.json
```

(`claude-kit-inventory` is linked into `~/.local/bin` by install.sh; otherwise
run `python3 -I "$KIT_DIR/upkeep/claude-kit-inventory.py"`, with `KIT_DIR` from
`~/.config/claude-kit/config`.) It maps every
CLAUDE.md and rules file, memory folder, skill, plugin, hook, settings file,
cron job and scheduled task; classifies the owner of each; and lists
mechanical findings: sizes against load caps, lint problems, missing paths,
duplicate skill copies, broken hooks, backup age, retention.

**Owner decides what's in scope.** Only `yours`, `yours (in a shared repo)`,
`yours (not linked)` and `kit` items can be proposed for change. `shared`
(a team repo, a repo's checked-in CLAUDE.md), `plugin` and `cache` (Cowork /
claude.ai sync) are listed, never edited: changes there go to their owner, or
in the Cowork case, as a patch the user pastes into claude.ai.

## 2. Placement review (judgment)

Read the user's own items (global and project CLAUDE.md, each non-scratch
memory folder's notes, their skills' descriptions) and test each against:

| If it is... | It belongs in |
|---|---|
| A rule that must never be missed | CLAUDE.md (global if it applies everywhere, project if not) |
| A fact that can change | memory: `reference_` / `project_` |
| A correction or preference from the user, with its reason | memory: `feedback_` |
| A procedure run more than twice | a skill |
| Something that must happen every time, no judgment | a hook or cron job |

Look specifically for:
- **Rules stranded in memory**: a `feedback_` note whose rule is critical but
  isn't in CLAUDE.md. Propose a one-line CLAUDE.md rule; the note keeps the why.
- **Procedures in CLAUDE.md**: step lists or templates longer than ~10 lines.
  Propose a skill or a reference file it points at.
- **Facts in CLAUDE.md** (ids, figures, people, dates) that will drift unaudited.
  Propose moving them to memory, where the dream check audits them.
- **Procedures in memory**: a `reference_` or `project_` note that is really a
  recurring run-book ("every Monday...", numbered steps, a fixed SQL file).
  Propose a skill.
- **Duplicates**: the same rule or fact in CLAUDE.md and memory, or in two
  notes. Keep one home; the other becomes a `[[link]]` or a pointer. Never
  drop the *why*: merged notes keep their incident lines.
- **Misfiled notes**: filename prefix vs `type:` mismatch; a `project_` note
  that is finished and now only a fact (re-file as `reference_`), or finished
  and no longer useful (archive).
- **Skill copies**: the same skill in two sources. Say which one is live and
  which is stale or a deliberate snapshot; ask if unclear.
- **Loose items**: files in the skills folder that aren't skills, empty memory
  folders for scratch directories.
- **Portable lessons**: anything that would hold at any company. Propose a
  company-neutral version for the kit's `lessons/` (the guard blocks employer
  terms, so write it neutral from the start).

Don't propose churn. A note in the right place that is merely long or
imperfect stays. Every proposal needs a reason a user would accept in one read.

## 3. Report

Append to the inventory report, or write `claude_setup_placement_<date>.md`
next to it:

1. **Health summary**: the inventory's table, plus one line on what matters.
2. **Proposals**, grouped and numbered, highest value first:
   - Move (wrong kind of home), Merge (duplicates), Re-file, Archive/delete,
     Fix (dead paths, broken links), Skill copies, Kit candidates.
   - Each: item, current place, proposed place, reason, effort (S/M/L).
3. **Not touched**: shared, plugin and cache items, with any issue worth
   raising with their owner.
4. **Leave as is**: a short list, so the user sees what was reviewed.

Then stop and ask which proposals to apply. Don't apply anything in phase 1.
