# Project state

Updated 2026-12-01. Package 0.1.0. The v0.1 source is public and untagged.

- **Runtime** Windows 10 x64, Python 3.14.3. Development uses WSL Ubuntu.
- **Features** Five hardware tools and three LM Studio tools. See [setup and tool reference](../README.md).
- **LLM Monitor** The Windows HTTP worker owns the LMS subscription. Stdio reads shared history. The shared SQLite database enforces idempotent inserts. [ADR-004](decisions/004-llm-monitor.md)

## Verification

- **Windows, 2026-11-29** 22 tests passed with one SDK warning. Local `tools/list` returned eight tools.
- **Windows, 2026-12-01** 25 tests passed on Python 3.14.3 with the SDK warning. WSL returned access denied.
- **Live HTTP and stdio, 2026-12-01** Both sessions were open during a test inference. One LMS subscription was active, and both tools returned the same single record for that inference.
- **History cleanup, 2026-12-01** Verified an 81-row SQLite backup. Removed the higher ID in the 21 reviewed pairs. The 75-row review snapshot now accounts for 54 rows. Three later pairs remain in history.
- **Live run** A REST inference on `qwen/qwen3-30b-a3b-2507` produced 15 input and 2 output tokens. REST, MCP, and SQLite agreed. The stream stayed `listening` and its last-event timestamp matched the history row.
- **ChatGPT** The user confirmed all eight tools. Calls through the existing tunnel returned the live inference row and stream status.

## Open checks

- Windows logon startup remains unverified. The server task was absent from the task list visible to the verification process.
- Independent HWMonitor comparison remains open. The SDK warns about `lifespan`. REST model discovery expects a local API without mandatory token auth. CLI downtime can leave gaps in history.
- The next planned release is continuous hardware monitoring. [v0.2 scope](../ROADMAP.md)
