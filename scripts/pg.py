"""A private PostgreSQL for this project: python scripts/pg.py init | start | stop

It lives in .pgdata on port 5544 and never touches the PostgreSQL service already on the machine.
"""

import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
DATA, ENV, PORT = ROOT / ".pgdata", ROOT / ".env", 5544
BIN = Path(os.environ.get("PG_BIN", r"C:\Program Files\PostgreSQL\16\bin"))


def run(*args: str) -> None:
    # DEVNULL matters: otherwise the server keeps our output open and the command never returns.
    null = subprocess.DEVNULL
    subprocess.run(args, check=True, stdin=null, stdout=null, stderr=null, timeout=90)


def start() -> None:
    options = f"-p {PORT} -c listen_addresses=127.0.0.1"
    log = str(DATA / "server.log")
    run(str(BIN / "pg_ctl"), "-D", str(DATA), "-l", log, "-o", options, "-w", "start")


def stop() -> None:
    run(str(BIN / "pg_ctl"), "-D", str(DATA), "-m", "fast", "-w", "stop")


def init() -> None:
    if DATA.exists():
        sys.exit(f"{DATA} already exists, nothing changed")
    if ENV.exists() and "DATABASE_URL" in ENV.read_text(encoding="utf-8"):
        sys.exit(".env already has database settings, nothing changed")
    owner, reader = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    with tempfile.TemporaryDirectory() as folder:
        password_file = Path(folder) / "pw"
        password_file.write_text(owner)
        run(
            str(BIN / "initdb"),
            *("-D", str(DATA), "-U", "app_owner", "-A", "scram-sha-256", "-E", "UTF8"),
            *("--locale=C", f"--pwfile={password_file}"),
        )
    start()
    base = f"127.0.0.1:{PORT}"
    admin = f"postgresql://app_owner:{owner}@{base}/postgres"
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute("CREATE DATABASE maintenance")
        conn.execute(
            sql.SQL("CREATE ROLE agent_reader LOGIN PASSWORD {}").format(sql.Literal(reader))
        )
        conn.execute("ALTER ROLE agent_reader SET default_transaction_read_only = on")
        conn.execute("ALTER ROLE agent_reader SET statement_timeout = '3s'")
    with ENV.open("a", encoding="utf-8") as file:
        file.write(f"APP_DATABASE_URL=postgresql://app_owner:{owner}@{base}/maintenance\n")
        file.write(f"READER_DATABASE_URL=postgresql://agent_reader:{reader}@{base}/maintenance\n")
    print("database created, settings written to .env")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "init":
        init()
    elif command == "start":
        start()
    elif command == "stop":
        stop()
    else:
        sys.exit(__doc__)
