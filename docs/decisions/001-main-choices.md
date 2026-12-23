# Main decisions

Drafted by Claude. Aditya still has to review these and be able to defend them.

| Decision | Why | Cost |
|---|---|---|
| Local `llama3.2:3b` | Free, private, already installed | Weak model. Scores show how it does, not what stronger models can do |
| Private PostgreSQL in `.pgdata`, no Docker | Little disk space, and the existing database stays untouched | Setup script is Windows-specific |
| Vectors in memory (NumPy), not pgvector | About 2,000 chunks, so exact search is fast. pgvector isn't included in the Windows PostgreSQL install | Everything must fit in memory. At 100x, move to pgvector |
| Synthetic work orders | IBM's public file has 3 rows | Results on made-up history may not carry over to real plants |
| Chiller 6 sensor readings not used | Values look random, with many zeros | No sensor evidence in diagnosis yet |
| Read-only database user | The text check can be fooled, but the database can't | Two sets of credentials |
| Neo4j Community has no read-only users | We check the query text and use a read session | Weaker than SQL. A separate read-only copy would be safer |
| Approval in `approvals.py` | A prompt injection can fool the model but not this code | None worth noting |
| Exact scoring, no LLM judge | Same answer, same score | Correct answers in unexpected wording are marked wrong |
