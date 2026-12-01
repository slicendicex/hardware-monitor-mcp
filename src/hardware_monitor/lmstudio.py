import asyncio
import json
import math
import os
import shutil
import sqlite3
import subprocess
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Annotated

import httpx
from pydantic import Field

MODELS_URL = "http://127.0.0.1:1234/api/v1/models"
STREAM_ARGS = ("log", "stream", "--source", "model", "--filter", "output", "--stats", "--json")
MAX_FRAME_BYTES = 1024 * 1024
POLL_INTERVAL = 5
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
METRICS = {
    "prompt_tokens": "promptTokensCount",
    "output_tokens": "predictedTokensCount",
    "total_tokens": "totalTokensCount",
    "tokens_per_second": "tokensPerSecond",
    "time_to_first_token_seconds": "timeToFirstTokenSec",
    "total_time_seconds": "totalTimeSec",
}


def utc(value):
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def health(state, reason=None):
    return {"state": state, "reason": reason, "checked_at_utc": utc(datetime.now(timezone.utc))}


def state_path():
    windows_state = os.environ.get("LOCALAPPDATA")
    root = Path(windows_state) if windows_state else Path.home() / ".local" / "state"
    return root / "HardwareMonitorMCP" / "inference.sqlite3"


def inference_record(frame):
    try:
        event = json.loads(frame)
        data = event["data"]
        if data["type"] != "llm.prediction.output" or type(event["timestamp"]) is not int:
            return None
        timestamp = utc(EPOCH + timedelta(milliseconds=event["timestamp"]))
        model_id = data["modelIdentifier"]
        if not isinstance(model_id, str) or not 0 < len(model_id) <= 512:
            return None
        model_id.encode("utf-8")
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return None

    stats = data.get("stats")
    stats = stats if isinstance(stats, dict) else {}
    record = {"timestamp_utc": timestamp, "model_id": model_id}
    for field, source in METRICS.items():
        value = stats.get(source)
        if field.endswith("_tokens"):
            valid = type(value) is int and 0 <= value < 2**63
        else:
            valid = type(value) in (int, float) and 0 <= value <= 1e308 and math.isfinite(value)
        record[field] = value if valid else None
    return record


def frames(pipe):
    while line := pipe.readline(MAX_FRAME_BYTES + 1):
        if len(line) <= MAX_FRAME_BYTES:
            yield line
            continue
        while line and not line.endswith(b"\n"):
            line = pipe.readline(MAX_FRAME_BYTES + 1)


def loaded_models(payload):
    models = payload["models"]
    if not isinstance(models, list):
        raise ValueError("Invalid models list")
    result = []
    for model in models:
        key = model["key"]
        instances = model["loaded_instances"]
        if not isinstance(key, str) or not isinstance(instances, list):
            raise ValueError("Invalid model entry")
        key.encode("utf-8")
        for instance in instances:
            instance_id = instance["id"]
            if not isinstance(instance_id, str):
                raise ValueError("Invalid model instance")
            instance_id.encode("utf-8")
            result.append({"model_id": key, "instance_id": instance_id})
    return result


def history_bound(value, fallback):
    if value is None:
        return fallback
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("Use an ISO 8601 timestamp with a UTC offset")
    return utc(parsed)


