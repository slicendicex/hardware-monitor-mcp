import asyncio
import io
import json
import os
import sqlite3
from contextlib import closing
from unittest.mock import MagicMock

from hardware_monitor import inference_store, lmstudio
from hardware_monitor.inference_store import InferenceStore
from hardware_monitor.lmstudio import LMStudioMonitor, inference_record, loaded_models


def event(timestamp=1_795_885_601_611, stats=None):
    return json.dumps({"timestamp": timestamp, "data": {
        "type": "llm.prediction.output", "modelIdentifier": "local/model",
        "input": "private prompt", "output": "private answer", "stats": stats,
    }}).encode()


def test_inference_schema_validates_and_discards_content():
    assert inference_record(event(stats={"promptTokensCount": 11, "predictedTokensCount": 3,
                                         "totalTokensCount": 14, "tokensPerSecond": 13.65,
                                         "timeToFirstTokenSec": 0.24, "totalTimeSec": 0.39})) == {
        "timestamp_utc": "2026-11-28T17:06:41.611000+00:00", "model_id": "local/model",
        "prompt_tokens": 11, "output_tokens": 3, "total_tokens": 14, "tokens_per_second": 13.65,
        "time_to_first_token_seconds": 0.24, "total_time_seconds": 0.39,
    }
    invalid = inference_record(event(stats={"promptTokensCount": 2**65, "predictedTokensCount": True,
                                            "tokensPerSecond": float("nan"), "totalTimeSec": -1}))
    assert all(invalid[field] is None for field in lmstudio.METRICS)
    assert inference_record(b'{"data":{"type":"llm.prediction.input"}}') is None
    assert inference_record(event(timestamp=2**64)) is None
    assert inference_record(b'{"data":null}') is None


def test_oversize_frame_is_discarded_through_next_newline(monkeypatch):
    monkeypatch.setattr(lmstudio, "MAX_FRAME_BYTES", 8)
    assert list(lmstudio.frames(io.BytesIO(b"oversized data\n{}\n"))) == [b"{}\n"]


def test_log_stream_bypasses_proxy_for_loopback(tmp_path, monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.example:8080")
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.setenv("NO_PROXY", "internal.example")
    monkeypatch.setattr(lmstudio.shutil, "which", lambda name: name)
    process = MagicMock()
    process.stdout = io.BytesIO()
    popen = MagicMock(return_value=process)
    monkeypatch.setattr(lmstudio.subprocess, "Popen", popen)

    LMStudioMonitor(InferenceStore(tmp_path / "history.sqlite3"))._read_stream()

    env = popen.call_args.kwargs["env"]
    assert env["NO_PROXY"] == "internal.example,localhost,127.0.0.1,::1"
    if os.name != "nt":
        assert env["no_proxy"] == env["NO_PROXY"]
    assert env["HTTP_PROXY"] == os.environ["HTTP_PROXY"]
    assert os.environ["NO_PROXY"] == "internal.example"


def test_only_loaded_instances_are_returned():
    assert loaded_models({"models": [
        {"key": "unloaded", "loaded_instances": []},
        {"key": "loaded", "loaded_instances": [{"id": "instance", "config": {"context_length": 4096}}]},
    ]}) == [{"model_id": "loaded", "instance_id": "instance"}]


def test_storage_retention_range_privacy_and_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(inference_store, "MAX_RECORDS", 2)
    path = tmp_path / "history.sqlite3"
    store = InferenceStore(path)
    store.initialize()
    for timestamp in (0, 1000, 2000):
        store.append(inference_record(event(timestamp)))
    restarted = LMStudioMonitor(InferenceStore(path))
    history = asyncio.run(restarted.get_inference_history(
        start_utc="1970-01-01T01:00:01+01:00", end_utc="1970-01-01T00:00:02Z"))
    assert [row["id"] for row in history["records"]] == [2]
    assert asyncio.run(restarted.get_last_inference())["inference"]["id"] == 3
    assert [row["id"] for row in asyncio.run(restarted.get_inference_history())["records"]] == [3, 2]
    assert asyncio.run(restarted.get_inference_history(start_utc="1970-01-01"))["status"] == "invalid_query"
    assert b"private" not in path.read_bytes()


def test_database_read_failure_is_distinct_from_empty_history(tmp_path):
    monitor = LMStudioMonitor(InferenceStore(tmp_path / "missing.db"))
    assert asyncio.run(monitor.get_last_inference()) == {
        "status": "unavailable", "reason": "database_read_failed", "inference": None,
    }
    assert not monitor.store.path.exists()


def test_repeated_events_do_not_consume_retention(tmp_path, monkeypatch):
    monkeypatch.setattr(inference_store, "MAX_RECORDS", 2)
    path = tmp_path / "history.sqlite3"
    store = InferenceStore(path)
    store.append(inference_record(event(0)))
    record = inference_record(event(1))
    store.append(record)
    restarted = InferenceStore(path)
    for _ in range(3):
        restarted.append(record)
    assert [row["timestamp_utc"] for row in restarted.history("", "\uffff", 10)] == [
        inference_record(event(ms))["timestamp_utc"] for ms in (1, 0)]
    restarted.append(inference_record(event(2)))
    assert [row["timestamp_utc"] for row in restarted.history("", "\uffff", 10)] == [
        inference_record(event(ms))["timestamp_utc"] for ms in (2, 1)]


def test_migration_preserves_legacy_rows_and_blocks_a_repeat(tmp_path):
    path = tmp_path / "history.sqlite3"
    record = inference_record(event(stats={"tokensPerSecond": 2}))
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE inference (
            id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp_utc TEXT NOT NULL, model_id TEXT NOT NULL,
            prompt_tokens INTEGER, output_tokens INTEGER, total_tokens INTEGER,
            tokens_per_second REAL, time_to_first_token_seconds REAL, total_time_seconds REAL
        )""")
        columns = ", ".join(record)
        placeholders = ", ".join(":" + field for field in record)
        for _ in range(2):
            db.execute(f"INSERT INTO inference ({columns}) VALUES ({placeholders})", record)
    store = InferenceStore(path)
    store.append(record)
    assert store.history("", "\uffff", 10) == [{"id": 2, **record}, {"id": 1, **record}]
