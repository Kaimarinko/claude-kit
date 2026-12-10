---
name: create-voice-profile
description: Creates or updates a user's voice profile — a markdown file at ~/.claude/voice-profile.md describing how they write, used by other skills to generate personalised written communications (emails, Slack messages, follow-ups, drafted replies) in the user's voice. Walks the user through self-description, sample collection, pattern synthesis, and validation. Use when someone says "/create-voice-profile", "create my voice profile", "set up my voice profile", "update my voice profile", "refresh my voice profile", "build a voice profile", "add to my snippet library", "update my anti-patterns", or any request to build, refresh, or edit their writing voice profile. This skill is the only entry point for managing the voice-profile.md file.
---

# Create Voice Profile

Builds a structured `voice-profile.md` file capturing the user's writing voice, used by other skills (or invoked directly in chat) to generate personalised communications that sound like the user.

**Default save location:** `~/.claude/voice-profile.md`. After saving in Create or Refresh mode, prompt for an additional copy location. Section update mode skips the copy prompt unless the user asks.

This skill is the single entry point for **Create**, **Refresh**, and **Section update** modes — detect intent at runtime.

---

## Mode detection

Before starting, check whether `~/.claude/voice-profile.md` exists.

**If file does NOT exist:** Create mode — proceed to "Create mode flow".

**If file EXISTS:** Read it. Note the `last_updated` field in the frontmatter.

Determine mode:
- User says "create" / "start over" / "rebuild" → confirm overwrite, then Create mode.
- User says "refresh" / "update with new samples" / "add new samples" → Refresh mode.
- User names a specific section ("update my snippet library", "add to my anti-patterns") → Section update mode.
- User says nothing specific → ask:

  > "You have an existing voice profile (last updated [date]). Do you want to: (a) refresh with new samples, (b) update a specific section, or (c) start over from scratch?"

### Age check

If file exists and `last_updated` is older than 3 months from today's date, surface this *regardless of mode*:

> "Heads up — your voice profile was last updated [N months] ago. Voice can drift over time, especially with new role/audience exposure. Consider running a Refresh while we're here."

Don't force a refresh — just flag it.

---

## Create mode flow

Use TodoWrite (load via ToolSearch if needed) to track these 15 steps. Mark each completed as you go.

### Step 1 — Identity & writing context

Ask in one batch:

> "Quick basics to set up your profile:
>
> 1. **Your full name** — saved in the profile's frontmatter (`owner` field).
> 2. **The name you typically sign off with** — e.g. 'Sam' if you sign emails 'Cheers, Sam'. Used to keep your name in calibration examples after sanitisation, and in 'What makes this sound like [name]' annotations.
> 3. **Your role and company, and your writing mix** — what types of content, in roughly what proportions. Be specific about two things:
>    - **TO vs FOR customers** — if you write 'customer-facing' content, is that direct communications **TO** customers (emails, support replies, chat) or content **FOR** customers (documentation, help articles, training materials)? These are different voices and the profile treats them separately.
>    - **Conversational vs instructional/technical** — flag any contexts that are intentionally instructional or technical (how-to guides, runbooks, training scripts, RFCs). They have a different register than conversational writing and need their own handling.
>
>    Example: *'CSM at a SaaS company — direct customer emails (60% — TO customers), internal Slack (25%), help articles (10% — FOR customers, instructional), occasional PRDs (5% — instructional).'*
>
> 4. **Do you use AI assistance** (Claude, ChatGPT, Copilot, Grammarly) in your writing? If yes, **for what types of content?** AI assistance is normal — no judgment — but for any AI-assisted contexts I'll need pre-AI samples or fresh self-written ones in the next step, not your AI-assisted output (it would taint the profile)."

