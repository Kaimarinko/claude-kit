---
name: feedback_capture_data_route_notes
description: "Close every multi-turn data investigation with a reference_ route note: grain, join path, trap, validation, provenance. The reusable asset is the table-choice reasoning, not the SQL"
metadata:
  type: feedback
---

At the end of any data investigation that took more than a couple of turns to land on the right tables, write (or update) a `reference_` memory recording the **route**, not the query. Do it even when it went smoothly: smooth ones are the ones that silently go uncaptured.

**Why:** one-off SQL is rightly discarded, but the expensive part goes with it. The expensive part is narrowing dozens of plausible models down to the right one, and the "similar but not the same" question months later pays that cost again from scratch. Old SQL wouldn't help: it shows what was picked, not what was rejected or why, and it rots against schema changes. A route note written as intent survives. MEMORY.md loads every session, so route notes surface unprompted.

**How to apply:** use the template in the kit's `methods/route-note-template.md`. Five parts:
1. **Grain and count column.** One row = what; which column is the count (often not the one whose name suggests it).
2. **Join path**, table by table, with the key at each hop.
3. **The trap**: the plausible wrong answer and why it's wrong. The highest-value line; a schema browse can't tell you this.
4. **A validation cross-check**: an independent table or total the figures must reconcile to.
5. **Provenance**: account, ids and date range it was derived on, so a later session can judge whether it still applies.

Link sibling notes in a domain both ways. Division of labour: the transformation repo (dbt or similar) says what *exists*; saved BI questions hold *repeatable* queries; route notes say which existing model is right for a *class of question*, and why. When finishing a data ask in a domain with no route note, that's the trigger to write one. Related: [[feedback_data_skill_correctness]].
