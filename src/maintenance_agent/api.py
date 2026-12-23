"""The web service. Run it with: uv run uvicorn maintenance_agent.api:app"""

import hmac
import json
import logging
import os
import time
from collections import defaultdict, deque
from functools import cache
from pathlib import Path
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from maintenance_agent import approvals
from maintenance_agent.db import connect_app
from maintenance_agent.llm import OllamaLLM
from maintenance_agent.versions import answer_safely, make_version

log = logging.getLogger("maintenance_agent")
app = FastAPI(title="Maintenance agent")
WEB = Path(__file__).parent / "web"
RATE_LIMIT = 20  # requests per minute for each user
_recent: dict[str, deque[float]] = defaultdict(deque)


class User(BaseModel):
    name: str
    role: str


def current_user(x_api_key: Annotated[str, Header()]) -> User:
    """API_KEYS in .env looks like: name:role:key,name:role:key"""
    for entry in filter(None, os.environ.get("API_KEYS", "").split(",")):
        name, role, key = entry.strip().split(":", 2)
        # compare_digest takes the same time for any wrong key, so timing gives nothing away.
        if hmac.compare_digest(key.encode(), x_api_key.encode()):
            return User(name=name, role=role)
    raise HTTPException(401, "unknown API key")


def limited_user(user: Annotated[User, Depends(current_user)]) -> User:
    """In memory, so it only works for a single server. Several servers would need Redis."""
    now, recent = time.monotonic(), _recent[user.name]
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= RATE_LIMIT:
        raise HTTPException(429, "too many requests, try again in a minute")
    recent.append(now)
    return user


def database():
    try:
        conn = connect_app()
    except (psycopg.OperationalError, KeyError) as exc:
        raise HTTPException(503, "the database is unavailable") from exc
    with conn:
        yield conn


@cache
def _agent():
    llm = OllamaLLM()
    return make_version("d", llm)


def get_agent():
    return _agent()


CurrentUser = Annotated[User, Depends(limited_user)]
Database = Annotated[psycopg.Connection, Depends(database)]


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class Draft(BaseModel):
    equipment_id: str = Field(max_length=20)
    problem: str = Field(min_length=3, max_length=2000)
    action: str = Field(min_length=3, max_length=2000)


class Decision(BaseModel):
    approve: bool


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    # The browser may only run this page's own code and only talk to this server.
    policy = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'"
    headers = {"Content-Security-Policy": policy, "Cache-Control": "no-cache"}
    return FileResponse(WEB / "index.html", headers=headers)


@app.get("/app.js", include_in_schema=False)
def script() -> FileResponse:
    headers = {"Cache-Control": "no-cache"}
    return FileResponse(WEB / "app.js", media_type="text/javascript", headers=headers)


@app.get("/me")
def me(user: CurrentUser) -> User:
    return user


@app.get("/equipment")
def equipment(user: CurrentUser, conn: Database) -> list[dict]:
    rows = conn.execute("SELECT id, name FROM equipment ORDER BY type, length(id), id")
    return [{"id": row[0], "name": row[1]} for row in rows]


@app.get("/health")
def health(conn: Database) -> dict:
    conn.execute("SELECT 1")
    return {"status": "ok"}


# A normal `def`, not `async def`: FastAPI then runs this slow, blocking call in a worker thread.
@app.post("/ask")
def ask(body: Ask, user: CurrentUser, conn: Database, agent=Depends(get_agent)) -> dict:  # noqa: B008
    started = time.perf_counter()
    result = answer_safely(agent, body.question)
    seconds = round(time.perf_counter() - started, 2)
    detail = {"question": body.question, "answer": result.answer, "steps": result.steps}
    detail |= {"sources": result.sources, "seconds": seconds}
    approvals.audit(conn, user.name, "question", detail)
    log.info(json.dumps({"event": "question", "user": user.name, "seconds": seconds}))
    return {
        "answer": result.answer if result.enough_evidence else None,
        "enough_evidence": result.enough_evidence,
        "sources": result.sources,
        "steps": result.steps,
    }


@app.post("/drafts", status_code=201)
def create(body: Draft, user: CurrentUser, conn: Database) -> dict:
    try:
        draft_id = approvals.create_draft(
            conn, body.equipment_id, body.problem, body.action, user.name
        )
    except psycopg.errors.ForeignKeyViolation as exc:
        raise HTTPException(422, "unknown equipment") from exc
    return {"draft_id": draft_id, "status": "pending"}


@app.get("/drafts")
def pending(
    user: CurrentUser, conn: Database, limit: Annotated[int, Query(ge=1, le=100)] = 20
) -> list[dict]:
    rows = conn.execute(
        "SELECT id::text, equipment_id, problem, action, created_by FROM drafts"
        " WHERE status = 'pending' ORDER BY created_at LIMIT %s",
        (limit,),
    )
    columns = ("draft_id", "equipment_id", "problem", "action", "created_by")
    return [dict(zip(columns, row, strict=True)) for row in rows]


@app.post("/drafts/{draft_id}/decision")
def decision(draft_id: UUID, body: Decision, user: CurrentUser, conn: Database) -> dict:
    try:
        status = approvals.decide(conn, str(draft_id), user.name, user.role, body.approve)
    except approvals.NotAllowed as exc:
        raise HTTPException(403, str(exc)) from exc
    except approvals.AlreadyDecided as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"draft_id": str(draft_id), "status": status}
