# ADR-003 — Collectors independent of MCP

Accepted 2026-11-25 for v0.1.

Collectors return Python dictionaries so sensor sources and failure paths can be tested independently. `server.py` assembles snapshots and handles MCP registration and transport. The MCP smoke test verifies `structuredContent`.

[Architecture](../ARCHITECTURE.md#components) · [Collector tests](../../tests/test_collectors.py) · [MCP tests](../../tests/test_mcp.py)
