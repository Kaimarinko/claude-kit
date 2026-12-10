---
name: feedback_automation_scripts_location
description: "Cron and automation scripts live in ~/.local/bin (executable, absolute paths), logs in ~/Library/Logs; never loose in ~, /tmp or the Desktop"
metadata:
  type: feedback
---

Personal automation scripts (cron jobs, hooks' helpers) go in `~/.local/bin/<descriptive-name>.sh`, which is on PATH. Logs from scheduled scripts go to `~/Library/Logs/<job-name>.log` (macOS; use `~/.local/state/<job>/` on Linux).

**Why:** one canonical location keeps `crontab -l` readable and every script runnable by name. Scripts scattered in `~`, `/tmp` or the Desktop get lost or deleted.

**How to apply:** executable, shebang line, absolute paths inside (cron has a minimal environment), the crontab entry points at the absolute path. Scheduled jobs fail silently, so every job logs a one-line OK/FAIL per run, and long-running ones should raise `ulimit -n` (cron starts jobs with a 256 open-file limit; rsync with --link-dest blew through it for months unnoticed).