Capture:
- **Full name** → goes in frontmatter `owner` field at save time (Step 15).
- **Sign-off / preferred first name** → preserved during sanitisation in Step 9 and used in annotation headers throughout.
- **Role + writing mix + register breakdown (TO/FOR + conversational/instructional)** → used to weight the audience dial table in Step 8, drive gap detection in Step 6, and shape calibration example selection in Step 9.
- **AI workflow context** → adapts the sample collection guidance in Step 4 (see below).

If the user provides only a first name, ask once for a last name. If they decline, save with first name only and note it in the frontmatter as `owner: [First name]`.

### Step 2 — Self-description with example

Ask:

> "Describe your voice in 2–3 sentences as if telling a new colleague how to write like you. Don't overthink it — your samples will fill in what you miss.
>
> Example: *'I'm warm but efficient — I get to the point but never sound clinical. With customers I lean polished without being stiff, with the team I'm casual and use a lot of "happy to" and "quick one". I never use corporate phrases like "circle back" or "touch base".'*"

Store the response — it'll be cross-checked against samples in Step 11.

### Step 3 — Direct elicitation

Ask in one batch:

> "Quick-fire — these surface things samples often miss:
>
> 1. Words/phrases you actively avoid?
> 2. Words/phrases you reach for repeatedly?
> 3. Default greeting and sign-off in customer emails?
> 4. Emoji policy — never, internal-only, or sprinkled freely?
> 5. Pet peeves about how others write that you'd never want in your drafts?"

Capture answers. They feed into Vocabulary, Structural Patterns, and Anti-Patterns sections.

### Step 4 — Sample collection (with LLM-tainting warning)

State the warning **first, before** asking for samples. Be blunt:

> "**Important — read before pasting:**
>
> Every sample you submit must be 100% written by **you**, not by AI. AI-generated content has its own distinctive voice and will **taint your profile**, making future drafts sound like a generic AI rather than you. If you're unsure whether a sample qualifies, leave it out. We'd rather have 4 clean samples than 8 contaminated ones."

**If the user flagged AI assistance for any contexts in Step 1**, add this guidance before asking for samples:

> "You mentioned AI assistance for [list contexts from Step 1 verbatim]. For those specifically, you have two options — pick whichever is easier:
>
> 1. **Pre-AI samples** — older emails, Slack messages, or docs from before you started using AI heavily. Most people have years of pre-AI material in their archives.
> 2. **Fresh self-written mocks** — write 2–3 sentences per AI-assisted context yourself (no AI help). E.g. a quick mock of 'pushing back to a teammate on Slack' — short is fine, just enough to capture voice patterns.
>
> Mix real samples and fresh mocks as needed. For contexts where you don't use AI, paste real samples normally."

Then ask for samples (this prompt fires regardless of AI workflow):

> "Now — give me 4–8 examples total, separated by `---`. Mix them up across all your writing types (including any instructional/technical content you flagged in Step 1). **Try to include at least one difficult or sensitive message** (delivering bad news, pushing back, saying no) and **at least one internal message** (peer or leadership). Don't label them — I'll infer."

Wait for samples.

### Step 5 — Inferred matrix verification

For each sample, infer:
- Type (email / Slack / doc / channel post / etc.)
- Audience (external Enterprise / external Mid-Market / internal peer / internal leadership / etc.)
- Tone read (warm-formal / casual-direct / diplomatic / etc.)
- Confidence (high / medium / low)

Present as a markdown table:

```
| # | Inferred type | Audience | Tone read | Confidence |
|---|---------------|----------|-----------|------------|
| 1 | Post-meeting follow-up | External Enterprise customer | Warm, professional | High |
| 2 | Slack to teammate | Internal peer | Casual, direct | High |
| 3 | Difficult news email | External, senior contact | Diplomatic, careful | Medium |
```

For Medium/Low confidence rows, frame as a hypothesis the user must confirm:

> "Sample 3 — I'm reading this as warm-formal, slightly more polished than your other client emails. Was that intentional, or were you actually being unusually buttoned-up here?"

Don't accept silent agreement on Medium/Low confidence rows. Push for confirmation.

