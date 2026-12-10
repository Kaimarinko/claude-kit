#!/bin/bash
# claude-kit installer. Safe to re-run: it never overwrites your CLAUDE.md,
# voice profile or memories, and skips hooks / cron jobs that already exist
# (including equivalents installed some other way).
#
# Usage:
#   ./install.sh                      interactive
#   ./install.sh -y --owner "Sam Lee" --role "Customer Success Manager" \
#       --company "Acme" --work-folder ~/Work/Claude [--no-cron]
#
# Everything is relative to $HOME, so HOME=/tmp/fakehome ./install.sh -y ...
# tests it without touching your real setup (add --no-cron: crontab is global).
set -euo pipefail

KIT_DIR=$(cd "$(dirname "$0")" && pwd)
CFG_DIR="$HOME/.config/claude-kit"
CFG="$CFG_DIR/config"
YES=0; NO_CRON=0
OWNER_NAME=""; ROLE=""; COMPANY=""; WORK_FOLDER=""

while [ $# -gt 0 ]; do
  case "$1" in
    -y|--yes) YES=1 ;;
    --no-cron) NO_CRON=1 ;;
    --owner) OWNER_NAME="$2"; shift ;;
    --role) ROLE="$2"; shift ;;
    --company) COMPANY="$2"; shift ;;
    --work-folder) WORK_FOLDER="$2"; shift ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

say()  { printf '  %s\n' "$*"; }
step() { printf '\n== %s\n' "$*"; }
command -v python3 >/dev/null || { echo "python3 is required" >&2; exit 1; }

# ---------------------------------------------------------------- 1. config
step "Config ($CFG)"
mkdir -p "$CFG_DIR"
if [ -f "$CFG" ]; then
  # shellcheck disable=SC1090
  . "$CFG"
