"""Zero-dependency MCP (Model Context Protocol) JSON-RPC 2.0 stdio server."""

from __future__ import annotations

import json
import sys
from typing import Any

from prompt_guard_mcp import __version__
from prompt_guard_mcp.sanitizer import estimate_tokens, redact_secrets

MAX_TEXT_LENGTH = 1_000_000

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
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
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
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
]


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Handle a single JSON-RPC 2.0 MCP request."""
    if not isinstance(req, dict):
        return _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object")

    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params")
    if params is None:
        params = {}
    elif not isinstance(params, dict):
        return _jsonrpc_error(req_id, -32602, "Invalid params: expected JSON object")

    if method == "notifications/initialized":
        return None

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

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
        args = params.get("arguments")
        if args is None:
            args = {}
        elif not isinstance(args, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid params: arguments must be an object")

        if name not in ("redact_secrets", "estimate_tokens"):
            return _jsonrpc_error(req_id, -32601, f"Unknown tool: {name}")

        if "text" not in args or not isinstance(args["text"], str):
            return _jsonrpc_error(req_id, -32602, "Invalid params: 'text' must be a string")

        text = args["text"]
        if len(text) > MAX_TEXT_LENGTH:
            return _jsonrpc_error(
                req_id,
                -32602,
                f"Invalid params: 'text' exceeds maximum length of {MAX_TEXT_LENGTH} characters",
            )

        res = redact_secrets(text) if name == "redact_secrets" else estimate_tokens(text)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2)}]},
        }

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def main() -> int:
    """Run stdio JSON-RPC loop."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps(_jsonrpc_error(None, -32700, "Parse error")) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
