---
name: feedback_drafts_in_session_not_email
description: "\"Draft a reply\" means text in the session for review; only create a draft in the email client when it is explicitly named"
metadata:
  type: feedback
---

"Create a draft reply" means write the draft in the Claude session for the owner to review and paste, not a draft saved in Gmail/Outlook through a connector. Only save it to the email client when that's explicitly asked for.

**Why:** a reply was once saved straight into the mailbox and the owner corrected it: "draft in session". Drafts in the client are easy to send by accident and hard to iterate on.

**How to apply:** put the draft text in the reply, built from the full voice profile ([[feedback_always_use_voice_profile]]). Offer the email-client draft as a follow-up, not a default.
