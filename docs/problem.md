# Problem definition

Status: ideation draft, 2026-12-22. Drafted by Claude, reviewed by Aditya.

## Problem statement

When equipment fails, an engineer must quickly decide whether to keep it running, shut it down or repair it. The same symptom can have many causes, and the evidence needed to tell them apart is scattered across manuals, repair history and sensor readings. Less experienced engineers often fall back on the usual fix, which wastes hours and parts and can damage equipment.

We will build an assistant that gathers this evidence, suggests likely causes with sources, says when it isn't sure, and drafts a work order that a human must approve.

**Unverified assumption:** "often" is our guess. We have no data on how frequently engineers pick the wrong fix.

## Example (invented)

Chiller 6 has high condenser pressure at 2:10 am. The usual fix is cleaning the condenser tubes.

| Source | What it adds |
|---|---|
| Manual | The possible causes and normal ranges, for any chiller of this model |
| Repair history | Tubes were cleaned twice, and the fault came back within days |
| Sensor readings | Water flow is at 62%, tower water temperature is normal |

Together they point to the pump or strainer first. This is not proof: badly clogged tubes can also reduce flow. No single source was enough.

## Research question

Does a knowledge graph improve a maintenance agent, or is any structured data enough?

If SQL and the graph score the same, the project has not failed. We would choose SQL, because it is one less database to run and keep in sync. With few questions, a tie means "no difference found on this test", not "they are equal".

## Question types

| Type | Example | Way to answer |
|---|---|---|
| Document lookup | What is the normal condenser pressure range? | Find a passage in a document |
| Count or filter | How many times did Chiller 6 fail in the last 12 months? | Query records |
| Multi-hop | Which other machines use the same pump, and have any had this fault? | Follow connections (SQL joins can also do this) |
| Combined evidence | Pressure is high and the tubes were just cleaned. What next? | Combine several sources |
| Unanswerable | On what date will Chiller 6 fail next? | Refuse and explain why |

These examples are invented. The real questions must come from the dataset, once we have inspected it.

## Why an agent?

Lookups and counts don't need one. Diagnosis might, because the next check depends on the last result. We start simple and keep the agent only if it scores better.

## Scope

| It must | It must never |
|---|---|
| Suggest likely causes with sources | Control equipment |
| Say when evidence is missing | Save a work order without approval |
| Draft a work order | Invent readings, history or sources |

**Why a human approves:** the assistant can be confident but wrong. A wrong work order costs far more than a short review, and a person must own a safety decision.

**Not building:** failure-date prediction, live sensor streaming, a mobile app.

## Success measures

- Correct answers, scored separately for each question type
- Sources that really support the answer
- Correct refusals on unanswerable questions
- Zero work orders saved without approval
- Time and cost per question

Targets will be set after measuring the V0 baseline.
