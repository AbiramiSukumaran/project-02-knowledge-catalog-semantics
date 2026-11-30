#!/usr/bin/env bash
# Cleans up Project 2 resources (DataScans, GCS signals bucket, BigQuery Object Table,
# and Business Glossary). Leaves Project 1's core `auraretail_ds` tables intact for Part 3!
set -euo pipefail

if [[ -f ".env" ]]; then
  # shellcheck disable=SC1091
  source ".env"
fi

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
REGION="${REGION:-us-central1}"
BQ_DATASET="${BQ_DATASET:-auraretail_ds}"
GCS_SIGNALS_BUCKET="${GCS_SIGNALS_BUCKET:?Set GCS_SIGNALS_BUCKET in .env}"

read -r -p "Clean up Project 2 DataScans, Object Table, and gs://${GCS_SIGNALS_BUCKET}? [y/N] " CONFIRM
if [[ ! "${CONFIRM}" =~ ^[Yy]$ ]]; then
  echo "==> Cleanup canceled."
  exit 0
fi

for SCAN in auraretail-profile-customers auraretail-profile-orders auraretail-dq-orders; do
  gcloud dataplex datascans delete "${SCAN}" --location="${REGION}" --project="${PROJECT_ID}" --quiet 2>/dev/null || true
done

bq --project_id="${PROJECT_ID}" rm -f -t "${BQ_DATASET}.obj_policy_documents" 2>/dev/null || true
bq --project_id="${PROJECT_ID}" rm -f -t "${BQ_DATASET}.extracted_policy_rules" 2>/dev/null || true
gcloud storage rm -r "gs://${GCS_SIGNALS_BUCKET}" --quiet 2>/dev/null || true

echo "==> Project 2 resources cleaned up. (Delete Context Sets via Knowledge Studio UI if desired.)"
