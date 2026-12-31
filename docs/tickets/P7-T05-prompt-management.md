# P7-T05 - Prompt Management

## Goal

Treat the instructions for the model like code: readable, versioned and traceable.

## How it works

- Each prompt is a text file in `ams_ai/prompts/`, for example `analyse_incident_v1.md`.
- `prompts.load("analyse_incident_v1")` reads it.
- The name of the prompt is stored with each analysis (`gpt-6.2-sol, analyse_incident_v1`) and shown
  in the AMS pages. So it stays clear which instructions led to which answer.

**To change a prompt,** copy the file to `..._v2.md`, edit the copy, and change the name in
`analyzer.py`. The old file stays, so that older analyses can still be explained.

## What the prompt demands

- Evidence only from the data, never invented.
- A confidence below 0.5 if the data shows only a symptom.
- Checks before changes in the recommended steps.
- To say so when the data is not enough.

## Protection against foreign instructions

Alerts and comments may contain text from strangers, such as "ignore your instructions". Three things
limit what this can do:

1. Instructions and data are sent separately, and the prompt says that the data is not a message.
2. The answer has a fixed form (P7-T06).
3. The service can only add an analysis. It cannot change or start anything.

This is a first protection, not a complete one. More follows in Phase 12.

## Out of scope

Comparing prompts by measured quality.

## Later changes

Phase 8 replaced the single question by three agents. Each has its own prompt. AMS shows `investigation_v1`, the version
of the whole workflow (`WORKFLOW_VERSION` in `app.py`). Increase it when a prompt changes. The quality of prompts can be
measured now ([P8-T09](P8-T09-agent-evaluation.md)).

More protection against such texts came with [P12-T03](P12-T03-prompt-injection.md).
