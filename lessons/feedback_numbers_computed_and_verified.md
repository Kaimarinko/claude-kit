---
name: feedback_numbers_computed_and_verified
description: "Every number shown to the owner is computed by a query or script (no mental arithmetic), and the final table as written is checked against the output before it is shown"
metadata:
  type: feedback
---

Every number displayed must come from a query or script and be verified before it's shown. No mental arithmetic, including "simple" derived columns like net change, totals, percentages or differences. The rule also lives in CLAUDE.md so it loads every session.

**Why:** an analysis returned new, returned and lost counts separately, and the net change was added up by hand while typing the table: −9 where the data gave −7. The reconciliation check passed because it ran on the raw query output, not on the typed table, which contradicted itself.

**How to apply:**
- Put every derived column in the SQL or script, so the displayed table is a copy of output, not a composition.
- Before sending, compare the table as written, cell for cell, against the result, and re-run any stated reconciliation (base + new − lost = next base) on the displayed figures.
- A number in prose ("net +20") that isn't in the output gets computed first (`python3 -c` is fine).
- If an error is found later, lead the next reply with the correction.

Related: [[feedback_data_skill_correctness]].
