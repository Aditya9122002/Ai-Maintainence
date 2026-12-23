# Requirements and load estimate

Status: draft, 2026-12-23. Every input below is an assumption about an imagined company. Only the arithmetic is solid.

## Functional

1. Accept a fault description and an equipment ID
2. Gather evidence from manuals and records
3. Return likely causes with sources, or say evidence is missing
4. Draft a work order, and save it only after approval

## Non-functional

| Area | Starting target |
|---|---|
| Speed | First progress shown within 2 s, full diagnosis within 30 s for 95% of questions |
| Failure | If one source is down, still answer and say what's missing |
| Security | Read-only access to records, and only approvers can approve |
| Audit | Log every question, source used and approval |

## Load estimate

Assumptions: 200 engineers, 5 questions each per day, 5 LLM calls per question, 4,000 input tokens per call, 20 s per answer, peak is 10 times the average.

| What | Calculation | Result |
|---|---|---|
| Questions per day | 200 x 5 | 1,000 |
| Average rate | 1,000 / 86,400 s | 0.0116 per s, about 1 every 86 s |
| Peak rate | 0.0116 x 10 | 0.116 per s, about 7 per minute |
| In progress at peak (Little's Law) | 0.116 per s x 20 s | about 2-3 |
| LLM calls at peak | 7 x 5 | about 35 per minute |
| Input tokens per day | 1,000 x 5 x 4,000 | 20 million |

**Conclusion:** one server and one PostgreSQL database are enough. Tokens drive the cost.

## At 100x (design only)

About 700 questions and 3,500 LLM calls per minute at peak, with about 230 questions in progress.

| Part | Problem first? | Why |
|---|---|---|
| PostgreSQL | No | At an assumed 10 simple, indexed queries per question, about 117 per second |
| API server | No | Mostly waiting on the LLM, and we can add servers |
| LLM provider | **Yes** | About 14 million input tokens per minute. The provider sets the limits, we can't add capacity ourselves, and cost grows with every call |

Options to study later: fewer calls per question, smaller models for easy steps, caching, a queue, a second provider.
