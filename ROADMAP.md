# Hardware Monitor MCP roadmap

Agree on scope changes with the user. Start the next version only when requested.

| Version | Status | Depends on | Scope and acceptance criteria |
|---|---|---|---|
| v0.1 | Completed | Base | Read CPU, RAM, NVIDIA GPU, and system details on Windows. The MCP smoke test calls all five read-only hardware tools and checks structured JSON and UTC. Tests cover missing GPUs and sensor failures. |
| v0.2 | Planned | v0.1 | Sample hardware periodically in memory. A session returns a UTC time series and stops cleanly. Handle missing readings and preserve the snapshot contract. |
| v0.3 | Planned | v0.2 | Persist hardware samples in SQLite. A time-range query after restart returns saved readings, units, timestamps, and sensor gaps. |
| v0.4 | Planned | v0.1–v0.3 | Correlate hardware samples with model information from the local LM Studio API. Verify on LM Studio and keep hardware telemetry available during LM Studio outages. |
| v0.5 | Planned | v0.3, v0.4 | Automate one reproducible LLM benchmark. A rerun from saved inputs records a separate result with the model, configuration, readings, and status. |
| v0.6 | Planned | v0.5 | Compare models and inference configurations. Show which settings and metrics differ between two runs and flag conditions that prevent comparison. |
| v1.0 | Planned | v0.1–v0.6 | Document and reproduce the full Windows workflow from collection to comparison. Pass regression checks and document known limitations. |

The approved v0.1 LLM Monitor addendum provides status and inference history in its own SQLite table. Hardware history belongs to v0.3 and correlation to v0.4. [ADR-004](docs/decisions/004-llm-monitor.md)
