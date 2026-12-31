# P17-T07 - MCP Tool Selection and Execution Evaluation

| Grade | Rule | Usual name | Baseline |
|---|---|---|---|
| looks in the right place | At least one tool was used that can show the cause | Tool selection accuracy | 23 of 23 |
| asks correctly | At most a quarter of the calls fails (wrong name, wrong argument, wrong PromQL) | Tool call accuracy | 25 of 25 |

The agents use the real MCP server with its real descriptions. Only the data behind it comes from the case. In the middle, one investigation needs 9 calls. `search_logs` is asked most often, then `query_metric`.

## Full marks, and still wrong

Both grades are perfect, but six causes were wrong. How is that possible?

In all six investigations with a full database disk, the agent chose the right tool, `search_logs`, and the right container. But it asked for lines with the word `error`. The line that explains everything is:

```
PANIC could not write to file "pg_wal/xlogtemp.71": No space left on device
```

It does not contain `error`. Five investigations stopped there and answered "the database is down". One asked again with an empty text, and found the cause.

**The right tool with the wrong question is as bad as the wrong tool.** And our own prompt had recommended the word `error`. The repair is in `collect_evidence_v5`: if a system is down, read its log with an empty text. The effect is in [P17-T08](P17-T08-root-cause-accuracy.md).

## Known limits

- The grades look at the tool, not at the question. "Finds the cause" shows the difference, but not the reason. A person has to read the tool calls, which are saved in each result.
- Recorded data never answers slowly and never fails. How the agents live with a broken tool is tested in `tests/test_agents.py`.
