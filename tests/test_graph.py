import os

import pytest

from maintenance_agent import graph

needs_neo4j = pytest.mark.skipif("NEO4J_PASSWORD" not in os.environ, reason="no Neo4j")


@pytest.mark.parametrize(
    "query",
    [
        "CREATE (n) RETURN n",
        "MATCH (n) DETACH DELETE n",
        "MATCH (n) SET n.name = 'x' RETURN n",
        "MATCH (n) RETURN n; MATCH (m) RETURN m",
        "CALL db.labels()",
    ],
)
def test_check_blocks_writes(query):
    with pytest.raises(graph.UnsafeCypher):
        graph.check(query)


def test_check_ignores_words_inside_strings():
    assert graph.check("MATCH (n {name: 'set; delete'}) RETURN n")


@needs_neo4j
def test_loading_twice_gives_the_same_graph_and_multi_hop_works():
    with graph.connect() as driver:
        count = "MATCH (n) OPTIONAL MATCH (n)-[r]->() RETURN count(DISTINCT n) AS n, count(r) AS r"
        graph.load(driver)
        before = graph.run(driver, count)
        graph.load(driver)
        assert graph.run(driver, count) == before
        rows = graph.run(
            driver,
            "MATCH (:Equipment {id: 'CH6'})-[:HAS_COMPONENT]->"
            "(:Component {name: 'condenser water pump'})<-[:HAS_COMPONENT]-(e) RETURN e.id AS id",
        )
        assert {"CH2", "CH9"} <= {row["id"] for row in rows}
