import pytest
from pydantic import ValidationError

from maintenance_agent.questions import Question, QuestionType


def test_accepts_answerable_question_with_answer():
    question = Question(id="q1", text="How many faults?", type="count", expected_answer="3")
    assert question.type is QuestionType.COUNT


def test_accepts_unanswerable_question_without_answer():
    question = Question(id="q2", text="When will it fail next?", type="unanswerable")
    assert question.expected_answer is None


def test_rejects_answerable_question_without_answer():
    with pytest.raises(ValidationError, match="needs an expected answer"):
        Question(id="q3", text="How many faults?", type="count")


def test_rejects_unanswerable_question_with_answer():
    with pytest.raises(ValidationError, match="must not have an expected answer"):
        Question(id="q4", text="When will it fail?", type="unanswerable", expected_answer="Monday")


def test_rejects_unknown_type():
    with pytest.raises(ValidationError):
        Question(id="q5", text="Hello?", type="magic", expected_answer="hi")


@pytest.mark.parametrize("blank", ["", "   "])
def test_rejects_blank_expected_answer(blank):
    with pytest.raises(ValidationError, match="needs an expected answer"):
        Question(id="q6", text="How many faults?", type="count", expected_answer=blank)
