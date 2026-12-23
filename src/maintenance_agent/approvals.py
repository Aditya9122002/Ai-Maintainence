"""Drafts and human approval. The rule lives here in code, so no prompt can talk its way past it.

Nothing the LLM can reach calls `decide`. Only the API does, after checking the user's role.
"""

import uuid

import psycopg
from psycopg.types.json import Jsonb


class NotAllowed(Exception):
    pass


class AlreadyDecided(Exception):
    pass


def audit(conn: psycopg.Connection, actor: str, event: str, detail: dict) -> None:
    conn.execute(
        "INSERT INTO audit_log (actor, event, detail) VALUES (%s, %s, %s)",
        (actor, event, Jsonb(detail)),
    )


def create_draft(
    conn: psycopg.Connection, equipment_id: str, problem: str, action: str, created_by: str
) -> str:
    draft_id = str(uuid.uuid4())
    with conn.transaction():
        conn.execute(
            "INSERT INTO drafts (id, equipment_id, problem, action, created_by)"
            " VALUES (%s, %s, %s, %s, %s)",
            (draft_id, equipment_id, problem, action, created_by),
        )
        audit(conn, created_by, "draft_created", {"draft_id": draft_id})
    return draft_id


def decide(conn: psycopg.Connection, draft_id: str, user: str, role: str, approve: bool) -> str:
    """Approve or reject once. The status change, work order and audit entry succeed together."""
    if role != "approver":
        raise NotAllowed("only an approver can decide on a draft")
    status = "approved" if approve else "rejected"
    with conn.transaction():
        # "AND status = 'pending'" means two people clicking at once can't both succeed.
        row = conn.execute(
            "UPDATE drafts SET status = %s, decided_by = %s, decided_at = now()"
            " WHERE id = %s AND status = 'pending' RETURNING equipment_id, problem, action",
            (status, user, draft_id),
        ).fetchone()
        if row is None:
            raise AlreadyDecided("the draft does not exist or was already decided")
        if approve:
            conn.execute(
                "INSERT INTO approved_work_orders"
                " (draft_id, equipment_id, problem, action, approved_by)"
                " VALUES (%s, %s, %s, %s, %s)",
                (draft_id, *row, user),
            )
        audit(conn, user, f"draft_{status}", {"draft_id": draft_id})
    return status
