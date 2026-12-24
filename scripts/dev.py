"""Start or stop what the project needs: python scripts/dev.py start | graph | status | stop

"start" leaves Neo4j off, because it needs about 1 GB of memory. "graph" starts it too.
"""

import ctypes
import socket
import sys

import httpx
import neo4j_server
import pg

NEEDED_GB = 4  # the language model needs about 3 GB, and the rest needs some too


def free_memory_gb() -> float:
    """Free RAM, or free RAM plus page file if that is smaller. Windows only."""

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong)
            for name in ("ram", "free_ram", "commit", "free_commit", "virtual", "free_v", "extra")
        ]

    memory = Status()
    memory.length = ctypes.sizeof(Status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    return min(memory.free_ram, memory.free_commit) / 2**30


def is_open(port: int) -> bool:
    with socket.socket() as connection:
        connection.settimeout(1)
        return connection.connect_ex(("127.0.0.1", port)) == 0


def missing_models() -> list[str] | None:
    """None means Ollama is not running."""
    try:
        reply = httpx.get("http://localhost:11434/api/tags", timeout=5).json()
    except httpx.HTTPError:
        return None
    installed = {model["name"] for model in reply["models"]}
    return [m for m in ("llama3.2:3b", "nomic-embed-text:latest") if m not in installed]


def status() -> bool:
    models = missing_models()
    problems = {
        "PostgreSQL": None if is_open(pg.PORT) else "not running",
        "Neo4j": None if is_open(7687) else "off. Only needed for the graph: scripts/dev.py graph",
        "Ollama": "not running. Open the Ollama app from the Start menu"
        if models is None
        else (f"missing models: {', '.join(models)}" if models else None),
    }
    for name, problem in problems.items():
        print(f"{name:<11}{problem or 'OK'}")
    free = free_memory_gb()
    enough = free >= NEEDED_GB
    advice = "OK" if enough else "TOO LOW. Close Chrome tabs and other apps, then try again"
    print(f"{'Memory':<11}{free:.1f} GB free, {advice}")
    return enough and not (problems["PostgreSQL"] or problems["Ollama"])


def start(with_graph: bool = False) -> None:
    if not is_open(pg.PORT):
        print("Starting PostgreSQL...")
        pg.start()
    if with_graph and not is_open(7687):
        print("Starting Neo4j, this can take a minute...")
        neo4j_server.start()
    if status():
        print("\nReady. To open the web page, run:\nuv run uvicorn maintenance_agent.api:app")


def stop() -> None:
    if is_open(pg.PORT):
        pg.stop()
    neo4j_server.stop()
    status()


if __name__ == "__main__":
    commands = {"start": start, "graph": lambda: start(True), "status": status, "stop": stop}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