class LMStudioMonitor:
    def __init__(self, store):
        self.store = store
        self._stop = Event()
        self._process_lock = Lock()
        self._process = None
        self._rest = {**health("starting"), "loaded_models": None}
        self._stream = health("starting")
        self._storage = health("starting")
        self._last_event = None

    def use_shared_history(self):
        self._rest = {**health("not_collected", "http_collector_only"), "loaded_models": None}
        self._stream = health("not_collected", "http_collector_only")
        self._storage = health("read_only", "shared_history")

    @asynccontextmanager
    async def lifespan(self):
        self._stop.clear()
        thread = Thread(target=self._collect_stream, name="lmstudio-stream")
        thread.start()
        rest = asyncio.create_task(self._poll_rest())
        try:
            yield
        finally:
            rest.cancel()
            try:
                await asyncio.gather(rest, return_exceptions=True)
            finally:
                await asyncio.to_thread(self._stop_stream, thread)

    async def _poll_rest(self):
        async with httpx.AsyncClient(trust_env=False, timeout=2) as client:
            while True:
                models = None
                try:
                    response = await client.get(MODELS_URL)
                    response.raise_for_status()
                    models = loaded_models(response.json())
                    status = health("available")
                except httpx.HTTPStatusError as exc:
                    status = health("unavailable", f"http_{exc.response.status_code}")
                except httpx.TimeoutException:
                    status = health("unavailable", "timeout")
                except httpx.HTTPError:
                    status = health("unavailable", "connection_error")
                except (ValueError, TypeError, KeyError, RecursionError):
                    status = health("unavailable", "invalid_response")
                self._rest = {**status, "loaded_models": models}
                await asyncio.sleep(POLL_INTERVAL)

    def _collect_stream(self):
        try:
            self.store.initialize()
            self._storage = health("available")
        except (OSError, sqlite3.Error):
            self._storage = health("unavailable", "database_init_failed")

        delay = 1
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                self._read_stream()
                reason = "stream_closed"
            except FileNotFoundError:
                reason = "lms_missing"
            except OSError:
                reason = "stream_failed"
            if self._stop.is_set():
                break
            self._stream = health("retrying", reason)
            if time.monotonic() - started >= 30:
                delay = 1
            self._stop.wait(delay)
            delay = min(delay * 2, 30)

    def _read_stream(self):
        exe = shutil.which("lms.exe" if os.name == "nt" else "lms")
        if exe is None:
            raise FileNotFoundError
        # The log subscriber connects to LM Studio on loopback.
        env = os.environ.copy()
        no_proxy = env.get("no_proxy") or env.get("NO_PROXY")
        env["NO_PROXY"] = ",".join(filter(None, (no_proxy, "localhost,127.0.0.1,::1")))
        if os.name != "nt":
            env["no_proxy"] = env["NO_PROXY"]
        with self._process_lock:
            if self._stop.is_set():
                return
            process = subprocess.Popen(
                [exe, *STREAM_ARGS], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                env=env,
            )
            self._process = process
        try:
            with process:
                self._stream = health("listening")
                try:
                    for frame in frames(process.stdout):
                        if self._stop.is_set():
                            break
                        record = inference_record(frame)
                        if record is not None:
                            try:
                                self.store.append(record)
                                self._last_event = max(self._last_event or "", record["timestamp_utc"])
                                self._storage = health("available")
                            except (OSError, sqlite3.Error):
                                self._storage = health("unavailable", "database_write_failed")
                finally:
                    self._kill(process)
        finally:
            with self._process_lock:
                self._process = None

    @staticmethod
    def _kill(process):
        try:
            process.kill()
        except ProcessLookupError:
            pass

    def _stop_stream(self, thread):
        with self._process_lock:
            self._stop.set()
            if self._process is not None:
                self._kill(self._process)
        thread.join()
        self._stream = health("stopped")

    def get_lmstudio_status(self) -> dict[str, object]:
        """Read the last background check for the LM Studio REST API, CLI stream and database."""
        return {"rest": self._rest, "stream": {**self._stream, "last_event_at_utc": self._last_event},
                "storage": self._storage}

    async def get_last_inference(self) -> dict[str, object]:
        """Read the latest stored inference, with null when history is empty."""
        result = await self.get_inference_history(limit=1)
        records = result["records"]
        return {"status": result["status"], "reason": result["reason"],
                "inference": records[0] if records else None}

    async def get_inference_history(
        self, start_utc: str | None = None, end_utc: str | None = None,
        limit: Annotated[int, Field(ge=1, le=500)] = 100,
    ) -> dict[str, object]:
        """Read stored inferences newest first, from inclusive start to exclusive end (ISO 8601 with offset)."""
        try:
            start = history_bound(start_utc, "")
            end = history_bound(end_utc, "\uffff")
            if start >= end or not 1 <= limit <= 500:
                raise ValueError
        except (ValueError, OverflowError):
            return {"status": "invalid_query", "reason": "invalid_range_or_limit", "records": []}
        try:
            records = await asyncio.to_thread(self.store.history, start, end, limit)
        except (OSError, sqlite3.Error):
            return {"status": "unavailable", "reason": "database_read_failed", "records": []}
        return {"status": "available", "reason": None, "records": records}
