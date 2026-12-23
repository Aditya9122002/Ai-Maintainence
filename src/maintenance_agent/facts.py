"""Turns IBM's FailureSensorIQ questions into (equipment type, failure mode, sensor) facts.

Each multiple-choice question names one side of the link in its text and the other side in its
correct option. We use plain code, not an LLM, so the same input always gives the same facts.
"""

import json
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple


class SensorFact(NamedTuple):
    equipment_type: str
    failure_mode: str
    sensor: str


def _longest_match(text: str, names: set[str]) -> str | None:
    """Prefer 'bearing damage' over 'bearing' when both appear in the text."""
    found = [name for name in names if name.lower() in text.lower()]
    return max(found, key=len) if found else None


def extract_facts(rows: list[dict], equipment_types: set[str]) -> tuple[set[SensorFact], int]:
    """Return the facts and the number of positive questions that could not be parsed."""
    sensors: dict[str, set[str]] = defaultdict(set)
    modes: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        target = sensors if "sensors_for" in row["relevancy"] else modes
        target[row["asset_name"]].update(row["options"])

    facts: set[SensorFact] = set()
    skipped = 0
    for row in rows:
        kind = row["asset_name"]
        if kind not in equipment_types or not row["relevancy"].startswith("relevant_"):
            continue
        # Remove the equipment name first, so "electric motor" can't match a sensor or fault name.
        text = row["question"].lower().replace(kind, " ")
        asks_for_sensor = row["relevancy"] == "relevant_sensors_for_failure_mode"
        other = _longest_match(text, modes[kind] if asks_for_sensor else sensors[kind])
        if other is None:
            skipped += 1
            continue
        for option, correct in zip(row["options"], row["correct"], strict=True):
            if correct:
                mode, sensor = (other, option) if asks_for_sensor else (option, other)
                facts.add(SensorFact(kind, mode, sensor))
    return facts, skipped


def load_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]
