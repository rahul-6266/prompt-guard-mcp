"""Zero-dependency MCP (Model Context Protocol) JSON-RPC 2.0 stdio server."""

from __future__ import annotations

import json
import sys
from typing import Any

from prompt_guard_mcp import __version__
from prompt_guard_mcp.sanitizer import estimate_tokens, redact_secrets

TOOLS: list[dict[str, Any]] = [
    {
        "name": "redact_secrets",
        "description": "Scan text/code/logs and redact API keys, GitHub tokens, JWTs, and private keys.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Input text, code, or logs to sanitize"}
            },
            "required": ["text"],
        },
    },
    {
        "name": "estimate_tokens",
        "description": "Estimate character, word, line, and approximate LLM token counts for a prompt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Input text to measure"}
            },
            "required": ["text"],
        },
    },
]


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Handle a single JSON-RPC 2.0 MCP request."""
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "prompt-guard-mcp", "version": __version__},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        text = args.get("text", "")

        if name == "redact_secrets":
            res = redact_secrets(text)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2)}]},
            }

        if name == "estimate_tokens":
            res = estimate_tokens(text)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2)}]},
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Unknown tool: {name}"},
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    """Run stdio JSON-RPC loop."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
