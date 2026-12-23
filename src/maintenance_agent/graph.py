"""Knowledge graph in Neo4j: loader and read-only queries.

(Equipment)-[:HAS_COMPONENT]->(Component)      (WorkOrder)-[:PERFORMED_ON]->(Equipment)
(Equipment)-[:IS_A]->(EquipmentType)-[:CAN_HAVE]->(FailureMode)-[:SHOWS_ON]->(Sensor)
(FailureMode)-[:FIXED_BY]->(Action)            (WorkOrder)-[:FOUND]->(FailureMode)
(WorkOrder)-[:USED]->(Component)
"""

import csv
import os
import re
from pathlib import Path

from neo4j import READ_ACCESS, Driver, GraphDatabase, Query

from maintenance_agent.db import ROOT

SCHEMA = """(:Equipment {id, name, site})-[:HAS_COMPONENT]->(:Component {part_no, name, stock})
(:Equipment)-[:IS_A]->(:EquipmentType {name})-[:CAN_HAVE]->(:FailureMode {key, name})
(:FailureMode)-[:SHOWS_ON]->(:Sensor {name})
(:FailureMode)-[:FIXED_BY]->(:Action {name})
(:WorkOrder {id, reported_on, outcome})-[:PERFORMED_ON]->(:Equipment)
(:WorkOrder)-[:FOUND]->(:FailureMode)
(:WorkOrder)-[:USED]->(:Component)
Examples: Equipment.id 'CH6', name 'Chiller 6', site 'Plant A'; EquipmentType.name is one of
chiller, pump, electric motor, compressor, fan; Component.part_no 'CWP-20',
name 'condenser water pump'; reported_on is a date; outcome is 'resolved' or 'recurred'
All IDs are text. Example, "Which fans at Plant B have an impeller?":
MATCH (t:EquipmentType {name: 'fan'})<-[:IS_A]-(e:Equipment {site: 'Plant B'})
MATCH (e)-[:HAS_COMPONENT]->(c:Component {name: 'impeller'}) RETURN e.id, e.name"""

# A failure mode belongs to one equipment type: "bearing damage" on a fan and on a pump have
# different sensors, so the key joins both.
KEYS = {
    "Equipment": "id",
    "EquipmentType": "name",
    "Component": "part_no",
    "FailureMode": "key",
    "Sensor": "name",
    "Action": "name",
    "WorkOrder": "id",
}
LOADS = {
    "equipment": """MERGE (e:Equipment {id: r.id}) SET e.name = r.name, e.site = r.site
        MERGE (t:EquipmentType {name: r.type}) MERGE (e)-[:IS_A]->(t)""",
    "components": "MERGE (c:Component {part_no: r.part_no})"
    " SET c.name = r.name, c.stock = toInteger(r.stock)",
    "equipment_components": """MATCH (e:Equipment {id: r.equipment_id})
        MATCH (c:Component {part_no: r.part_no}) MERGE (e)-[:HAS_COMPONENT]->(c)""",
    "sensor_facts": """MERGE (t:EquipmentType {name: r.equipment_type})
        MERGE (f:FailureMode {key: r.equipment_type + '|' + r.failure_mode})
        SET f.name = r.failure_mode
        MERGE (s:Sensor {name: r.sensor}) MERGE (t)-[:CAN_HAVE]->(f)
        MERGE (f)-[x:SHOWS_ON]->(s) SET x.source = r.source""",
    "failure_actions": """MATCH (f:FailureMode {key: r.equipment_type + '|' + r.failure_mode})
        MERGE (a:Action {name: r.action}) MERGE (f)-[:FIXED_BY]->(a)""",
    "work_orders": """MATCH (e:Equipment {id: r.equipment_id})-[:IS_A]->(t:EquipmentType)
        MATCH (f:FailureMode {key: t.name + '|' + r.failure_mode})
        MERGE (w:WorkOrder {id: r.id})
        SET w.reported_on = date(r.reported_on), w.outcome = r.outcome
        MERGE (w)-[:PERFORMED_ON]->(e) MERGE (w)-[:FOUND]->(f)
        WITH w, r WHERE r.part_no <> ''
        MATCH (c:Component {part_no: r.part_no}) MERGE (w)-[:USED]->(c)""",
}
_WRITES = re.compile(
    r"\b(create|merge|delete|detach|set|remove|drop|load|call|foreach|insert|alter|grant)\b", re.I
)


class UnsafeCypher(Exception):
    pass


def check(query: str) -> str:
    """Neo4j Community has no read-only users, so this check matters more than the SQL one."""
    query = query.strip().rstrip(";").strip()
    without_strings = re.sub(r"'[^']*'|\"[^\"]*\"", "''", query)
    if not re.match(r"(optional\s+match|match|with|unwind)\b", without_strings, re.I):
        raise UnsafeCypher("the query must start by reading data")
    if ";" in without_strings or _WRITES.search(without_strings):
        raise UnsafeCypher("only read queries are allowed")
    return query


def connect() -> Driver:
    auth = (os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"])
    url = os.environ.get("NEO4J_URL", "bolt://127.0.0.1:7687")
    return GraphDatabase.driver(url, auth=auth, connection_timeout=5)


def load(driver: Driver, folder: Path = ROOT / "data" / "synthetic") -> None:
    """MERGE plus unique constraints make this safe to run twice."""
    for label, key in KEYS.items():
        driver.execute_query(
            f"CREATE CONSTRAINT {label.lower()}_key IF NOT EXISTS"
            f" FOR (n:{label}) REQUIRE n.{key} IS UNIQUE"
        )
    for name, statement in LOADS.items():
        with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as file:
            driver.execute_query(f"UNWIND $rows AS r {statement}", rows=list(csv.DictReader(file)))


def run(driver: Driver, query: str, max_rows: int = 50) -> list[dict]:
    with driver.session(default_access_mode=READ_ACCESS) as session:
        result = session.run(Query(check(query), timeout=3))
        return [{k: str(v) for k, v in row.data().items()} for row in result.fetch(max_rows)]
