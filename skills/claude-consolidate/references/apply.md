# Phase 2: applying proposals, user-led

Load when the user wants to act on a placement report.

The user decides everything: which proposals happen, which don't, and how any
of them should be changed. Claude's job is to make each decision concrete, show
exactly what will change, and carry it out through the apply engine so every
change is exact, backed up and undoable.

**Never apply anything the user hasn't approved in this conversation, after
seeing its preview.** Approval of one batch doesn't extend to the next. Anything
the user didn't mention stays undecided, not applied.

## 1. Lay out the choices

Read the latest placement report and the decision history
(`claude-kit-apply --decisions`). Show one compact table:

| # | Proposal | Effort | Needs an answer first? |
|---|---|---|---|

Mark anything previously **skipped** (with the reason given then) or
**deferred**. Then ask the user to decide each one, in their own words, as
loosely as they like ("apply 2, 3 and 6, skip 5, park 1, for 8 my title is now
AM"). Four options per item:

- **Apply** as proposed.
- **Skip**: won't happen. Ask for a one-line reason only if they want it kept;
  it's recorded so the proposal isn't raised again.
- **Change it**: apply a different version. If they haven't said how, ask.
  Restate the changed version in one line and get a yes before building it.
- **Later**: deferred; it comes up again next review.

Proposals that need an answer (a fact only the user knows, or "is this
deliberate?") get the question asked, not assumed. If the answer makes the
proposal moot, record it as skipped with that answer as the reason.

## 2. Build the plan

Write `<scratchpad>/consolidate-plan-<date>.json` (format in the engine's
`--help`). For each approved item:

- `id` from the report, a stable `key` (`<kind>:<main file stem>`, e.g.
  `move:reference_forhealth_weekly_reporting`), a one-line `summary`, and
  `"modified": true` if the user changed it.
- Ops built from the files **as they are now**: read each file first and copy
  the exact text for `replace`, so the engine's exactly-once check means
  something. Prefer small `replace` ops over rewriting whole files.
- Memory edits keep the note's *Why* lines. A trimmed note still says what
  happened and when.
- Renames of memory notes use `"update_links": true`.
- Removals use `trash` (kept in the backup, restored by undo), never `rm`.
- `allow`: the user's working folder and their own repos. `own_git_owners`:
  their git host username(s).
- Bigger items (turning a run-book note into a skill, splitting a note into an
  account folder) are drafted first: show the new skill or file content, take
  edits, then add it to the plan as `create` ops plus the trimming `replace`
  ops on the old note.

Items that touch someone else's property can't be in a plan (the engine refuses
team repos, plugins and the Cowork cache). If the user wants one changed,
draft the suggestion for its owner instead: a PR description, a message, or for
Cowork a patch to paste into claude.ai.

## 3. Preview, adjust, repeat

Run the dry run and show it:

```
claude-kit-apply <plan> [--items P2,P6]
```

For a long preview, summarise per item (file, what changes, lines) and offer
the full diff. The user can drop items, change wording, or ask for something
different; rebuild the plan and preview again. Loop until they say go. If the
engine refuses the plan, explain the refusal in plain words and fix the plan;
never route around a refusal.

## 4. Apply

```
claude-kit-apply <plan> --apply [--items ...]
```

Tell the user the backup location and the undo command. The engine records
each item as applied (or modified) and runs the memory lint and kit guard on
whatever it touched; any problem it reports gets fixed now, through another
previewed plan.

Then record what was turned down or parked:

```
claude-kit-apply <plan> --decide P5 --as skipped --reason "<their reason>"
claude-kit-apply <plan> --decide P1 --as deferred
```

## 5. Close out

- **Commits**: the engine lists repos with uncommitted changes. Commit only
  with the user's go-ahead, per repo, and push only their own repos.
- **Report**: append a "Phase 2, <date>" section to the placement report: each
  proposal with its decision (applied / modified: how / skipped: why /
  deferred), plus the backup path.
- **Undo**: if the user changes their mind later, `claude-kit-apply --undo
  <backup>` restores everything from that run. It refuses if a file has been
  edited since, unless they confirm `--force`.
