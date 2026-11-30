---
type: table-context
title: auraretail_ds.orders
description: Order transaction ledger with gross, discount, net revenue, and adjustment flags.
sources:
  - knowledge_signals/refund_policy.md
  - knowledge_signals/vip_tier_and_channel_dictionary.md
verified: "2026-11-30"
---

# Table Context: `auraretail_ds.orders`

## Grain & Primary Key
- One row per `order_id` (`ORD-XXXXXXX`), referencing `customers.customer_id`.

## Critical Column Semantics & Data Hygiene
- **`rev_adj_flg` (`STRING`):** `'N'` = clean recognized revenue; `'Y'` = returned, refunded, or chargeback-adjusted order.
- **`net_amount_usd` (`FLOAT64`):** Contains ~0.3% negative legacy POS reversal glitches and ~0.5% extreme B2B outliers (`> $5,000`).
  - For **Net Revenue**, ALWAYS filter `rev_adj_flg = 'N' AND net_amount_usd > 0`.
  - For **Average Order Value (AOV)** in ML features, also cap `net_amount_usd < 5000`.
- **`product_category` (`STRING`):** Note that `'Beauty'` is excluded from VIP Refund Exceptions per `FIN-POL-2026-04`.

## Verified SQL Example (Official Net Revenue by Region)
```sql
SELECT
  region,
  COUNT(DISTINCT order_id) AS clean_orders,
  ROUND(SUM(net_amount_usd), 2) AS net_revenue_usd
FROM `auraretail_ds.orders`
WHERE rev_adj_flg = 'N'
  AND net_amount_usd > 0
GROUP BY region
ORDER BY net_revenue_usd DESC;
```
