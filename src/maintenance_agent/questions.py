"""The shape of one test question. See docs/problem.md for the five types."""

from enum import StrEnum

from pydantic import BaseModel, model_validator


class QuestionType(StrEnum):
    LOOKUP = "lookup"
    COUNT = "count"
    MULTI_HOP = "multi_hop"
    COMBINED = "combined"
    UNANSWERABLE = "unanswerable"


class Question(BaseModel):
    id: str
    text: str
    type: QuestionType
    # Items separated by ";" must all appear. "a|b" means either wording is fine.
    expected_answer: str | None = None
    held_out: bool = False

    @model_validator(mode="after")
    def check_expected_answer(self) -> "Question":
        """Only unanswerable questions may leave out the expected answer."""
        is_unanswerable = self.type == QuestionType.UNANSWERABLE
        if is_unanswerable and self.expected_answer is not None:
            raise ValueError("an unanswerable question must not have an expected answer")
        if not is_unanswerable and not (self.expected_answer or "").strip():
            raise ValueError("an answerable question needs an expected answer")
        return self
