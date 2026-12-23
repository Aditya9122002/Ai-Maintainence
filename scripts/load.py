"""Load data/synthetic into PostgreSQL, and into Neo4j when it is configured. Safe to run twice."""

import os

from maintenance_agent import db, graph

with db.connect_app() as conn:
    print("PostgreSQL:", db.load(conn))
if os.environ.get("NEO4J_PASSWORD"):
    with graph.connect() as driver:
        graph.load(driver)
    print("Neo4j: loaded")
else:
    print("Neo4j: skipped, NEO4J_PASSWORD is not set")
