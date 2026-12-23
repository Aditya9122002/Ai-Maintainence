from maintenance_agent.facts import SensorFact, extract_facts


def row(question, options, correct, relevancy):
    return {
        "asset_name": "pump",
        "question": question,
        "options": options,
        "correct": correct,
        "relevancy": relevancy,
    }


ROWS = [
    row(
        "For pump, which failure mode fits if vibration is abnormal?",
        ["bearing damage", "seal leak"],
        [True, False],
        "relevant_failure_modes_for_sensor",
    ),
    row(
        "For pump, which sensor detects bearing damage?",
        ["speed", "vibration"],
        [True, False],
        "relevant_sensors_for_failure_mode",
    ),
    row(
        "For pump, which sensor is irrelevant to seal leak?",
        ["speed"],
        [True],
        "irrelevant_sensors_for_failure_mode",
    ),
]


def test_reads_links_in_both_directions_and_ignores_irrelevant_ones():
    facts, skipped = extract_facts(ROWS, {"pump"})
    assert facts == {
        SensorFact("pump", "bearing damage", "vibration"),
        SensorFact("pump", "bearing damage", "speed"),
    }
    assert skipped == 0


def test_ignores_other_equipment_types():
    assert extract_facts(ROWS, {"fan"}) == (set(), 0)
