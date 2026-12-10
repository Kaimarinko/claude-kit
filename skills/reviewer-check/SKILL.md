---
name: reviewer-check
description: Use when the user wants a draft (email, chat post, reply, CRM note, deck outline) reviewed the way a specific person, usually their manager, would review it before it goes out - "reviewer check", "run this past <name>", "what would <name> change", "<name>-proof this" - or wants to BUILD or refresh that person's reviewer profile from their past feedback. On-demand only. Never drafts from scratch and never applies edits automatically.
---

# Reviewer check

Reviews a draft against the judgment one named reviewer has applied to the
user's drafts, distilled from real feedback into a principles file. The output
is a short list of flags, each with the reviewer's reason and a minimal
rewrite; the user decides what to take.

Profiles live outside this skill so the skill can travel between jobs and the
profiles can't: `~/.config/claude-kit/reviewers/<reviewer-slug>/principles.md`.
A profile is about one person at one company. Never copy one into the kit repo.

## Modes

- **Review** (default): a draft is pasted or pointed at, and a profile exists.
- **Build / refresh**: no profile yet, or the user asks to update it. Load
  `references/building-a-profile.md` and follow it. Building takes a couple of
  sessions; a profile needs about 2 to 3 months of feedback to be worth having.

If several profiles exist and the request doesn't name one, ask which.

## What this is and is not

- A **judgment** review: what the draft commits us to, where fault and credit
  land, what travels outside the room, whether the ask gets the answer it needs.
- **Not a style review.** The user's voice (greeting, warmth, sign-off) is
  governed by `~/.claude/voice-profile.md`. Flags about style get deleted.
- **Not an editor.** It never rewrites the draft wholesale and never applies
  changes. It proposes; the user accepts or rejects line by line.

## Review procedure

1. **Read the profile in full**, section 0 (calibration) first. Calibration
   matters more than any single rule.
2. **Classify the audience**: external customer, internal chat, colleague DM,
   CRM note, deck. Ask only if two readings would change the verdict.
3. **Hard checks first**: walk the draft once against the profile's
   high-exposure sections (commitments, saying no, blame, numbers,
   confidentiality, commercial). Note each line that trips a rule, with its id.
4. **Rank and cap**: 3 to 5 flags for a long draft, 1 or 2 for a short reply.
   Exposure order: commitment > confidentiality > framing of the no or ask >
   blame > numbers > tone. Drop the rest; a good reviewer doesn't list them either.
5. **Structure and tone last**: at most one flag, and only if nothing above
   fired or the draft is long.
6. **Gate check**: if the user's context shows frustration with the recipient,
   or the account is flagged high-stakes in the profile, recommend the reviewer
   sees it before send. Don't skip the review; add the gate on top.
7. **Rewrites**: for each flag, the minimal edit of the user's own sentence, in
   their voice, in the shape the reviewer uses. Rephrase rather than delete.
   Check rewrites against the voice profile's anti-patterns.
8. **Verdict**: send as-is / send with small tidbits / needs a look. "Needs a
   look" is reserved for a commitment we can't keep, a confidentiality
   exposure, blame on a customer or partner, or frustration in the register.

## Output format

```
Verdict: <send as-is | send with small tidbits | needs a look>
[Gate: recommend <reviewer> sees this before send, because <reason>.]

1. "<quoted line from the draft>"
   Rule <id>: <one-line rule>
   <Reviewer>'s reason: "<their words, from the profile's evidence>"
   Try: "<minimal rewrite in the user's voice>"

Passes: <one line on what already matches, so the user knows what to keep>
```

No preamble, no summary of the draft, no general advice.

## The calibration trap

A generic reviewer raises 7 to 9 flags and calls everything "needs rework". A
real manager usually makes 1 to 3 surgical edits and says "otherwise looks
great". Generic reviewers add sign-off requirements, owners and dates on every
action, and delete risky sentences; good reviewers rephrase instead. If a review
produces more than five flags, or any flag is generic risk hygiene the reviewer
has never asked for, it's wrong. Cut it down.
