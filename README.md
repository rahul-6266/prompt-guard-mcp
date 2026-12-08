# prompt-guard-mcp

**Zero-dependency MCP (Model Context Protocol) AI plugin for Claude, ChatGPT, and Cursor that redacts secrets and estimates token usage before prompting.**

## Features

- **Secret Redaction (`redact_secrets`):** Detects and redacts AWS keys, GitHub PATs, Anthropic/OpenAI keys, Bearer JWTs, and private keys.
- **Token Estimation (`estimate_tokens`):** Reports characters, words, lines, and approximate token counts.
- **Zero External Dependencies:** Pure Python 3.10+ standard library over stdio JSON-RPC 2.0.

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
