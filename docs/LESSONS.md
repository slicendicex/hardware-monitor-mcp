# Engineering lessons

## L-01 pip returns HTTP 407

If PyPI works in WSL but Windows pip gets HTTP 407, build a wheelhouse in WSL for `win_amd64`, CPython 3.14, and `cp314`. Include Windows dependencies (`pywin32`, `colorama`) and the build dependency (`setuptools`). The MVP was installed in Windows from these wheels.

```powershell
.\.venv\Scripts\python.exe -m pip install --no-index --find-links=.wheelhouse -c requirements-win314.txt -e ".[test]"
```

## Other checks

| ID | Finding | Check |
|---|---|---|
| L-02 | SDK startup emits `IncompleteFieldDefinitionWarning` for `lifespan` through pydantic-settings. | Run the Windows MCP smoke test after SDK or settings changes and report any warning. |
| L-03 | WSL tests cover mock behavior. Windows sensor availability depends on the OS and driver. | Check readings on the Windows host after driver or environment changes. |
| L-04 | GPU memory activity and VRAM use measure different things. | `test_gpu_partial` expects 7% activity and 25% use for 1 of 4 MiB allocated. |
| L-05 | Snapshot CPU, RAM, and GPU reads are sequential. | Use `timestamp_utc` as the completion time. The smoke test checks the UTC offset. |
| L-06 | ChatGPT can keep a stale tool list after interface changes. | Refresh the connection's tool list, compare with local `tools/list`, and call the changed tool. |
| L-07 | Inherited HTTP proxies can make LMS CLI exit while REST remains healthy. | Bypass loopback via the child's `NO_PROXY`. Verify with a live inference and a new SQLite record. [Project state](PROJECT_STATE.md#verification) |
