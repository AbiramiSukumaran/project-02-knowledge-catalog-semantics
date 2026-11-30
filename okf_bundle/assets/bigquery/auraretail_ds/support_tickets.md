---
type: table-context
title: auraretail_ds.support_tickets
description: Customer support interaction history including escalation flags, resolution hours, and CSAT scores.
sources:
  - knowledge_signals/refund_policy.md
  - knowledge_signals/churn_metric_charter.md
verified: "2026-11-30"
---

# Table Context: `auraretail_ds.support_tickets`

## Grain & Primary Key
- One row per `ticket_id` (`TKT-XXXXXXX`), referencing `customers.customer_id`.

## Critical Column Semantics & Data Hygiene
- **`is_escalated` (`INT64`):** `1` if ticket exceeded SLA or required Tier-2 escalation; key input to the Enterprise VIP Refund Exception rule.
- **`csat_score` (`FLOAT64`):** 1–5 satisfaction survey rating; ~6% NULLs when customers skip surveys. Impute customer-level average with neutral `3.5` when NULL.
