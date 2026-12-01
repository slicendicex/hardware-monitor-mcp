# Architecture

## Transport and access

FastMCP serves stateless Streamable HTTP with JSON and `structuredContent` at `http://127.0.0.1:8765/mcp`. ChatGPT reaches it through the separate Windows OpenAI Secure MCP Tunnel client.

All tools are explicitly registered with `readOnlyHint`. They expose no command, path, or registry-key parameters. System information omits usernames, hostnames, and network addresses.

Windows startup uses one proxy-free MCP `initialize` probe for status and tunnel readiness. Each worker owns a Windows Job Object with `KILL_ON_JOB_CLOSE`. The tunnel client or LMS process inherits membership and stops when Windows closes the job handle.

## Components

Modules live under [src/hardware_monitor](../src/hardware_monitor/). Collectors return Python dictionaries and can be tested independently of MCP.

| Module | Tools and responsibility |
|---|---|
| `cpu.py` | `get_cpu_stats` samples logical CPU utilization over 200 ms and averages it. Reports core counts and frequency in MHz. |
| `memory.py` | `get_ram_stats` reads total, used, available, and utilization from one psutil call. |
| `gpu.py` | `get_gpu_stats` reads GPU 0 via NVML and releases NVML after sampling. |
| `system.py` | `get_system_info` returns hardware, OS, and Python details. The Windows CPU name comes from `ProcessorNameString`. |
| `readings.py` | Defines the MiB conversion and handles unavailable readings. |
| `server.py` | Registers tools. `get_snapshot` returns the full `cpu`, `ram`, and `gpu` results with an ISO 8601 UTC timestamp at completion. |
| `lmstudio.py` | Polls REST, reads LMS events, and serves the [LLM Monitor tools](../README.md#llm-monitor). |
| `inference_store.py` | Indexes SQLite records by UTC and prunes old rows in the write transaction. |

## Telemetry

Memory uses MiB, temperature uses °C, and power uses watts. `memory_utilization_percent` measures NVML memory activity. `vram_used_percent` is the fraction of VRAM allocated.

Missing readings use `null` and a reason in `unavailable`. The GPU result contains `gpu: null` if no card is available or NVML cannot start. A single sensor failure leaves other fields available.

## LLM Monitor

The HTTP ASGI lifespan owns the collector. Stdio opens the same history read-only. The collector polls REST every five seconds without a proxy and reads JSON Lines from one `lms` process using fixed arguments. The child gets loopback entries in `NO_PROXY`. After a disconnect, the collector retries with a 1–30 second delay. Shutdown terminates the child.

The parser accepts `llm.prediction.output` frames up to 1 MiB, converts Unix milliseconds to UTC, and stores only allowed metadata and statistics. Missing metrics use `null`. Stored history stays readable during REST or CLI outages while SQLite is available. [ADR-004](decisions/004-llm-monitor.md)

SQLite enforces a unique key derived from timestamp, model ID, and normalized metrics. Upgrading a legacy database reserves each key on its oldest matching row and preserves existing rows and public IDs. The retention cap counts rows across gaps in IDs.
