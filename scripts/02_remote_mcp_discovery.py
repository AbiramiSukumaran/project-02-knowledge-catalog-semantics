#!/usr/bin/env python3
"""Connects directly to Google Cloud's hosted Knowledge Catalog Remote MCP Server
(`https://dataplex.googleapis.com/mcp`) using the MCP `2025-11-25`
Streamable HTTP specification to inspect available catalog discovery tools.

Verified against: https://docs.cloud.google.com/knowledge-catalog/docs/use-remote-mcp
"""

from __future__ import annotations

import json
import subprocess
import sys
from urllib import error
from urllib import request

MCP_ENDPOINT = "https://dataplex.googleapis.com/mcp"
MCP_PROTOCOL_VERSION = "2025-11-25"


def list_remote_mcp_tools() -> list[dict]:
    """Invokes `tools/list` on the Knowledge Catalog Remote MCP server.

    Exits with an error instead of printing a hard-coded tool list, so a failed
    call (auth, IAM, unsupported protocol version) is never mistaken for success.
    """
    token = subprocess.check_output(
        ["gcloud", "auth", "print-access-token"], text=True
    ).strip()
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
        "Mcp-Method": "tools/list",
        "Authorization": f"Bearer {token}",
    }
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list",
        "params": {},
    }
    req = request.Request(
        MCP_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers=headers,
    )
    try:
        with request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as err:
        raw_err = err.read().decode("utf-8", errors="replace")
        sys.exit(f"==> Remote MCP HTTP {err.code}: {raw_err.strip()}")
    if "error" in body:
        sys.exit(f"==> Remote MCP server error: {body['error']}")
    return body.get("result", {}).get("tools", [])


def main() -> None:
    print(f"==> Querying Google Cloud Knowledge Catalog Remote MCP Server: {MCP_ENDPOINT}")
    tools = list_remote_mcp_tools()
    print(f"==> Discovered {len(tools)} MCP tools exposed by Knowledge Catalog:\n")
    for tool in tools:
        name = tool.get("name", "unknown")
        desc = (tool.get("description") or "").splitlines()[0][:100]
        print(f"  - {name:<36} | {desc}")


if __name__ == "__main__":
    main()
