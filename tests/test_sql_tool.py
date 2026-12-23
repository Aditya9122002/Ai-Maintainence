import os

import psycopg
import pytest

from maintenance_agent import db, sql_tool

needs_db = pytest.mark.skipif("READER_DATABASE_URL" not in os.environ, reason="no database")


@pytest.mark.parametrize("query", ["DELETE FROM work_orders", "SELECT 1; DROP TABLE equipment", ""])
def test_check_rejects_unsafe_text(query):
    with pytest.raises(sql_tool.UnsafeQuery):
        sql_tool.check(query)


@needs_db
@pytest.mark.parametrize(
    "query",
    [
        "WITH gone AS (DELETE FROM work_orders RETURNING *) SELECT * FROM gone",
        "SELECT * FROM drafts",
        "SELECT * FROM audit_log",
    ],
)
def test_database_blocks_what_the_text_check_misses(query):
    with pytest.raises(psycopg.Error):
        sql_tool.run(query)


@needs_db
def test_slow_query_is_stopped():
    with pytest.raises(psycopg.errors.QueryCanceled):
        sql_tool.run("SELECT pg_sleep(10)")


@needs_db
def test_rows_are_capped():
    assert len(sql_tool.run("SELECT * FROM work_orders")) == sql_tool.MAX_ROWS


@needs_db
def test_loading_again_does_not_duplicate_rows():
    with db.connect_app() as conn:
        before = conn.execute("SELECT count(*) FROM work_orders").fetchone()
        db.load(conn)
        assert conn.execute("SELECT count(*) FROM work_orders").fetchone() == before
