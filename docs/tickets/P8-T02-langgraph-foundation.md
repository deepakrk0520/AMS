# P8-T02 - LangGraph Foundation

## Goal

Describe an investigation as a graph, so that its steps are visible, testable and can be resumed.

## Three ideas of LangGraph

| Idea | Here |
|---|---|
| **State** | The class `Investigation`: everything that is known so far |
| **Node** | A function that reads the state and returns what it adds, for example `diagnose` |
| **Edge** | Who comes next. A conditional edge decides that with a function |

```python
graph.add_node("diagnose", self.diagnose)
graph.add_edge("collect_evidence", "diagnose")
graph.add_conditional_edges("diagnose", next_after_diagnosis)
```

A new value normally replaces the old one. `Annotated[list[Finding], add]` says that new findings are *added* to
the list. LangGraph calls this a reducer.

## LangChain or LangGraph?

Both. LangChain's agents are for open tasks, where the model decides the next step: "look for evidence".
LangGraph is for the fixed way around them, where *we* decide the next step.

## Code

| File | Contains |
|---|---|
| `workflow.py` | State, nodes and edges |
| `investigator.py` | The use case: start, resume, clean up |
| `watcher.py` | Finds waiting incidents (P7-T07) |

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py
```
