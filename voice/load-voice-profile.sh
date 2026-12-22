#!/usr/bin/env bash
# claude-kit UserPromptSubmit hook: tell Claude to read ~/.claude/voice-profile.md when the
# user's prompt looks like a request to DRAFT AUDIENCE-FACING PROSE.
# Silent no-op otherwise.
#
# This points at the file instead of injecting it. Claude Code cuts large hook
# output to a 2 KB preview, so an injected profile never arrives whole, and it
# does not work in fragments.
#
# Trigger model: intent verb + noun, where nouns are two tiers.
#   Tier 1 — unambiguously comms. Verb + tier-1 noun is enough.
#   Tier 2 — ambiguous words that dominate data/analysis work ("report",
#            "summary", "update", "notes"). These need an additional audience
#            signal, so "generate a report of recall volumes" stays quiet while
#            "write the monthly update for the team" fires.
set -euo pipefail

profile="$HOME/.claude/voice-profile.md"
[ -f "$profile" ] || exit 0

input=$(cat)
prompt=$(printf '%s' "$input" | jq -r '.prompt // ""' | tr '[:upper:]' '[:lower:]')
[ -n "$prompt" ] || exit 0

# Automated turns (background-task notices, side-session events) are not the
# user asking for prose, but their text can contain "write"/"report"/"message"
# and fire the reminder. Skip them.
case "$prompt" in
  *"<task-notification>"*|*"[system notification"*|*"<side-sessions-event>"*|*"<ci-monitor-event>"*) exit 0 ;;
esac

verbs='creat(e|ing)|draft(ing)?|writ(e|ing|e up| up)|compos(e|ing)|prepar(e|ing)|generat(e|ing)|put together|mak(e|ing)|re-?word|rewrite|reply|respond|polish|tighten|send'

# Tier 1: audience-facing by definition.
nouns_t1='email|e-mail|slack|message|dm|memo|letter|announcement|newsletter|comms|one-?pager|proposal|pitch|follow-?up|thank you|intro|apology'

# Tier 2: real comms artefacts, but also everyday analysis vocabulary.
nouns_t2='summary|update|report|note|notes|brief|response|reply|doc|document|slide|slides|deck|presentation|post|paragraph|blurb|caption|copy|blog'

# Audience signal: evidence a human recipient is on the other end.
# Owner's first name (from ~/.config/claude-kit/config) so "in <name>'s voice" fires too.
owner=""
cfg="$HOME/.config/claude-kit/config"
[ -f "$cfg" ] && owner=$(sed -n 's/^OWNER_NAME=//p' "$cfg" | head -1 | tr -d '"' | tr '[:upper:]' '[:lower:]' | cut -d' ' -f1)
audience='to (the )?(customer|client|account|site|team|group|stakeholder|him|her|them|[a-z]+)|for (the )?(customer|client|account|site|team|group|stakeholder)|slack|teams|email|e-mail|channel|customer|client|stakeholder|send|recipient|in my voice'
[ -n "$owner" ] && audience="$audience|in ${owner}'s voice"

has() { printf '%s' "$prompt" | grep -Eq "\b(${1})\b"; }

fire=0
if has "$verbs"; then
  if has "$nouns_t1"; then
    fire=1
  elif has "$nouns_t2" && has "$audience"; then
    fire=1
  fi
fi

# Explicit override — always honour a direct request for the voice.
override='voice profile|in my voice|my writing voice'
[ -n "$owner" ] && override="$override|in ${owner}'s voice"
if printf '%s' "$prompt" | grep -Eq "$override"; then
  fire=1
fi

[ "$fire" -eq 1 ] || exit 0

jq -n --arg ctx "The user is probably asking you to draft written content for a human audience.
If so, before drafting, read $profile with the Read tool: the whole
file, no offset or limit, unless its full text is already in this conversation.
Match its voice, tone and structure, and check the draft against its
Anti-Patterns before returning it. If this is not a drafting request, ignore this." \
  '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $ctx}}'
exit 0
