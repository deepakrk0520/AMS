# P17-T15 - Automated Evaluation Pipeline in CI/CD

| | `Jenkinsfile`, every build | `Jenkinsfile.evaluation`, started by a person |
|---|---|---|
| Runs | Tests of the examiners, guardrails, search by words, risk rules | The agents solve all cases, then the report |
| Model | none | OpenAI, or the free one |
| Time | under a minute | about an hour with the free model and two repetitions |
| Fails if | a measurement falls below its goal | a goal is missed, or something is clearly worse than the baseline |
| Result | the log | `latest.json` and `report.html`, kept by Jenkins |

New in this phase:

- The risk rules are measured in every build ([P17-T11](P17-T11-risk-classification.md)).
- The evaluation can use the free model. The agent of Jenkins then needs Docker Model Runner, so a computer with a fast graphics chip.
- The report decides whether the pipeline fails, not the run. So there is a page even after a bad result, and that is when people need it most.

## Decisions

- **The expensive part has no trigger.** An hour for each commit is too slow, and with OpenAI it costs money. A person starts it before a change of a prompt, a tool or the model is merged.
- **The result is not saved in Git by the pipeline.** A person has to look at it first ([P17-T13](P17-T13-regression-suite.md)).
- **Jenkins, and not GitHub Actions,** because the project already uses it.

## Known limits

- The pipelines have never run in a Jenkins. The commands of the evaluation were run on a Mac, one of them in the same container.
- Nothing forces a person to start it. A rule "no change of a prompt without a report" would have to be checked by reviewers.
