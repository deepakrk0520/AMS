# AiAnswersUnusable: many answers of the language model cannot be used

## Symptoms

The alert `AiAnswersUnusable` fires: more than 20 % of the answers have the wrong form, are cut off or are refused.
These incidents get no analysis, but the answers have to be paid.

## Checks

1. Which reason is in the logs of `ams-ai`? Search for `UnusableAnswer`.
2. Were the answers cut off? Then the log says `incomplete`, and the limit `AI_MAX_OUTPUT_TOKENS` is too low.
3. Was the model, a prompt or an answer type changed shortly before?
4. Is it only one agent? Compare `ams_ai_questions_total` by `agent` and `outcome`.

## Solutions

- Cut off: raise `AI_MAX_OUTPUT_TOKENS`. Risk: LOW. The daily budget still limits the costs.
- After a change of the model or a prompt: go back to the version before. Risk: LOW.
- OpenAI refuses the requests: compare the tools and answer types with its documentation. Risk: LOW.
