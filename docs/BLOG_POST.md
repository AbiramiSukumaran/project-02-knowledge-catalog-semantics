# Agent-Ready Data Prep: Semantic Enrichment, Unstructured Policy Grounding & Context Sets in Google Cloud Knowledge Catalog

> **Series:** *The Modern Agentic Data Science Stack on Google Cloud* — **Part 2 of 5**
> **Previous Post:** [Part 1 — A Day in the Life of an Agentic Data Scientist (Medium)](https://medium.com/@abidsukumaran/a-day-in-the-life-of-an-agentic-data-scientist-building-end-to-end-churn-revenue-models-with-the-949b79c624d8)
> **GitHub Companion Repo:** `https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics`
> **Stack:** Google Cloud Knowledge Catalog, Knowledge Studio, Context Sets (`type="context-set"`), Cloud Enrichment Tasks & Self-Learning, Open Knowledge Format (OKF v0.2) + `@google-cloud/kcmd`, BigQuery Object Tables + Gemini (`ML.GENERATE_TEXT`), `LookupContext` API, Knowledge Catalog Remote MCP Server (`https://dataplex.googleapis.com/mcp`)

---

## Picking Up Where Part 1 Broke at 5:00 PM

In [Part 1](https://medium.com/@abidsukumaran/a-day-in-the-life-of-an-agentic-data-scientist-building-end-to-end-churn-revenue-models-with-the-949b79c624d8), the **Gemini Data Science Agent** sailed through four execution engines—BigQuery Data Canvas, local Python, BigQuery DataFrames 2.0, BigQuery ML, and Apache Spark 4.0—until 5:00 PM, when we threw one realistic executive question at it:

> *"Calculate last quarter's net revenue for Enterprise VIP customers who were eligible for an exception under our refund policy."*

That single question exposed **the Semantic Gap** that silently breaks enterprise data science and AI agents alike:
1. **Inversely coded legacy columns:** `customers.cust_tier_cd` stores `1`, `2`, and `3` with zero column descriptions—where `1` is **Enterprise VIP** and `3` is **Standard**. An ungrounded model or analyst naturally assumes higher = better, inverting the entire VIP cohort.
2. **Tribal metric formulas:** Summing `orders.net_amount_usd` without excluding `rev_adj_flg = 'Y'` (returns/chargebacks) and negative POS reversal glitches silently inflates revenue.
3. **Dark unstructured business rules:** AuraRetail’s 30-day VIP Refund Exception policy (`FIN-POL-2026-04`: `tenure_days >= 180`, escalated ticket or `avg_csat_score < 3.0`, excluding `Beauty`) lives inside an unstructured **PDF in Cloud Storage**—invisible to raw SQL schemas.

In **Part 2**, we fix all three before a Data Scientist writes another line of modeling code, using what’s new in **[Google Cloud Knowledge Catalog](https://docs.cloud.google.com/knowledge-catalog/docs/introduction)** (the Gemini-powered evolution of Dataplex Universal Catalog).

---

## What Is New in Google Cloud Knowledge Catalog?

Traditional data catalogs were passive, search-only metadata registries built for governance auditors—rarely consulted by Data Scientists and completely unusable by autonomous agents. **Knowledge Catalog** re-architects cataloging as an **active semantic context plane** with five major capabilities:

1. **[Knowledge Studio](https://docs.cloud.google.com/knowledge-catalog/docs/manage-context-sets) & Bounded [Context Sets](https://docs.cloud.google.com/knowledge-catalog/docs/context-sets) (Preview):** Instead of forcing an AI agent to search an entire enterprise catalog (slow, noisy, token-heavy), a **Context Set** (`type="context-set"`) packages schemas, column caveats, glossary terms, operational policies, and verified SQL into a hermetic, domain-scoped container—using an **overlay architecture** that enriches semantics via `reference` entry links *without overwriting physical BigQuery table descriptions*.
2. **Autonomous [Enrichment Tasks](https://docs.cloud.google.com/knowledge-catalog/docs/about-enrichment-tasks) & Self-Learning (Preview):** A background enrichment agent analyzes up to **500 data assets**, mines `INFORMATION_SCHEMA.JOBS_BY_PROJECT` query history, reads **unstructured Knowledge Signals** (Cloud Storage PDFs/Markdown, Google Drive, GitHub, Confluence, SharePoint), grades its own proposals against a `.jsonl` **Evaluation Set** using a Gemini autorater, and mines downstream conversation traces (*trajectory mining*) to propose diffs with confidence scores for human-in-the-loop approval.
3. **Metadata-as-Code via [Open Knowledge Format (OKF v0.2)](https://docs.cloud.google.com/knowledge-catalog/docs/curate-context-sets-data-agent-kit) & `@google-cloud/kcmd`:** Data engineers and stewards can curate Context Sets locally as Git-versioned Markdown files with YAML frontmatter (using the `curate-context` skill in **Google Cloud Data Agent Kit**), compile-check SQL via zero-cost BigQuery dry runs, preview diffs with `kcmd push --dry-run`, and sync directly to Knowledge Catalog.
4. **Single-Call [`LookupContext` API](https://docs.cloud.google.com/knowledge-catalog/docs/retrieve-data-context):** A REST/gRPC endpoint that bundles technical schema, Data Profile statistics, Data Quality pass/fail results, business descriptions, and frequent joins into one compact **YAML/JSON/XML** payload filtered automatically by the caller’s IAM permissions.
5. **Hosted [Remote MCP Server](https://docs.cloud.google.com/knowledge-catalog/docs/use-remote-mcp) (`https://dataplex.googleapis.com/mcp`):** Activated automatically when you enable `dataplex.googleapis.com`, speaking the stateless **MCP `2026-07-28`** Streamable HTTP specification so ADK agents, VS Code, or Antigravity can discover catalog context with zero local proxy infrastructure.

![Google Cloud Knowledge Catalog: Semantic Context Architecture](images/kc_architecture.jpg)

---

## Step 1: Getting the 3-Identity IAM Architecture Right (Don't Miss This Gotcha!)

One of the sharpest real-world pitfalls in Knowledge Catalog Enrichment & Context Sets is **IAM separation**. Per the official [Manage context sets](https://docs.cloud.google.com/knowledge-catalog/docs/manage-context-sets) and [Create enrichment tasks](https://docs.cloud.google.com/knowledge-catalog/docs/create-enrichment-tasks) documentation:

> **Critical IAM Gotcha:** Context Set permissions (`dataplex.entryGroups.*ContextSet`, `dataplex.entries.*Context`) are **not included** in `roles/dataplex.catalogAdmin` or `roles/dataplex.entryGroupOwner`. You **must** grant the dedicated predefined **Content roles** (`roles/dataplex.contentCreator`, `roles/dataplex.contentAdmin`, `roles/dataplex.contentEditor`, `roles/dataplex.contentUser`).

Furthermore, Knowledge Studio Enrichment Tasks require bindings across **three distinct identities**:

| Identity | Purpose | Required Predefined Roles |
|---|---|---|
| **1. End User (You / Steward)** | Creates context sets, configures tasks, calls MCP tools | `roles/dataplex.contentCreator`, `roles/dataplex.contentAdmin`, `roles/dataplex.catalogAdmin`, `roles/dataplex.dataScanEditor`, `roles/mcp.toolUser`, `roles/iam.serviceAccountUser` (on Execution SA) |
| **2. Customer-Managed Execution SA** | Runs the enrichment job, reads BigQuery/GCS signals, proposes context diffs | `roles/serviceusage.serviceUsageConsumer`, `roles/dataplex.contentEditor`, `roles/dataplex.catalogEditor`, `roles/dataplex.catalogViewer`, `roles/bigquery.dataViewer`, `roles/bigquery.jobUser`, `roles/bigquery.resourceViewer`, `roles/storage.objectViewer` |
| **3. Knowledge Catalog Service Agent** (`service-<PROJECT_NUMBER>@gcp-sa-dataplex.iam.gserviceaccount.com`) | Google-managed backend agent that impersonates the Execution SA and mines query history | `roles/iam.serviceAccountTokenCreator` (on Execution SA), `roles/bigquery.dataViewer`, `roles/bigquery.resourceViewer` |

Our repo’s [`infra/01_enable_apis_and_iam.sh`](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics/blob/main/infra/01_enable_apis_and_iam.sh) automates all three identities (passing `--condition=None` on every binding so projects with existing conditional IAM policies succeed cleanly):

```bash
cp .env.example .env
# Populate PROJECT_ID, REGION (us-central1), GCS_SIGNALS_BUCKET, PRINCIPAL_EMAIL
./infra/01_enable_apis_and_iam.sh
```

---

## Step 2: Preparing Unstructured Data (PDFs + Object Tables + Knowledge Signals)

Data Scientists rarely get clean structured tables alone—key rules live in **PDFs, policy handbooks, and metric charters**. Our repository solves unstructured preparation in two complementary layers via [`infra/02_upload_unstructured_signals.sh`](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics/blob/main/infra/02_upload_unstructured_signals.sh):

1. **Generates real, text-extractable PDFs** (`refund_policy.pdf` containing `FIN-POL-2026-04` and `vip_tier_sla_handbook.pdf`) using a zero-dependency pure-Python PDF 1.4 generator (`knowledge_signals/generate_policy_pdfs.py`), and uploads them alongside Markdown charters and our `.jsonl` evaluation set to Cloud Storage (`gs://${GCS_SIGNALS_BUCKET}`).
2. **Creates a BigQuery [Object Table](https://docs.cloud.google.com/bigquery/docs/object-table-introduction)** (`auraretail_ds.obj_policy_documents`) backed by a Cloud Resource Connection (`auraretail-gcs-conn`), exposing `ObjectRef` (`ref`) access delegation so Data Scientists can parse PDFs right inside SQL using Gemini (`ML.GENERATE_TEXT`):

```sql
CREATE OR REPLACE EXTERNAL TABLE `YOUR_PROJECT_ID.auraretail_ds.obj_policy_documents`
WITH CONNECTION `YOUR_PROJECT_ID.US.auraretail-gcs-conn`
OPTIONS (
  object_metadata = 'SIMPLE',
  uris = ['gs://YOUR_GCS_SIGNALS_BUCKET/policies/pdf/*.pdf']
);
```

Now `refund_policy.pdf` serves **double duty**: Knowledge Studio’s Enrichment Agent reads it directly from Cloud Storage as an unstructured Knowledge Signal, *and* Data Scientists can extract structured JSON policy thresholds (`vip_tier_code: 1`, `min_tenure_days: 180`, `excluded_category: "Beauty"`) inside BigQuery ML!

---

## Step 3: Generating Statistical Trust Signals (Data Profiling, AutoDQ & Business Glossary)

Before enriching semantics, Knowledge Catalog recommends running **[Data Profiling](https://docs.cloud.google.com/knowledge-catalog/docs/data-profiling-overview)** and **AutoDQ Data Quality** scans so null ratios, value cardinality, and rule pass/fail signals flow directly into `LookupContext` payloads and Enrichment proposals.

```bash
./infra/03_run_profiling_and_dq_scans.sh
```

In [`infra/dq_specs/orders_dq_spec.json`](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics/blob/main/infra/dq_specs/orders_dq_spec.json), we codify four declarative checks on `auraretail_ds.orders`: `order_id` uniqueness, `customer_id` completeness, `rev_adj_flg IN ('Y', 'N')`, and `net_amount_usd >= 0.01` (catching the ~0.3% legacy negative POS glitches we injected in Part 1!).

> 📸 **[Capture Screenshot 1 — `docs/images/ss_01_profile_and_dq.png`]:** *Knowledge Catalog Data Profile distributions (`cust_tier_cd`, `age_band` null ratio) and AutoDQ quality scan results on `auraretail_ds.orders`.*

Next, we create AuraRetail’s **[Business Glossary](https://docs.cloud.google.com/knowledge-catalog/docs/manage-glossaries)** (`auraretail-business-glossary`) programmatically via the Dataplex v1 REST API (`infra/04_setup_glossary_and_templates.py`), defining 4 authoritative terms (`Net Revenue`, `Enterprise VIP Customer`, `Revenue Adjustment Flag`, `30-Day VIP Refund Exception`).

> **Documented Limit to Remember:** Per the [Business Glossary limitations](https://docs.cloud.google.com/knowledge-catalog/docs/manage-glossaries), a BigQuery data agent imports a **maximum of 10 glossary terms per table** (additional terms are ignored). Keep terms focused on high-leverage domain disambiguations!

> 📸 **[Capture Screenshot 2 — `docs/images/ss_02_business_glossary.png`]:** *AuraRetail Business Glossary in the Knowledge Catalog Console showing categories and canonical definitions.*

---

## Step 4: Building the Bounded Context Set (`auraretail-churn-context`)

Knowledge Catalog gives teams **two completely interoperable authoring workflows** that share the exact same **progressive-disclosure entry hierarchy**:

![Progressive-Disclosure Context Set Hierarchy (OKF v0.2)](images/context_set_hierarchy.jpg)

Notice why progressive disclosure matters for LLM accuracy and token cost: an agent opens the root `agents` router (`document.type: "context-set"`), traverses `assets` (`knowledge-base-index`) down to `assets/bigquery/<project>/auraretail_ds/orders` (`table-context`), and only loads `documents/policies/refund-exception-policy` (`knowledge-base`) or certified `queries/*` (`query-template`) when the user’s question touches refund policy!

### Authoring Path A — Knowledge Studio Cloud Enrichment + Evaluation Benchmarking (UI)
Inside **[Knowledge Studio](https://console.cloud.google.com/dataplex/studio)**:
1. Create Context Set `auraretail-churn-context` in region **`us`** *(critical: each `reference` entry link target must match the Context Set's location—since `auraretail_ds` lives in BigQuery multi-region `US`, the Context Set must live in `us`!)*.
2. Create an **Enrichment Task** targeting the 4 `auraretail_ds` tables, attaching:
   * **Unstructured Knowledge Signals:** `gs://${GCS_SIGNALS_BUCKET}/policies/` (PDFs + Markdown dictionaries) + `auraretail-business-glossary`
   * **Evaluation Benchmark Set (`.jsonl`):** `gs://${GCS_SIGNALS_BUCKET}/eval/enrichment_eval_set.jsonl` formatted strictly per the [official Knowledge Studio evaluation schema](https://docs.cloud.google.com/knowledge-catalog/docs/configure-enrichment-prerequisites):

```json
{
  "display_name": "q3-vip-refund-exception-revenue",
  "evaluation_request": {
    "prompt": {
      "text": "Calculate last quarter (Q3 2026) Net Revenue for Enterprise VIP customers eligible for the 30-day VIP Refund Exception under AuraRetail policy."
    },
    "golden_response": {
      "candidate": "golden",
      "text": "WITH eligible_vips AS (SELECT c.customer_id FROM `PROJECT.auraretail_ds.customers` c LEFT JOIN `PROJECT.auraretail_ds.support_tickets` t USING (customer_id) WHERE c.cust_tier_cd = 1 AND c.tenure_days >= 180 GROUP BY c.customer_id HAVING COALESCE(SUM(t.is_escalated), 0) >= 1 OR COALESCE(AVG(t.csat_score), 3.5) < 3.0) SELECT COUNT(DISTINCT o.customer_id) AS eligible_vip_customers, COUNT(DISTINCT o.order_id) AS eligible_orders, ROUND(SUM(o.net_amount_usd), 2) AS q3_eligible_net_revenue_usd FROM `PROJECT.auraretail_ds.orders` o INNER JOIN eligible_vips v USING (customer_id) WHERE o.rev_adj_flg = 'N' AND o.net_amount_usd > 0 AND o.product_category != 'Beauty' AND o.order_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30';"
    }
  }
}
```

During the run (typically 20–60 minutes), a Gemini autorater checks semantic SQL equivalence against every golden query before staging change requests for human approval (or auto-publishing only if overall confidence ≥ 85% and quality drop ≤ 5%).

> 📸 **[Capture Screenshot 3 — `docs/images/ss_03_knowledge_studio_enrichment.png`]:** *Knowledge Studio Enrichment Run Details showing confidence scores, evaluation pass rate, and staged diff proposals.*
> 📸 **[Capture Screenshot 4 — `docs/images/ss_04_context_set_graph.png`]:** *Approved `auraretail-churn-context` Context Set and interactive Context Graph Visualizer.*

### Authoring Path B — Local Metadata-as-Code with OKF v0.2 & `@google-cloud/kcmd`
Want Git PR reviews, instant local iteration, and zero-cost BigQuery dry-run SQL compilation? Our repo includes a complete **[Open Knowledge Format (OKF v0.2)](https://docs.cloud.google.com/knowledge-catalog/docs/curate-context-sets-data-agent-kit)** directory under [`okf_bundle/`](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics/tree/main/okf_bundle):

```markdown
---
type: table-context
title: auraretail_ds.customers
description: Customer master table with loyalty tier codes, acquisition source IDs, tenure, and churn status.
sources:
  - knowledge_signals/vip_tier_and_channel_dictionary.md
verified: "2026-11-30"
---
```

Install the **scoped** CLI (`Node.js 22.12+` required—never install an unscoped `kcmd` package):

```bash
npm install -g @google-cloud/kcmd
```

> **Two Essential CLI Guardrails (Verified from Docs):**
> 1. **Never pre-create a standard entry group** with `gcloud dataplex entry-groups create`—an entry group's type cannot be changed after creation. Let `kcmd push` (or Knowledge Studio) create the `type="context-set"` container automatically.
> 2. **Explicitly grant reader access after publishing**—Context Sets do not inherit project viewer roles:
> ```bash
> gcloud dataplex entry-groups add-iam-policy-binding auraretail-churn-context \
>   --location=us --project="${PROJECT_ID}" \
>   --member="user:analyst@example.com" --role="roles/dataplex.contentUser"
> ```

---

## Step 5: Programmatic Grounding via `LookupContext` API & Remote MCP Server

How do Data Science notebooks, CI pipelines, and custom multi-agent apps (like our **Part 5** ADK Java orchestrator!) consume this enriched semantic graph? Two clean, standardized interfaces:

### 1. Single-Call `LookupContext` REST API (`scripts/01_lookup_context_demo.py`)
Request up to 10 entry resources at once—Knowledge Catalog automatically computes cross-table join relationships and respects caller IAM permissions:

```bash
curl --request POST \
  "https://dataplex.googleapis.com/v1/projects/${PROJECT_ID}/locations/us:lookupContext" \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d "{
    \"resources\": [
      \"projects/${PROJECT_ID}/locations/us/entryGroups/@bigquery/entries/bigquery.googleapis.com/projects/${PROJECT_ID}/datasets/auraretail_ds/tables/customers\",
      \"projects/${PROJECT_ID}/locations/us/entryGroups/@bigquery/entries/bigquery.googleapis.com/projects/${PROJECT_ID}/datasets/auraretail_ds/tables/orders\"
    ],
    \"options\": { \"format\": \"yaml\", \"context_budget\": \"6000\" }
  }"
```

### 2. Google-Hosted Knowledge Catalog Remote MCP Server (`scripts/02_remote_mcp_discovery.py`)
Using the stateless **MCP `2026-07-28`** Streamable HTTP protocol (no `initialize` handshake or `Mcp-Session-Id` required), any MCP-compatible client can inspect Knowledge Catalog’s managed discovery tools at `https://dataplex.googleapis.com/mcp`:

```bash
curl -X POST https://dataplex.googleapis.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json' \
  -H 'MCP-Protocol-Version: 2026-07-28' \
  -H 'Mcp-Method: tools/list' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28"}}}'
```

> 📸 **[Capture Screenshot 5 — `docs/images/ss_05_lookup_context_and_mcp.png`]:** *Cloud Shell output showing the compact YAML context returned by `01_lookup_context_demo.py` and the managed MCP tools listed by `02_remote_mcp_discovery.py`.*

---

## Step 6: Solving the 5:00 PM Query — Before vs. After Proof

Upload [`notebooks/02_semantic_prep_and_grounded_ds.ipynb`](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics/blob/main/notebooks/02_semantic_prep_and_grounded_ds.ipynb) via **BigQuery Studio → Explorer → Notebooks → `⋮` (View actions) → Upload notebook** and run Stage 4 to compare Part 1’s ungrounded SQL guess against Part 2’s Knowledge Catalog-grounded SQL side-by-side:

![Solving the 5:00 PM Query: Ungrounded vs. Knowledge Catalog Grounded](images/before_after_grounding.jpg)

```sql
WITH eligible_vips AS (
  SELECT c.customer_id
  FROM `YOUR_PROJECT_ID.auraretail_ds.customers` AS c
  LEFT JOIN `YOUR_PROJECT_ID.auraretail_ds.support_tickets` AS t
    USING (customer_id)
  WHERE c.cust_tier_cd = 1
    AND c.tenure_days >= 180
  GROUP BY c.customer_id
  HAVING COALESCE(SUM(t.is_escalated), 0) >= 1
      OR COALESCE(AVG(t.csat_score), 3.5) < 3.0
)
SELECT
  o.region,
  COUNT(DISTINCT o.customer_id) AS eligible_vip_customers,
  COUNT(DISTINCT o.order_id) AS eligible_clean_orders,
  ROUND(SUM(o.net_amount_usd), 2) AS q3_eligible_net_revenue_usd
FROM `YOUR_PROJECT_ID.auraretail_ds.orders` AS o
INNER JOIN eligible_vips AS v
  USING (customer_id)
WHERE o.rev_adj_flg = 'N'
  AND o.net_amount_usd > 0
  AND o.product_category != 'Beauty'
  AND o.order_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30'
GROUP BY o.region
ORDER BY q3_eligible_net_revenue_usd DESC;
```

The numerical difference is dramatic—the ungrounded query targets the wrong loyalty tier (`3` instead of `1`), counts returned/chargeback orders (`rev_adj_flg = 'Y'`), and ignores the `FIN-POL-2026-04` eligibility criteria completely, whereas the Knowledge Catalog-grounded query produces an auditable, finance-reconciled figure every single time.

> 📸 **[Capture Screenshot 6 — `docs/images/ss_06_before_after_notebook.png`]:** *Colab Enterprise notebook displaying Gemini's structured JSON extraction from `refund_policy.pdf` and the Before vs. After Q3 revenue comparison table.*

---

## Wrapping Up Part 2 — And What Comes Next

Semantic preparation is no longer a manual spreadsheet exercise performed *after* models fail in production. With **Google Cloud Knowledge Catalog**:
* **Unstructured PDFs** and **structured BigQuery tables** live inside one unified, permission-checked context graph.
* **Data Profiling, AutoDQ, Business Glossaries, Knowledge Studio Enrichment Tasks, and OKF v0.2 Git bundles** work together as an auditable Context Set.
* **`LookupContext` API** and the **Remote MCP Server** (`https://dataplex.googleapis.com/mcp`) deliver deterministic grounding to both human Data Scientists and autonomous agents.

👉 **Coming in Part 3:** AuraRetail’s analytics estate just expanded beyond Google Cloud—partner inventory sits in **AWS Glue / Apache Iceberg**, European sales sit in **Snowflake Horizon**, and ML feature tables sit in **Databricks Unity Catalog**. Next, we build a **Borderless Lakehouse** so **BigQuery, Managed Service for Apache Spark, Apache Spark, and Trino** can query shared Apache Iceberg & Hive tables across clouds with **zero data movement**.

---

## Official Documentation References
1. [Google Cloud Knowledge Catalog Overview](https://docs.cloud.google.com/knowledge-catalog/docs/introduction)
2. [Context Sets Overview (Preview)](https://docs.cloud.google.com/knowledge-catalog/docs/context-sets)
3. [Manage Context Sets in Knowledge Studio (Preview)](https://docs.cloud.google.com/knowledge-catalog/docs/manage-context-sets)
4. [Curate Context Sets with Google Cloud Data Agent Kit & OKF v0.2 (Preview)](https://docs.cloud.google.com/knowledge-catalog/docs/curate-context-sets-data-agent-kit)
5. [About Enrichment Tasks & Self-Learning (Preview)](https://docs.cloud.google.com/knowledge-catalog/docs/about-enrichment-tasks)
6. [Create Enrichment Tasks (Preview)](https://docs.cloud.google.com/knowledge-catalog/docs/create-enrichment-tasks)
7. [Configure Prerequisites & Evaluation JSONL Datasets for Enrichment Tasks (Preview)](https://docs.cloud.google.com/knowledge-catalog/docs/configure-enrichment-prerequisites)
8. [Retrieve Grounded Context Using the `LookupContext` API](https://docs.cloud.google.com/knowledge-catalog/docs/retrieve-data-context)
9. [Use the Knowledge Catalog Remote MCP Server (`https://dataplex.googleapis.com/mcp`)](https://docs.cloud.google.com/knowledge-catalog/docs/use-remote-mcp)
10. [Generate Automated Data Insights for Structured Data](https://docs.cloud.google.com/knowledge-catalog/docs/data-insights-structured-data)
11. [Manage Business Glossaries in Knowledge Catalog](https://docs.cloud.google.com/knowledge-catalog/docs/manage-glossaries)
12. [Data Profiling Overview](https://docs.cloud.google.com/knowledge-catalog/docs/data-profiling-overview)
13. [Introduction to BigQuery Object Tables (Unstructured Data)](https://docs.cloud.google.com/bigquery/docs/object-table-introduction)
