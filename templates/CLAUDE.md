# Operating rules

{{OWNER_NAME}}: {{ROLE}} at {{COMPANY}}. {{WORK_SUMMARY}}

These are the rules that must never be missed. Facts and route notes live in the
memory system and load only when recalled; this file is the part that has to be
deterministic, so it stays short.

## Drafting anything in {{OWNER_NAME}}'s voice

- Any communication going out under {{OWNER_NAME}}'s name (email, chat message,
  follow-up, reply, announcement, CRM note, PR comment) is drafted from
  `~/.claude/voice-profile.md`, applied **in full**.
- Read the entire file. Partial or offset reads produce unusable drafts. A
  UserPromptSubmit hook injects the complete profile on comms-shaped prompts;
  if it fired, the profile is already in context. If it didn't and you are
  drafting, read the file yourself, completely.
- Hard-check every draft against the profile's Anti-Patterns before returning
  it. No em dashes anywhere.
- Pull openers, closers and transitions from the Snippet Library rather than
  inventing them.
- This applies to chat messages as well as email. "Draft a reply" means text in
  the session, not a draft saved in the email client, unless that is named.

## Data work

- State the grain before reporting a number, and name the count column.
- Work within the customer's declared parameters: filter on what our data shows
  under their own naming conventions. Don't compensate for customer-side
  configuration errors unless explicitly asked; flag the undercount as a caveat.
- Report the system's number, not one reverse-engineered to match what the
  customer said. If they diverge, give both and explain.
- Verify premises empirically before building on them, and cite the check.
- Prefer NULL or a loud failure over a fake zero.
- Every number shown to {{OWNER_NAME}} is computed by a query or script, never
  by mental arithmetic. Derived columns (net change, totals, %, differences) go
  in the SQL. Before displaying, check the final table as written against the
  query result, and re-run any stated reconciliation on the displayed figures.
- {{ID_WARNING}}
- Close any multi-turn warehouse investigation by writing a `reference_` memory
  capturing the route: grain, join path, the trap, a reconciliation cross-check,
  provenance (template: `{{KIT_DIR}}/methods/route-note-template.md`). The
  reusable asset is the table-choice reasoning, not the SQL.

## Where things live

- Working folder: `{{WORK_FOLDER}}`. Keep its top level clean; new files go in
  a subfolder.
- Portable kit (company-neutral, goes with {{OWNER_NAME}} between jobs):
  `{{KIT_DIR}}`. Nothing employer-specific goes in it; its pre-commit guard
  enforces that. Company-specific skills live in a separate repo.
- Cron and automation scripts: `~/.local/bin/<name>.sh`, executable, absolute
  paths inside, logs to `~/Library/Logs/<job>.log`. Never loose in `~`, `/tmp`
  or the Desktop.
- Skill edits made through `~/.claude/skills/` symlinks land in whichever repo
  the link points at: commit and push them there.
- Skills synced from claude.ai (Cowork) are a read-only local cache; local edits
  don't propagate back. Hand {{OWNER_NAME}} a patch to paste instead.

## Memory hygiene

- Memory files use lowercase underscored names (`project_q3_launch.md`), and
  the frontmatter `name:` equals the filename stem. Cross-links match exactly:
  `[[project_q3_launch]]`.
- Before acting on a recalled memory that names a file, path, skill or flag,
  verify it still exists. Memories drift from reality.
- Every memory file has a line in `MEMORY.md`, and nothing in `MEMORY.md`
  points at a file that is gone. The SessionStart lint reports both.
- When a lesson learned here would hold at any company, offer to add a
  company-neutral version to the kit's `lessons/`.
