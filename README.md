# Hardware Monitor MCP v0.1

Windows telemetry for Local AI Lab. The server exposes eight read-only tools over Streamable HTTP at `http://127.0.0.1:8765/mcp`. Five tools cover hardware and three cover LM Studio.

## Install and run

From the project root in Windows PowerShell, use Python 3.14 x64 and your configured PyPI proxy.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c requirements-win314.txt -e ".[test]"
.\.venv\Scripts\python.exe -m hardware_monitor.server
```

Press Ctrl+C to stop. For offline installation, see [Lessons](docs/LESSONS.md#l-01-pip-returns-http-407).

## LLM Monitor

Run LM Studio and put `lms.exe` on the MCP user's `PATH`. Enable the local REST API at `127.0.0.1:1234` for model discovery. If the API requires a token, the REST status reports the HTTP error. CLI collection and history work independently.

| Tool | Result |
|---|---|
| `get_lmstudio_status` | REST health, loaded model instances, CLI stream and SQLite health. `listening` means the CLI process is running. |
| `get_last_inference` | Latest record or `null`. |
| `get_inference_history` | Newest records first. Optional bounds `start_utc` (inclusive) and `end_utc` (exclusive) accept ISO 8601 with an offset. `limit` is 1–500, default 100. |

SQLite keeps the latest 10,000 records in `%LOCALAPPDATA%\HardwareMonitorMCP\inference.sqlite3`. Records contain UTC timestamps, model IDs, and available token counts, throughput, and timing. Prompt and response text are discarded. The stream reconnects after a disconnect. Events missed while it was down may be absent from history.

The Windows HTTP service owns collection. The optional MCP stdio transport reads the same database and reports its local collection status as `not_collected`. Use HTTP to check the collector's REST and stream health.

## Verify locally

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -c "from hardware_monitor.server import get_snapshot; import json; print(json.dumps(get_snapshot(), indent=2))"
```

The MCP smoke test calls all tools on a spare loopback port. Use the snapshot on Windows to check GPU name, total VRAM, and utilization under load.

## Use an existing tunnel

If the existing tunnel targets `http://127.0.0.1:8765/mcp`, start its Windows client and select the connection in ChatGPT. Call `get_system_info` to verify access. Local checks work without a tunnel.

## Windows logon startup

Run this from the project root.

```powershell
.\.venv\Scripts\python.exe .\ops\windows_startup.py install
```

The installer reads `CONTROL_PLANE_TUNNEL_ID`, `CONTROL_PLANE_API_KEY` (or `OPENAI_API_KEY`), and `CONTROL_PLANE_HTTP_PROXY`. Enter missing values at the hidden local prompts. It stores a per-user DPAPI copy at `%LOCALAPPDATA%\HardwareMonitorMCP\connection.dpapi`. Rerun `install` to update values or after moving the project.

Task Scheduler registers **Hardware Monitor MCP - Server** and **Hardware Monitor MCP - Tunnel** under the current user. The tasks use `pythonw.exe` and expect the client at `..\tunnel_client\tunnel-client.exe`. The tunnel waits up to 60 seconds for MCP initialization. An existing listener or client keeps running. The client retries proxy failures. At shutdown, each task's Windows Job Object cleans up its children.

```powershell
.\.venv\Scripts\python.exe .\ops\windows_startup.py status
.\.venv\Scripts\python.exe .\ops\windows_startup.py remove
```

- `status` checks tasks, port ownership, MCP initialization, and tunnel readiness, including a successful control-plane poll. `managed=True` marks a project worker. Task codes are 20 for a skipped launch, 21 for missing credentials, and 22 for the MCP timeout. Startup events and client exit codes are in `%LOCALAPPDATA%\HardwareMonitorMCP\tunnel-startup.log`.
- `remove` stops and deletes both tasks and removes the DPAPI copy. Manual connection settings remain available.
- After Windows logon, call `get_snapshot` in ChatGPT and check that `timestamp_utc` is recent.

## Project docs

[Roadmap](ROADMAP.md) · [Project state](docs/PROJECT_STATE.md) · [Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/decisions/) · [Lessons](docs/LESSONS.md) · [Changelog](CHANGELOG.md) · [Agent instructions](AGENTS.md)
