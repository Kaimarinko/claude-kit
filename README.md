# claude-kit

A portable, company-neutral setup for working with Claude Code: operating rules,
hard-won working lessons, a voice profile, and the upkeep that keeps a memory
system trustworthy over years. It goes with me between jobs. Nothing in it
belongs to an employer.

## Why a kit and not a framework

Claude Code's built-in memory already gives a fresh install the structure: the
`MEMORY.md` index, one file per fact, the four memory types. A fresh Claude
rebuilds that on its own. What it doesn't build:

- **The lessons.** Each rule here came from a real mistake (a hand-added net
  change that shipped −9 instead of −7, a keyword filter that dropped 85% of
  attribution, a draft that broke the voice profile's literal rules). A fresh
  instance only learns these by making the mistakes again.
- **The upkeep.** Claude doesn't lint its own memory, back it up, or audit it
  against what happened later. Unmaintained memory drifts, and drifted memory
  gets trusted.

## What's in it

| Path | What it does |
|---|---|
| `install.sh` | One-shot setup on a new machine or at a new company. Safe to re-run. |
| `templates/CLAUDE.md` | Operating rules: voice, data work, where things live, memory hygiene. Rules that must never be missed go here, not in memory (memory only loads when recalled). |
| `lessons/` | 11 working lessons as starter `feedback_` memories, written without company examples. |
| `voice/voice-profile.md` | My writing voice: registers, vocabulary, anti-patterns, snippets. Example details are placeholders. |
| `voice/load-voice-profile.sh` | Hook that tells Claude to read the whole profile when a prompt asks for audience-facing writing. |
| `skills/create-voice-profile` | Builds or refreshes a voice profile from writing samples. |
| `skills/memory-dream-check` | Quarterly audit: checks every memory note against later transcripts and files, proposes fixes by tier, applies only what's approved. |
| `skills/claude-consolidate` | For a machine already in use: maps all existing Claude structure (rules, memory, skills, hooks, automation), who owns each piece, and proposes where each belongs. Phase 1 is read-only; phase 2 applies what you pick (or change), one previewed, undoable run at a time. |
| `upkeep/claude-kit-apply.py` | Phase 2 engine: applies only the proposals the user approved, after a preview, with a backup; refuses team repos, plugins and caches; `--undo` puts a whole run back; remembers skipped items so they aren't re-proposed. |
| `upkeep/claude-kit-inventory.py` | The read-only inventory behind it, also usable alone as a health check (`claude-kit-inventory`). |
| `skills/reviewer-check` | Builds a judgment profile of a manager from their real feedback on my drafts, then reviews drafts the way they would. Profiles stay at the company (`~/.config/claude-kit/reviewers/`). |
| `methods/route-note-template.md` | The five-part note to write after any data investigation: grain, join path, trap, reconciliation, provenance. |
| `upkeep/claude-kit-check-memory-index.sh` | SessionStart lint: orphan files, dead index lines, broken `[[links]]`, name/description/type in frontmatter. Silent when clean. |
| `upkeep/claude-kit-backup-transcripts.sh` | Daily hardlinked snapshots of transcripts and memory (memory is machine-local and transcripts expire). |
| `guard/` | Pre-commit check that refuses employer-specific terms. `check_terms.py --history` scans every past commit (identities, messages, file names, added lines) before a repo goes public. |

## The one rule

**Nothing employer-specific goes in this repo.** No customer names, colleague
names, internal systems, schemas, ids, figures or processes. Those belong to the
employer and stay there when I leave.

The guard enforces it. It reads a blocklist that lives outside the repo, at
`~/.config/claude-kit/blocked-terms.txt` (so the list of customer names isn't
committed either), and blocks any commit that adds one of the terms. Check the
whole repo any time with `python3 guard/check_terms.py --all`.

## Starting at a new company

1. Clone this repo (somewhere outside the employer's folders) and run
   `./install.sh`. It asks name, role, company and working folder, then:
   links the scripts and skills, adds the two hooks and transcript retention to
   `~/.claude/settings.json`, writes `~/.claude/CLAUDE.md` (or a `.claude-kit`
   copy to merge if one exists), seeds the lessons into the working folder's
   memory, adds the daily backup to cron, and installs the guard.
2. Fill `~/.config/claude-kit/blocked-terms.txt` with the new company's name,
   customers, colleagues and system names. Keep the previous employer's terms
   in it too.
3. Add a line about the work to the top of `~/.claude/CLAUDE.md`, and any
   company-specific rules (id types, data stack) under Data work.
4. If the machine was already used with Claude, run `/claude-consolidate`
   for a placement report on what's already there before adding more.
5. After a month or two of writing in the new role, run `/create-voice-profile`
   to refresh the voice profile's calibration examples.
6. After two or three months of a manager's feedback, build their profile with
   `/reviewer-check`.

Company-specific skills (queries against their warehouse, their CRM workflows)
go in a separate repo that belongs to that job.

## Keeping it growing

The kit improves through one habit: **when a lesson learned at work would hold
at any company, add a company-neutral version to `lessons/`.** The dream check
lists candidates each time it runs. Write the lesson without the employer's
examples, add its line to `lessons/MEMORY.seed.md`, commit (the guard checks
it), push.

## Leaving a company

- Promote any last general lessons into `lessons/`, then push.
- Don't take memory folders, account notes, reviewer profiles, data route
  notes or company skills. Those are the employer's.
- Remove the kit's cron line and hooks from the work machine if it's being
  handed back (`crontab -e`; the hooks are in `~/.claude/settings.json`).

## Requirements

macOS (the scripts use `~/Library/Logs` and macOS paths for the desktop app's
session index), zsh, python3, jq (ships with macOS 15+), git. On Linux the
scripts run with small path changes.
