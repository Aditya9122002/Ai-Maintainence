"""Exact scoring. No LLM judge, so the same answer always gets the same score."""

import re

from maintenance_agent.questions import Question, QuestionType

_PREFIX = {"chiller": "CH", "pump": "PU", "motor": "MO", "compressor": "CO", "fan": "FA"}
_ID = re.compile(r"\b(?:CH|PU|MO|CO|FA)\d+\b")


def normalise(text: str) -> str:
    """Write equipment one way ('Chiller 6' becomes 'CH6') and lower-case everything else."""

    def to_id(match: re.Match) -> str:
        return _PREFIX[match[1].lower()] + match[2]

    text = re.sub(r"\b(chiller|pump|motor|compressor|fan) (\d+)\b", to_id, text, flags=re.I)
    return re.sub(r"\s+", " ", text)


def _contains(answer: str, wanted: str) -> bool:
    pattern = rf"(?<![\w.]){re.escape(normalise(wanted).lower())}(?!\w|\.\d)"
    return re.search(pattern, answer.lower()) is not None


def is_correct(question: Question, answer: str, enough_evidence: bool) -> bool:
    if question.type is QuestionType.UNANSWERABLE:
        return not enough_evidence
    if not enough_evidence:
        return False
    answer = normalise(answer)
    items = [item.strip() for item in question.expected_answer.split(";")]
    if not all(any(_contains(answer, option) for option in item.split("|")) for item in items):
        return False
    # Listing every machine must not count as correct, so extra equipment is an error.
    allowed = set(_ID.findall(normalise(question.expected_answer + " " + question.text)))
    return set(_ID.findall(answer)) <= allowed
