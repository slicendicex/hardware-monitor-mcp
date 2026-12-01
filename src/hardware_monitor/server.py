from contextlib import asynccontextmanager
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from .cpu import get_cpu_stats
from .gpu import get_gpu_stats
from .inference_store import InferenceStore
from .lmstudio import LMStudioMonitor, state_path
from .memory import get_ram_stats
from .system import get_system_info

def get_snapshot() -> dict[str, object]:
    """Sample CPU, RAM and GPU sequentially and timestamp completion in UTC."""
    result = {"cpu": get_cpu_stats(), "ram": get_ram_stats(), "gpu": get_gpu_stats()}
    result["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
    return result


class HardwareMonitorServer(FastMCP):
    def __init__(self, monitor):
        super().__init__("Hardware Monitor", host="127.0.0.1", port=8765,
                         streamable_http_path="/mcp", stateless_http=True, json_response=True)
        self.monitor = monitor
        for tool in (get_cpu_stats, get_ram_stats, get_gpu_stats, get_system_info, get_snapshot,
                     monitor.get_lmstudio_status, monitor.get_last_inference, monitor.get_inference_history):
            self.tool(annotations=ToolAnnotations(readOnlyHint=True))(tool)

    async def run_stdio_async(self):
        self.monitor.use_shared_history()
        await super().run_stdio_async()

    def streamable_http_app(self):
        app = super().streamable_http_app()
        mcp_lifespan = app.router.lifespan_context

        @asynccontextmanager
        async def lifespan(application):
            async with self.monitor.lifespan(), mcp_lifespan(application) as state:
                yield state

        app.router.lifespan_context = lifespan
        return app


server = HardwareMonitorServer(LMStudioMonitor(InferenceStore(state_path())))


if __name__ == "__main__":
    server.run(transport="streamable-http")
