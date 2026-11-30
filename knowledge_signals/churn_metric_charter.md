# AuraRetail Data Science Metric & Feature Engineering Charter

**Document ID:** DS-CHARTER-2026-02
**Owner:** Applied Data Science & Revenue Analytics

## 1. Official Churn Definition (`customers.churned`)
- A customer is labeled `churned = 1` if they have zero clean orders (`rev_adj_flg = 'N'`) for more than 90 consecutive days following the observation cutoff (`2026-10-31`) or formally canceled their loyalty subscription.
- Expected baseline churn rate across AuraRetail is **18%–24%**; always apply `AUTO_CLASS_WEIGHTS = TRUE` or stratified sampling.

## 2. Approved Feature Hygiene Rules
- **`age_band` NULL / Empty String:** Impute as `'Unknown'` (never drop rows—missing demographics correlate with guest checkouts).
- **`support_tickets.csat_score` NULLs:** Impute at customer aggregate level with neutral score `3.5` when no survey was completed.
- **Extreme Order Outliers (`net_amount_usd > 5000`):** Exclude from `avg_order_value_usd` (B2B bulk resellers) while retaining clean sales in `net_lifetime_spend_usd`.
- **Negative `net_amount_usd`:** Data-entry POS reversal glitch; exclude from all monetary aggregations.

## 3. Last Quarter Definition (FY2026 Anchor = `2026-10-31`)
- When finance asks for **"Last Quarter" (Q3 FY2026)** relative to the dataset anchor (`2026-10-31`), filter `order_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30'`.
