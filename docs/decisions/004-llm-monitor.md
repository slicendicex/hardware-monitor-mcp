# ADR-004 — Background LM Studio monitoring

Accepted 2026-11-28 as a v0.1 addendum.

Own one collector per ASGI app so log collection continues between MCP requests and stops with the app. The pinned SDK's low-level lifespan runs per request in stateless HTTP.

Use REST for model state and a fixed `lms` command for completed inference events. Report REST, CLI, and database health independently. Keep up to 10,000 normalized records in SQLite and expose status and history as read-only tools.

The parser handles raw events in memory and stores only allowed metadata and statistics. Disconnects and unsupported events can leave gaps.

[Architecture](../ARCHITECTURE.md#llm-monitor) · [Roadmap](../../ROADMAP.md) · [Tool reference](../../README.md#llm-monitor)
