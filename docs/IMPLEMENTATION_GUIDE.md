# Project 2 — Step-by-Step Implementation & Screenshot Guide

This guide walks you through preparing **structured BigQuery tables** and **unstructured Cloud Storage policy PDFs** in **Google Cloud Knowledge Catalog**, curating a bounded **Context Set** via both **Knowledge Studio Enrichment** and **Open Knowledge Format (OKF v0.2)**, and verifying live grounding via **`LookupContext` API**, **Remote MCP**, and **Colab Enterprise**.

---

## Prerequisites

1. **Project 1 dataset loaded:** `auraretail_ds` (`customers`, `orders`, `support_tickets`, `web_events`, `v_customer_churn_features`) already exists in your GCP project from [Project 1](https://github.com/AbiramiSukumaran/project-01-data-science-agent).
2. **Cloud Shell** (recommended—has `gcloud`, `bq`, `python3`, `git`, `gh`, and **Data Agent Kit** preinstalled!).
3. **Preview note:** Knowledge Studio **Context Sets** and **Enrichment Tasks** are currently in **Preview** (Pre-GA Offerings Terms). Core Knowledge Catalog discovery, Business Glossaries, Data Profiling, Data Quality, `LookupContext` API, and BigQuery Object Tables work across standard GCP projects.

---

## Step 1 — Configure `.env` & Bootstrap APIs + 3-Identity IAM Matrix

```bash
cp .env.example .env
```
Edit `.env` with your values (pick a globally unique `GCS_SIGNALS_BUCKET`, e.g., `<your-project-id>-auraretail-kc-signals`), then run:

```bash
./infra/01_enable_apis_and_iam.sh
```

**Why this script configures 3 distinct IAM identities (verified from official docs):**
1. **Your User Account:** Granted `roles/dataplex.contentCreator`, `roles/dataplex.contentAdmin`, `roles/dataplex.catalogAdmin`, `roles/dataplex.dataScanEditor`, `roles/mcp.toolUser`, `roles/bigquery.studioUser`, `roles/aiplatform.colabEnterpriseUser`, and `roles/iam.serviceAccountUser` on the Execution SA. *(Crucial gotcha: `roles/dataplex.catalogAdmin` does NOT include Context Set permissions!)*
2. **Customer-Managed Execution Service Account (`auraretail-kc-enrichment-sa`):** Granted `roles/dataplex.contentEditor`, `roles/dataplex.catalogEditor`, `roles/bigquery.dataViewer`, `roles/bigquery.jobUser`, `roles/bigquery.resourceViewer`, and `roles/storage.objectViewer`.
3. **Google-Managed Knowledge Catalog Service Agent (`service-<PROJECT_NUMBER>@gcp-sa-dataplex.iam.gserviceaccount.com`):** Granted `roles/iam.serviceAccountTokenCreator` on the Execution SA + `roles/bigquery.dataViewer` and `roles/bigquery.resourceViewer` for backend sampling and `INFORMATION_SCHEMA.JOBS_BY_PROJECT` query-log mining.

---

## Step 2 — Generate Real Policy PDFs, Upload Signals & Create BigQuery Object Table

```bash
./infra/02_upload_unstructured_signals.sh
```

This single script:
- Generates valid, text-extractable PDFs (`refund_policy.pdf`, `vip_tier_sla_handbook.pdf`) using pure Python stdlib.
- Populates `eval/enrichment_eval_set.jsonl` with your `PROJECT_ID` and `BQ_DATASET` in the official Knowledge Studio `.jsonl` schema.
- Uploads PDFs (`policies/pdf/`), Markdown dictionaries (`policies/markdown/`), and the eval benchmark (`eval/enrichment_eval_set.jsonl`) to `gs://${GCS_SIGNALS_BUCKET}`.
- Creates a BigQuery Cloud Resource connection (`auraretail-gcs-conn`), grants its service account `storage.objectViewer` + `aiplatform.user`, and builds the BigQuery Object Table `auraretail_ds.obj_policy_documents`.

---

## Step 3 — Run Knowledge Catalog Data Profiling & AutoDQ Scans

```bash
./infra/03_run_profiling_and_dq_scans.sh
```

Wait 2–3 minutes, then check scan completion:
```bash
source .env
gcloud dataplex datascans jobs list --datascan=auraretail-dq-orders --location="${REGION}" --project="${PROJECT_ID}"
```
Open **Google Cloud Console → Knowledge Catalog → Profile / Data quality** to inspect null ratios (~4% empty `age_band`), value distributions (`cust_tier_cd` = `1, 2, 3`), and the negative `net_amount_usd` quality alert!

📸 **Capture Screenshot 1 (`docs/images/ss_01_profile_and_dq.png`).**

---

## Step 4 — Create AuraRetail Business Glossary

```bash
source .env
python3 infra/04_setup_glossary_and_templates.py
```

Open **[Google Cloud Console → Knowledge Catalog → Glossaries](https://console.cloud.google.com/dataplex/glossaries)** to verify **AuraRetail Business Glossary** with categories (`Revenue & Finance Metrics`, `Customer Tiers & Channels`) and 4 canonical terms (keeping well under the documented **10-term per-table** BigQuery Data Agent limit!).

📸 **Capture Screenshot 2 (`docs/images/ss_02_business_glossary.png`).**

---

## Step 5 — Build & Enrich Your Bounded Context Set (Choose Path A, Path B, or Both!)

### Path A: Knowledge Studio Cloud Enrichment Task (Visual UI + Self-Learning + Eval Set)
1. Open **[Google Cloud Console → Knowledge Studio](https://console.cloud.google.com/dataplex/studio)**.
2. In the left navigation, click **Context sets → Create context set**:
   - **Display name:** `AuraRetail Churn and Revenue Context`
   - **Context set ID:** `auraretail-churn-context`
   - **Region:** `us` *(matches `auraretail_ds` multi-region `US`! Remember: cross-location entry links fail if locations mismatch!)*
3. Click **Enrichments → + Create enrichment task**:
   - **Display name:** `AuraRetail Semantic Enrichment`
   - **Goal:**
     ```text
     Curate the authoritative context set for AuraRetail's `auraretail_ds` customer churn
     and revenue analytics domain. Resolve cryptic legacy codes (`cust_tier_cd`, `rev_adj_flg`,
     `chnl_src_id`), codify the official Net Revenue formula, and extract the 30-day Enterprise
     VIP Refund Exception rules (FIN-POL-2026-04) from the attached Cloud Storage policy PDFs.
     ```
   - **Scope → Context set:** Select `auraretail-churn-context` (Enrichment task region: `us-central1`).
   - **Resources to enrich:** Browse and select `auraretail_ds.customers`, `auraretail_ds.orders`, `auraretail_ds.support_tickets`, `auraretail_ds.web_events`.
   - **Knowledge signals:**
     - **Cloud Storage:** Add `gs://<your-GCS_SIGNALS_BUCKET>/policies/`
     - **Glossaries:** Attach `auraretail-business-glossary`
   - **Improve → Evaluation set:** **Leave blank** *(Recommended during Preview: `gs://<your-GCS_SIGNALS_BUCKET>/eval/enrichment_eval_set.jsonl` is included in the repo as a ready-to-use benchmark template, but attaching an evaluation set while staging Change Requests can trigger a Preview `RequestBatchMetadataChange` HTTP 400 error referencing a temporary `-curate-tmp-*` entry group).*
   - **Publishing:** Leave **Enable auto-publish** *unchecked* so you can inspect human-in-the-loop Change Requests!
   - **Run → Service account:** Select `auraretail-kc-enrichment-sa@<PROJECT_ID>.iam.gserviceaccount.com` (click **Grant all** if Policy Troubleshooter flags any remaining binding, and enable **Grant access to BigQuery query history**).
   - **Trigger:** `On demand` → click **Create**, then click **Run**.
4. *(Note per official docs: Enrichment runs take **20–60 minutes**; execution logs appear after ~20 minutes.)* When the run finishes, its status will show **`Needs review`** (expected when auto-publish is unchecked!). Open **Jobs → Enrichment run details**, spot-check the proposed diffs and confidence scores (`cust_tier_cd`, `chnl_src_id`, `rev_adj_flg` / Net Revenue, `FIN-POL-2026-04`), and click **Approve** to publish into `auraretail-churn-context`!

📸 **Capture Screenshot 3 (`docs/images/ss_03_knowledge_studio_enrichment.png`)** and **Screenshot 4 (`docs/images/ss_04_context_set_graph.png`)**.

### Path B: Local Metadata-as-Code with OKF v0.2 & `@google-cloud/kcmd` (Fast Developer / Git Workflow)
Want to publish your Git-versioned `okf_bundle/` immediately without waiting 30 minutes for a cloud run?
1. Verify Node.js 22.12+ (`node --version`) and install the **scoped** CLI package:
   ```bash
   npm install -g @google-cloud/kcmd
   kcmd --version
   ```
   *(Never install an unscoped `kcmd` package from npm or PyPI!)*
2. In your coding agent (Antigravity CLI, Claude Code, or VS Code with **Google Cloud Data Agent Kit** extension v1.3.0+), prompt:
   ```text
   Import the OKF bundle in ./okf_bundle/ into a Knowledge Catalog context set named
   auraretail-churn-context in project YOUR_PROJECT_ID (location us), compile-check the
   BigQuery SQL queries, preview with kcmd push --dry-run, and publish after my approval.
   ```
   *(Remember the official caution: let `kcmd push` create the `type="context-set"` entry group automatically—do NOT pre-create a plain entry group with `gcloud dataplex entry-groups create`!)*
3. Grant teammates/agents reader access explicitly (Context Sets do NOT inherit project viewer roles):
   ```bash
   source .env
   gcloud dataplex entry-groups add-iam-policy-binding "${CONTEXT_SET_ID}"      --location="${CONTEXT_SET_LOCATION}"      --project="${PROJECT_ID}"      --member="${PRINCIPAL_EMAIL}"      --role="roles/dataplex.contentUser"
   ```
4. Optionally publish the certified standalone parameterized **`query-template`** entry:
   ```bash
   source .env
   PUBLISH_QUERY_TEMPLATE=true python3 infra/04_setup_glossary_and_templates.py
   ```

---

## Step 6 — Test `LookupContext` API & Remote MCP Server from Cloud Shell

```bash
source .env
python3 scripts/01_lookup_context_demo.py
python3 scripts/02_remote_mcp_discovery.py
```

📸 **Capture Screenshot 5 (`docs/images/ss_05_lookup_context_and_mcp.png`).**

---

## Step 7 — Run the Grounded Data Science Notebook in BigQuery Studio

> **Important BigQuery Studio UI Reminder (from Part 1):** Upload `.ipynb` files via **BigQuery Explorer → `<your project>` → Notebooks → `⋮` (View actions) → Upload notebook**—*not* into the local VM runtime's `/content/` Files pane!

1. Upload `notebooks/02_semantic_prep_and_grounded_ds.ipynb` under **Explorer → Notebooks**, open it, and click **Connect** (BigQuery Studio automatically provisions a standard **Default runtime** — no custom Colab Enterprise runtime template is required).
   - *Optional (only if your org policy disables default runtimes or you want to run via `gcloud colab` CLI):* Create a clean standard template explicitly instead of reusing unrelated project templates:
     ```bash
     source .env
     gcloud colab runtime-templates create \
       --runtime-template-id="auraretail-default-template" \
       --display-name="AuraRetail Default Runtime" \
       --region="${REGION}" \
       --machine-type="e2-standard-4" \
       --project="${PROJECT_ID}"
     ```
2. Set `PROJECT_ID` in Cell 0 and run Stages 1–4:
   - Stage 1: Verify `obj_policy_documents` + run Gemini (`ML.GENERATE_TEXT`) over `refund_policy.pdf` to extract structured JSON rules.
   - Stage 2: Call `LookupContext` API inline from Python.
   - Stage 3: List live Knowledge Catalog Remote MCP tools.
   - Stage 4: Run the **Before vs. After 5:00 PM Query** comparison table!

📸 **Capture Screenshot 6 (`docs/images/ss_06_before_after_notebook.png`).**

---

## Screenshot Capture Checklist (For `docs/BLOG_POST.md`)

| # | Filename to Save | Console / Output Screen to Capture |
|---|---|---|
| 1 | `docs/images/ss_01_profile_and_dq.png` | Knowledge Catalog Data Profile (`customers`/`orders`) + AutoDQ Quality scan results flagging negative `net_amount_usd` |
| 2 | `docs/images/ss_02_business_glossary.png` | AuraRetail Business Glossary showing categories and the 4 canonical business terms |
| 3 | `docs/images/ss_03_knowledge_studio_enrichment.png` | Knowledge Studio Enrichment Run Details showing AI-proposed table/concept diffs & confidence score |
| 4 | `docs/images/ss_04_context_set_graph.png` | Knowledge Studio Context Set (`auraretail-churn-context`) entries & Context Graph Visualizer |
| 5 | `docs/images/ss_05_lookup_context_and_mcp.png` | Terminal output of `01_lookup_context_demo.py` (YAML context payload) & `02_remote_mcp_discovery.py` (Remote MCP tools) |
| 6 | `docs/images/ss_06_before_after_notebook.png` | Colab Enterprise notebook showing Gemini PDF rule extraction + Before vs. After 5:00 PM query revenue comparison |

---

## Step 8 — Cleanup (Preserves `auraretail_ds` for Part 3!)

```bash
./infra/99_cleanup.sh
```
