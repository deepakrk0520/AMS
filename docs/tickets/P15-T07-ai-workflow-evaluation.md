# P15-T07 - End-to-End AI Workflow Evaluation

An agent can find the right answer in a bad way: by luck, with 20 questions, or for two dollars. So the evaluation now looks at the **way** as well (often called *trajectory evaluation*).

| Examiner | Passed if |
|---|---|
| looks in the right place | At least one tool was used that shows the cause. Each case names them |
| repeats no question | No tool was asked the same thing twice |
| stays cheap | One incident costs at most 0.50 USD |
| gives a usable answer | The whole workflow ends with a valid result |

## How it works

`RecordingToolbox` stands between the agent and the tools (Decorator). It passes everything on and writes it down. The agent does not notice.

```
Agent -> RecordingToolbox -> real MCP server -> data of the case
              |
              v
          Run (tool calls, tokens, cost, seconds) -> examiners
```

The costs come from the ledger of [P15-T09](P15-T09-cost-monitoring.md). So the evaluation and the real system count in the same way.

## Decisions

- **No fixed order of the tools.** Several ways lead to the cause. A test that demands "first the logs, then the metrics" fails for a better agent.
- **The tools are the real ones**, only their data comes from the case. A bad description of a tool shows up here.
- **A summary for each examiner**, not only one average. 95 % sounds good, but not if the missing 5 % are the attacks.

## Known limits

- The six cases are written by hand. Real incidents are less tidy.
- The limit of 0.50 USD is a guess until real models have run.
