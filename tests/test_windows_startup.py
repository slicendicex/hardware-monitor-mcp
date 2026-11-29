import io
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest.mock import Mock

import psutil
import pytest

if sys.platform != "win32":
    pytest.skip("Windows startup requires pywin32", allow_module_level=True)

from ops import windows_startup as startup


@pytest.fixture(autouse=True)
def local_state(monkeypatch, tmp_path):
    monkeypatch.setattr(startup, "STATE", tmp_path)


@pytest.mark.parametrize("result, expected", [
    ({"result": {"serverInfo": {"name": "Hardware Monitor"}}}, True),
    ({"result": {"serverInfo": {"name": "another service"}}}, False),
    ({"result": None}, False),
])
def test_initialize_probe(monkeypatch, result, expected):
    opener = Mock()
    opener.open.return_value = io.BytesIO(json.dumps(result).encode())
    build_opener = Mock(return_value=opener)
    monkeypatch.setattr(startup.urllib.request, "build_opener", build_opener)

    assert startup.mcp_initialized(timeout=2) is expected
    assert build_opener.call_args.args[0].proxies == {}
    request = opener.open.call_args.args[0]
    assert request.full_url == startup.URL
    assert json.loads(request.data)["method"] == "initialize"
    assert opener.open.call_args.kwargs == {"timeout": 2}


def test_retry_uses_remaining_budget(monkeypatch):
    clock = [0]
    monkeypatch.setattr(startup.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(startup.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    attempts = []

    def initialize(*, timeout):
        attempts.append(timeout)
        clock[0] += timeout
        return False

    monkeypatch.setattr(startup, "mcp_initialized", initialize)
    ready = threading.Event()
    startup.retry_mcp_initialize(7, ready)

    assert startup.MCP_STARTUP_TIMEOUT == 60
    assert attempts == [4, 2]
    assert clock[0] == 7
    assert not ready.is_set()


def test_wait_times_out_even_if_probe_is_blocked(monkeypatch):
    blocked = threading.Event()
    monkeypatch.setattr(startup, "MCP_STARTUP_TIMEOUT", 0.05)
    monkeypatch.setattr(startup, "mcp_initialized", lambda *, timeout: blocked.wait(5))
    try:
        assert not startup.wait_for_mcp()
        assert not blocked.is_set()
    finally:
        blocked.set()


@pytest.mark.parametrize("ready", [True, False])
def test_worker_launches_only_after_initialize(monkeypatch, tmp_path, ready):
    values = dict(zip(startup.KEYS, ("fake-tunnel-id", "fake-api-key", "http://fake-proxy")))
    attempts = Mock()
    attempts.clients.return_value = []
    attempts.settings.return_value = values
    attempts.initialize.side_effect = [False, ready]
    attempts.run.return_value = subprocess.CompletedProcess([], 37)
    monkeypatch.setattr(startup, "clients", attempts.clients)
    monkeypatch.setattr(startup, "settings", attempts.settings)
    monkeypatch.setattr(startup, "bind_worker_lifetime", attempts.bind)
    monkeypatch.setattr(startup, "mcp_initialized", attempts.initialize)
    monkeypatch.setattr(startup.subprocess, "run", attempts.run)
    if not ready:
        monkeypatch.setattr(startup, "MCP_STARTUP_TIMEOUT", 0.05)

    assert startup.worker("tunnel") == (37 if ready else 22)
    calls = [call[0] for call in attempts.mock_calls]
    if ready:
        assert calls == ["clients", "settings", "initialize", "initialize", "clients", "bind", "run"]
        args, options = attempts.run.call_args
        assert args[0] == [str(startup.CLIENT), "run", "--mcp.server-url=" + startup.URL,
                           "--health.listen-addr", "127.0.0.1:0"]
        assert {key: options["env"][key] for key in values} == values
        assert options["env"]["LOG_HTTP_RAW_UNSAFE"] == "false"
        assert options["stdout"] == options["stderr"] == subprocess.DEVNULL
    else:
        attempts.bind.assert_not_called()
        attempts.run.assert_not_called()

    log = (tmp_path / "tunnel-startup.log").read_text(encoding="utf-8")
    assert ("Tunnel client exited with code 37." if ready else "MCP initialize timed out.") in log
    assert all(value not in log for value in values.values())


def test_worker_does_not_log_exception_payload(monkeypatch, tmp_path):
    monkeypatch.setattr(startup, "clients", lambda: [])
    monkeypatch.setattr(startup, "settings", Mock(side_effect=ValueError("sensitive payload")))

    with pytest.raises(ValueError):
        startup.worker("tunnel")
    log = (tmp_path / "tunnel-startup.log").read_text(encoding="utf-8")
    assert "Tunnel worker failed." in log
    assert "sensitive payload" not in log


def test_server_worker_binds_lifetime_before_running_mcp(monkeypatch):
    calls = Mock()
    monkeypatch.setattr(startup, "listeners", lambda: [])
    monkeypatch.setattr(startup, "bind_worker_lifetime", calls.bind)
    monkeypatch.setattr(startup.os, "chdir", calls.chdir)
    monkeypatch.setattr(startup.runpy, "run_module", calls.run)

    assert startup.worker("server") == 0
    assert [call[0] for call in calls.mock_calls] == ["bind", "chdir", "run"]
    calls.run.assert_called_once_with("hardware_monitor.server", run_name="__main__")


def test_forced_pythonw_stop_ends_worker_and_child(tmp_path):
    pid_file = tmp_path / "child.pid"
    code = """
import subprocess
import os
import sys
from pathlib import Path
from ops.windows_startup import bind_worker_lifetime

bind_worker_lifetime()
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
pid_file = Path(sys.argv[1])
pending = pid_file.with_suffix(".tmp")
pending.write_text(f"{os.getpid()} {child.pid}", encoding="ascii")
pending.replace(pid_file)
sys.exit(child.wait())
"""
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    launcher = subprocess.Popen([str(pythonw), "-c", code, str(pid_file)], cwd=startup.ROOT)
    worker = child = None
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and launcher.poll() is None:
            if pid_file.exists():
                worker, child = map(psutil.Process, map(int, pid_file.read_text(encoding="ascii").split()))
                break
            time.sleep(0.02)
        assert child is not None
        launcher.terminate()
        launcher.wait(timeout=5)
        worker.wait(timeout=5)
        child.wait(timeout=5)
    finally:
        if launcher.poll() is None:
            launcher.kill()
            launcher.wait(timeout=5)
        for process in (worker, child):
            if process is not None and process.is_running():
                process.kill()
                process.wait(timeout=5)
