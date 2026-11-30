---
type: concept
title: Net Revenue
description: Official AuraRetail Finance formula for recognized Net Revenue excluding returns, chargebacks, and negative POS glitches.
sources:
  - knowledge_signals/refund_policy.md
verified: "2026-11-30"
---

# Concept: Net Revenue

**Official Formula:**
```sql
SUM(CASE WHEN rev_adj_flg = 'N' AND net_amount_usd > 0 THEN net_amount_usd ELSE 0 END)
```

**Mandatory Exclusions:**
1. Exclude all rows where `rev_adj_flg = 'Y'` (returns, refunds, and chargebacks).
2. Exclude rows where `net_amount_usd <= 0` (legacy POS reversal glitches).
