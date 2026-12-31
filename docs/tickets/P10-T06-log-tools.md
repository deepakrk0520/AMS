# P10-T06 - Log Analysis Tools

## Goal

Find the right lines among thousands.

| Tool | Answers |
|---|---|
| `list_containers` | Whose logs are there? |
| `search_logs` | Which are the latest lines with this text? |
| `count_logs` (new) | How many lines with this text, over time? |

`count_logs` shows when a problem began. That takes 20 numbers instead of thousands of lines, which is faster and cheaper.

## Safety

- The model gives a container and a text, never a query. Both are escaped, so a quotation mark cannot change the query.
- At most 30 lines with 500 characters each.
- Email addresses are removed before anything is sent to the language model.
- Lines are data. The prompt says not to follow instructions in them.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_agents.py tests/test_mcp.py
```
