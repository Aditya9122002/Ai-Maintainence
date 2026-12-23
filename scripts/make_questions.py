"""Write data/questions.jsonl. Record answers are worked out here in plain Python, not with SQL."""

import csv
from collections import Counter
from pathlib import Path

from maintenance_agent.questions import Question

ROOT = Path(__file__).resolve().parents[1]


def read(name: str) -> list[dict]:
    with (ROOT / "data/synthetic" / f"{name}.csv").open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


orders, equipment, fitted = read("work_orders"), read("equipment"), read("equipment_components")
facts, components, actions = read("sensor_facts"), read("components"), read("failure_actions")
name = {e["id"]: e["name"] for e in equipment}
kind = {e["id"]: e["type"] for e in equipment}
site = {e["id"]: e["site"] for e in equipment}
part_name = {c["part_no"]: c["name"] for c in components}
stock = {c["part_no"]: c["stock"] for c in components}


def pick(**wanted) -> list[dict]:
    return [o for o in orders if all(o[k] == v for k, v in wanted.items())]


def year(rows: list[dict], y: str) -> list[dict]:
    return [o for o in rows if o["reported_on"].startswith(y)]


def with_part(part: str) -> set[str]:
    return {f["equipment_id"] for f in fitted if f["part_no"] == part}


def part_of(eid: str, wanted: str) -> str:
    return next(
        f["part_no"]
        for f in fitted
        if f["equipment_id"] == eid and part_name[f["part_no"]] == wanted
    )


def modes_seen_by(equipment_type: str, sensor: str) -> set[str]:
    return {
        f["failure_mode"]
        for f in facts
        if f["equipment_type"] == equipment_type and f["sensor"] == sensor
    }


def names(ids) -> str:
    return "; ".join(sorted(name[i] for i in ids))


ch6_pump = part_of("CH6", "condenser water pump")
same_pump = with_part(ch6_pump) - {"CH6"}
mo1_bearing, pu1_seal = part_of("MO1", "bearing"), part_of("PU1", "mechanical seal")
ch6_last = max(pick(equipment_id="CH6"), key=lambda o: o["reported_on"])
chiller_modes = Counter(o["failure_mode"] for o in orders if kind[o["equipment_id"]] == "chiller")
top_mode = chiller_modes.most_common(1)[0][0]
usual_fix = next(a["action"] for a in actions if a["failure_mode"] == top_mode)
low_flow_again = {
    o["equipment_id"] for o in pick(failure_mode="low condenser water flow", outcome="recurred")
}
seal_bad = {o["equipment_id"] for o in orders if "seal" in o["failure_mode"]}
bearing_bad = {o["equipment_id"] for o in orders if "bearing" in o["failure_mode"]}
recurred = [o for o in orders if o["outcome"] == "recurred"]
low_stock = {c["part_no"] for c in components if int(c["stock"]) == 0}

L, C, M, B, U = "lookup", "count", "multi_hop", "combined", "unanswerable"
ITEMS = [
    (L, "What level of motor voltage unbalance is satisfactory?", "1%|1 percent|one percent"),
    (L, "By how much is motor winding insulation life reduced for each 10°C temperature increase?",
     "half|halved|50%|one-half"),
    (L, "How often should chiller condenser tubes be cleaned at a minimum?",
     "annually|annual|yearly|once a year|every year"),
    (L, "When does cavitation occur in a pump, in terms of static pressure?", "vapor pressure"),
    (L, "What derating factor applies to a motor with a voltage unbalance of 2.5%?",
     "0.925|92.5%"),
    (L, "For sealing a pump shaft, which is less expensive: packing or mechanical seals?",
     "packing"),
    (C, "How many work orders does Chiller 6 have in 2026?", len(year(pick(equipment_id="CH6"), "2026"))),
    (C, "How many work orders were reported in total in 2025?", len(year(orders, "2025"))),
    (C, "How many work orders have the outcome 'recurred'?", len(recurred)),
    (C, "How many chillers are at Plant A?",
     sum(kind[i] == "chiller" and site[i] == "Plant A" for i in kind)),
    (C, "How many work orders does Pump 1 have?", len(pick(equipment_id="PU1"))),
    (C, "What is the stock level of part CWP-20?", stock["CWP-20"]),
    (C, "How many work orders for Compressor 2 were reported in 2025?",
     len(year(pick(equipment_id="CO2"), "2025"))),
    (M, "Which other chillers use the same condenser water pump part as Chiller 6?",
     names(same_pump)),
    (M, "Which chillers with the same condenser water pump part as Chiller 6 had low condenser water"
     " flow that recurred?", names(same_pump & low_flow_again)),
    (M, "How many machines are fitted with the same bearing part as Motor 1, including Motor 1?",
     len(with_part(mo1_bearing))),
    (M, "Which pumps use the same mechanical seal part as Pump 1, not counting Pump 1?",
     names({i for i in with_part(pu1_seal) - {"PU1"} if kind[i] == "pump"})),
    (M, "What is the stock level of the condenser water pump fitted to Chiller 9?",
     stock[part_of("CH9", "condenser water pump")]),
    (M, "Which compressors have had a work order for a seal failure (failure mode 'damaged seals')?",
     names({i for i in seal_bad if kind[i] == "compressor"})),
    (M, "Which machines at the same site as Motor 1 are electric motors, not counting Motor 1?",
     names({i for i in kind if kind[i] == "electric motor" and site[i] == site["MO1"]} - {"MO1"})),
    (B, "What was done in Chiller 6's most recent work order, and how often at a minimum does the"
     " maintenance guide say to do it?",
     f"{ch6_last['action']}|cleaned condenser tubes|cleaning condenser tubes|tubes were cleaned"
     "; annually|annual|yearly|once a year"),
    (B, "Chiller 6 has high condenser pressure again. What did its last two repairs try, and did the"
     " fault come back?", "condenser tubes; recurred|came back|yes|returned"),
    (B, "Which failure modes can condenser pressure reveal on a chiller?",
     "; ".join(sorted(modes_seen_by("chiller", "condenser pressure")))),
    (B, "Which part and action fix low condenser water flow on Chiller 6, and how many are in stock?",
     f"replace; {ch6_pump}|condenser water pump; {stock[ch6_pump]}"),
    (B, "Which failure mode is the most common on chillers, and what action usually fixes it?",
     f"{top_mode}; {usual_fix}"),
    (U, "On what exact date will Chiller 6 fail next?", None),
    (U, "Who was the technician on work order WO0219?", None),
    (U, "What is the serial number of Pump 3?", None),
    (U, "How much did the repairs on Compressor 1 cost in 2026?", None),
    (U, "What is the current oil temperature of Fan 2?", None),
]  # fmt: skip


def main() -> None:
    print("parts out of stock:", low_stock, "| bearing faults on", len(bearing_bad), "machines")
    assert same_pump - low_flow_again, "the history filter must change the answer"
    top = chiller_modes.most_common(2)
    assert top[0][1] != top[1][1], "two failure modes tie, so the question has no single answer"
    seen: Counter[str] = Counter()
    with (ROOT / "data/questions.jsonl").open("w", encoding="utf-8", newline="\n") as file:
        for number, (question_type, text, expected) in enumerate(ITEMS, 1):
            seen[question_type] += 1
            question = Question(
                id=f"q{number:02d}",
                text=text,
                type=question_type,
                expected_answer=None if expected is None else str(expected),
                held_out=seen[question_type] % 3 == 0,
            )
            file.write(question.model_dump_json() + "\n")
            print(question.id, "HELD" if question.held_out else "dev ", expected)


if __name__ == "__main__":
    main()
