# Building or refreshing a reviewer profile

Load when the user asks to build a reviewer profile, or to refresh one.

The profile is evidence-led: every rule traces to dated feedback the reviewer
actually gave on the user's drafts. Expect two or three sessions for a first
build. Ask before reading any channel or meeting record, and keep the raw dumps
and catalogue in the user's working folder (not the kit, not the scratchpad):
`<work folder>/outputs/reviewer-feedback/<reviewer-slug>/`.

## 1. Agree the design with the user

- Who the reviewer is (name, role, their chat user id if known).
- Sources: usually the DM channel between the user and the reviewer, plus 1:1
  meeting notes or transcripts (Granola, Meetings, Gong...).
- Time window: from when they started working together.
- Shape: on-demand review lens, flag + propose + cite rule, no auto-apply.
  Judgment profile, not style profile.

## 2. Dump the raw material

- Chat: read the DM channel in date windows (e.g. quarters), 100 messages a
  page, detailed format, and fetch every thread. Save each window to
  `raw/` with the cursor, so a cut-off run resumes. Dedupe on message timestamp
  across window boundaries.
- Meetings: keyword sweeps of the reviewer+user 1:1s ("draft", "email",
  "reword", "send", "before you send", "change", "tweak").
- Write a `CHECKPOINT.md` as you go: windows done, cursors, files produced.
  Long builds outlive sessions.

Known hazard: agents writing large dumps occasionally get stopped mid-write by
a safety classifier for no content reason. A plain retry from the cursor works.
Don't put "retry in smaller pieces" fallbacks in agent prompts; the auto-mode
classifier refuses those.

## 3. Extract instances

Process the dump in chunks (3 pages each works). An **instance** is a draft the
user shared plus what the reviewer did with it. Record per instance:

```
### <YYYY-MM-DD> <short label>
- Draft (excerpt): "<the line(s) the reviewer touched>"
- Reviewer: "<their words, verbatim>"
- Change made: <before -> after, if visible>
- Verdict: approved as-is / small edits / reworked
- Tags: commitment | no/ask | blame | numbers | confidentiality | commercial | structure | internal | gate | tone
- Source: <channel id + message ts, or meeting id>
```

Approvals with no edits are instances too ("looks great, send it"): they show
what passes, which is half the calibration.

Merge chunk files into one `catalogue.md`, chronological, with a tag count
table at the top. Show the user the catalogue before distilling.

## 4. Distil principles

Write `~/.config/claude-kit/reviewers/<slug>/principles.md` from
`principles-template.md`. Each rule: one imperative sentence, the trigger,
one or two before/after pairs, and dated source links. Merge near-duplicates.
Section 0 (how they review: how many edits, what they never ask for, their
usual verdict wording) comes first and matters most.

## 5. Test the calibration

Take three or four drafts the reviewer actually reviewed (not used as rule
evidence if possible). Run a generic review with no profile, then a review with
the profile, and compare both to what the reviewer really did. Save as
`baseline_vs_reviewer.md`. If the profiled review still over-flags, tighten
section 0. This test is what makes the profile worth having.

## 6. Validate and date it

- Ask the user to sanity-check the rules list with the reviewer (ten minutes).
- Record the evidence end date in the profile header. To refresh: dump from
  that date, extract new instances in the same format, add or adjust rules with
  the new dated evidence, update the date.
