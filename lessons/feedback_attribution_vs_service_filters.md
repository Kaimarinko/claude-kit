---
name: feedback_attribution_vs_service_filters
description: "Attribution questions count any outcome in the window (no keyword filter on free-text type fields); service-volume questions filter on the customer's declared naming"
metadata:
  type: feedback
---

Two question shapes look alike and need opposite filters.

- **"Did mechanism X cause outcome Y?"** (attribution: did the campaign drive bookings, sign-ups, purchases) → count ANY outcome in the attribution window. Don't filter a free-text type field by keyword.
- **"How many of service Z happened?"** (service measurement) → DO filter on the type field, using the customer's own declared naming convention ([[feedback_work_within_customer_parameters]]).

**Why:** free-text type fields are named differently by every customer site: five labels can mean the same thing. On one campaign analysis a keyword filter counted 6 outcomes where "any outcome in the window" counted 42, dropping about 85% of legitimate attribution.

**How to apply:** for attribution, count every valid (not cancelled) outcome in the window. Add a type filter only when the customer explicitly asked for one specific type AND confirmed the exact label(s). If they ask a narrow question ("how many booked *this* type"), surface the naming-variance issue before pulling, so they choose the scope.
