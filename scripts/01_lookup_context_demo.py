#!/usr/bin/env python3
"""Retrieves LLM-ready semantic context from Google Cloud Knowledge Catalog
using the official `lookupContext` REST API (`projects.locations.lookupContext`).

Returns a compact YAML bundle containing technical schema, operational join
relationships, business glossary descriptions, Data Profile stats, and Data
Quality results—filtered automatically by the caller's IAM permissions!
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from urllib import request


def main() -> None:
    project_id = os.environ.get("PROJECT_ID")
    bq_dataset = os.environ.get("BQ_DATASET", "auraretail_ds")
    # BigQuery multi-region US entries live under location `us` (lowercase) in Knowledge Catalog
    kc_location = os.environ.get("CONTEXT_SET_LOCATION", "us").lower()

    if not project_id or project_id == "your-gcp-project-id":
        sys.exit("Error: export PROJECT_ID (or `source .env`) before running.")

    token = subprocess.check_output(
        ["gcloud", "auth", "print-access-token"], text=True
    ).strip()

    resources = [
        f"projects/{project_id}/locations/{kc_location}/entryGroups/@bigquery/entries/"
        f"bigquery.googleapis.com/projects/{project_id}/datasets/{bq_dataset}/tables/customers",
        f"projects/{project_id}/locations/{kc_location}/entryGroups/@bigquery/entries/"
        f"bigquery.googleapis.com/projects/{project_id}/datasets/{bq_dataset}/tables/orders",
    ]

    url = f"https://dataplex.googleapis.com/v1/projects/{project_id}/locations/{kc_location}:lookupContext"
    payload = {
        "resources": resources,
        "options": {
            "format": "yaml",
            "context_budget": "6000",
        },
    }

    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )

    print(f"==> Calling Knowledge Catalog LookupContext API for {len(resources)} tables...")
    with request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))

    print("\n=== LLM-READY YAML CONTEXT RETURNED BY KNOWLEDGE CATALOG ===\n")
    print(result.get("context", "(Empty context — verify roles/dataplex.catalogViewer and table location)"))


if __name__ == "__main__":
    main()
