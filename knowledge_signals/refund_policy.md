# AuraRetail Global Refund & VIP Exception Policy (FY2026)

**Document ID:** FIN-POL-2026-04
**Owner:** AuraRetail Finance & Customer Operations
**Effective Date:** January 1, 2026

## 1. Standard Return & Refund Window
- Standard customers (`cust_tier_cd = 3`) receive a **14-day** return window from `order_date`.
- Gold customers (`cust_tier_cd = 2`) receive a **21-day** return window from `order_date`.

## 2. Enterprise VIP Refund Exception Rule
- **Enterprise VIP customers** (`cust_tier_cd = 1`) are eligible for a **30-day VIP Refund Exception** on any clean order (`rev_adj_flg = 'N'` and `net_amount_usd > 0`) provided ALL of the following criteria hold:
  1. Customer tier is Enterprise VIP (`cust_tier_cd = 1`).
  2. Customer lifetime tenure is at least **180 days** (`tenure_days >= 180`).
  3. Customer has experienced **at least 1 escalated support ticket** (`is_escalated = 1`) OR has an average CSAT score below **3.0** (`avg_csat_score < 3.0`) during the active review period.
  4. Order category is NOT `Beauty` (hygiene exclusions apply to all tiers).

## 3. Financial Reporting Rules for Adjusted Orders (`rev_adj_flg`)
- `rev_adj_flg = 'Y'` designates orders subject to return, chargeback, or post-settlement financial adjustment.
- `rev_adj_flg = 'N'` designates clean, recognized revenue orders.
- **Official Net Revenue Formula:** Always compute Net Revenue as `SUM(net_amount_usd)` filtered strictly to `rev_adj_flg = 'N' AND net_amount_usd > 0` (negative rows are legacy POS reversal glitches and must be excluded).
