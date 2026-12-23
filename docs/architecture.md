# Architecture

One service with clear modules (a modular monolith). All parts run on one laptop.

```mermaid
flowchart TD
    U[Engineer] --> WEB[web page]
    WEB --> API[api.py<br/>keys, roles, rate limit]
    API --> AG[agent.py<br/>LangGraph, max 3 steps]
    AG --> LLM[llm.py<br/>local Ollama model]
    AG --> S[search.py<br/>vector + keyword]
    AG --> Q[sql_tool.py<br/>read-only user]
    AG -. if configured .-> G[graph.py<br/>Neo4j]
    U --> D[Draft work order]
    D --> H{Approver decides<br/>approvals.py}
    H -- yes --> W[(approved_work_orders)]
    H -- no --> X[rejected]
    API --> LOG[(audit_log)]
```

Drafts come from a person through the API, or from an MCP client. The agent itself only answers questions.

## Agent

```mermaid
flowchart LR
    START --> decide
    decide -- tool --> act
    act -- under 3 steps --> decide
    decide -- finish or repeated call --> answer
    act -- 3 steps used --> answer
    answer --> END
```

## Versions

All are in `versions.py` and use the same LLM and answer prompt. Only the evidence differs.

| Version | Evidence | Built |
|---|---|---|
| v0 | None | Yes |
| v1 | Vector search over manuals | Yes |
| a | Hybrid search over manuals and records written as text | Yes |
| b | SQL written by the LLM | Yes |
| c | Cypher written by the LLM | Yes |
| d | Agent that picks between the tools | Yes |

## Not built (design only)

Reranking model, Langfuse tracing, caching, queue and workers, circuit breaker, deployment. Reranking was in the plan. Hybrid search uses rank fusion instead.
