import os

import pytest

from maintenance_agent import db
from maintenance_agent.llm import Reply


class FakeLLM:
    """Returns prepared replies in order, so agent tests are fast and always give one result."""

    def __init__(self, *replies: dict):
        self.replies, self.prompts = list(replies), []

    def ask(self, system: str, user: str, schema: dict) -> Reply:
        self.prompts.append(user)
        return Reply(self.replies.pop(0))


@pytest.fixture
def fake_llm():
    return FakeLLM


@pytest.fixture
def conn():
    """A real connection whose changes are always rolled back."""
    if "APP_DATABASE_URL" not in os.environ:
        pytest.skip("no database")
    connection = db.connect_app()
    # Open a transaction now. Otherwise conn.transaction() in the code is the outermost one, and
    # it would commit. Inside an open transaction it is only a savepoint, so rollback undoes it.
    connection.execute("SELECT 1")
    yield connection
    connection.rollback()
    connection.close()
