import asyncio
from contextlib import asynccontextmanager

import anyio
from mcp import ClientSession
from mcp.server.fastmcp import server as fastmcp_server

from hardware_monitor.inference_store import InferenceStore
from hardware_monitor.lmstudio import LMStudioMonitor, inference_record
from hardware_monitor.server import HardwareMonitorServer


def test_stdio_reads_shared_history_without_starting_collector(tmp_path, monkeypatch):
    path = tmp_path / "inference.sqlite3"
    monitor = LMStudioMonitor(InferenceStore(path))
    server = HardwareMonitorServer(monitor)

    def unexpected_collection():
        raise AssertionError("stdio started the collector")

    monkeypatch.setattr(monitor, "lifespan", unexpected_collection)

    async def check():
        client_write, server_read = anyio.create_memory_object_stream(10)
        server_write, client_read = anyio.create_memory_object_stream(10)

        @asynccontextmanager
        async def transport():
            async with server_read, server_write:
                yield server_read, server_write

        monkeypatch.setattr(fastmcp_server, "stdio_server", transport)
        task = asyncio.create_task(server.run_stdio_async())
        try:
            async with client_write, client_read:
                async with ClientSession(client_read, client_write) as session:
                    await session.initialize()
                    tools = {tool.name for tool in (await session.list_tools()).tools}
                    assert {"get_lmstudio_status", "get_last_inference", "get_inference_history"} <= tools
                    assert monitor.get_lmstudio_status()["stream"]["state"] == "not_collected"
                    reply = await session.call_tool("get_last_inference", {})
                    assert reply.structuredContent["reason"] == "database_read_failed"
                    assert not path.exists()
                    writer = InferenceStore(path)
                    frame = b'{"timestamp":1,"data":{"type":"llm.prediction.output","modelIdentifier":"test"}}'
                    writer.append(inference_record(frame))
                    writer.append(inference_record(frame))
                    reply = await session.call_tool("get_inference_history", {})
                    assert [row["model_id"] for row in reply.structuredContent["records"]] == ["test"]
        finally:
            await client_write.aclose()
            await asyncio.wait_for(task, timeout=5)
    asyncio.run(asyncio.wait_for(check(), timeout=15))
