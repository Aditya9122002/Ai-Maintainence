# Maintenance Agent

An assistant that helps maintenance engineers diagnose equipment faults. It gathers evidence from manuals and repair records, answers with sources or says it doesn't know, and saves a work order only after a human approves the draft.

**Research question:** does a knowledge graph improve a maintenance agent, or is any structured data enough? The first answer is "not settled yet".

| Version | Correct | Best at |
|---|---|---|
| No evidence | 5/30 | Refusing |
| Document search | 11/30 | Manual lookups, 5/6 |
| SQL | 10/30 | Counting, 5/7 |
| Knowledge graph | 6/30 | Refusing. The small model writes poor Cypher |
| Agent | 10/30 | Counting, 4/7. It never chose the manuals |

One run with a 3B local model. The limits and causes are in [docs/experiments.md](docs/experiments.md).

This is a learning project, built with heavy help from an AI coding assistant. It is not for use on real equipment.

![Architecture: an agent answers questions using three tools, and work orders need human approval](docs/architecture.svg)

## Run it

You need [uv](https://docs.astral.sh/uv/), PostgreSQL 16 installed, and [Ollama](https://ollama.com) with `llama3.2:3b` and `nomic-embed-text`. No Docker and no paid API.

```powershell
uv sync
uv run python scripts/pg.py init
uv run python scripts/load.py
uv run pytest
```

`pg.py init` creates a separate database in `.pgdata` on port 5544. After a restart, run `uv run python scripts/pg.py start`.

For the knowledge graph, unpack [Neo4j Community 5.26](https://neo4j.com/deployment-center/) and a [Java 21 runtime](https://adoptium.net) into `.neo4j`, then run `scripts/neo4j_server.py init` and `start`, and `scripts/load.py` again. Without Neo4j, everything else still works.

To use the manuals, download the four PDFs below into `data/raw/manuals` as `doe_pump_sourcebook.pdf`, `doe_motor_handbook.pdf`, `doe_om_guide.pdf` and `army_tm_5_692_1.pdf`, then run `uv run python scripts/extract_manuals.py`. The first question then takes a long time, because every passage is embedded once. A manual added later only processes itself.

| What | Command |
|---|---|
| Start the web page at http://localhost:8000 (API docs at `/docs`) | `uv run uvicorn maintenance_agent.api:app` |
| Start or stop the databases | `uv run python scripts/dev.py start`, `graph` or `stop` |
| Try one part at a time | `uv run python scripts/try.py` |
| Score a version (`v0 v1 a b c d`) | `uv run python scripts/evaluate.py b` |
| Start an MCP server | `uv run python -m maintenance_agent.mcp_servers evidence` |

The page and the API need `API_KEYS` in `.env`. See `.env.example`. Sign in with one of those keys.

## Data and credits

| Data | Source and terms |
|---|---|
| Sensor and failure links in `sensor_facts.csv` | Derived from FailureSensorIQ in [AssetOpsBench](https://huggingface.co/datasets/ibm-research/AssetOpsBench) by IBM, Apache-2.0 (code and dataset both). Changed: questions were turned into facts |
| **Everything else in `data/synthetic`** | **Synthetic.** Invented for this project, including all machines, work orders and chiller sensor links |
| [Pump sourcebook](https://www.energy.gov/sites/prod/files/2014/05/f16/pump.pdf), [motor guide](https://www.energy.gov/sites/prod/files/2014/04/f15/amo_motors_handbook_web.pdf), [O&M guide](https://www.energy.gov/sites/prod/files/2020/04/f74/omguide_complete_w-eo-disclaimer.pdf) | US Department of Energy. Some were written by contractors, and the reuse terms have not been checked, so the PDFs and their text are not in this repo |
| [TM 5-692-1](https://www.wbdg.org/FFC/ARMYCOE/COETM/tm_5_692_1.pdf) | Department of the Army TM 5-692-1, Maintenance of Mechanical and Electrical Equipment at Command, Control, Communications, Computer, Intelligence, Surveillance, and Reconnaissance (C4ISR) Facilities - Recommended Maintenance Practices, 22 July 2005. States that it is public property and not subject to copyright, except where noted. Added after the comparison above, so those scores do not include it |

IBM's repo has its own MCP servers. The ones here were written separately.
