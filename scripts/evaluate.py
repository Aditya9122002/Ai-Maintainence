"""Score versions on the test questions: python scripts/evaluate.py b --repeat 1 [--ids q01,q07]"""

import argparse
import json
import statistics
import time
from collections import defaultdict

from maintenance_agent.db import ROOT
from maintenance_agent.llm import OllamaLLM
from maintenance_agent.questions import Question
from maintenance_agent.scoring import is_correct
from maintenance_agent.versions import Meter, answer_safely, make_version


def percent(values) -> str:
    values = list(values)
    return f"{sum(values)}/{len(values)}" if values else "-"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--ids", default="")
    args = parser.parse_args()
    lines = (ROOT / "data/questions.jsonl").read_text(encoding="utf-8").splitlines()
    questions = [Question.model_validate_json(line) for line in lines]
    if args.ids:
        questions = [q for q in questions if q.id in args.ids.split(",")]
    meter = Meter(OllamaLLM())
    version = make_version(args.version, meter)
    (ROOT / "results").mkdir(exist_ok=True)
    rows = []
    name = f"{args.version}{'_partial' if args.ids else ''}"
    with (ROOT / f"results/{name}.jsonl").open("w", encoding="utf-8", newline="\n") as out:
        for run in range(args.repeat):
            for q in questions:
                meter.queries.clear()
                before, started = (meter.input_tokens, meter.output_tokens), time.perf_counter()
                result = answer_safely(version, q.text)
                row = {
                    "run": run,
                    "id": q.id,
                    "type": q.type,
                    "held_out": q.held_out,
                    "correct": is_correct(q, result.answer, result.enough_evidence),
                    "refused": not result.enough_evidence,
                    "expected": q.expected_answer,
                    "answer": result.answer,
                    "sources": result.sources,
                    "steps": result.steps,
                    "queries": list(meter.queries),
                    "evidence": result.evidence[:1500],
                    "seconds": round(time.perf_counter() - started, 2),
                    "tokens": [
                        meter.input_tokens - before[0],
                        meter.output_tokens - before[1],
                    ],
                }
                rows.append(row)
                out.write(json.dumps(row) + "\n")
                out.flush()
    by_type = defaultdict(list)
    for row in rows:
        by_type[row["type"]].append(row["correct"])
    print(f"version {name}: {percent(r['correct'] for r in rows)} correct")
    print("  held out:", percent(r["correct"] for r in rows if r["held_out"]))
    print("  " + ", ".join(f"{t}: {percent(v)}" for t, v in by_type.items()))
    seconds = sorted(r["seconds"] for r in rows)
    p95 = seconds[min(len(seconds) - 1, int(len(seconds) * 0.95))]
    print(f"  p50 {statistics.median(seconds)}s, p95 {p95}s")


if __name__ == "__main__":
    main()
