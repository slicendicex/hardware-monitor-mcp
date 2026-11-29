import asyncio
import json
import socket
from contextlib import closing
from datetime import datetime, timedelta

import httpx
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from hardware_monitor import lmstudio
from hardware_monitor.inference_store import InferenceStore
from hardware_monitor.lmstudio import LMStudioMonitor
from hardware_monitor.server import HardwareMonitorServer, server


async def check_tools(url):
    async with httpx.AsyncClient(trust_env=False) as http:
        async with streamable_http_client(url, http_client=http) as (reader, writer, _):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                assert {tool.name for tool in tools} == {
                    "get_cpu_stats", "get_ram_stats", "get_gpu_stats", "get_system_info", "get_snapshot",
                    "get_lmstudio_status", "get_last_inference", "get_inference_history"}
                for tool in tools:
                    assert tool.annotations.readOnlyHint is True
                    reply = await session.call_tool(tool.name, {})
                    assert not reply.isError and isinstance(reply.structuredContent, dict)
                    data = reply.structuredContent
                    json.dumps(data, allow_nan=False)
                    if tool.name == "get_snapshot":
                        assert set(data) == {"cpu", "ram", "gpu", "timestamp_utc"}
                        assert datetime.fromisoformat(data["timestamp_utc"]).utcoffset() == timedelta(0)
                    elif tool.name == "get_lmstudio_status":
                        assert data["rest"]["state"] == "unavailable"
                        assert data["stream"]["reason"] == "lms_missing"
                    elif tool.name == "get_last_inference":
                        assert data == {"status": "available", "reason": None, "inference": None}
                    elif tool.name == "get_inference_history":
                        assert data == {"status": "available", "reason": None, "records": []}
                reply = await session.call_tool("get_inference_history", {"limit": 501})
                assert reply.isError


async def smoke(tmp_path, monkeypatch):
    assert (server.settings.host, server.settings.port, server.settings.streamable_http_path) == (
        "127.0.0.1", 8765, "/mcp")
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        host, port = sock.getsockname()
        monitor = LMStudioMonitor(InferenceStore(tmp_path / "inference.sqlite3"))
        test_server = HardwareMonitorServer(monitor)
        monkeypatch.setattr(lmstudio, "MODELS_URL", f"http://{host}:{port}/missing")
        runner = uvicorn.Server(uvicorn.Config(test_server.streamable_http_app(), log_level="warning"))
        task = asyncio.create_task(runner.serve(sockets=[sock]))
        try:
            while not runner.started:
                if task.done():
                    await task
                    raise RuntimeError("Server exited before startup")
                await asyncio.sleep(0.02)
            while monitor.get_lmstudio_status()["rest"]["state"] == "starting":
                await asyncio.sleep(0.02)
            while monitor.get_lmstudio_status()["stream"]["state"] == "starting":
                await asyncio.sleep(0.02)
            await check_tools(f"http://{host}:{port}/mcp")
        finally:
            runner.should_exit = True
            await task
        assert monitor.get_lmstudio_status()["stream"]["state"] == "stopped"


def test_streamable_http(tmp_path, monkeypatch):
    monkeypatch.setattr(lmstudio.shutil, "which", lambda _: None)
    asyncio.run(asyncio.wait_for(smoke(tmp_path, monkeypatch), timeout=30))
