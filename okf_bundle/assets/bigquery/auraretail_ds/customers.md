---
type: table-context
title: auraretail_ds.customers
description: Customer master table with loyalty tier codes, acquisition source IDs, tenure, and churn status.
sources:
  - knowledge_signals/vip_tier_and_channel_dictionary.md
  - knowledge_signals/churn_metric_charter.md
verified: "2026-11-30"
---

# Table Context: `auraretail_ds.customers`

## Grain & Primary Key
- One row per unique `customer_id` (`CUST-XXXXXX`).

## Critical Column Semantics
- **`cust_tier_cd` (`INT64`):** Inversely coded loyalty tier. `1` = **Enterprise VIP** (highest tier), `2` = **Gold**, `3` = **Standard**. Cast to categorical `STRING` for ML.
- **`chnl_src_id` (`INT64`):** Acquisition channel source. `10` = Organic, `20` = Paid Digital, `30` = Referral, `40` = Partner Marketplace.
- **`age_band` (`STRING`):** ~4% empty/NULL rows from guest checkouts; coalesce to `'Unknown'` rather than dropping rows.
- **`churned` (`INT64`):** Binary target (`1` = churned, `0` = active). Imbalanced (~19–24% positive); never include as an input feature.

## Verified Join Keys
- Join to `auraretail_ds.orders` on `customer_id`.
- Join to `auraretail_ds.support_tickets` on `customer_id`.
- Join to `auraretail_ds.web_events` on `customer_id`.

## Verified SQL Example
```sql
SELECT
  CASE cust_tier_cd
    WHEN 1 THEN 'Enterprise VIP'
    WHEN 2 THEN 'Gold'
    WHEN 3 THEN 'Standard'
  END AS customer_tier,
  COUNT(*) AS customer_count,
  ROUND(AVG(churned) * 100, 2) AS churn_rate_pct
FROM `auraretail_ds.customers`
GROUP BY customer_tier
ORDER BY churn_rate_pct DESC;
```
