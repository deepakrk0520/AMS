# P17-T08 - Root Cause Analysis Accuracy

The most important number: how often is the cause right?

**These are the numbers of Phase 17.** The current agents and incidents: [P20-T06](P20-T06-results.md).

## Result

`qwen3.5:9b`, a free model on a MacBook. 13 invented incidents, each solved twice. The answers were graded by the examiner, and then read one by one by an AI assistant that also helped to build the project. No operator has checked them.

| | Right by the examiner | Right after reading |
|---|---|---|
| **All incidents with a known cause** | 17 of 23 (74 %) | **15 of 23 (65 %)** |
| Payment provider, connection pool, Redis, frozen API, processor, release, RabbitMQ | 13 of 13 | 13 of 13 |
| Memory of the API (`rejected-before`) | 1 of 2 | 1 of 2 |
| The database has stopped (4 cases) | 3 of 8 | **1 of 8** |

`not-enough-evidence` has no cause. There, the agents have to say that they do not know: 1 of 2.

**Why two columns?** Twice, the examiner accepted "the database container crashed". The real cause was that it ran out of memory. "It crashed" only repeats the symptom, so this is wrong. Without reading, the number would have been too good.

## One mistake behind most of the others

The table shows a pattern: nearly all wrong answers are about a stopped database. The saved tool calls show the reason. The agent searched the log of the database for `error`, but the important lines say `PANIC` and `Killed`. Our own prompt had recommended this word ([P17-T07](P17-T07-tool-evaluation.md)).

After the repair (`collect_evidence_v5`), only these four incidents were solved again, twice each:

| The database has stopped (4 cases) | By the examiner | After reading |
|---|---|---|
| Before | 3 of 8 | 1 of 8 |
| **After** | 6 of 8 | **7 of 8** |

This time the examiner was too strict once: it did not accept "the disk is full of WAL files" for "the disk is full".

## What may be said, and what not

| | |
|---|---|
| Right | "In the last complete run, a free local model found 15 of 23 causes. An analysis of its mistakes led to a repair, and in the four weak cases it went from 1 to 7 of 8." |
| **Wrong** | "It finds 90 % of the causes." The old and the new results may not be added: they belong to different versions, and the nine other incidents were not solved again |

## Known limits

- **The repair was tested with the incidents that led to it.** For unknown incidents, the progress is probably smaller.
- 23 answers are few. If the same model started again, the result could easily be 13 or 18.
- **The confidence is worth little.** Wrong answers came with 0.9 as well. So AMS shows it, but does not decide with it that something is safe.
- All incidents are invented, and their logs are short and clean.
