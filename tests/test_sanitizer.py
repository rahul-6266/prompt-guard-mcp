"""Tests for prompt-guard-mcp sanitizer and MCP server protocol."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from prompt_guard_mcp.sanitizer import estimate_tokens, redact_secrets
from prompt_guard_mcp.server import handle_request


class TestPromptGuardMCP(unittest.TestCase):
    def test_redacts_api_keys_and_tokens(self) -> None:
        sample = "AWS=AKIA1234567890ABCDEF GH=ghp_1234567890abcdefghij"
        res = redact_secrets(sample)
        self.assertEqual(res["total_redactions"], 2)
        self.assertIn("[REDACTED_AWS_ACCESS_KEY]", res["redacted_text"])
        self.assertIn("[REDACTED_GITHUB_TOKEN]", res["redacted_text"])
        self.assertNotIn("AKIA1234567890ABCDEF", res["redacted_text"])

    def test_estimate_tokens(self) -> None:
        stats = estimate_tokens("Hello world\nSecond line")
        self.assertEqual(stats["words"], 4)
        self.assertEqual(stats["lines"], 2)
        self.assertGreater(stats["estimated_tokens"], 0)

    def test_mcp_tools_call(self) -> None:
        resp = handle_request({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "redact_secrets", "arguments": {"text": "key=AKIA1234567890ABCDEF"}},
        })
        payload = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(payload["total_redactions"], 1)


if __name__ == "__main__":
    unittest.main()
