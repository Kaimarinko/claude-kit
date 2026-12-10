---
name: feedback_data_skill_correctness
description: "Correctness principles for any skill or analysis producing money or count figures from a warehouse: grain, cross-system joins, verified premises, loud wrongness, failing examples"
metadata:
  type: feedback
---

The serious bugs in data-backed skills fail *silently*: plausible wrong figures, not errors (a 4x overstated group total, an 8x understated discount rate, a no-op status filter). Walk these when authoring or reviewing anything that runs warehouse SQL.

1. **State the grain; make everything obey it.** Every figure declares its grain. A join across grains needs a stated reason it can't fan out. (Worst bug seen: entity rows x account-grain invoices = 4x double count.)
2. **Cross-system seams are where numbers go quietly wrong.** Filter to the source's real record states (VOIDED/DELETED rows exist), join on the coarsest reliable key (month, not exact date), normalise case on string keys, and treat "no match" as a signal to surface, not a zero to COALESCE away.
3. **Verify premises empirically and cite the check inline.** "This total is ex-tax" gets checked against live data once, with the numbers written down and a "re-validate if the pipeline changes" note. Watch for no-op filters (`!= 'DRAFT'` against lowercase data matched nothing).
4. **Make wrongness loud.** NULL over a fake zero, reconciliation tie-outs, anomaly alerts. `ROW_NUMBER` always needs a tiebreaker. Denominators match what the figure claims (discount / subscription base, not / whole invoice).
5. **Pick worked examples for their power to fail.** A convenient example can be structurally unable to catch a bug class (one entity per account never exposes a fan-out). Choose a case that discriminates and record what shape means the bug is back.
6. **Review claims with data, including the reviewer's.** One plausible review finding was refuted by six months of data; applying it would have been a regression.
7. **Rank saved queries by last-edited date, never by name.** Teams save new versions instead of updating, so names don't tell you which generation is current. Read the winner's SQL to confirm it covers the ask, and name the rejected alternatives.
8. **"Most recent" ranks by business period, not record.** When an entity can have several records per period (a subscription invoice AND a separate usage-only invoice), latest-record logic silently drops one; rank periods with DENSE_RANK. A tiebreaker makes the wrong answer deterministic, not right. Run the regression example through every mode of a skill.
9. **Derived columns inherit their computation's grain.** A LAG computed record-to-record on a correctly grained table still embeds a wrong-grain comparison. Recompute at the right grain rather than filtering bad rows.
10. **Classification codes get overloaded.** A code that meant one thing for years can start carrying a second meaning, split only by an auxiliary column. Dynamic lookups guard against new codes, not reused ones; check and date-anchor any change.

Related: [[feedback_capture_data_route_notes]], [[feedback_numbers_computed_and_verified]], [[feedback_work_within_customer_parameters]].
