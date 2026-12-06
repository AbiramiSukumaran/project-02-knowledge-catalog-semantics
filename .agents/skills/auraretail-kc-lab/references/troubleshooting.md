# Project 2 — Interactive Lab Troubleshooting Reference

Read this reference only when a learner encounters an error during the lab.

1. **`PERMISSION_DENIED` creating or reading a Context Set even with `roles/dataplex.catalogAdmin`:**
   - Cause: Knowledge Studio Context Set permissions (`dataplex.entryGroups.*ContextSet`, `dataplex.entries.*Context`) are NOT included in `roles/dataplex.catalogAdmin`.
   - Fix: Grant `roles/dataplex.contentCreator` + `roles/dataplex.contentAdmin` (or `roles/dataplex.contentUser` for readers) via `./infra/01_enable_apis_and_iam.sh`.
2. **Cross-location entry link error when attaching `auraretail_ds` tables to a Context Set:**
   - Cause: Context Set location does not match table location (e.g., creating Context Set in `us-central1` while `auraretail_ds` is in multi-region `US`).
   - Fix: Create `auraretail-churn-context` in location `us` (matching `US`).
3. **`kcmd push` fails because entry group already exists with wrong type:**
   - Cause: Pre-creating an entry group via `gcloud dataplex entry-groups create` creates a standard entry group whose type cannot be changed to `context-set`.
   - Fix: Delete the plain entry group (or pick a new `CONTEXT_SET_ID`) and let Knowledge Studio or `kcmd push` create it automatically with `type="context-set"`.
4. **Accidentally installed wrong `kcmd` package:**
   - Fix: Always install the scoped npm package `npm install -g @google-cloud/kcmd` (requires Node.js 22.12+). Never install unscoped `kcmd`.
5. **Knowledge Studio Enrichment Task logs stay blank right after clicking Run:**
   - Cause: Documented normal behavior—enrichment runs take 20–60 minutes, and initial logs can take 20–30 minutes to appear while initializing.
6. **`LookupContext` returns an empty response:**
   - Cause: Caller lacks `roles/dataplex.catalogViewer` or BigQuery read permissions on the requested resource, or location casing is wrong (`us` lowercase vs `US`).
   - Fix: Check `CONTEXT_SET_LOCATION="us"` in `.env` and verify `roles/dataplex.catalogViewer`.
7. **BigQuery `ML.GENERATE_TEXT` over `obj_policy_documents` returns connection permission error:**
   - Cause: BigQuery Cloud Resource Connection SA needs `roles/storage.objectViewer` on `gs://${GCS_SIGNALS_BUCKET}` and `roles/aiplatform.user` on the project.
   - Fix: Re-run `./infra/02_upload_unstructured_signals.sh` and wait ~60s for IAM propagation.
8. **Knowledge Studio Enrichment Task fails after ~25 min with `RequestBatchMetadataChange failed (HTTP 400)` / `Entry Group ...-curate-tmp-... does not exist`:**
   - Cause: Known Knowledge Studio Preview backend bug when attaching an **Evaluation set** (`eval/enrichment_eval_set.jsonl`) while staging Change Requests—the temporary `-curate-tmp-*` sandbox entry group is deleted before staging, leaving stale temp-group references in a few batch changes.
   - Fix: Edit the Enrichment Task to **remove the Evaluation set** (leave **Improve → Evaluation set** blank) and re-run; it will complete cleanly in **`Needs review`** status ready for human approval. Alternatively, use **Path B (`okf_bundle/` + `@google-cloud/kcmd`)**.
9. **Colab Enterprise asks for a runtime template at Stage 6 (or CLI notebook execution fails with missing runtime template):**
   - Cause: Fresh GCP projects do not have pre-existing custom runtime templates, and some environments either require creating a template explicitly (when running via `gcloud colab`) or lack BigQuery Studio/Colab Enterprise APIs and roles (`dataform.googleapis.com`, `compute.googleapis.com`, `roles/bigquery.studioUser`, `roles/aiplatform.colabEnterpriseUser`).
   - Fix: In BigQuery Studio UI, click **Connect** to use the auto-provisioned **Default runtime** (no custom template required). If prompted to choose/create a template or executing via `gcloud colab` CLI, create a fresh standard template explicitly instead of assuming any custom template exists:
     ```bash
     source .env
     gcloud colab runtime-templates create \
       --runtime-template-id="auraretail-default-template" \
       --display-name="AuraRetail Default Runtime" \
       --region="${REGION}" \
       --machine-type="e2-standard-4" \
       --project="${PROJECT_ID}"
     ```
     Also re-run `./infra/01_enable_apis_and_iam.sh` if `dataform.googleapis.com`, `compute.googleapis.com`, or Colab Enterprise User roles were not previously enabled.
