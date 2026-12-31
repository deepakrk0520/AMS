# P17-T06 - Agent Workflow Evaluation

The right answer can be found in a bad way. So the way is examined, too.

| Grade | Rule | Baseline |
|---|---|---|
| ends in time | Fewer than 12 tool calls in each round. An agent that has to be stopped did not know what it was looking for | 22 of 25 |
| repeats no question | No tool is asked the same thing twice | 19 of 25 |

One round is: collect evidence, then diagnose. If the diagnosis has open questions, there is a second round.

## What the evaluation has changed

| Seen | Reason | Solution in `ams_ai/agents/middleware.py` |
|---|---|---|
| Some investigations ended without an answer | The agent used all 10 questions for tools | `AnswerInTime`: with the last question, it gets no tools and has to answer |
| The same question again and again | Small models forget what they have asked | `RefuseRepeats`: the second time it gets "You have already asked this" |

In the first run, 4 of 12 investigations ended in time. In the baseline it was 22 of 25. Two other things have changed in between: the prompt says how many calls are normal, and the rule now counts for each round. So not all of the progress comes from the agent.

All six repeated questions are from investigations with **two rounds**. `RefuseRepeats` looks at one round only, because the second round is a new conversation. It gets the findings of the first one, but not the list of questions.

## Decisions

- **Rules in code instead of a request in the prompt.** "Do not repeat yourself" in the prompt did not work reliably. Middleware always works.
- **No prescribed order of tools**, see [P15-T07](P15-T07-ai-workflow-evaluation.md).

## Known limits

- The second round could get the questions of the first one. That would save time in the slowest cases.
