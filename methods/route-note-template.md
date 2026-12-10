# Route note template

A route note records **which tables answer a class of question, and why**, so
the next "similar but not the same" question doesn't pay the narrowing cost
again. Write one at the end of any data investigation that took more than a
couple of turns, as a `reference_<domain>_route.md` memory.

It is not a query store. SQL rots against schema changes; the reasoning about
which model is right, and which plausible one is wrong, doesn't.

Copy this into the memory folder and fill it in:

```markdown
---
name: reference_<domain>_route
description: "<one line: the question class, the table, and the trap in a few words>"
metadata:
  type: reference
---

**Question it answers:** <the class of business question, in the asker's words>

**Grain / count column:** `<schema.table>`, one row = <what>. Count with
`<COUNT(DISTINCT x)>` (not `<the column whose name suggests it>`). <State the
id in scope if several id types exist.>

**Join path:**
- `<table A>` → `<table B>` on `<key>` (<why this key, any fan-out risk>)
- `<table B>` → `<table C>` on `<key>`

**The trap:** <the plausible-looking wrong answer and why it's wrong: a fan-out,
a NULL key that silently returns zero rows, a column that means something else,
a stale snapshot, a timezone anchor. This is the highest-value line.>

**Reconciliation:** <an independent table or total these figures must tie to,
and the result when checked, e.g. "per-site sum = whole-account total, 12,509
both ways">

**Provenance:** derived <date> for <who asked / which account>, on <ids, date
range>. <Repo commit or model file path if relevant.> Re-check if <condition
that would invalidate it>.

Related: [[reference_<sibling_route>]]
```

Rules of thumb:
- One note per question class, not per query. Update the note when a later
  question in the same domain teaches something new, with a dated line.
- Link sibling notes both ways. A domain covered by three linked notes beats
  three orphans.
- Numbers in the note were computed, not typed from memory. If a figure is
  quoted, say what query produced it.
- When a note is contradicted later, correct it in place and say what changed
  and when. The dream check (skills/memory-dream-check) looks for exactly this.
