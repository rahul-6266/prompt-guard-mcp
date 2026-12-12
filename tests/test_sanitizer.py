"""Tests for prompt-guard-mcp sanitizer and MCP server protocol."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from prompt_guard_mcp.sanitizer import estimate_tokens, redact_secrets
from prompt_guard_mcp.server import MAX_TEXT_LENGTH, handle_request


class TestPromptGuardMCP(unittest.TestCase):
    def test_redacts_api_keys_and_tokens(self) -> None:
        sample = (
            "AWS=AKIA1234567890ABCDEF "
            "GH=ghp_1234567890abcdefghij "
            "OAI=sk-proj-abcdefghijklmnopqrstuvwxyz1234 "
            "ANT=sk-ant-api03-abcdefghijklmnop"
        )
        res = redact_secrets(sample)
        self.assertEqual(res["total_redactions"], 4)
        self.assertIn("[REDACTED_AWS_ACCESS_KEY]", res["redacted_text"])
        self.assertIn("[REDACTED_GITHUB_TOKEN]", res["redacted_text"])
        self.assertIn("[REDACTED_OPENAI_KEY]", res["redacted_text"])
        self.assertIn("[REDACTED_ANTHROPIC_KEY]", res["redacted_text"])
        self.assertNotIn("AKIA1234567890ABCDEF", res["redacted_text"])

    def test_estimate_tokens(self) -> None:
        stats = estimate_tokens("Hello world\nSecond line")
        self.assertEqual(stats["words"], 4)
        self.assertEqual(stats["lines"], 2)
        self.assertGreater(stats["estimated_tokens"], 0)
        self.assertEqual(estimate_tokens("")["estimated_tokens"], 0)

    def test_mcp_tools_list_annotations(self) -> None:
        resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = resp["result"]["tools"]
        self.assertEqual(len(tools), 2)
        for tool in tools:
            ann = tool.get("annotations")
            self.assertIsInstance(ann, dict)
            self.assertIs(ann.get("readOnlyHint"), True)
            self.assertIs(ann.get("destructiveHint"), False)
            self.assertIs(ann.get("idempotentHint"), True)
            self.assertIs(ann.get("openWorldHint"), False)

    def test_mcp_tools_call(self) -> None:
        resp = handle_request({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "redact_secrets", "arguments": {"text": "key=AKIA1234567890ABCDEF"}},
        })
        payload = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(payload["total_redactions"], 1)

        resp_tok = handle_request({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "estimate_tokens", "arguments": {"text": "one two three"}},
        })
        tok_payload = json.loads(resp_tok["result"]["content"][0]["text"])
        self.assertEqual(tok_payload["words"], 3)

    def test_mcp_initialize_and_ping(self) -> None:
        init_resp = handle_request({"jsonrpc": "2.0", "id": 10, "method": "initialize"})
        self.assertEqual(init_resp["result"]["protocolVersion"], "2024-11-05")
        ping_resp = handle_request({"jsonrpc": "2.0", "id": 11, "method": "ping"})
        self.assertEqual(ping_resp["result"], {})

    def test_input_validation_errors(self) -> None:
        bad_missing = handle_request({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "redact_secrets", "arguments": {}},
        })
        self.assertEqual(bad_missing["error"]["code"], -32602)

        bad_type = handle_request({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "estimate_tokens", "arguments": {"text": 123}},
        })
        self.assertEqual(bad_type["error"]["code"], -32602)

        bad_len = handle_request({
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "redact_secrets", "arguments": {"text": "a" * (MAX_TEXT_LENGTH + 1)}},
        })
        self.assertEqual(bad_len["error"]["code"], -32602)

        bad_req = handle_request(["not", "an", "object"])  # type: ignore[arg-type]
        self.assertEqual(bad_req["error"]["code"], -32600)


if __name__ == "__main__":
    unittest.main()
