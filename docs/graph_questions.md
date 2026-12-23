# Ten questions the graph must answer

Written before running the graph. Aditya writes the Cypher by hand as the learning exercise.

1. Which parts are fitted to Chiller 6?
2. Which other machines share a part with Chiller 6?
3. Which of those had low condenser water flow?
4. Which failure modes can condenser pressure reveal on a chiller?
5. Which sensors help tell bearing damage from misalignment on a pump?
6. What action usually fixes damaged seals on a compressor?
7. Which out-of-stock parts are fitted to machines at Plant A?
8. Which repairs recurred on machines sharing a part with Pump 1?
9. Which failure modes appear on both pumps and fans?
10. What is the shortest path between Chiller 6 and Chiller 9?

Your work order IDs and names are in `data/synthetic`. The graph layout is at the top of `src/maintenance_agent/graph.py`.
