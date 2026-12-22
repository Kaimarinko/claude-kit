---
name: feedback_always_use_voice_profile
description: "Every draft in the owner's voice is built from the FULL voice profile at ~/.claude/voice-profile.md and hard-checked against its anti-patterns"
metadata:
  type: feedback
---

For ANY communication drafted in the owner's voice (email, chat message, follow-up, reply, CRM note, PR review comment), load and apply `~/.claude/voice-profile.md` **in its entirety**. Pick the audience register from the Audience Dials, then conform to Vocabulary, Structural Patterns, Signature Moves, Anti-Patterns and the Snippet Library, not just the summary.

**Why:** a first draft that "read directionally right" still broke the profile's literal rules: an em dash (the cardinal AI tell), a missing trailing period on the sign-off, and a phrase the owner never uses. Approximating the voice from the summary isn't enough, and partial or offset reads of the file produce unusable drafts.

**How to apply:** read the whole profile before drafting (the UserPromptSubmit hook gives a reminder on comms-shaped prompts; if it didn't fire, read it anyway). Hard-check the draft against every Anti-Pattern before returning it. Pull openers, closers and transitions from the Snippet Library instead of inventing them. Deliberate quirks listed in the profile (lowercase "i'll" in casual registers, for example) are the voice, not typos. If no profile exists yet, the create-voice-profile skill builds one. Related: [[feedback_drafts_in_session_not_email]].
