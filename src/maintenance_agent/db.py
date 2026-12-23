"""PostgreSQL connections and the loader. Two users: the app can write, the agent can only read."""

import csv
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

# Parents before children, because of the foreign keys.
TABLES = [
    "equipment",
    "components",
    "equipment_components",
    "sensor_facts",
    "failure_actions",
    "work_orders",
]


def connect_app() -> psycopg.Connection:
    return psycopg.connect(os.environ["APP_DATABASE_URL"], connect_timeout=5)


def connect_reader() -> psycopg.Connection:
    return psycopg.connect(os.environ["READER_DATABASE_URL"], connect_timeout=5)


def load(conn: psycopg.Connection, folder: Path = ROOT / "data" / "synthetic") -> dict[str, int]:
    """Create tables and upsert every CSV row. Safe to run twice."""
    counts = {}
    with conn.transaction():
        conn.execute((Path(__file__).parent / "schema.sql").read_text(encoding="utf-8"))
        for table in TABLES:
            with (folder / f"{table}.csv").open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            columns = list(rows[0])
            keys = [
                r[0]
                for r in conn.execute(
                    "SELECT a.attname FROM pg_index i JOIN pg_attribute a"
                    " ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)"
                    " WHERE i.indrelid = %s::regclass AND i.indisprimary",
                    (table,),
                )
            ]
            updates = [c for c in columns if c not in keys]
            statement = sql.SQL("INSERT INTO {} ({}) VALUES ({}) ON CONFLICT ({}) DO {}").format(
                sql.Identifier(table),
                sql.SQL(", ").join(map(sql.Identifier, columns)),
                sql.SQL(", ").join(sql.Placeholder() * len(columns)),
                sql.SQL(", ").join(map(sql.Identifier, keys)),
                sql.SQL("UPDATE SET ")
                + sql.SQL(", ").join(
                    sql.SQL("{0} = EXCLUDED.{0}").format(sql.Identifier(c)) for c in updates
                )
                if updates
                else sql.SQL("NOTHING"),
            )
            with conn.cursor() as cursor:
                cursor.executemany(statement, [[r[c] or None for c in columns] for r in rows])
            conn.execute(
                sql.SQL("GRANT SELECT ON {} TO agent_reader").format(sql.Identifier(table))
            )
            counts[table] = len(rows)
    return counts
