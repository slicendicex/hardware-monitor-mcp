# Coding agent instructions

In WSL, read `~/.codex/RTK.md` and prefix shell commands with `rtk`.

## Start here

Read [PROJECT_STATE.md](docs/PROJECT_STATE.md), run `rtk git status --short --branch`, and check the next step against the request. Reread documents when they change or when you need context.

| Task | Read |
|---|---|
| Release work | The relevant [roadmap](ROADMAP.md) row and [architecture](docs/ARCHITECTURE.md) section |
| Architecture change | The affected component and its [ADRs](docs/decisions/) |
| Debugging | The relevant [lesson](docs/LESSONS.md) |
| History | [CHANGELOG.md](CHANGELOG.md) and the relevant Git history |
| Behavior change | The affected code and tests |

## Development

- Confirm release scope against the roadmap. Ask the user before changing its direction or starting the next version.
- Plan the work, inspect the affected code, and implement the agreed scope. Update tests and check compatibility with existing tools and formats.
- Run available tests and report results, the test environment, and remaining limitations. Update the relevant docs and project state.
- To close a release, check every roadmap acceptance criterion, update its status and the next version, and record the changes in the changelog. Update the architecture when it changes.

## Environment and safety

- Develop in WSL Ubuntu with Codex CLI. Run and verify hardware readings on Windows with Python 3.14. WSL tests cover the WSL environment.
- Serve Streamable HTTP only on `http://127.0.0.1:8765/mcp`. Preserve TLS verification. External access uses the Windows OpenAI Secure MCP Tunnel client and requires a proxy. The user manages tunnel settings and Windows Firewall rules.
- Keep v0.1 MCP access read-only for hardware telemetry and the approved [LLM Monitor](docs/decisions/004-llm-monitor.md). Prohibit arbitrary commands, unrestricted filesystem access, and hardware changes.
- Design and get approval for each future MCP capability that controls a session, writes metrics, or runs a benchmark. Specify side effects and tool annotations. Distinguish application state, such as a sampling session or its database, from host settings for hardware, the OS, or the network. A roadmap entry alone grants no authority.
- Keep API keys, proxy credentials, and tunnel IDs out of Git.
- Commit, push, or publish only on explicit request. Before committing, review `git diff --cached --name-status` and `git diff --cached`. Verify both identities locally with `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT`. Use the agreed public name and GitHub noreply address. Keep personal values out of reports.

## Documentation

- Write documentation in English. Keep every entry short and clear. Use brief paragraphs or bullets, omit filler, and link to existing details instead of repeating them.
- Keep release scope in the roadmap, current facts and next steps in project state, design in the architecture, and release changes in the changelog. A new session should have enough context without chat history.
- Verify behavior from code, configuration, and tests. Record conflicts with the roadmap or these instructions in project state and agree on scope changes with the user.
- After substantial work, replace outdated project state. Aim for under 100 lines or about 1,500 tokens. Distinguish verified results, assumptions, and plans. Cite external evidence and record failed or pending checks.
- Record significant architecture decisions in an ADR. Keep superseded ADRs, update their status, and cross-link the decisions. Add only reproducible lessons and check relative links and anchors.
