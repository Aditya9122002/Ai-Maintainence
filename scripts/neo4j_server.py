"""A private Neo4j for this project: python scripts/neo4j_server.py init | start | stop

It expects Neo4j Community 5.26 and a Java 21 runtime unpacked in .neo4j.
"""

import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

from maintenance_agent import graph

ROOT = Path(__file__).resolve().parents[1]
FOLDER, ENV = ROOT / ".neo4j", ROOT / ".env"
PID = FOLDER / "server.pid"


def find(pattern: str) -> Path:
    match = next(FOLDER.glob(pattern), None)
    if match is None:
        sys.exit(f"nothing matches {FOLDER / pattern}")
    return match


def environment() -> dict[str, str]:
    return {**os.environ, "JAVA_HOME": str(find("jdk-21*"))}


def init() -> None:
    if "\nNEO4J_PASSWORD=" in "\n" + ENV.read_text(encoding="utf-8"):
        sys.exit("NEO4J_PASSWORD is already in .env, nothing changed")
    home, password = find("neo4j-community-*"), secrets.token_urlsafe(24)
    with (home / "conf" / "neo4j.conf").open("a", encoding="utf-8") as file:
        file.write("\n# Added by scripts/neo4j_server.py: small memory use, this computer only\n")
        file.write("server.memory.heap.initial_size=512m\nserver.memory.heap.max_size=512m\n")
        file.write("server.memory.pagecache.size=128m\nserver.default_listen_address=127.0.0.1\n")
        file.write("dbms.usage_report.enabled=false\n")
    admin = [str(home / "bin" / "neo4j-admin.bat"), "dbms", "set-initial-password", password]
    subprocess.run(admin, check=True, env=environment(), capture_output=True, timeout=90)
    with ENV.open("a", encoding="utf-8") as file:
        file.write(f"NEO4J_PASSWORD={password}\n")
    print("password set and written to .env")


def start() -> None:
    home = find("neo4j-community-*")
    with (FOLDER / "console.log").open("w") as log:
        process = subprocess.Popen(
            [str(home / "bin" / "neo4j.bat"), "console"],
            env=environment(),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW,
        )
    PID.write_text(str(process.pid))
    for _ in range(45):
        try:
            with graph.connect() as driver:
                driver.verify_connectivity()
            return print("Neo4j is ready")
        except Exception:
            time.sleep(2)
    sys.exit(f"Neo4j did not start, see {FOLDER / 'console.log'}")


def stop() -> None:
    """Stop only our own server. After a restart, Windows may give the saved ID to another program,
    so check what the process is before ending it."""
    if not PID.exists():
        return print("Neo4j was not started by this script")
    pid = int(PID.read_text())
    query = f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"
    shell = ["powershell", "-NoProfile", "-Command", query]
    command = subprocess.run(shell, capture_output=True, text=True, timeout=30).stdout
    if str(FOLDER).lower() in command.lower():
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], check=True, capture_output=True)
    PID.unlink()


if __name__ == "__main__":
    commands = {"init": init, "start": start, "stop": stop}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