fi
ask() {  # var prompt default
  local var=$1 prompt=$2 def=$3 cur
  cur=$(eval "printf '%s' \"\${$var:-}\"")
  if [ -z "$cur" ]; then
    if [ $YES -eq 1 ]; then cur=$def
    else read -r -p "  $prompt [$def]: " cur; cur=${cur:-$def}; fi
  fi
  eval "$var=\$cur"
}
ask OWNER_NAME "Your name" "$(id -F 2>/dev/null || whoami)"
ask ROLE "Your role" "Customer Success Manager"
ask COMPANY "Current company" "my company"
ask WORK_FOLDER "Working folder Claude runs in" "$HOME/Claude"
WORK_FOLDER=${WORK_FOLDER/#\~/$HOME}
cat > "$CFG" <<EOF
OWNER_NAME="$OWNER_NAME"
ROLE="$ROLE"
COMPANY="$COMPANY"
WORK_FOLDER="$WORK_FOLDER"
KIT_DIR="$KIT_DIR"
EOF
say "owner=$OWNER_NAME | company=$COMPANY | work folder=$WORK_FOLDER"
mkdir -p "$WORK_FOLDER"

# ---------------------------------------------------------------- 2. scripts
step "Scripts (~/.local/bin, symlinked so git pull updates them)"
mkdir -p "$HOME/.local/bin" "$HOME/.claude/hooks" "$HOME/.claude/skills"
link() {  # target linkpath
  if [ -L "$2" ] || [ ! -e "$2" ]; then ln -sfn "$1" "$2"; say "linked $2"
  else say "SKIP $2 exists and is not a symlink"; fi
}
link "$KIT_DIR/upkeep/claude-kit-check-memory-index.sh" "$HOME/.local/bin/claude-kit-check-memory-index.sh"
link "$KIT_DIR/upkeep/claude-kit-backup-transcripts.sh" "$HOME/.local/bin/claude-kit-backup-transcripts.sh"
link "$KIT_DIR/upkeep/claude-kit-inventory.py" "$HOME/.local/bin/claude-kit-inventory"
link "$KIT_DIR/upkeep/claude-kit-apply.py" "$HOME/.local/bin/claude-kit-apply"
link "$KIT_DIR/voice/load-voice-profile.sh" "$HOME/.claude/hooks/claude-kit-load-voice-profile.sh"

# ---------------------------------------------------------------- 3. skills
step "Skills (~/.claude/skills)"
for d in "$KIT_DIR"/skills/*/; do
  name=$(basename "$d")
  link "${d%/}" "$HOME/.claude/skills/$name"
done

# ---------------------------------------------------------------- 4. voice
step "Voice profile"
if [ -f "$HOME/.claude/voice-profile.md" ]; then
  say "kept existing ~/.claude/voice-profile.md"
else
  cp "$KIT_DIR/voice/voice-profile.md" "$HOME/.claude/voice-profile.md"
  say "copied the portable profile; refresh its examples with /create-voice-profile once you have writing from this role"
fi

# ---------------------------------------------------------------- 5. settings
step "Hooks and retention (~/.claude/settings.json)"
python3 -I - "$HOME" <<'PY'
import json, os, sys
home = sys.argv[1]
path = os.path.join(home, ".claude", "settings.json")
s = json.load(open(path)) if os.path.exists(path) else {}
hooks = s.setdefault("hooks", {})

def has(event, needles):
    for group in hooks.get(event, []):
        for h in group.get("hooks", []):
            if any(n in h.get("command", "") for n in needles):
                return True
    return False

def add(event, cmd, msg, timeout):
    hooks.setdefault(event, []).append(
        {"hooks": [{"type": "command", "command": cmd, "timeout": timeout, "statusMessage": msg}]})

changed = []
if not has("SessionStart", ["check-memory-index"]):
    add("SessionStart", f"{home}/.local/bin/claude-kit-check-memory-index.sh", "Checking memory index...", 10)
    changed.append("SessionStart memory index check")
if not has("UserPromptSubmit", ["load-voice-profile"]):
    add("UserPromptSubmit", "~/.claude/hooks/claude-kit-load-voice-profile.sh", "Loading voice profile...", 10)
    changed.append("UserPromptSubmit voice profile loader")
if "cleanupPeriodDays" not in s:
    s["cleanupPeriodDays"] = 3650
    changed.append("cleanupPeriodDays=3650 (keep transcripts ~10 years)")
os.makedirs(os.path.dirname(path), exist_ok=True)
json.dump(s, open(path, "w"), indent=2)
print("  " + ("added: " + "; ".join(changed) if changed else "nothing to add (equivalents already present)"))
PY

# ---------------------------------------------------------------- 6. CLAUDE.md
step "Operating rules (~/.claude/CLAUDE.md)"
rendered=$(OWNER_NAME="$OWNER_NAME" ROLE="$ROLE" COMPANY="$COMPANY" WORK_FOLDER="$WORK_FOLDER" KIT_DIR="$KIT_DIR" \
  python3 -I - "$KIT_DIR/templates/CLAUDE.md" <<'PY'
import os, sys
t = open(sys.argv[1]).read()
vals = {k: os.environ[k] for k in ("OWNER_NAME", "ROLE", "COMPANY", "WORK_FOLDER", "KIT_DIR")}
vals["OWNER_NAME"] = vals["OWNER_NAME"].split()[0] if vals["OWNER_NAME"] else "the user"
vals["WORK_SUMMARY"] = ""
vals["ID_WARNING"] = ("Ids from different levels (account, site, billing entity) are not "
                      "interchangeable. State which one is in scope.")
for k, v in vals.items():
    t = t.replace("{{%s}}" % k, v)
t = "\n".join(line.rstrip() for line in t.split("\n"))
sys.stdout.write(t)
PY
)
if [ -f "$HOME/.claude/CLAUDE.md" ]; then
  printf '%s\n' "$rendered" > "$HOME/.claude/CLAUDE.md.claude-kit"
  say "kept your existing CLAUDE.md; the kit version is at ~/.claude/CLAUDE.md.claude-kit to merge by hand"
else
  printf '%s\n' "$rendered" > "$HOME/.claude/CLAUDE.md"
  say "wrote ~/.claude/CLAUDE.md (add a one-line summary of your work under the first line)"
fi

# ---------------------------------------------------------------- 7. memory
key=$(printf '%s' "$WORK_FOLDER" | sed 's/[^A-Za-z0-9]/-/g')
MEM="$HOME/.claude/projects/$key/memory"
step "Starter memories ($MEM)"
mkdir -p "$MEM"
[ -f "$MEM/MEMORY.md" ] || printf '# Memory Index\n\n' > "$MEM/MEMORY.md"
added=0
for f in "$KIT_DIR"/lessons/feedback_*.md; do
  b=$(basename "$f")
  [ -f "$MEM/$b" ] || { cp "$f" "$MEM/$b"; added=$((added+1)); }
  if ! grep -qF "($b)" "$MEM/MEMORY.md"; then
    grep -F "($b)" "$KIT_DIR/lessons/MEMORY.seed.md" >> "$MEM/MEMORY.md"
  fi
done
say "$added lesson(s) added; existing ones left alone"

# ---------------------------------------------------------------- 8. backup cron
step "Daily transcript + memory backup (cron)"
if [ $NO_CRON -eq 1 ]; then
  say "skipped (--no-cron)"
else
  current=$(crontab -l 2>/dev/null || true)
  if printf '%s' "$current" | grep -Eq 'backup-claude-transcripts|claude-kit-backup-transcripts'; then
    say "a transcript backup job already exists; left it"
  else
    { printf '%s\n' "$current"; echo "0 10 * * * $HOME/.local/bin/claude-kit-backup-transcripts.sh"; } | sed '/^$/d' | crontab -
    say "added: daily 10:00, log ~/Library/Logs/claude-kit-transcript-backup.log"
  fi
fi

# ---------------------------------------------------------------- 9. guard
step "Company-term guard"
if [ -d "$KIT_DIR/.git" ]; then
  cp "$KIT_DIR/guard/pre-commit" "$KIT_DIR/.git/hooks/pre-commit"; chmod +x "$KIT_DIR/.git/hooks/pre-commit"
  say "pre-commit hook installed in the kit repo"
fi
if [ -f "$CFG_DIR/blocked-terms.txt" ]; then
  say "blocklist present: $CFG_DIR/blocked-terms.txt"
else
  cp "$KIT_DIR/guard/blocked-terms.example.txt" "$CFG_DIR/blocked-terms.txt"
  say "ACTION: fill $CFG_DIR/blocked-terms.txt with $COMPANY's name, customers, colleagues and internal system names"
fi

# ---------------------------------------------------------------- 10. check
step "Check"
out=$("$KIT_DIR/upkeep/claude-kit-check-memory-index.sh" --plain "$MEM" </dev/null)
if [ -z "$out" ]; then say "memory index clean"; else printf '%s\n' "$out"; fi
echo
echo "Done. Start a new Claude Code session in $WORK_FOLDER to pick everything up."
