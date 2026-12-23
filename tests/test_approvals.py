import psycopg
import pytest

from maintenance_agent import approvals


def saved(conn, draft_id):
    query = "SELECT count(*) FROM approved_work_orders WHERE draft_id = %s"
    return conn.execute(query, (draft_id,)).fetchone()[0]


@pytest.fixture
def draft_id(conn):
    return approvals.create_draft(conn, "CH6", "low flow", "check the pump", "ravi")


def test_a_draft_is_not_a_work_order(conn, draft_id):
    assert saved(conn, draft_id) == 0


def test_only_an_approver_can_approve(conn, draft_id):
    with pytest.raises(approvals.NotAllowed):
        approvals.decide(conn, draft_id, "ravi", "engineer", approve=True)
    assert saved(conn, draft_id) == 0


def test_approving_twice_saves_one_work_order(conn, draft_id):
    assert approvals.decide(conn, draft_id, "meera", "approver", approve=True) == "approved"
    with pytest.raises(approvals.AlreadyDecided):
        approvals.decide(conn, draft_id, "meera", "approver", approve=True)
    assert saved(conn, draft_id) == 1


def test_a_rejected_draft_is_never_saved(conn, draft_id):
    approvals.decide(conn, draft_id, "meera", "approver", approve=False)
    with pytest.raises(approvals.AlreadyDecided):
        approvals.decide(conn, draft_id, "meera", "approver", approve=True)
    assert saved(conn, draft_id) == 0


def test_unknown_equipment_is_refused(conn):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        approvals.create_draft(conn, "NOPE", "problem", "action", "ravi")
