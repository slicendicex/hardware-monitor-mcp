import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path


MAX_RECORDS = 10_000
RECORD_COLUMNS = (
    "timestamp_utc", "model_id", "prompt_tokens", "output_tokens", "total_tokens",
    "tokens_per_second", "time_to_first_token_seconds", "total_time_seconds",
)
HISTORY_COLUMNS = ", ".join(("id", *RECORD_COLUMNS))


def event_key(record):
    values = [record[column] for column in RECORD_COLUMNS]
    # SQLite stores the timing and throughput fields as REAL.
    values[5:] = [float(value) or 0.0 if value is not None else None for value in values[5:]]
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode("utf-8")).hexdigest()


class InferenceStore:
    def __init__(self, path: Path):
        self.path = path

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=1)
        try:
            with db:
                db.execute("""CREATE TABLE IF NOT EXISTS inference (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    prompt_tokens INTEGER,
                    output_tokens INTEGER,
                    total_tokens INTEGER,
                    tokens_per_second REAL,
                    time_to_first_token_seconds REAL,
                    total_time_seconds REAL,
                    event_key TEXT
                )""")
                db.execute("CREATE INDEX IF NOT EXISTS inference_time ON inference(timestamp_utc, id)")
                if not self._has_event_key(db):
                    db.execute("BEGIN IMMEDIATE")
                    if not self._has_event_key(db):
                        db.execute("ALTER TABLE inference ADD COLUMN event_key TEXT")
                        db.execute("CREATE UNIQUE INDEX inference_event_key ON inference(event_key)")
                        db.row_factory = sqlite3.Row
                        rows = db.execute(f"SELECT {HISTORY_COLUMNS} FROM inference ORDER BY id").fetchall()
                        # Keep existing history and reserve the key on the oldest matching row.
                        db.executemany("UPDATE OR IGNORE inference SET event_key = ? WHERE id = ?",
                                       ((event_key(row), row["id"]) for row in rows))
                db.execute("CREATE UNIQUE INDEX IF NOT EXISTS inference_event_key ON inference(event_key)")
        except sqlite3.Error:
            db.close()
            raise
        return db

    @staticmethod
    def _has_event_key(db):
        return any(column[1] == "event_key" for column in db.execute("PRAGMA table_info(inference)"))

    def initialize(self):
        with closing(self._connect()):
            pass

    def append(self, record):
        with closing(self._connect()) as db, db:
            result = db.execute("""INSERT INTO inference (
                timestamp_utc, model_id, prompt_tokens, output_tokens,
                total_tokens, tokens_per_second, time_to_first_token_seconds, total_time_seconds, event_key
            ) VALUES (
                :timestamp_utc, :model_id, :prompt_tokens, :output_tokens,
                :total_tokens, :tokens_per_second, :time_to_first_token_seconds, :total_time_seconds, :event_key
            ) ON CONFLICT(event_key) DO NOTHING""", {**record, "event_key": event_key(record)})
            if result.rowcount:
                db.execute("""DELETE FROM inference WHERE id <= (
                    SELECT id FROM inference ORDER BY id DESC LIMIT 1 OFFSET ?
                )""", (MAX_RECORDS,))

    def history(self, start, end, limit):
        uri = self.path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(f"""SELECT {HISTORY_COLUMNS} FROM inference
                WHERE timestamp_utc >= ? AND timestamp_utc < ?
                ORDER BY timestamp_utc DESC, id DESC LIMIT ?""", (start, end, limit))
            return [dict(row) for row in rows]
