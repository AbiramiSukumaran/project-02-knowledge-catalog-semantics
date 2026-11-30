-- =============================================================================
-- Unstructured Data Prep: BigQuery Object Table over Cloud Storage Policy PDFs
-- Verified against: https://docs.cloud.google.com/bigquery/docs/object-table-introduction
-- =============================================================================

CREATE OR REPLACE EXTERNAL TABLE `{{PROJECT_ID}}.{{BQ_DATASET}}.obj_policy_documents`
WITH CONNECTION `{{PROJECT_ID}}.{{BQ_LOCATION}}.{{BQ_CONNECTION_ID}}`
OPTIONS (
  object_metadata = 'SIMPLE',
  uris = ['gs://{{GCS_SIGNALS_BUCKET}}/policies/pdf/*.pdf']
);

-- Verify indexed unstructured PDFs (Notice the `ref` ObjectRef column & metadata)
SELECT
  uri,
  content_type,
  size AS size_bytes,
  updated
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.obj_policy_documents`
ORDER BY uri;
