# Changelog

## v0.1 addendum (unreleased)

- Added three read-only LM Studio tools for status, latest inference, and history. [Tool reference](README.md#llm-monitor)
- The Windows HTTP service owns the REST poller and LMS log subscription. Stdio reads shared history. The CLI bypasses the proxy for loopback and reconnects after a disconnect.
- Store up to 10,000 inference records in SQLite and discard prompt and response text.
- Suppress repeated inference events with a unique SQLite key while preserving the existing MCP history format.
- Bind the LMS CLI lifetime to the Windows server task.

## v0.1 (package 0.1.0)

- Added five read-only hardware tools with structured results, explicit units, and reasons for missing values. The smoke test verifies `structuredContent` for each tool.
- Added loopback Streamable HTTP, Windows setup, and psutil and NVML tests.
- Tunnel startup waits up to 60 seconds for MCP initialization, logs startup events, and stops the client with its Windows task.

### Known limitations

- Reads the first NVIDIA GPU. Available sensors depend on the driver.
- Windows may report nominal CPU frequency. CPU temperature is unavailable.
- Snapshot reads are sequential. The UTC timestamp marks completion.
