# P7-T01 - AI Backend Project Structure

## Goal

A separate, small project for everything that has to do with language models.

## Delivered

- Project `ai/ams-agents` with the package `ams_ai`, set up like `ai/ams-api`: Python 3.15, uv, ruff
  and pytest.
- Ports and adapters as the architecture. See the [README](../../ai/ams-agents/README.md) for the files.

## How it works

```
 api.py ----+                                  +---> adapters/ams_client.py ----> AMS API
            +--> analyzer.py --> domain.py ----+
 watcher.py +     (use case)      (ports)      +---> decorators.py --> adapters/openai_model.py --> OpenAI

 app.py creates all of them and connects them
```

The core (`domain.py`, `analyzer.py`, `watcher.py`) knows neither OpenAI nor HTTP. It says what it needs
as two interfaces, `LanguageModel` and `Incidents`. The adapters fulfil them.

## Design patterns

| Pattern | Where | Problem it solves |
|---|---|---|
| Ports and Adapters (Hexagonal) | `domain.py`, `adapters/` | The core stays the same when the provider changes, and can be tested without a network |
| Dependency Injection | all constructors | Each part gets its partners; nothing is created or looked up inside |
| Composition Root | `app.py` | One place shows how everything is connected |

**Alternative considered:** simple modules with global clients. That was the first version. It was
shorter, but tests had to replace global variables, and OpenAI's errors reached every file.

**Trade-off:** more files and one more step to follow. It pays off because Phase 8 adds more agents
that use the same ports.

## Decisions

- **Separate from the AMS API.** AMS keeps working when the AI is down, and only this service has the
  OpenAI key.
- **`Protocol` instead of base classes.** Python checks by shape: a class with the right methods fits,
  without inheriting.
- **`async` functions here, normal ones in the AMS API.** This service mostly waits for answers over
  the network, sometimes for minutes, and has no database.
- **No LangChain yet.** One question with one answer does not need it. It comes with the agents in
  Phase 8.

## Verify

```bash
cd ai/ams-agents
uv run pytest
```

## Later changes

Phase 8 replaced the single question by three agents. See the current structure in the
[README](../../ai/ams-agents/README.md).
