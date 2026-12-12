# prompt-guard-mcp

[![M8ven Score](https://m8ven.ai/badge/mcp/rahul-6266-prompt-guard-mcp-qtdh7w?v=05b98eea4ce75c3fcf5bda4c73b6ef1a)](https://m8ven.ai/mcp/rahul-6266-prompt-guard-mcp-qtdh7w?s=readme)

**Zero-dependency MCP (Model Context Protocol) AI plugin for Claude, ChatGPT, and Cursor that redacts secrets and estimates token usage before prompting.**

## Features

- **Secret Redaction (`redact_secrets`):** Detects and redacts AWS keys, GitHub PATs, Anthropic/OpenAI keys (`sk-` and `sk-proj-`), Bearer JWTs, and private keys.
- **Token Estimation (`estimate_tokens`):** Reports characters, words, lines, and approximate token counts.
- **MCP Tool Annotations:** Declares explicit boolean `readOnlyHint`, `destructiveHint`, `idempotentHint`, and `openWorldHint` hints on every tool matching its pure in-memory behavior.
- **Zero External Dependencies:** Pure Python 3.10+ standard library over stdio JSON-RPC 2.0, with no network calls or filesystem access and a 1,000,000-character input size limit.

## Tools & Annotations

| Tool | `readOnlyHint` | `destructiveHint` | `idempotentHint` | `openWorldHint` | Behavior |
|---|---|---|---|---|---|
| `redact_secrets` | `true` | `false` | `true` | `false` | Pure in-memory regex redaction |
| `estimate_tokens` | `true` | `false` | `true` | `false` | Pure in-memory text/token counting |

## Installation

```bash
pip install -e .
```

## Claude Desktop / Cursor / MCP Configuration

```json
{
  "mcpServers": {
    "prompt-guard": {
      "command": "python",
      "args": ["-m", "prompt_guard_mcp"]
    }
  }
}
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
