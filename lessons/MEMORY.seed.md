# Starter memory index (claude-kit lessons)

- [Always use voice profile](feedback_always_use_voice_profile.md) — Every draft in the owner's voice is built from the FULL voice profile at ~/.claude/voice-profile.md and hard-checked against its anti-patterns
- [Audience first artefacts](feedback_audience_first_artefacts.md) — When a brief names the reader and an effort cap, build for that reader and to that cap; defensibility goes in a companion doc, not on the page
- [Attribution vs service filters](feedback_attribution_vs_service_filters.md) — Attribution questions count any outcome in the window (no keyword filter on free-text type fields); service-volume questions filter on the customer's declared naming
- [Capture data route notes](feedback_capture_data_route_notes.md) — Close every multi-turn data investigation with a reference_ route note: grain, join path, trap, validation, provenance. The reusable asset is the table-choice reasoning, not the SQL
- [Automation scripts location](feedback_automation_scripts_location.md) — Cron and automation scripts live in ~/.local/bin (executable, absolute paths), logs in ~/Library/Logs; never loose in ~, /tmp or the Desktop
- [Data skill correctness](feedback_data_skill_correctness.md) — Correctness principles for any skill or analysis producing money or count figures from a warehouse: grain, cross-system joins, verified premises, loud wrongness, failing examples
- [Drafts in session not email](feedback_drafts_in_session_not_email.md) — "Draft a reply" means text in the session for review; only create a draft in the email client when it is explicitly named
- [Light research for refreshes](feedback_light_research_for_refreshes.md) — Refreshing an account page or handover doc gets a light, targeted research pass, not deep-dive scale
- [Numbers computed and verified](feedback_numbers_computed_and_verified.md) — Every number shown to the owner is computed by a query or script (no mental arithmetic), and the final table as written is checked against the output before it is shown
- [Skill maintenance](feedback_skill_maintenance.md) — Heuristics for keeping Claude skills lean and safe to edit: line targets, redundancy checks, progressive disclosure, guardrail preservation, backups, and the $<digit> placeholder trap
- [Work within customer parameters](feedback_work_within_customer_parameters.md) — For customer data asks, filter on what our data shows under the customer's own declared conventions; don't compensate for their configuration errors unless asked, flag the undercount instead
- [Skills repo branch trap](feedback_skills_repo_branch_trap.md) — A skills repo symlinked into ~/.claude/skills runs whatever branch the clone has checked out; switch back to main after pushing a skill branch
- [Unused productivity systems](feedback_unused_productivity_systems.md) — Two working personal task systems went unused; before building a third, find out why the existing list isn't opened
