import numpy as np
import pytest

from maintenance_agent.search import Chunk, SearchIndex, fuse, split


def test_split_overlaps_and_keeps_every_word():
    parts = split("a b c d e f g", size=4, overlap=1)
    assert parts == ["a b c d", "d e f g"]
    assert split("") == []


def test_split_rejects_overlap_that_would_never_advance():
    with pytest.raises(ValueError):
        split("a b", size=2, overlap=2)


def test_fusion_prefers_items_ranked_well_in_both_lists():
    assert fuse([[1, 2, 3], [2, 4, 1]])[0] == 2


def test_hybrid_finds_an_exact_part_number_that_vectors_miss():
    chunks = [Chunk("a", "pumps move water"), Chunk("b", "part CWP-20 stock")]
    vectors = np.array([[1.0, 0.0], [0.0, 1.0]])
    index = SearchIndex(chunks, vectors, embed_query=lambda _: np.array([1.0, 0.0]))
    assert index.search("CWP-20", k=1, mode="vector")[0].source == "a"
    assert index.search("CWP-20", k=1, mode="keyword")[0].source == "b"
    assert {c.source for c in index.search("CWP-20", k=2)} == {"a", "b"}
