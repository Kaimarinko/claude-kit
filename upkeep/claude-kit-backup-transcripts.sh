#!/bin/zsh
# claude-kit-backup-transcripts.sh: snapshot Claude Code session transcripts,
# memory folders (they live under ~/.claude/projects) and the desktop session index.
# Hardlinked snapshots (rsync --link-dest): each run only stores new/changed
# files, so a daily snapshot costs ~nothing after the first.
# Restore = copy a dated dir straight back over ~/.claude/projects.
# Run daily from cron; check the log for one OK line per day.
#
# Why this exists: Claude Code deletes transcripts after cleanupPeriodDays
# (default 30) and memory is machine-local. Set cleanupPeriodDays high in
# ~/.claude/settings.json AND keep this running.

LOG="$HOME/Library/Logs/claude-kit-transcript-backup.log"
DEST="${CLAUDE_KIT_BACKUP_DIR:-$HOME/claude-transcript-backups}/snapshots"
LOCK="${TMPDIR:-/tmp}/claude-kit-backup-transcripts.lock"
KEEP=30

SRC_PROJECTS="$HOME/.claude/projects"
SRC_INDEX="$HOME/Library/Application Support/Claude/claude-code-sessions"
SRC_SETTINGS="$HOME/.claude/settings.json"
/bin/mkdir -p "${LOG:h}" 2>/dev/null

log() { echo "[$(/bin/date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG" }

# cron/launchd starts jobs with a 256 open-file soft limit. Apple's openrsync
# holds a descriptor per --link-dest directory it walks, so with ~2k project
# dirs it died with "Too many open files" on every run for over three months
# without anyone noticing, and never reached memory/. Raise the soft limit.
ulimit -n 65536 2>/dev/null || ulimit -n 10240 2>/dev/null || log "WARN: could not raise open-file limit ($(ulimit -n))"

# Don't overlap with a still-running snapshot
if /bin/mkdir "$LOCK" 2>/dev/null; then
  trap '/bin/rmdir "$LOCK" 2>/dev/null' EXIT INT TERM
else
  log "SKIP: another run holds the lock ($LOCK)"
  exit 0
fi

# List existing snapshot dirs, newest last. find (not a glob) so an empty
# backup dir isn't a zsh "no matches found" error.
list_snaps() { /usr/bin/find "$DEST" -maxdepth 1 -type d -name '20*' 2>/dev/null | /usr/bin/sort }

STAMP=$(/bin/date '+%Y-%m-%d')
SNAP="$DEST/$STAMP"
# Never link against the snapshot we're about to write (re-run on the same day)
PREV=$(list_snaps | /usr/bin/grep -v "^${SNAP}\$" | /usr/bin/tail -1)
[ -n "$PREV" ] && PREV="$PREV/"

/bin/mkdir -p "$SNAP" || { log "FAIL: cannot create $SNAP"; exit 1; }

[ -d "$SRC_PROJECTS" ] || { log "FAIL: source missing: $SRC_PROJECTS"; exit 1; }

sync_one() {  # $1=source dir  $2=name inside snapshot
  local src=$1 name=$2 linkopt=()
  [ -n "$PREV" ] && [ -d "${PREV}${name}" ] && linkopt=(--link-dest "${PREV}${name}")
  /usr/bin/rsync -a --delete $linkopt "$src/" "$SNAP/$name/" >> "$LOG" 2>&1
  return $?
}

rc=0
sync_one "$SRC_PROJECTS" projects || { rc=1; log "ERROR: rsync failed for projects"; }
if [ -d "$SRC_INDEX" ]; then
  sync_one "$SRC_INDEX" session-index || { rc=1; log "ERROR: rsync failed for session-index"; }
else
  log "WARN: session index not found at $SRC_INDEX"
fi
[ -f "$SRC_SETTINGS" ] && /bin/cp "$SRC_SETTINGS" "$SNAP/settings.json" 2>/dev/null

# Point 'latest' at this snapshot
/bin/ln -sfn "$SNAP" "$DEST/latest"

# Retention: keep the most recent $KEEP snapshots
COUNT=$(list_snaps | /usr/bin/wc -l | /usr/bin/tr -d ' ')
if [ "$COUNT" -gt "$KEEP" ]; then
  list_snaps | /usr/bin/head -n $((COUNT - KEEP)) | while read -r old; do
    /bin/rm -rf "$old" && log "pruned old snapshot: $(basename "$old")"
  done
fi

TRANSCRIPTS=$(/usr/bin/find "$SNAP/projects" -name '*.jsonl' 2>/dev/null | /usr/bin/wc -l | /usr/bin/tr -d ' ')
SIZE=$(/usr/bin/du -sh "$DEST" 2>/dev/null | /usr/bin/cut -f1)
if [ $rc -eq 0 ]; then
  log "OK: $STAMP — $TRANSCRIPTS transcripts, $COUNT snapshots, $SIZE total"
else
  log "COMPLETED WITH ERRORS: $STAMP — see rsync output above"
fi

# Keep the log from growing without bound
if [ -f "$LOG" ] && [ "$(/usr/bin/stat -f%z "$LOG")" -gt 2000000 ]; then
  /usr/bin/tail -n 500 "$LOG" > "$LOG.tmp" && /bin/mv "$LOG.tmp" "$LOG"
fi

exit $rc
