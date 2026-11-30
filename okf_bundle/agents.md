---
type: context-set
title: AuraRetail Churn & Revenue Intelligence Context Set
description: Authoritative semantic context grounding AI agents and Data Scientists across AuraRetail structured BigQuery tables and unstructured FY2026 finance policies.
status: active
verified: "2026-11-30"
sources:
  - knowledge_signals/refund_policy.md
  - knowledge_signals/vip_tier_and_channel_dictionary.md
  - knowledge_signals/churn_metric_charter.md
---

# AuraRetail Churn & Revenue Intelligence — Root Router

Use this context set when answering analytical, retention modeling, or revenue questions on the `auraretail_ds` BigQuery dataset.

## Navigation
- **[Data Assets Index](./assets.md)** — Table-level guidance, cryptic code decodings, join keys, and verified SQL queries for `customers`, `orders`, and `support_tickets`.
- **[Domain Concepts & Policies Index](./documents.md)** — Official KPI formulas (`Net Revenue`, `Enterprise VIP Tier`) and unstructured operational policies (`30-Day VIP Refund Exception`).

## Critical Guardrails
1. **Never treat `cust_tier_cd` as ascending numeric value:** `1` = Enterprise VIP (highest), `2` = Gold, `3` = Standard.
2. **Always apply the Net Revenue filter:** `rev_adj_flg = 'N' AND net_amount_usd > 0`.
3. **Never leak `churned` into feature queries** and impute NULL/empty `age_band` as `'Unknown'`.
