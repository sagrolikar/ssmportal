---
name: SCSHSS substitute SMS
description: DLT template matching and delivery verification for SCSHSS teacher-substitution notices.
---

SCSHSS teacher-substitution notices use the BulkSMSPlans DLT route. The generated message body must match the provider-approved template; grouping multiple periods into one message requires a template that supports the combined wording.

BulkSMSPlans Job Management statuses such as “Completed” or “Sent 1” show provider-side processing, not confirmed handset delivery. Use the recipient-level DLR report to check delivery.

**Why:** the user confirmed the DLT route, and a provider screenshot showed completed jobs without recipient-level delivery evidence.

**How to apply:** keep fixes limited to SCSHSS substitution messages, match the approved wording exactly, and do not resend until the user requests it or the delivery status is checked.
