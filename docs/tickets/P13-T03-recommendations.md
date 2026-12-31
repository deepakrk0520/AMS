# P13-T03 - Remediation Recommendation Engine

## Goal

Propose an action that fits the cause, that AMS can really do, and that has helped before.

## Who decides what

1. AMS lists the actions that it could run for this incident, each with `tried` and `helped`.
2. The planning agent chooses one, or none. It names `kind` and `target`.
3. AMS checks the choice again and scores the risk. An action that did not help the last time gets 20 more points.

The agent can propose other things, too. Then AMS shows them as before, and people do them by hand.

## When an action is runnable

All of these must be true (`is_runnable`):

- Remediation is switched on.
- The kind is in the catalog: RESTART or SCALE.
- The target is on the list `AMS_REMEDIATION_TARGETS`.
- The target is the service of the incident, or one that it depends on.

## Why the text comes from AMS

The AI writes the title and the reason. What will really happen is a separate sentence, which AMS makes from kind and target (`command`). A person approves that sentence. So a friendly title cannot hide another action.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "known_actions or experience or depends"
```

## Known limits

- Experience needs numbers. After two or three attempts, "helped" says little.
- SCALE is offered also for a container without a CPU limit. It then ends as ABORTED, with the reason.
- The new prompts have not run with a real model yet.
