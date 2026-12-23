"""Build the CSV files in data/. Same seed, same output.

sensor_facts.csv      real links from IBM FailureSensorIQ, plus synthetic ones for chillers
everything else       SYNTHETIC, invented for this project
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

from maintenance_agent.facts import extract_facts, load_rows

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "synthetic"
RAW = ROOT / "data/raw/assetopsbench/hf/data/failuresensoriq_standard/all.jsonl"
START, END = date(2025, 1, 1), date(2026, 12, 20)

FLEET = {  # type: (id prefix, name, count)
    "chiller": ("CH", "Chiller", 9),
    "pump": ("PU", "Pump", 6),
    "electric motor": ("MO", "Motor", 5),
    "compressor": ("CO", "Compressor", 4),
    "fan": ("FA", "Fan", 4),
}
COMPONENTS = {  # part number: (name, equipment types it fits)
    "CWP-20": ("condenser water pump", ["chiller"]),
    "CWP-30": ("condenser water pump", ["chiller"]),
    "STR-05": ("water strainer", ["chiller"]),
    "BRG-6205": ("bearing", ["pump", "electric motor", "fan"]),
    "BRG-6310": ("bearing", ["pump", "compressor", "electric motor"]),
    "SEAL-A": ("mechanical seal", ["pump", "compressor"]),
    "SEAL-B": ("mechanical seal", ["pump", "fan"]),
    "IMP-03": ("impeller", ["pump", "compressor", "fan"]),
    "WND-11": ("winding set", ["electric motor"]),
}
CHILLER_FACTS = [
    ("low condenser water flow", "condenser water flow"),
    ("low condenser water flow", "condenser pressure"),
    ("fouled condenser tubes", "condenser pressure"),
    ("fouled condenser tubes", "condenser approach temperature"),
    ("cooling tower fault", "condenser pressure"),
    ("cooling tower fault", "tower supply temperature"),
    ("refrigerant leak", "evaporator pressure"),
]
CHILLER_ACTIONS = {
    "low condenser water flow": ("replace condenser water pump", "condenser water pump"),
    "fouled condenser tubes": ("clean condenser tubes", ""),
    "cooling tower fault": ("repair cooling tower fan", ""),
    "refrigerant leak": ("repair leak and recharge", ""),
}


def action_for(mode: str) -> tuple[str, str]:
    """Return (action, name of the component it uses, or '' for none)."""
    if mode in CHILLER_ACTIONS:
        return CHILLER_ACTIONS[mode]
    for word, component in [
        ("bearing", "bearing"),
        ("seal", "mechanical seal"),
        ("impeller", "impeller"),
        ("windings", "winding set"),
    ]:
        if word in mode:
            return f"replace {component}", component
    if mode in ("misalignment", "unbalance", "mounting fault"):
        return "realign and balance", ""
    return "inspect and repair", ""


def write(name: str, header: list[str], rows: list[tuple]) -> None:
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def main() -> None:
    rng = random.Random(42)
    OUT.mkdir(parents=True, exist_ok=True)
    real, skipped = extract_facts(load_rows(RAW), set(FLEET))
    print(f"questions that could not be parsed: {skipped}")
    facts = [(*fact, "IBM FailureSensorIQ") for fact in sorted(real)]
    facts += [("chiller", mode, sensor, "synthetic") for mode, sensor in CHILLER_FACTS]
    modes: dict[str, list[str]] = {}
    for kind, mode, *_ in facts:
        if mode not in modes.setdefault(kind, []):
            modes[kind].append(mode)

    equipment, fitted, parts_of = [], [], {}
    for kind, (prefix, name, count) in FLEET.items():
        for n in range(1, count + 1):
            eid = f"{prefix}{n}"
            equipment.append((eid, f"{name} {n}", kind, rng.choice(["Plant A", "Plant B"])))
            by_name: dict[str, list[str]] = {}
            for part, (part_name, kinds) in COMPONENTS.items():
                if kind in kinds:
                    by_name.setdefault(part_name, []).append(part)
            parts_of[eid] = {pn: rng.choice(options) for pn, options in by_name.items()}
            if eid in ("CH2", "CH6", "CH9"):  # the shared-pump story from docs/problem.md
                parts_of[eid]["condenser water pump"] = "CWP-20"
            fitted += [(eid, part) for part in parts_of[eid].values()]

    history = []

    def add(eid: str, kind: str, day: date, mode: str, outcome: str) -> None:
        action, component = action_for(mode)
        history.append((day, eid, mode, action, parts_of[eid].get(component, ""), outcome))

    for _ in range(236):
        eid, _, kind, _ = rng.choice(equipment)
        if eid == "CH6":
            continue
        day = START + timedelta(days=rng.randrange((END - START).days))
        outcome = "resolved" if rng.random() < 0.85 else "recurred"
        add(eid, kind, day, rng.choice(modes[kind]), outcome)
    add("CH6", "chiller", date(2026, 3, 4), "refrigerant leak", "resolved")
    add("CH6", "chiller", date(2026, 11, 29), "fouled condenser tubes", "recurred")
    add("CH6", "chiller", date(2026, 12, 6), "fouled condenser tubes", "recurred")
    add("CH9", "chiller", date(2026, 9, 14), "low condenser water flow", "resolved")
    history.sort(key=lambda row: (row[0], row[1], row[2]))

    write("sensor_facts.csv", ["equipment_type", "failure_mode", "sensor", "source"], facts)
    write("equipment.csv", ["id", "name", "type", "site"], equipment)
    write(
        "components.csv",
        ["part_no", "name", "stock"],
        [(p, name, rng.randrange(0, 6)) for p, (name, _) in COMPONENTS.items()],
    )
    write("equipment_components.csv", ["equipment_id", "part_no"], sorted(set(fitted)))
    write(
        "failure_actions.csv",
        ["equipment_type", "failure_mode", "action"],
        [(kind, mode, action_for(mode)[0]) for kind in modes for mode in modes[kind]],
    )
    write(
        "work_orders.csv",
        ["id", "reported_on", "equipment_id", "failure_mode", "action", "part_no", "outcome"],
        [(f"WO{n:04d}", *row) for n, row in enumerate(history, 1)],
    )


if __name__ == "__main__":
    main()
