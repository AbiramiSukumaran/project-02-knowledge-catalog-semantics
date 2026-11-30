#!/usr/bin/env python3
"""Connects directly to Google Cloud's hosted Knowledge Catalog Remote MCP Server
(`https://dataplex.googleapis.com/mcp`) using the stateless MCP `2026-07-28`
Streamable HTTP specification to inspect available catalog discovery tools.

Verified against: https://docs.cloud.google.com/knowledge-catalog/docs/use-remote-mcp
"""

from __future__ import annotations

import json
from urllib import request

MCP_ENDPOINT = "https://dataplex.googleapis.com/mcp"
MCP_PROTOCOL_VERSION = "2026-07-28"


def list_remote_mcp_tools() -> list[dict]:
    '''Invokes `tools/list` on the Knowledge Catalog Remote MCP server (unauthenticated discovery).'''
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list",
        "params": {
            "_meta": {
                "io.modelcontextprotocol/protocolVersion": MCP_PROTOCOL_VERSION,
            }
        },
    }
    req = request.Request(
        MCP_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
            "Mcp-Method": "tools/list",
        },
    )
    with request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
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
