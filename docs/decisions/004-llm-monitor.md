# ADR-004 — Background LM Studio monitoring

Accepted 2026-11-28 as a v0.1 addendum.

Own the collector in the Windows HTTP service so log collection continues between MCP requests and stops with the app. The pinned SDK's low-level lifespan runs per request in stateless HTTP. MCP stdio reads shared history without spawning a collector.

Use REST for model state and a fixed `lms` command for completed inference events. Report REST, CLI, and database health independently. Keep up to 10,000 normalized records in SQLite and expose status and history as read-only tools.

The parser handles raw events in memory and stores only allowed metadata and statistics. Disconnects and unsupported events can leave gaps.

Observed CLI output frames have no event ID. Two concurrent subscribers received equal frames for each test prediction, while two identical outputs from separate requests had different millisecond timestamps. Enforce idempotency in SQLite with a key derived from timestamp, model ID, and normalized metrics. Two predictions with the same millisecond, model, and normalized metrics can share a key.

[Architecture](../ARCHITECTURE.md#llm-monitor) · [Roadmap](../../ROADMAP.md) · [Tool reference](../../README.md#llm-monitor)
