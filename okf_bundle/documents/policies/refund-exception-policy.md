---
type: knowledge-base
title: 30-Day VIP Refund Exception Policy (FIN-POL-2026-04)
description: Structured policy criteria extracted from refund_policy.pdf defining Enterprise VIP refund exception eligibility.
sources:
  - knowledge_signals/refund_policy.md
verified: "2026-11-30"
---

# Policy: 30-Day VIP Refund Exception (`FIN-POL-2026-04`)

An order qualifies for the **30-day VIP Refund Exception** if and only if:
1. Customer is **Enterprise VIP** (`customers.cust_tier_cd = 1`).
2. Customer tenure is **>= 180 days** (`customers.tenure_days >= 180`).
3. Customer had **>= 1 escalated support ticket** (`SUM(is_escalated) >= 1`) **OR** average CSAT **< 3.0** (`COALESCE(AVG(csat_score), 3.5) < 3.0`).
4. Order is a clean recognized sale (`orders.rev_adj_flg = 'N' AND orders.net_amount_usd > 0`).
5. Product category is **NOT `'Beauty'`** (`orders.product_category != 'Beauty'`).

**Last Quarter (Q3 FY2026) Window:** `order_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30'`.
