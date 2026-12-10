#!/bin/zsh
# claude-kit-check-memory-index.sh: lint for Claude Code's per-project memory folder.
#
# Runs as a SessionStart hook (reads {"cwd": ...} on stdin and derives the
# memory folder from it) or by hand with the folder as an argument.
#
# Checks, in order:
#   1. dangling   MEMORY.md index line whose (file.md) target does not exist
#   2. unindexed  *.md file in the folder with no index line in MEMORY.md
#   3. misnamed   index target that breaks the underscored-lowercase rule
#   4. stale-link [[name]] in any memory body with no name.md beside it
#   5. bad-name   frontmatter name: differs from the filename stem (Claude
#                 resolves [[links]] by name:, people write links with the
#                 filename, so the two must match)
#   6. no-desc / no-type  frontmatter missing description: or type:
#
# Silent (no output, exit 0) when everything is clean. When something is off
# it prints hook JSON: systemMessage for the user, additionalContext for the model.
# Pass --plain for human-readable text instead. Findings are also appended to
# the log below. Never exits non-zero: a lint must not block a session.
#
# Usage:
#   claude-kit-check-memory-index.sh                   # hook mode, stdin JSON
#   claude-kit-check-memory-index.sh [--plain] <dir>   # manual
#
# Needs jq (ships with macOS 15+; otherwise brew install jq).

set -u
setopt null_glob

LOG="$HOME/Library/Logs/claude-kit-check-memory-index.log"
PROJECTS="$HOME/.claude/projects"
JQ=$(command -v jq || echo /usr/bin/jq)
/bin/mkdir -p "${LOG:h}" 2>/dev/null

plain=0
dir=""
for arg in "$@"; do
  case "$arg" in
    --plain) plain=1 ;;
    *) dir="$arg" ;;
  esac
done

if [ -z "$dir" ]; then
  cwd=""
  if [ ! -t 0 ]; then
    cwd=$(cat | "$JQ" -r '.cwd // empty' 2>/dev/null)
  fi
  [ -n "$cwd" ] || cwd="$PWD"
  # Claude Code keys the project folder on cwd with every non-alphanumeric
  # character replaced by '-', e.g. /Users/x/Desktop/Claude -> -Users-x-Desktop-Claude
  key=$(printf '%s' "$cwd" | /usr/bin/sed 's/[^A-Za-z0-9]/-/g')
  dir="$PROJECTS/$key/memory"
fi

index="$dir/MEMORY.md"
[ -f "$index" ] || exit 0
cd "$dir" || exit 0

typeset -a problems

# 1 + 3: every (something.md) link target in the index
for target in $(/usr/bin/grep -o '\]([^)]*\.md)' "$index" | /usr/bin/sed 's/^](//; s/)$//'); do
  [ -f "$target" ] || problems+=("dangling: $target (indexed, file missing)")
  [[ "$target" =~ '^[a-z0-9_]+\.md$' ]] || problems+=("misnamed: $target (index targets must be lowercase_with_underscores.md)")
done

# 2: files with no index line
for f in *.md; do
  [ "$f" = "MEMORY.md" ] && continue
  /usr/bin/grep -qF "($f)" "$index" || problems+=("unindexed: $f (no line in MEMORY.md)")
done

# 4: [[wiki-links]] with no target file
for link in $(/usr/bin/grep -oh '\[\[[^]]*\]\]' *.md 2>/dev/null | /usr/bin/tr -d '[]' | /usr/bin/sort -u); do
  [ -f "$link.md" ] || problems+=("stale-link: [[$link]] (no $link.md)")
done

# 5 + 6: frontmatter name/description/type
for f in *.md; do
  [ "$f" = "MEMORY.md" ] && continue
  fm=$(/usr/bin/awk 'NR==1 && $0!="---"{exit} NR>1 && $0=="---"{exit} NR>1{print}' "$f")
  nm=$(printf '%s\n' "$fm" | /usr/bin/sed -n 's/^name:[[:space:]]*//p' | /usr/bin/head -1)
  [ "$nm" = "${f%.md}" ] || problems+=("bad-name: $f (name: '$nm', expected '${f%.md}')")
  dsc=$(printf '%s\n' "$fm" | /usr/bin/sed -n 's/^description:[[:space:]]*//p' | /usr/bin/head -1 | /usr/bin/tr -d "\"'[:space:]")
  [ -n "$dsc" ] || problems+=("no-desc: $f (missing description:)")
  printf '%s\n' "$fm" | /usr/bin/grep -Eq '^[[:space:]]*type:[[:space:]]*(user|feedback|project|reference)[[:space:]]*$' || problems+=("no-type: $f (missing type: user|feedback|project|reference)")
done

[ ${#problems[@]} -eq 0 ] && exit 0

body=$(printf '%s\n' "${problems[@]}")
count=${#problems[@]}
header="Memory index check: $count problem(s) in $dir"

{
  echo "$(date '+%Y-%m-%d %H:%M:%S') $header"
  printf '  %s\n' "${problems[@]}"
} >> "$LOG" 2>/dev/null

if [ $plain -eq 1 ]; then
  echo "$header"
  printf '  %s\n' "${problems[@]}"
  exit 0
fi

"$JQ" -n --arg msg "$header"$'\n'"$body" \
  --arg ctx "The memory index lint found problems. Fix them before writing any new memory (memory hygiene rules in CLAUDE.md): add missing MEMORY.md lines, remove lines for deleted files, rename to lowercase_with_underscores, fix [[links]], set name: to the filename stem, add missing description:/type:."$'\n'"$body" \
  '{systemMessage: $msg, hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $ctx}}'
exit 0
