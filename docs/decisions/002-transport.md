# ADR-002 — Loopback Streamable HTTP and Secure MCP Tunnel

Accepted 2026-11-25 for v0.1.

Listen at `http://127.0.0.1:8765/mcp` using Streamable HTTP. The existing Windows tunnel client provides ChatGPT access through the proxy while the server stays on loopback. Verify the local and tunneled routes independently.

[Server](../../src/hardware_monitor/server.py) · [Tunnel setup](../../README.md#use-an-existing-tunnel)
