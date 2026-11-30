# AuraRetail Legacy Schema & Codebook Dictionary

**Document ID:** DATA-DICT-2026-01
**Applies To:** BigQuery dataset `auraretail_ds` (`customers`, `orders`, `support_tickets`, `web_events`)

## 1. `customers.cust_tier_cd` (Customer Loyalty Tier Code)
| Code (`INT64`) | Official Business Label | SLA Target | Annual Minimum Spend |
|---|---|---|---|
| `1` | **Enterprise VIP** | 12-hour resolution SLA | >= $2,500 |
| `2` | **Gold** | 24-hour resolution SLA | $750 – $2,499 |
| `3` | **Standard** | 48-hour resolution SLA | < $750 |

> **Modeling Warning for Data Scientists:** `cust_tier_cd` is **inversely coded** (`1` is the highest tier, `3` is the lowest). Always cast to categorical (`STRING`) or explicitly re-encode before training linear or tree-based models.

## 2. `customers.chnl_src_id` (Acquisition Channel Source ID)
| Code (`INT64`) | Acquisition Source |
|---|---|
| `10` | Organic Search / Direct |
| `20` | Paid Digital Media |
| `30` | Customer Referral Program |
| `40` | Affiliate / Partner Marketplace |

## 3. `orders.rev_adj_flg` (Revenue Adjustment Flag)
| Flag (`STRING`) | Meaning | Include in Net Revenue? |
|---|---|---|
| `'N'` | Clean recognized sale | **YES** (when `net_amount_usd > 0`) |
| `'Y'` | Returned, refunded, or chargeback-adjusted order | **NO** (exclude from Net Revenue; count in `return_rate`) |

## 4. Canonical Table Join Keys
- `customers.customer_id = orders.customer_id` (1-to-many)
- `customers.customer_id = support_tickets.customer_id` (1-to-many)
- `customers.customer_id = web_events.customer_id` (1-to-many)
