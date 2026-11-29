import sqlite3
from contextlib import closing
from pathlib import Path


MAX_RECORDS = 10_000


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
                    total_time_seconds REAL
                )""")
                db.execute("CREATE INDEX IF NOT EXISTS inference_time ON inference(timestamp_utc, id)")
        except sqlite3.Error:
            db.close()
            raise
        return db

    def initialize(self):
        with closing(self._connect()):
            pass

    def append(self, record):
        with closing(self._connect()) as db, db:
            result = db.execute("""INSERT INTO inference (
                timestamp_utc, model_id, prompt_tokens, output_tokens,
                total_tokens, tokens_per_second, time_to_first_token_seconds, total_time_seconds
            ) VALUES (
                :timestamp_utc, :model_id, :prompt_tokens, :output_tokens,
                :total_tokens, :tokens_per_second, :time_to_first_token_seconds, :total_time_seconds
            )""", record)
            db.execute("DELETE FROM inference WHERE id <= ?", (result.lastrowid - MAX_RECORDS,))

    def history(self, start, end, limit):
        uri = self.path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT * FROM inference
                WHERE timestamp_utc >= ? AND timestamp_utc < ?
                ORDER BY timestamp_utc DESC, id DESC LIMIT ?""", (start, end, limit))
            return [dict(row) for row in rows]
