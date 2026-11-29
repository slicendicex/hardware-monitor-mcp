# ADR-001 — WSL development and Windows runtime

Accepted 2026-11-25 for v0.1.

Develop with Codex CLI in WSL Ubuntu. Run the server and verify sensors with Windows Python 3.14 because readings depend on the target OS and drivers. Windows Python can be called from WSL.

[Setup](../../README.md#install-and-run) · [Windows system collector](../../src/hardware_monitor/system.py)