### Step 6 — Gap detection

Compare the verified matrix against the role mix from Step 1. Identify missing contexts. Examples:
- Role says 30% internal Slack but no internal samples submitted
- No difficult/sensitive examples
- No examples to leadership
- Role implies docs/PRDs but none submitted

Surface gaps:

> "I notice I don't have anything from you for [specific context — e.g. 'delivering bad news to a teammate' or 'a message to leadership']. Got one to drop in, or should I skip it?"

Loop until satisfied or user says skip.

### Step 7 — Pattern synthesis

From samples, propose:

1. **Signature moves** — specific phrases or patterns repeated across samples. Quote them with sample numbers as evidence: *"You open difficult emails with 'I hear you on...' — I see that in samples 3 and 7."*
2. **Anti-patterns** — what's notably *absent* (e.g. no "I hope this finds you well", no exclamation marks, no apologetic openers).
3. **Vocabulary preferred/avoided** — combine direct elicitation (Step 3) with sample evidence.

Present:

> "Here's what I'm pulling from your samples:
>
> **Signature moves I see:**
> - [move 1] — evidence in samples [#, #]
> - [move 2] — evidence in samples [#, #]
>
> **Anti-patterns (what's notably absent):**
> - [anti 1]
> - [anti 2]
>
> **Vocabulary:**
> - Preferred: [list]
> - Avoided: [list]
>
> Sound right? Anything off, or anything obvious I missed?"

Iterate based on user feedback before moving on.

### Step 8 — Audience dials

Propose dial values per audience based on samples + role context.

**Scale (use consistently):**
- **Formality** — 1 = very casual (slang, fragments, irreverent), 5 = very formal (corporate, full sentences, no contractions)
- **Warmth** — 1 = clinical/transactional (just facts), 5 = very warm (personal, friendly, expressive)

Present:

```
| Audience | Formality | Warmth | Default length | Notes |
|----------|-----------|--------|----------------|-------|
| External — Enterprise customer | 4/5 | 4/5 | Medium | [pattern observed] |
| External — Mid-Market customer | 3/5 | 5/5 | Medium-short | [pattern observed] |
| External — sensitive / bad news | 4/5 | 3/5 | Short | [pattern observed] |
| Internal — peer (Slack) | 1/5 | 4/5 | Very short | [pattern observed] |
| Internal — leadership | 3/5 | 3/5 | Short-medium | [pattern observed] |
```

Adjust rows based on the user's role mix — don't include audiences they don't actually write to.

Ask:

> "Here's the audience matrix based on what I've seen. Do these dials match how you write to each audience? Adjust anything that's off."

### Step 9 — Calibration example selection

Pick **3 samples** that best represent distinct contexts. Aim for diversity — typically:
1. One warm customer email (post-meeting, follow-up, or success)
2. One difficult/sensitive message (bad news, pushback, decline)
3. One internal message (Slack to peer, or message to leadership)

For each:

**Sanitisation rules:**
- Replace customer/site/company names with `[Customer Contact]`, `[Customer Name]`, `[Site Name]`, `[Group Name]`
- **Keep the user's first name** (it's part of their voice)
- Replace project names, deliverable names, dollar amounts, unique identifiers with `[deliverable]`, `[Q1]`, `[Action 1]`, etc.
- Generic dates ("Thursday", "next week") can stay
- If a sample quotes someone else, keep the quote but replace identifying info
- **Always strip:** phone numbers, email addresses, URLs

**Annotate** each sanitised example with a "What makes this sound like [User Name]" bullet list (4–5 specific observations tying back to signature moves, vocabulary, structural patterns).

Show all 3 to the user:

> "Here are the 3 calibration examples I've picked, sanitised and annotated. Review and let me know:
> - Did sanitisation go too far or not far enough on any?
> - Should I swap any out for a different sample?
> - Are the annotations capturing what makes each sound like you?"

Iterate based on feedback.

### Step 10 — Snippet library extraction

Pull short, reusable phrase patterns from samples. Organise by **intent**, not audience. Common categories:

- Openings — warm follow-up
- Openings — bad news / sensitive
- Pushing back (internal)
- Declining a request (external)
- Closing with momentum
- Acknowledging without overcommitting
- Asking for help internally

Add categories specific to the user's role (e.g. an engineer might have "PR description openings"; a CSM might have "post-SBR follow-ups"; growth might have "experiment announcements").

Present:

> "Here's the snippet library, organised by intent. These are the short patterns drafting skills will reach for. Anything to add, rephrase, or reorganise?"

### Step 11 — Self-description gap check

Compare Step 2 (self-description) against Steps 5–10 (what samples actually showed).

If material mismatch, surface it:

> "Quick gap-check — you described yourself as [X], but samples show [Y]. For example: [specific evidence with sample reference]. Two possibilities:
> - The self-description is right and the samples are exceptions
> - The samples reflect how you actually write, and the self-description was off
>
> Which is it?"

Update relevant profile sections based on the answer. **Don't skip this step** — the mismatch is diagnostic.

### Step 12 — Draft profile shown

Render the full `voice-profile.md` using the template (see "Voice profile template" below). Show inline.

> "Here's your draft voice profile. Read through, then we'll do a test message to validate it actually captures your voice."

### Step 13 — Test message validation

Ask:

> "Pick a context and I'll draft a sample message in your voice using **only this profile** (no other context). You redline anything that doesn't sound right.
>
> Suggestions:
> - Post-meeting follow-up to a Mid-Market customer
> - Pushing back to a teammate on Slack
> - Declining a feature request from a customer
> - Update to leadership about a project
>
> Or pick your own."

User picks. Generate the draft using only the profile. Show it.

> "Mark up anything that doesn't sound right — wrong word, wrong tone, missing your usual move, too long, too short, etc."

Capture redlines.

### Step 14 — Incorporate redlines

Update relevant profile sections based on redlines. Common updates:
- New signature move added
- Snippet library expanded with the user's correction
- Anti-pattern added (the wrong word/phrase you used)
- Audience dial adjusted

Show the diff:

> "Based on your redlines, here's what I'd update in the profile:
>
> - **Add to signature moves:** [item]
> - **Add to snippet library — [intent]:** [item]
> - **Add to anti-patterns:** [item]
>
> OK to apply?"

If user wants another test pass after updates, run Step 13 again with a different context. Otherwise proceed to Save.

### Step 15 — Save

Set `last_updated` in the frontmatter to today's date.

Write the final profile to `~/.claude/voice-profile.md`. If `~/.claude/` doesn't exist, create it first.

After saving, ask about an additional copy. **Don't bury the value of this step** — most users write more in Chat than CLI and need to know they have to actively grab a portable copy if they want to use the profile outside Claude Code:

> "Saved to `~/.claude/voice-profile.md`.
>
> **Heads up:** that location is only reachable from Claude Code on this machine. If you also use Claude Chat (claude.ai) or Cowork, they can't see `~/.claude/` — for those surfaces you'll want a local copy you can paste into the conversation or upload as a file attachment. Most people pick:
> - `~/Desktop` — quick to grab when you need it
> - A synced folder like `~/Dropbox`, `~/iCloud`, or `~/Google Drive` — accessible across devices and web sessions
>
> Want me to drop a copy somewhere? Give me a path (directory or full filename), or say 'no' to skip."

If the user provides a path, resolve it as follows:
- **If the path is an existing directory** (e.g. `~/Desktop`, `~/Downloads`, `~/Dropbox/Work`), save the file as `voice-profile.md` inside it (final path: `~/Desktop/voice-profile.md`).
- **If the path includes a filename ending in `.md`** (e.g. `~/Desktop/my-voice-profile.md`), use exactly that path.
- **If the path is ambiguous** — doesn't exist as a directory, has no `.md` extension, or could reasonably be either (e.g. `~/Desktop/voice`) — ask the user to confirm: "Should I treat this as a directory and save as `[path]/voice-profile.md`, or use it as the literal filename?"

After copying, confirm the final destination path back to the user.

End the skill:

> "Done. Your profile lives at `~/.claude/voice-profile.md`. Skills that support voice personalisation will reference it from there.
>
> To refresh later, run `/create-voice-profile` again — I'll detect the existing file and offer Refresh mode. Voice can drift, so plan to refresh every 3 months or after any significant role/audience change."

---

## Refresh mode flow

For users who already have a profile and want to update it with new samples.

1. **Read existing profile.** Confirm owner name and `last_updated` date with the user.
2. **Ask what's changed:**

   > "What's changed about how you write since [last_updated date]? New role, new audience type, anything specific you want me to look out for?"

3. **Sample collection.** Same as Create Step 4, including the LLM-tainting warning. Ask for 3–5 new samples.
4. **Inferred matrix verification.** Same as Create Step 5 — for new samples only.
5. **Diff pass.** Compare new samples against the existing profile. Propose specific changes:

   > "Based on these new samples, here's what I'd change:
   >
   > - **Add to signature moves:** [new move with evidence]
   > - **Update audience dial — Mid-Market warmth from 5/5 to 4/5:** [evidence]
   > - **Add to snippet library — closings:** [new snippet]
   > - **Remove from anti-patterns:** [pattern that no longer holds]
   >
   > Each one — yes/no?"

   Apply only the changes the user accepts.

6. **Test message validation (optional).** Ask: "Want to run a test message to validate the updated profile, or skip?" If yes, same as Create Step 13–14.
7. **Save.** Bump `last_updated` to today's date in frontmatter. Save to `~/.claude/voice-profile.md`. Offer additional copy as in Create Step 15.

---

## Section update mode flow

For targeted updates to a single section.

1. **Read existing profile.**
2. **Confirm section.** Ask which section the user wants to update if not already specified:
   - Snippet library
   - Anti-patterns
   - Vocabulary (preferred or avoided)
   - Audience dials
   - Signature moves
   - Calibration examples (less common — usually requires new samples; suggest Refresh mode instead)

3. **Targeted prompt** for that section only:
   - **Snippet library:** "What new snippets, organised by intent? Format: 'Intent: [snippet]'"
   - **Anti-patterns:** "What new patterns to flag as 'don't do this'?"
   - **Vocabulary:** "Words/phrases to add to preferred or avoided?"
   - **Audience dials:** "Which audience, and what's changing? (Formality, warmth, length, notes)"
   - **Signature moves:** "What new moves? Quote a recent example if you have one."

4. **Apply update.** Show the diff:

   > "Adding to [section]:
   > - [item 1]
   > - [item 2]
   >
   > OK to apply?"

5. **Save.** Bump `last_updated`. No need to offer additional copy unless user asks.

---

## Voice profile template

This is the structure of the saved file. Fill all sections during Create mode. Refresh and Section update modes preserve unchanged sections.

```markdown
---
name: Voice Profile
owner: [User First and Last Name]
role: [Role / Team]
context: [Company]
last_updated: YYYY-MM-DD
---

# Voice Profile — [User Name]

## Summary

[3–4 sentences capturing the user's voice in plain English. The elevator pitch — what this person sounds like.]

## Audience Dials

| Audience | Formality | Warmth | Default length | Notes |
|----------|-----------|--------|----------------|-------|
| [Audience 1] | X/5 | X/5 | [length] | [notes] |
| [Audience 2] | X/5 | X/5 | [length] | [notes] |

Scale: Formality 1 = very casual, 5 = very formal. Warmth 1 = clinical, 5 = very warm.

## Vocabulary

### Preferred
- "[phrase]"
- "[phrase]"

### Avoided
- "[phrase]"
- "[phrase]"

## Structural Patterns

### Openings
- **[Context]:** "[opener]"
- **[Context]:** "[opener]"

### Closings
- **[Context]:** "[closer]"
- **[Context]:** "[closer]"

### Sentence rhythm
- [observation]
- [observation]

## Signature Moves

- [Move with quoted phrase or pattern]
- [Move with quoted phrase or pattern]

## Anti-Patterns

- [What NOT to do]
- [What NOT to do]

## Calibration Examples

### Example 1 — [Context label] ([audience])

**Context:** [1–2 sentence setup]

> [Sanitised sample]

**What makes this sound like [User Name]:**
- [observation]
- [observation]
- [observation]
- [observation]

### Example 2 — [Context label] ([audience])

**Context:** [1–2 sentence setup]

> [Sanitised sample]

**What makes this sound like [User Name]:**
- [observation]
- [observation]
- [observation]
- [observation]

### Example 3 — [Context label] ([audience])

**Context:** [1–2 sentence setup]

> [Sanitised sample]

**What makes this sound like [User Name]:**
- [observation]
- [observation]
- [observation]
- [observation]

## Snippet Library

Short, reusable patterns by intent. Drafting skills should pull from here when composing.

### Openings — warm follow-up
- "[snippet]"
- "[snippet]"

### Openings — bad news / sensitive
- "[snippet]"
- "[snippet]"

### Pushing back (internal)
- "[snippet]"
- "[snippet]"

### Closing with momentum
- "[snippet]"
- "[snippet]"

### Acknowledging without overcommitting
- "[snippet]"
- "[snippet]"

[Add more intent categories specific to the user's role.]
```

---

## Sanitisation rules (reference)

When preparing calibration examples or quoting from samples in the profile:

- **Names of people other than the user:** Replace with `[Customer Contact]`, `[Teammate Name]`, etc.
- **User's first name:** Keep — it's part of their voice (sign-offs, etc.).
- **Company / site / group names:** Replace with `[Customer Name]`, `[Site Name]`, `[Group Name]`.
- **Project / deliverable names:** Replace with `[deliverable]`, `[project]` unless generic.
- **Numbers (dollar amounts, KPIs, dates that uniquely identify):** Replace with `[Q1]`, `[N]`, `[amount]`.
- **Generic dates** like "Thursday", "next week", "this quarter": Keep.
- **Always strip:** phone numbers, email addresses, URLs, account IDs.

---

## What NOT to persist

The voice profile file is the ONLY artefact this skill produces. Do not:
- Save raw sample content to memory
- Save sanitisation decisions to memory
- Save user role/details to memory beyond what's in the profile file itself
- Add hooks, settings.json entries, or self-trigger directives
- Add references to this profile from CLAUDE.md or other config

The profile is a passive resource. Other skills are responsible for their own loading logic when they want to use it.

---

## Edge cases

- **LLM-tainted samples after the fact.** If during Step 5 (matrix verification) a sample reads notably different from the others in tone (overly polished, generic professional voice, lots of hedging that doesn't appear elsewhere), gently flag it: *"Sample 4 reads quite differently from your others — more polished and a bit more generic. Did this one have any AI assistance, even partial?"* Drop the sample if confirmed.
- **Single-voice trap.** If all samples are the same register, prompt explicitly for the missing register before pattern synthesis: *"All your samples are external customer emails. To capture your full voice, I need at least one internal/casual sample. Got one?"*
- **Conflicting samples.** If two samples in the same audience contradict each other, surface it: *"These both look like internal Slack but the tone is quite different — was one of them in a tense moment, or do you switch deliberately?"*
- **Empty or corrupt existing file.** If `~/.claude/voice-profile.md` exists but is empty/corrupt, treat as Create mode with a warning: *"I found an existing voice profile but it looks empty/corrupt. I'll create a fresh one — OK?"*
- **User pastes samples without warning being seen.** If user starts pasting samples before Step 4's warning, pause and deliver the warning before processing.
