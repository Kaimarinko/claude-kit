---
name: feedback_work_within_customer_parameters
description: "For customer data asks, filter on what our data shows under the customer's own declared conventions; don't compensate for their configuration errors unless asked, flag the undercount instead"
metadata:
  type: feedback
---

When pulling data for a customer, work within their declared parameters: filter on what our side's data shows under the customer's own naming or configuration conventions. Don't compensate for customer-side configuration errors unless they explicitly ask.

**Why:** customer intent governs methodology. If they say "all our X appointments contain 'X' in the name", the filter is `LOWER(name) LIKE '%x%'`. Sites that misnamed theirs won't be counted; that's an ops issue on their side, not a methodology fix. Compensating (broader patterns, switching to another identity axis, fuzzy matching) changes the unit of measurement and answers a different question.

**How to apply:**
- Honour the stated convention when picking the filter.
- State any known undercount as a caveat in the reply, plainly, without correcting for it.
- Don't switch methodology axes to "fix" their configuration.
- Exception: they explicitly ask for compensation ("also include anything that looks like X"). Only on explicit request, never by inference.
- Their stated count vs ours: report the system's number. If they diverge (they say 241, the system shows 215), give both and explain; don't reverse-engineer to match.

The deeper principle: customer-side configuration errors are an ops problem for them to solve, not a measurement problem for us to fix. Related: [[feedback_attribution_vs_service_filters]].
