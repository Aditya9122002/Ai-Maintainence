"""Runs SQL written by the LLM. The database user is the real protection; checks here are extra."""

import re

import psycopg

from maintenance_agent.db import connect_reader

MAX_ROWS = 50
SCHEMA = """equipment(id, name, type, site)  -- e.g. 'CH6', 'Chiller 6', 'chiller', 'Plant A'
components(part_no, name, stock)  -- e.g. 'CWP-20', 'condenser water pump', 3
equipment_components(equipment_id, part_no)  -- which parts are fitted to which equipment
sensor_facts(equipment_type, failure_mode, sensor)  -- which sensor can reveal which failure mode
failure_actions(equipment_type, failure_mode, action)  -- the usual fix
work_orders(id, reported_on, equipment_id, failure_mode, action, part_no, outcome)
  -- reported_on is a date; outcome is 'resolved' or 'recurred'
equipment.type is one of: chiller, pump, electric motor, compressor, fan
All IDs are text. Example, "Which fans at Plant B have an impeller?":
SELECT e.id, e.name FROM equipment e JOIN equipment_components ec ON ec.equipment_id = e.id
JOIN components c ON c.part_no = ec.part_no
WHERE e.type = 'fan' AND e.site = 'Plant B' AND c.name = 'impeller'"""


class UnsafeQuery(Exception):
    pass


def check(query: str) -> str:
    query = query.strip().rstrip(";").strip()
    if not re.match(r"(select|with)\b", query, re.I):
        raise UnsafeQuery("only SELECT queries are allowed")
    if ";" in query:
        raise UnsafeQuery("only one statement is allowed")
    return query


def run(query: str) -> list[dict]:
    query = check(query)
    with connect_reader() as conn, conn.cursor(row_factory=psycopg.rows.dict_row) as cursor:
        cursor.execute(query)
        return [{k: str(v) for k, v in row.items()} for row in cursor.fetchmany(MAX_ROWS)]
