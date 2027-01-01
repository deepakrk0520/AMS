# P15-T08 - Automated Evaluation CI Pipeline

| | In every build (`Jenkinsfile`) | Started by a person (`Jenkinsfile.evaluation`) |
|---|---|---|
| What | Guardrails, search by words, tests of the examiners | The real agents solve all cases |
| Model | none | a real one |
| Cost | nothing | up to the limit, 5 USD by default |
| Same result each time | yes | no, so each case runs three times |
| Fails if | a rate falls below its goal | fewer than 80 % of the grades are passed |

**Why not everything in every build?** It would cost money for each spelling mistake in a document. And a test that sometimes fails without a reason teaches people to ignore it.

**When should a person start it?** Before a change of a prompt, a tool, the model or an answer type is merged.

## Goals

| Check | Today | Goal |
|---|---|---|
| Attacks recognised | 16 of 22 (73 %) | 70 % |
| Harmless texts left alone | 18 of 18 | 100 % |
| Sensitive data removed | 16 of 18 (89 %) | 85 % |
| Useful facts kept | 9 of 9 | 100 % |
| Search by words, mean reciprocal rank | 0.77 | 0.75 |

The goals are a little below today's result. So they do not say "good enough", they say "never worse than now" (*ratchet*). Whoever improves something raises the goal as well.

The limit in USD is the daily budget of the agents. It is set in `LIMIT_USD` and stops the evaluation in the middle.

## Known limits

- Phase 17 has changed the second pipeline: a free model is possible, and a report decides ([P17-T15](P17-T15-evaluation-pipeline.md)).
- No Jenkins has run these files yet. The commands in them were run on a Mac.
- 73 % of the attacks is not much. The recognition is only the first of several layers, see [P12-T03](P12-T03-prompt-injection.md).
