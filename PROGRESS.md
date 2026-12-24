# Progress

Last updated: 2026-12-24

## Where we are

- **Built:** all main parts and the web page, first comparison done ([results](docs/experiments.md)). Pushed to GitHub, CI passes
- **Next action:** learn the project from the beginning, lesson 1 of the study guide in `learn/index.html` (kept on the laptop only)

Aditya chose to build first and learn afterwards. Claude wrote the code, so nothing below counts as understood until Aditya has explained it.

## Learning checklist

- [ ] 1. Start the project
- [ ] 2. The problem
- [ ] 3. The data
- [ ] 4. Questions and scoring
- [ ] 5. The LLM
- [ ] 6. Document search
- [ ] 7. SQL and safety
- [ ] 8. Knowledge graph, with [10 Cypher queries by hand](docs/graph_questions.md)
- [ ] 9. Agent and LangGraph, then fix its tool choice
- [ ] 10. Approval
- [ ] 11. API and MCP
- [ ] 12. Testing and deployment (deployment is design only)
- [ ] 13. Results and mock interview

## I can explain

- Why a human must approve work orders: the assistant can be confident but wrong
- Why the LLM provider is the first bottleneck at 100x: another company controls it

## Open work

- The agent never chooses the manual search tool
- 50 questions, three runs per version, a clean held-out set
- Not built: reranking model, Langfuse, caching, deployment
