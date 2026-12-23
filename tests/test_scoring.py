import pytest

from maintenance_agent.questions import Question
from maintenance_agent.scoring import is_correct


def q(expected, text="Which?", kind="multi_hop"):
    return Question(id="x", text=text, type=kind, expected_answer=expected)


@pytest.mark.parametrize(
    ("expected", "answer", "correct"),
    [
        ("3", "There were 3 faults.", True),
        ("3", "There were 13 faults.", False),
        ("3", "It rose by 3.5 units", False),
        ("annual|yearly", "Do it yearly", True),
        ("Chiller 2; Chiller 9", "CH9 and CH2", True),
        ("Chiller 2; Chiller 9", "Chiller 2", False),
        ("Chiller 2", "Chiller 2, Chiller 3 and Chiller 4", False),
        ("Chiller 1", "Chiller 10", False),
    ],
)
def test_answer_matching(expected, answer, correct):
    assert is_correct(q(expected), answer, True) is correct


def test_naming_the_machine_from_the_question_is_not_an_error():
    question = q("Chiller 9", text="Which shares a part with Chiller 6?")
    assert is_correct(question, "Chiller 9 shares it with Chiller 6", True)


def test_unanswerable_needs_a_refusal_and_refusing_an_answerable_one_is_wrong():
    assert is_correct(q(None, kind="unanswerable"), "", False)
    assert not is_correct(q(None, kind="unanswerable"), "Monday", True)
    assert not is_correct(q("3"), "3", False)
