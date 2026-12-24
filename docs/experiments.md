# Experiments

## Run 1, 2026-12-23: thrown away

SQL often found the right number, but the final answer was nonsense ("Pivot" instead of 45). The model could not connect a bare `{"count": "45"}` to the question. Fix: results in plain words and a simpler answer prompt. On 6 count and stock questions with the right evidence, 6 were then correct, up from 3.

## Run 2, 2026-12-23: first comparison

Settings: `llama3.2:3b` on a laptop CPU, temperature 0, 30 questions, **one run**.

| Version | Total | Lookup | Count | Multi-hop | Combined | Unanswerable | Held out | p50 | p95 |
|---|---|---|---|---|---|---|---|---|---|
| v0 no evidence | 5/30 | 0/6 | 0/7 | 0/7 | 0/5 | 5/5 | 1/8 | 4.0 s | 4.9 s |
| v1 vector search, manuals only | 10/30 | 5/6 | 0/7 | 0/7 | 0/5 | 5/5 | 3/8 | 22.8 s | 31.7 s |
| A hybrid search, manuals and records | 11/30 | 5/6 | 1/7 | 0/7 | 1/5 | 4/5 | 4/8 | 21.9 s | 44.5 s |
| B SQL | 10/30 | 0/6 | 5/7 | 1/7 | 0/5 | 4/5 | 1/8 | 15.7 s | 28.5 s |
| C knowledge graph | 6/30 | 0/6 | 0/7 | 1/7 | 0/5 | 5/5 | 1/8 | 17.5 s | 49.2 s |
| D agent | 10/30 | 0/6 | 4/7 | 1/7 | 0/5 | 5/5 | 2/8 | 33.5 s | 61.0 s |

A's timing leaves out one question that took two hours, almost certainly because the laptop slept. The API cost is zero because the model is local.

### What we can say

- **The research question is still open.** SQL beat the graph on counting, but both got 1 of 7 multi-hop questions, where a graph should help most.
- C's score mostly measures how well a 3B model writes Cypher. It reversed relationships, invented labels and compared dates with text. PostgreSQL converts text to dates by itself and Neo4j doesn't, which favours B.
- Each source is good at its own job: documents for lookups, SQL for counts.
- The agent did not beat simpler versions. It **never chose the manual search tool**, so it failed every lookup.
- v0 refused or was wrong on everything answerable. Refusing alone scores 5/30, so 5 is the floor.

### What we can't say

- That 10 and 11 are really different. There are 30 questions and one run, so small gaps may be luck.
- That any of this holds for a stronger model or real plant data.

### Known unfairness

- B and C can't reach the manuals, so lookups are impossible for them. Compare by question type, not by total.
- The held-out answers were seen while looking at run 1. The prompt was tuned only on development questions, but the held-out set is not fully clean.
- Exact scoring marks some correct answers wrong. The agent answered "0" correctly on q12 and q18 but also said it had not found the answer.

### Not measured yet

Repeat runs, a full retrieval hit rate, and a check that each cited source supports its answer. The plan asks for at least 50 questions, and there are 30.

## Next experiments

1. Fix the agent's tool choice, so lookups reach the manuals.
2. Explain dates and relationship directions better in the graph schema, then rerun C.
3. Try a stronger model, with everything else the same.
4. Grow to 50 questions, with a new held-out set, and run each version three times.

## Check, 2026-12-24: a fourth manual

Added the US Army manual TM 5-692-1 (261 pages, 479 passages). The index grew from 1,493 to 1,972 manual passages. **The scores above were measured without it.** v1 and A must be scored again before comparing them with a later run. D also has the manual search tool, but never chose it.

Two questions with the same answer (4 F, page 86), asked once each through version A, which reads the top 5 passages:

| Question | Page 86 rank: vector / keyword / hybrid | Answer |
|---|---|---|
| "What temperature difference suggests dirty condenser tubes?" | not in top 60 / 3 / 16 | Wrong: "yes" |
| "For a centrifugal chiller, how large can the difference between water outlet and refrigerant outlet temperature be before condenser tubes are considered fouled?" | 1 / 1 / 1 | "4 F", correct, but it cited the wrong page (O&M guide p.174) |

- Short everyday wording failed in retrieval, before the model answered. The table on page 86 mixes many tasks in one passage, which may be why its vector is a poor match.
- Rank fusion made keyword search's good result worse, because vector search missed the page.
- The code only checks that a cited source was among the retrieved passages, not that it supports the answer.
