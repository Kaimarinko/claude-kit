---
name: feedback_skills_repo_branch_trap
description: "A skills repo symlinked into ~/.claude/skills runs whatever branch the clone has checked out; after pushing a skill branch, switch the clone back to main"
metadata:
  type: feedback
---

When skills are symlinked into `~/.claude/skills/` from a git clone, the clone's checked-out branch IS the installed version of every skill in it. Leave the clone on a feature branch after opening a PR and every symlinked skill silently runs that branch, not main; `git pull origin main` then fails with divergent branches.

**Why:** a shared skills clone was left on a publish branch for weeks. Every skill from that repo ran the branch version, including unmerged changes, and the scheduled update job's pull kept failing. It happened twice with the same branch before the PR merged.

**How to apply:** after pushing a skill branch, check out main again in that clone. A scheduled repo-update job should switch back to main and say so when it finds a non-main branch. When a skill seems to run outdated or unexpected logic, check which branch its clone is on before debugging the skill.
