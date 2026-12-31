# P12-T01 - Guardrails Architecture

## Goal

The AI may be wrong, and somebody may try to control it. In both cases, nothing bad should happen.

## The main idea

**Assume that the model does what an attacker wants.** Then ask what this attacker can reach. Everything that must not happen is prevented by ordinary code, because no text can talk code
out of its rules.

## The layers

```
alerts, logs, comments, runbooks
      |
      |  1. clean the text, withhold orders to an AI, remove secrets        ams_ai/guardrails
      v
   the model        2. only reading tools, limited number of calls      agents/tools.py, ams_mcp
      |
      |  3. check form and content of the answer                        ams_ai/guardrails/output.py
      v
   AMS API          4. own rules: risk, approver, forbidden actions     ams/actions/policy.py
      |
      v
   a person         5. approves or rejects, in time and on the record   ams/actions/service.py
```

This is called **defence in depth**: each layer has holes, but they are in different places.

## Which layer can be trusted?

| Layer | Kind | Can it be tricked? |
|---|---|---|
| 1, marking | Guess (patterns) | Yes. It recognises 16 of our 22 examples |
| 1, removing secrets | Guess (patterns) | Partly. Names in ordinary sentences stay |
| 2, tools | Rule | No tool can change anything |
| 3, output | Rule | It does not understand the meaning |
| 4, rules of AMS | Rule | The list of forbidden words is not complete |
| 5, person | Judgement | People can be deceived. So they see all reasons and warnings |

## Two services, two checks

The AI backend checks its own answers. AMS checks them **again** and trusts nothing: not even the risk that the AI names. If somebody takes over the AI backend, the rules of AMS still
apply.

## Alternatives

| Alternative | Why not |
|---|---|
| A second model as a guard | Costs money for each question, and can be tricked with the same methods |
| A library such as NeMo Guardrails or Guardrails AI | A large dependency for a few rules. Ours can be read in ten minutes |
| A policy engine such as Open Policy Agent | Good for many services with shared rules. Here, one Python function is enough |

## Tickets

[Input](P12-T02-input-validation.md), [prompt injection](P12-T03-prompt-injection.md), [output](P12-T04-output-validation.md),
[tools](P12-T05-tool-access.md), [risk](P12-T06-risk-scoring.md), [approval](P12-T07-human-approval.md),
[redaction](P12-T08-redaction.md), [audit](P12-T09-audit-policy.md), [evaluation](P12-T10-security-evaluation.md)
