"""Try one part of the project at a time.

search "question" [vector|keyword|hybrid]   find passages in the manuals
sql "SELECT ..."                            run your own SQL as the read-only user
cypher "MATCH ..."                          run your own Cypher
ask-sql "question"                          the LLM writes the SQL
agent "question"                            the full agent, with its steps
answers v0|v1|a|b|c|d                       saved answers from the last scoring run
"""

import json
import sys
import time

from maintenance_agent import graph, sql_tool
from maintenance_agent.db import ROOT
from maintenance_agent.llm import OllamaLLM
from maintenance_agent.versions import Meter, build_index, make_version


def table(rows: list[dict]) -> None:
    for row in rows:
        print("  ".join(f"{key}={value}" for key, value in row.items()))
    print(f"({len(rows)} rows)")


def cypher(query: str) -> None:
    with graph.connect() as driver:
        table(graph.run(driver, query))


def search(question: str, mode: str = "hybrid") -> None:
    for chunk in build_index().search(question, k=3, mode=mode):
        print(f"[{chunk.source}] {chunk.text[:350]}...\n")


def ask(version: str, question: str) -> None:
    llm, started = Meter(OllamaLLM()), time.perf_counter()
    result = make_version(version, llm)(question)
    for number, step in enumerate(result.steps, 1):
        print(f"step {number}: {step['tool']}: {step['input']}")
    for query in llm.queries:
        print(f"query written by the LLM: {query}")
    print(f"\nevidence:\n{result.evidence[:1200]}\n")
    print(f"answer: {result.answer}\nenough evidence: {result.enough_evidence}")
    print(f"took {time.perf_counter() - started:.0f} s")


def answers(version: str) -> None:
    for line in (ROOT / f"results/{version}.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        mark = "RIGHT" if row["correct"] else "wrong"
        print(f"{row['id']} {mark} {row['type']:<13} expected: {str(row['expected'])[:45]}")
        print(f"          got: {row['answer'][:90]}")


COMMANDS = {
    "search": search,
    "sql": lambda query: table(sql_tool.run(query)),
    "cypher": cypher,
    "ask-sql": lambda question: ask("b", question),
    "agent": lambda question: ask("d", question),
    "answers": answers,
}

if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # Windows terminals can't print every PDF character
    if len(sys.argv) < 3 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    try:
        COMMANDS[sys.argv[1]](*sys.argv[2:])
    except Exception as error:  # a short message is easier to learn from than a long traceback
        sys.exit(f"{type(error).__name__}: {error}")
