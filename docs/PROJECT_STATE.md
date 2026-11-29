# Project state

Updated 2026-11-29. Package 0.1.0. The v0.1 source is public and untagged. The LLM Monitor addendum is implemented and locally committed.

- **Runtime** Windows 10 x64, Python 3.14.3. Development uses WSL Ubuntu.
- **Features** Five hardware tools and three LM Studio tools. See [setup and tool reference](../README.md).
- **Latest fix** LMS CLI inherits loopback exclusions through `NO_PROXY`. The local MCP server was restarted through the project `pythonw.exe` worker.

## Verification

- **Windows, 2026-11-29** 22 tests passed with one SDK warning. Local `tools/list` returned eight tools.
- **Live run** A REST inference on `qwen/qwen3-30b-a3b-2507` produced 15 input and 2 output tokens. REST, MCP, and SQLite agreed. The stream stayed `listening` and its last-event timestamp matched the history row.
- **ChatGPT** The user confirmed all eight tools. Calls through the existing tunnel returned the live inference row and stream status.

## Open checks

- Windows logon startup remains unverified. The server task was absent from the task list visible to the verification process.
- Independent HWMonitor comparison remains open. The SDK warns about `lifespan`. REST model discovery expects a local API without mandatory token auth. CLI downtime can leave gaps in history.
- The next planned release is continuous hardware monitoring. [v0.2 scope](../ROADMAP.md)
